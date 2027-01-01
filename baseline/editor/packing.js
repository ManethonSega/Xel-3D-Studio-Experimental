import { check, joined } from './geometry.js';
import { screen } from './print.js';
import { inputMesh, build } from './sections.js';
import { zipSync, strToU8 } from 'fflate';

export async function tag(bytes) {
  const hash = await crypto.subtle.digest('SHA-256', bytes);
  return Array.from(new Uint8Array(hash).slice(0, 8), (n) => n.toString(16).padStart(2, '0')).join('');
}
export {download} from './export.js';
export function sources(K, m, parts, split) {
  let pieces;
  if (m.split) {
    const r = split || build(K, m, parts, m.split);
    check(!r.traps.length, r.traps.join(' '));
    pieces = r.output;
  } else {
    const bodies = m.kind === 'camera' ? joined(parts, m.dimensions) : parts;
    const xyz = new Float32Array(bodies.reduce((n, b) => n + b.xyz.length, 0));
    let offset = 0;
    for (const b of bodies) {
      xyz.set(b.xyz, offset);
      offset += b.xyz.length;
    }
    pieces = [{ name: 'whole', mesh: { xyz }, material: m.printer.pieces.whole || m.printer.material }];
  }
  return pieces.map((o) => ({
    name: o.name,
    xyz: o.mesh.xyz,
    material: o.material,
    project: m.project,
    revision: m.revision,
    title: m.title,
    grade: o.material === m.printer.material ? m.printer.grade : '',
    process: [m.printer.nozzle, m.printer.raft, m.printer.brim, m.printer.support],
    orientation: m.printer.orientation,
  }));
}
const orders = ['XYZ', 'YXZ', 'XZY', 'ZXY', 'YZX', 'ZYX'];
const allowed = (mode) => ({ fixed: 1, flat: 2, any: 6 })[mode];
export const rotations = (item, p) =>
  orders.slice(0, Math.min(allowed(item.orientation), allowed(p.orientation)));
const epsilon = 1e-6;
// Odd permutations also reverse X to preserve handedness. Plate controls use
// top-left coordinates while 3MF and the solid kernel use positive Y upwards.
function orient(K, item, order, p) {
  const axes = [...order].map((c) => 'XYZ'.indexOf(c)),
    sign = ['YXZ', 'XZY', 'ZYX'].includes(order) ? -1 : 1;
  const xyz = new Float32Array(item.xyz.length);
  const lo = [Infinity, Infinity, Infinity],
    hi = lo.map((x) => -x);
  for (let i = 0; i < xyz.length; i += 3)
    for (let k = 0; k < 3; k++) {
      const n = (xyz[i + k] = item.xyz[i + axes[k]] * (k ? 1 : sign));
      lo[k] = Math.min(lo[k], n);
      hi[k] = Math.max(hi[k], n);
    }
  const pad = p.brim + p.support;
  const [w, h, z] = hi.map((n, k) => n - lo[k] + (k === 2 ? p.raft : 2 * pad));
  const solid = inputMesh(K, [{ xyz }]);
  const held = [];
  const hold = (o) => {
    held.push(o);
    return o;
  };
  try {
    check(!solid.isEmpty() && solid.volume() > 0, item.name + ' needs a closed solid');
    const outline = hold(solid.project());
    check(!outline.isEmpty(), 'Empty projection for ' + item.name);
    const local = hold(outline.translate([pad - lo[0], pad - lo[1]]));
    const expanded = pad ? hold(local.offset(pad, 'Miter', 2)) : local;
    const separated = p.spacing ? hold(expanded.offset(p.spacing / 2, 'Miter', 2)) : expanded;
    const shape = expanded.toPolygons();
    const inspection = screen(
      [{ xyz }],
      2,
      item.material === p.material && item.grade === p.grade ? p.overhang : null,
      p.nozzle,
    );
    return {
      xyz,
      lo,
      w,
      h,
      z,
      shape,
      inspection,
      actual: local.toPolygons(),
      spaced: separated.toPolygons(),
    };
  } finally {
    solid.delete();
    for (const obj of held) obj.delete();
  }
}
const overlap = (a, b, g) =>
  a.x + a.w + g > b.x + epsilon &&
  a.y + a.h + g > b.y + epsilon &&
  b.x + b.w + g > a.x + epsilon &&
  b.y + b.h + g > a.y + epsilon;
