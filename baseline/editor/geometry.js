import {
  Shape,
  Path,
  ExtrudeGeometry,
  BufferGeometry,
  Float32BufferAttribute,
  Box3,
  Vector3,
  Matrix4,
} from 'three';
import { STLLoader } from 'three/addons/loaders/STLLoader.js';
import { OBJLoader } from 'three/addons/loaders/OBJLoader.js';
import { SVGLoader } from 'three/addons/loaders/SVGLoader.js';
import DxfParser from 'dxf-parser';
import { gunzipSync, unzipSync } from 'fflate';

export function check(value, msg = 'Invalid or unsupported geometry') {
  if (!value) throw Error(msg);
}
export const encode = (bytes) => {
  let s = '';
  for (let i = 0; i < bytes.length; i += 32768) s += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(s);
};
export async function upload(bytes) {
  check(bytes.length <= 8388608, 'Choose a file up to 8 MiB');
  return (await call('design_asset', { blob: encode(bytes) }))._meta.asset;
}
export async function read(asset,progress) {
  let bytes,
    offset = 0;
  do {
    const { blob, size } = (await call('design_asset', { asset, offset }))._meta;
    bytes ??= new Uint8Array(size);
    const piece = Uint8Array.from(atob(blob), (c) => c.charCodeAt(0));
    check(piece.length);
    bytes.set(piece, offset);
    offset += piece.length;
    progress?.(offset,size);
  } while (offset < bytes.length);
  return bytes;
}
const v = (x, y, z) => new Vector3(x, y, z);
function extrude(shape, h) {
  return new ExtrudeGeometry(shape, { depth: h, bevelEnabled: false, curveSegments: 32 });
}
function plate(w, d, t, holes, h) {
  const shape = new Shape();
  shape.moveTo(-w / 2, -d / 2);
  shape.lineTo(w / 2, -d / 2);
  shape.lineTo(w / 2, d / 2);
  shape.lineTo(-w / 2, d / 2);
  shape.closePath();
  for (const [x, y] of holes) {
    const ring = new Path();
    ring.absarc(x, y, h / 2, 0, Math.PI * 2, true);
    shape.holes.push(ring);
  }
  return extrude(shape, t);
}
export function centers(d) {
  const x = d.width / 2 - d.inset,
    y = d.depth / 2 - d.inset;
  return [
    [-x, -y],
    [x, -y],
    [x, y],
    [-x, y],
  ];
}
function builtIn(m) {
  const d = m.dimensions,
    { width: w, depth: y, height: z, wall: t, hole: h, clearance: c, pivot: p } = d;
  if (m.kind === 'camera') {
    const base = plate(w + 2 * (c + t), y, t, [[0, 0]], h);
    const arms = [-1, 1].map((side) =>
      plate(z, y, t, [[z / 2 - p, 0]], h)
        .rotateY(Math.PI / 2)
        .translate(side * (w / 2 + c + t / 2) - t / 2, 0, z / 2 + t),
    );
    return [base, ...arms];
  }
  if (m.kind === 'profile') return [extrude(new Shape(m.outline.map(([x, y]) => v(x, y, 0))), z)];
  return [plate(w, y, z, m.kind === 'panel' ? centers(d) : [], h)];
}
function raw(positions, index) {
  const g = new BufferGeometry();
  g.setAttribute('position', new Float32BufferAttribute(positions, 3));
  if (index) g.setIndex(Array.from(index));
  return g;
}
function xml(s) {
  check(!/<!DOCTYPE|<!ENTITY/i.test(s), 'External XML declarations are unsupported');
  const doc = new DOMParser().parseFromString(s, 'application/xml');
  check(!doc.querySelector('parsererror'));
  return doc;
}
// Read only Core mesh geometry. Resource links and embedded textures never load.
function threeMF(bytes) {
  let total = 0;
  const zip = unzipSync(bytes, {
    filter: (f) => {
      if (!/\.model$/i.test(f.name)) return false;
      total += f.originalSize;
      check(total < 32 * 1024 * 1024, '3MF model exceeds the unpacked limit');
      return true;
    },
  });
  const files = Object.values(zip);
  check(files.length === 1, 'Select a single-model 3MF');
  const doc = xml(new TextDecoder().decode(files[0]));
  const unit = { millimeter: 1, inch: 25.4, foot: 304.8, meter: 1000, centimeter: 10, micron: 0.001 }[
    doc.documentElement.getAttribute('unit') || 'millimeter'
  ];
  check(unit);
  const out = [],
    objects = new Map();
  let remaining = 250000,
    visits = 0;
  for (const o of doc.querySelectorAll('object')) objects.set(o.getAttribute('id'), o);
  function place(node, parent, depth) {
    check(depth < 32 && ++visits <= 1024, 'Unsupported 3MF component hierarchy');
    const obj = objects.get(node.getAttribute('objectid'));
    check(obj);
    const mat = parent.clone(),
      attr = node.getAttribute('transform');
    if (attr) {
      const a = attr.trim().split(/\s+/).map(Number);
      check(a.length === 12 && a.every(Number.isFinite));
      mat.multiply(
        new Matrix4().fromArray([
          ...a.slice(0, 3),
          0,
          ...a.slice(3, 6),
          0,
          ...a.slice(6, 9),
          0,
          ...a.slice(9),
          1,
        ]),
      );
    }
    for (const c of obj.querySelectorAll('component')) place(c, mat, depth + 1);
    const ts = obj.querySelectorAll('triangle');
    if (!ts.length) return;
    remaining -= ts.length;
    check(remaining >= 0);
    const values = (selector, keys) =>
      Array.from(obj.querySelectorAll(selector)).flatMap((e) =>
        keys.map((k) => {
          check(e.hasAttribute(k));
          return Number(e.getAttribute(k));
        }),
      );
    out.push(
      raw(values('vertex', ['x', 'y', 'z']), values('triangle', ['v1', 'v2', 'v3']))
        .applyMatrix4(mat)
        .scale(unit, unit, unit),
    );
  }
  for (const i of doc.querySelectorAll('build item')) place(i, new Matrix4(), 0);
  return out;
}
function profiles(text, fmt) {
  const loader = new SVGLoader();
  loader.defaultUnit = 'mm';
  if (fmt === 'svg') {
    const doc = xml(text);
    check(
      !doc.querySelector('script,image,use,foreignObject,style,iframe') && !/url\s*\(|href\s*=/i.test(text),
      'Use plain SVG outlines without links',
    );
    return loader
      .parse(text)
      .paths.flatMap((p) => SVGLoader.createShapes(p))
      .map((s) => extrude(s, 1).rotateX(Math.PI));
  }
  const drawing = new DxfParser().parseSync(text);
  const units = { 0: 1, 1: 25.4, 2: 304.8, 4: 1, 5: 10, 6: 1000 }[drawing.header?.$INSUNITS || 0];
  check(units, 'Unsupported DXF units');
  const paths = [],
    lines = [];
  for (const e of drawing.entities) {
    if (e.type === 'LINE') {
      lines.push(e.vertices);
      continue;
    }
    if (e.type === 'CIRCLE') {
      const p = new Path();
      p.absarc(e.center.x, e.center.y, e.radius, 0, Math.PI * 2, true);
      paths.push(p);
      continue;
    }
    check(
      ['LWPOLYLINE', 'POLYLINE'].includes(e.type) && e.shape && !e.vertices.some((v) => v.bulge),
      'Use closed, straight DXF polylines, connected lines or circles',
    );
    const p = new Path(e.vertices.map((a) => v(a.x, a.y, 0)));
    p.closePath();
    paths.push(p);
  }
  const near = (a, b) => Math.hypot(a.x - b.x, a.y - b.y) < 1e-6;
  check(lines.length <= 4096);
  while (lines.length) {
    const pts = lines.pop();
    while (!near(pts.at(-1), pts[0])) {
      const i = lines.findIndex((pair) => pair.some((a) => near(a, pts.at(-1))));
      check(i >= 0, 'DXF contour is open');
      const [a, b] = lines.splice(i, 1)[0];
      pts.push(near(a, pts.at(-1)) ? b : a);
    }
    paths.push(new Path(pts.map((a) => v(a.x, a.y, 0))));
  }
  return SVGLoader.createShapes({ subPaths: paths, userData: { style: { fillRule: 'evenodd' } } }).map((s) =>
    extrude(s, 1).scale(units, units, 1),
  );
}
let kernel;
export async function decode(bytes, fmt) {
  const text = () => new TextDecoder().decode(bytes);
  let parts,
    kind = 'mesh';
  switch (fmt) {
    case 'stl': {
      if (bytes.length >= 84) {
        const count = new DataView(bytes.buffer).getUint32(80, true);
        check(
          count * 50 + 84 === bytes.length || /^\s*solid/i.test(new TextDecoder().decode(bytes.slice(0, 80))),
          'Invalid STL header',
        );
      }
      parts = [new STLLoader().parse(bytes.buffer)];
      break;
    }
    case 'obj': {
      parts = [];
      new OBJLoader().parse(text()).traverse((o) => {
        if (o.isMesh) parts.push(o.geometry);
      });
      break;
    }
    case '3mf':
      parts = threeMF(bytes);
      break;
    case 'svg':
    case 'dxf':
      parts = profiles(text(), fmt);
      kind = 'drawing';
      break;
    case 'step':
    case 'stp': {
      const source = text()
        .replace(/\/\*[\s\S]*?\*\//g, '')
        .replace(/'(?:''|[^'])*'/g, "''");
      check(/ISO-10303-21;/i.test(source), 'Invalid STEP header');
      kernel ??= await occtimportjs({
        wasmBinary: gunzipSync(await read('step-reader')),
        locateFile: () => 'local.wasm',
      });
      const result = kernel.ReadStepFile(bytes, { linearUnit: 'millimeter' });
      check(result.success, 'STEP could not be read');
      kind = /\b(?:MANIFOLD_SOLID_BREP|BREP_WITH_VOIDS|FACETED_BREP)\s*\(/i.test(source)
        ? 'solid'
        : 'surface';
      parts = result.meshes.map((o) => {
        const g = raw(o.attributes.position.array, o.index.array);
        g.userData.faces = o.brep_faces;
        g.userData.component = o.name;
        return g;
      });
      break;
    }
    default:
      throw Error('Choose STEP, STL, OBJ, 3MF, DXF or SVG');
  }
  const b = bounds(parts),
    size = b.getSize(v()).toArray();
  check(size[0] > 0 && size[1] > 0, 'Use a model with measurable X and Y spans');
  if (!size[2] && kind === 'mesh') throw Error('Flat mesh. Use a solid mesh or a drawing to extrude.');
  const [width, depth, height] = size.map((n) => +n.toFixed(5));
  return { parts, kind, dimensions: { width, depth, height: kind === 'drawing' ? 4 : height } };
}
function bounds(parts) {
  const b = new Box3();
  let count = 0;
  check(parts.length > 0 && parts.length <= 1024, 'No supported parts or too many components');
  for (const g of parts) {
    const p = g.attributes.position;
    count += g.index?.count ?? p.count;
    check(count <= 750000 && p.count && count % 3 === 0, 'Use up to 250,000 complete triangles');
    check(p.array.every(Number.isFinite) && (!g.index || g.index.array.every((i) => i < p.count)));
    g.computeBoundingBox();
    b.union(g.boundingBox);
  }
  return b;
}
let cached;
export async function geometry(m) {
  let parts;
  if (m.asset) {
    if (cached?.id !== m.asset) cached = { id: m.asset, ...(await decode(await read(m.asset), m.format)) };
    check(cached.kind === m.kind);
    parts = cached.parts;
  } else parts = builtIn(m);
  const b = bounds(parts),
    span = b.getSize(v()),
    mid = b.getCenter(v());
  const d = m.dimensions,
    scale =
      m.cad || m.mechanism || m.kind === 'camera'
        ? v(1, 1, 1)
        : v(d.width / span.x, d.depth / span.y, d.height / span.z);
  return parts.map((g, i) => {
    const flat = g.index ? g.toNonIndexed() : g.clone();
    flat.translate(-mid.x, -mid.y, -mid.z).scale(...scale.toArray());
    flat.computeBoundingBox();
    const xyz = flat.attributes.position.array;
    const groups = new Int32Array(xyz.length / 9),
      planes = new Map();
    for (let f = 0; f < groups.length; f++) {
      groups[f] = f;
      // Planar sides of generated extrusions use one selectable surface.
      if (!m.asset)
        for (let k = 0; k < 3; k++) {
          const j = f * 9 + k;
          if (xyz[j] !== xyz[j + 3] || xyz[j] !== xyz[j + 6]) continue;
          const tag = k + ':' + xyz[j];
          if (!planes.has(tag)) planes.set(tag, f);
          groups[f] = planes.get(tag);
          break;
        }
    }
    for (const face of g.userData.faces || [])
      if (face.first >= 0 && face.last < groups.length) groups.fill(face.first, face.first, face.last + 1);
    return {
      xyz,
      groups,
      name: m.mechanism ? g.userData.component : undefined,
      origin: mid.toArray(),
      center: flat.boundingBox.getCenter(v()).toArray(),
      id: i,
    };
  });
}
// Always export the assembled model. View clipping and explosion are inspection only.
// Merge the holder at the two rectangular seats. Remove the touching faces,
// replace the floor with the actual inner span, and subdivide both side edges
// to match the four seat corners. No boolean tolerance between touching solids.
export function joined(parts, d) {
  const out = [],
    t = d.wall,
    x = (d.width + 2 * d.clearance) / 2,
    X = x + t,
    y = d.depth / 2,
    z = -(d.height + t) / 2,
    h = z + t;
  const snap = (n, levels) => levels.find((l) => Math.abs(n - l) < 1e-4) ?? n;
  function keep(a, test) {
    for (let i = 0; i < a.length; i += 9) {
      const tri = Array.from(a.subarray(i, i + 9), (n, k) =>
        snap(
          n,
          [
            [x, -x, X, -X],
            [y, -y],
            [z, h, -z],
          ][k % 3],
        ),
      );
      const plane = (k, n) => [0, 3, 6].every((j) => tri[k + j] === n);
      if (test(plane)) out.push(...tri);
    }
  }
  keep(parts[0].xyz, (p) => !p(2, h) && !p(1, y) && !p(1, -y));
  for (const arm of parts.slice(1)) keep(arm.xyz, (p) => !p(2, h));
  const inner = plate(2 * x, 2 * y, t, [[0, 0]], d.hole).translate(0, 0, z);
  keep(inner.attributes.position.array, (p) => p(2, h));
  for (const side of [-1, 1]) {
    const front = side * y,
      A = [-X, front, z],
      B = [X, front, z],
      rim = [X, x, -x, -X].map((a) => [a, front, h]);
    for (const [a, b, c] of [[A, B, rim[0]], ...rim.slice(1).map((pt, i) => [A, rim[i], pt])]) {
      if (side < 0) out.push(...a, ...b, ...c);
      else out.push(...a, ...c, ...b);
    }
  }
  return [{ xyz: new Float32Array(out) }];
}
export function stl(parts, model) {
  if (model.kind === 'camera') parts = joined(parts, model.dimensions);
  const n = parts.reduce((s, p) => s + p.xyz.length / 9, 0);
  const b = new Uint8Array(84 + n * 50),
    out = new DataView(b.buffer);
  out.setUint32(80, n, true);
  let at = 84;
  for (const { xyz: a } of parts)
    for (let i = 0; i < a.length; i += 9) {
      const first = v().fromArray(a, i),
        normal = v()
          .fromArray(a, i + 3)
          .sub(first)
          .cross(
            v()
              .fromArray(a, i + 6)
              .sub(first),
          )
          .normalize();
      for (const f of [...normal.toArray(), ...a.subarray(i, i + 9)]) {
        out.setFloat32(at, f, true);
        at += 4;
      }
      at += 2;
    }
  return b;
}