export function packing(K, p, items, solo) {
  const cache = new Map();
  function geometry(row) {
    const item = items.get(row.id);
    check(item && rotations(item, p).includes(row.order), 'Invalid part or locked rotation');
    const key = item.key + row.order;
    if (!cache.has(key)) cache.set(key, orient(K, item, row.order, p));
    return cache.get(key);
  }
  function bounds(row) {
    const { w, h } = geometry(row);
    return { ...row, w, h };
  }
  function intersects(a, b, exclude = false) {
    if (!overlap(a, b, exclude ? 0 : p.spacing)) return false;
    const poly = (r) =>
      geometry(r)[exclude ? 'shape' : 'spaced'].map((loop) =>
        loop.map(([x, y]) => [r.x + x, p.y - r.y - r.h + y]),
      );
    const left = new K.CrossSection(poly(a), 'NonZero');
    try {
      const right = exclude
        ? [
            [
              [b.x, p.y - b.y - b.h],
              [b.x + b.w, p.y - b.y - b.h],
              [b.x + b.w, p.y - b.y],
              [b.x, p.y - b.y],
            ],
          ]
        : poly(b);
      const other = new K.CrossSection(right, 'NonZero');
      try {
        const common = left.intersect(other);
        try {
          return common.area() > 1e-7;
        } finally {
          common.delete();
        }
      } finally {
        other.delete();
      }
    } finally {
      left.delete();
    }
  }
  function valid(row, others) {
    const a = bounds(row),
      g = geometry(row),
      m = p.margin;
    if (
      !Number.isSafeInteger(a.plate) ||
      a.plate < 1 ||
      ![a.x, a.y].every(Number.isFinite) ||
      a.x < m - epsilon ||
      a.y < m - epsilon ||
      a.x + a.w > p.x - m + epsilon ||
      a.y + a.h > p.y - m + epsilon ||
      g.z > p.z + epsilon
    )
      return false;
    if (
      p.shape === 'circle' &&
      g.shape.some((loop) =>
        loop.some(([x, y]) => Math.hypot(x + a.x - p.x / 2, a.y + a.h - y - p.y / 2) > p.x / 2 - m + epsilon),
      )
    )
      return false;
    if (p.exclude.some(([x, y, w, h]) => intersects(a, { x, y, w, h }, true))) return false;
    const item = items.get(a.id);
    return !others.some(
      (r) =>
        r.plate === a.plate && (solo || items.get(r.id).family !== item.family || intersects(a, bounds(r))),
    );
  }
  function place(id, rows) {
    const plates = [...new Set(rows.map((r) => r.plate))].sort((a, b) => a - b);
    let next = 1;
    while (plates.includes(next)) next++;
    for (const plate of [...plates, next]) {
      const group = rows.filter((r) => r.plate === plate);
      if (group.length && (solo || items.get(group[0].id).family !== items.get(id).family)) continue;
      for (const order of rotations(items.get(id), p)) {
        const row = { id, order, plate, locked: false };
        const { w, h } = geometry(row),
          m = p.margin;
        const xs = new Set([m, (p.x - w) / 2, p.x - w - m]),
          ys = new Set([m, (p.y - h) / 2, p.y - h - m]);
        function edges(x, y, width, height, gap) {
          xs.add(x + width + gap);
          xs.add(x - w - gap);
          ys.add(y + height + gap);
          ys.add(y - h - gap);
        }
        for (const b of p.exclude) edges(...b, 0);
        for (const r of group) {
          const b = bounds(r);
          edges(b.x, b.y, b.w, b.h, p.spacing);
        }
        const sorted = (s) => [...s].sort((a, b) => a - b);
        for (const y of sorted(ys))
          for (const x of sorted(xs)) {
            const candidate = { ...row, x, y };
            if (valid(candidate, group)) return candidate;
          }
      }
    }
    throw Error(
      items.get(id).name + ' cannot be placed. Review the split or printer. Locked constraints kept.',
    );
  }
  function verify(rows, complete = true) {
    const seen = new Set(),
      plates = new Map();
    for (const r of rows) {
      const others = plates.get(r.plate) || [];
      check(
        !seen.has(r.id) && items.has(r.id) && valid(r, others),
        'Check placement for ' + r.id + ' · bed, gap, material, rotation or lock conflict',
      );
      seen.add(r.id);
      others.push(r);
      plates.set(r.plate, others);
    }
    check(!complete || seen.size === items.size, 'Incomplete job. Resume before exporting.');
  }
  return { place, valid, geometry, verify };
}
const escape = (s) =>
  String(s)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;');
export function make3mf(rows, items, engine, p) {
  const objects = [], build = [], settings = [];
  const plates = [...new Set(rows.map(r => r.plate))].sort((a,b) => a-b);
  const groups = plates.map(() => []);
  const cols = Math.ceil(Math.sqrt(plates.length));
  const meta = (key, value) => '<metadata key="'+key+'" value="'+escape(String(value))+'"/>';
  rows.forEach((r, index) => {
    const { xyz, lo, h } = engine.geometry(r),
      id = index + 1;
    const name = items.get(r.id).name + ' ' + r.id + ' ' + items.get(r.id).material;
    const keys = new Map(),
      vertices = [],
      triangles = [],
      indices = [];
    const pad = p.brim + p.support;
    const origin = [r.x + pad, p.y - r.y - h + pad, 0];
    for (let i = 0; i < xyz.length; i += 3) {
      const v = origin.map((n, k) => n + xyz[i + k] - lo[k]);
      const key = v.join(',');
      if (!keys.has(key)) {
        keys.set(key, vertices.length);
        vertices.push('<vertex x="' + v[0] + '" y="' + v[1] + '" z="' + v[2] + '"/>');
      }
      indices.push(keys.get(key));
      if (indices.length === 3) {
        triangles.push('<triangle v1="' + indices[0] + '" v2="' + indices[1] + '" v3="' + indices[2] + '"/>');
        indices.length = 0;
      }
    }
    objects.push(
      '<object type="model" id="' +
        id +
        '" name="' +
        escape(name) +
        '"><mesh><vertices>' +
        vertices.join('') +
        '</vertices><triangles>' +
        triangles.join('') +
        '</triangles></mesh></object>',
    );
    const n=plates.indexOf(r.plate), dx=(n%cols)*1.2*p.x, dy=-Math.floor(n/cols)*1.2*p.y;
    build.push(`<item objectid="${id}" transform="1 0 0 0 1 0 0 0 1 ${dx} ${dy} 0"/>`);
    settings.push(`<object id="${id}">${meta('name',name)}${meta('extruder',1)}</object>`);
    groups[n].push('<model_instance>'+meta('object_id',id)+meta('instance_id',0)+meta('identify_id',id)+'</model_instance>');
  });
  const xml = '<?xml version="1.0" encoding="UTF-8"?>';
  groups.forEach((g,i)=>settings.push('<plate>'+meta('plater_id',i+1)+meta('plater_name','Plate '+plates[i])+meta('locked','false')+g.join('')+'</plate>'));
  return zipSync({
    'Metadata/model_settings.config': strToU8(xml+'<config>'+settings.join('')+'</config>'),
    'Metadata/project_settings.config': strToU8(JSON.stringify({printable_area:['0x0',p.x+'x0',p.x+'x'+p.y,'0x'+p.y],printable_height:String(p.z)})),
    '[Content_Types].xml': strToU8(
      xml +
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/><Default Extension="config" ContentType="application/octet-stream"/></Types>',
    ),
    '_rels/.rels': strToU8(
      xml +
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel" Target="/3D/3dmodel.model"/></Relationships>',
    ),
    '3D/3dmodel.model': strToU8(
      xml +
        '<model xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><metadata name="Application">OrcaSlicer-2.5.5+Xel.0.38.0</metadata><metadata name="Designer">Xel 3D Studio</metadata><metadata name="BambuStudio:3mfVersion">1</metadata><resources>' +
        objects.join('') +
        '</resources><build>' +
        build.join('') +
        '</build></model>',
    ),
  });
}
