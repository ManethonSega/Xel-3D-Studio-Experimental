import factory from 'manifold-3d';
import { gunzipSync } from 'fflate';
import { read, check, joined, centers } from './geometry.js';
import { fmt } from './print.js';

const axes = 'XYZ',
  ids = [0, 1, 2],
  unit = (k) => ids.map((i) => +(i === k));
const volume = (a) => Math.max(0, a.volume());
const overlaps = (a, b) =>
  ids.every((i) => Math.min(a.max[i], b.max[i]) - Math.max(a.min[i], b.min[i]) > 1e-6);
const sizeOf = (b) => ids.map((k) => b.max[k] - b.min[k]);
const centerOf = (b) => ids.map((k) => (b.max[k] + b.min[k]) / 2);

export const baseRecipe = () => ({
  mode: 'auto',
  grid: [3, 2, 1],
  cuts: [],
  regions: [],
  target: 6,
  style: 'straight',
  seam: '',
  length: 6,
  width: 3,
  gap: 0.2,
  wall: 1,
  reverse: false,
  late: false,
});
let lib;
export async function kernel() {
  if (!lib) {
    lib = await factory({
      wasmBinary: gunzipSync(await read('split-reader')),
      locateFile: () => 'local.wasm',
    });
    lib.setup();
  }
  return lib;
}
function guards(m, parts, p) {
  const size = m.fit.size;
  const zones = p.regions.map(({ kind, bounds: b }) => {
    check(
      b.length === 6 && ids.every((k) => b[k] >= 0 && b[k] < b[k + 3] && b[k + 3] <= size[k] + 1e-5),
      'Check bounds for ' + kind,
    );
    return { name: kind, min: b.slice(0, 3), max: b.slice(3) };
  });
  for (const key of m.protected) {
    const min = [0, 0, 0],
      max = [...size];
    if (key.startsWith('hole-')) {
      const c = centers(m.dimensions)[+key.slice(-1) - 1];
      for (let j = 0; j < 2; j++) {
        min[j] = size[j] / 2 + c[j] - m.dimensions.hole / 2;
        max[j] = min[j] + m.dimensions.hole;
      }
    } else if (key.startsWith('edge-')) {
      const k = ['edge-left', 'edge-right'].includes(key) ? 0 : 1;
      if (['edge-left', 'edge-front'].includes(key)) max[k] = 0;
      else min[k] = size[k];
    } else {
      const [, body, face] = key.split('-'),
        a = parts[+body];
      check(a, 'Missing protected face');
      min.fill(Infinity);
      max.fill(-Infinity);
      for (let t = 0; t < a.groups.length; t++)
        if (a.groups[t] === +face)
          for (let i = t * 9; i < t * 9 + 9; i++) {
            const k = i % 3,
              x = a.xyz[i] + size[k] / 2;
            min[k] = Math.min(min[k], x);
            max[k] = Math.max(max[k], x);
          }
      check(min.every(Number.isFinite), 'Protected face changed. Review it before splitting.');
    }
    zones.push({ name: key, min, max });
  }
  return zones;
}
function dimensions(m, p) {
  const size = m.fit.size,
    s = m.printer;
  const cap = m.fit.usable.map((v, k) =>
    k === 2 ? v - s.raft : (s.shape === 'circle' ? v / Math.sqrt(2) : v) - 2 * (s.brim + s.support),
  );
  check(
    cap.every((v) => v > 0),
    'Allowances consume the printer envelope',
  );
  const candidates = [];
  for (const o of m.fit.options) {
    const bound = ids.map((k) => cap[o.orientation.indexOf(axes[k])]);
    if (p.mode === 'auto' && m.fit.fits && !p.cuts.some((c) => c.locked))
      return { grid: [1, 1, 1], bound: size };
    const grid = size.map((v, k) => Math.ceil(v / bound[k]));
    if (p.mode === 'auto' && ['keyed', 'pin'].includes(p.style)) {
      for (const k of ids)
        if (grid[k] > 1) {
          bound[k] -= p.length;
          grid[k] = bound[k] > 0 ? Math.ceil(size[k] / bound[k]) : Infinity;
        }
    }
    if (p.mode === 'target') {
      check(
        Number.isSafeInteger(p.target) && p.target > 0 && p.target <= 100000,
        'Target exceeds the interactive planning budget',
      );
      for (let x = 1; x <= p.target; x++)
        if (p.target % x === 0)
          for (let y = 1; y <= p.target / x; y++)
            if (p.target % (x * y) === 0) {
              const g = [x, y, p.target / x / y];
              const mx = Math.max(...g.map((n, k) => size[k] / n / bound[k]));
              candidates.push({ grid: g, bound, score: mx + g[2] * 0.001 });
            }
    } else candidates.push({ grid, bound, score: grid.reduce((a, b) => a * b, 1) });
  }
  const best = candidates.sort((a, b) => a.score - b.score)[0];
  check(Number.isFinite(best.score), 'Joint reach consumes the printer width. Try a separate key.');
  return best;
}
export function plan(m, parts, p) {
  const size = m.fit.size,
    zones = guards(m, parts, p);
  const choice = dimensions(m, p),
    grid = p.mode === 'grid' ? p.grid : choice.grid;
  const generated = p.mode !== 'manual',
    manual = p.cuts.filter((c) => !generated || c.locked);
  const names = new Set(),
    cuts = [];
  check(
    grid.length === 3 && grid.every((n) => Number.isSafeInteger(n) && n >= 1),
    'Use positive integer counts',
  );
  for (const c of manual) {
    check(
      c.axis.length === 1 && axes.includes(c.axis) && c.name.trim() && !names.has(c.name),
      'Each cut needs a unique name and X, Y or Z axis',
    );
    names.add(c.name);
  }
  for (const k of ids) {
    const axis = axes[k],
      fixed = manual.filter((c) => c.axis === axis).sort((a, b) => a.at - b.at);
    const conflict = (x) => zones.find((z) => x >= z.min[k] - p.wall && x <= z.max[k] + p.wall);
    for (const [i, c] of fixed.entries()) {
      check(
        c.at > 0 && c.at < size[k] && (!i || c.at - fixed[i - 1].at > 0.001),
        'Duplicate or out-of-range plane ' + c.name,
      );
      const hit = conflict(c.at);
      check(!hit, c.name + ' crosses protected ' + hit?.name + ' · Move the seam or change axis');
      cuts.push({ ...c });
    }
    if (!generated) continue;
    const ends = [0, ...fixed.map((c) => c.at), size[k]];
    let counts = ends
      .slice(1)
      .map((v, i) => (p.mode === 'auto' ? Math.ceil((v - ends[i]) / choice.bound[k]) : 1));
    check(p.mode === 'auto' || grid[k] >= counts.length, 'Grid conflicts with locked ' + axis + ' planes');
    let required = p.mode === 'auto' ? counts.reduce((a, b) => a + b, 0) : grid[k];
    check(required <= 100000, 'Planning budget exceeded. Original model preserved.');
    if (counts.length === 1) counts[0] = required;
    else
      for (let j = counts.length; j < required && p.mode !== 'auto'; j++) {
        const widths = counts.map((n, i) => (ends[i + 1] - ends[i]) / n);
        counts[widths.indexOf(Math.max(...widths))]++;
      }
    let serial = 1;
    function add(pos) {
      while (names.has(axis + serial)) serial++;
      cuts.push({ axis, name: axis + serial++, at: fmt(pos), locked: p.mode === 'grid' });
    }
    for (const [i, n] of counts.entries()) {
      let prev = ends[i];
      // When an equal cut would hit a locked feature, take the furthest
      // safe step within capacity, and repartition all remaining material.
      if (
        p.mode === 'auto' &&
        n > 1 &&
        Array.from({ length: n - 1 }, (_, j) => ends[i] + ((ends[i + 1] - ends[i]) * (j + 1)) / n).some(
          conflict,
        )
      ) {
        while (ends[i + 1] - prev > choice.bound[k] + 1e-6) {
          const reach = prev + choice.bound[k];
          const options = [reach, ...zones.map((z) => z.min[k] - p.wall - 0.01)].filter(
            (v) => v > prev + 0.001 && v <= reach + 1e-6 && !conflict(v),
          );
          check(options.length, 'Protected region blocks ' + axis + ' within the available printer span');
          prev = Math.max(...options);
          add(prev);
        }
        continue;
      }
      for (let j = 1; j < n; j++) {
        const x = ends[i] + ((ends[i + 1] - ends[i]) * j) / n;
        let pos = x;
        if (conflict(x)) {
          check(
            p.mode !== 'grid',
            'Locked grid crosses protected ' + conflict(x).name + ' · Use automatic or manual cuts',
          );
          const options = zones
            .flatMap((z) => [z.min[k] - p.wall - 0.01, z.max[k] + p.wall + 0.01])
            .filter((v) => v > prev + 0.001 && v < ends[i + 1] - 0.001 && !conflict(v))
            .sort((a, b) => Math.abs(a - x) - Math.abs(b - x));
          check(options.length, 'No legal ' + axis + ' plane around ' + conflict(x).name);
          pos = options[0];
        }
        check(pos > prev + 0.001, 'Protected region leaves no legal section. Add a plane or change axis.');
        add(pos);
        prev = pos;
      }
    }
  }
  const count = ids
    .map((k) => 1 + cuts.filter((c) => c.axis === axes[k]).length)
    .reduce((a, b) => a * b, 1);
  check(
    count < 2e6 &&
      count * (110000 + parts.reduce((n, a) => n + a.xyz.byteLength, 0) * 0.02) < 96 * 1024 * 1024,
    'Insufficient interactive geometry budget. Plan unfinished. No pieces exported.',
  );
  return { cuts: cuts.sort((a, b) => a.axis.localeCompare(b.axis) || a.at - b.at), zones };
}
function displayMesh(obj, id) {
  const { triVerts, vertProperties, numProp } = obj.getMesh();
  const xyz = new Float32Array(triVerts.length * 3);
  for (let i = 0; i < triVerts.length; i++)
    for (let k = 0; k < 3; k++) xyz[i * 3 + k] = vertProperties[triVerts[i] * numProp + k];
  return { xyz, id, groups: new Int32Array(xyz.length / 9), center: centerOf(obj.boundingBox()) };
}
export function inputMesh(K, parts) {
  const xyz = new Float32Array(parts.reduce((n, a) => n + a.xyz.length, 0));
  let j = 0;
  for (const a of parts) {
    xyz.set(a.xyz, j);
    j += a.xyz.length;
  }
  const mesh = new K.Mesh({
    numProp: 3,
    vertProperties: xyz,
    triVerts: Uint32Array.from({ length: xyz.length / 3 }, (_, i) => i),
  });
  mesh.merge();
  return new K.Manifold(mesh);
}
function faceArea(body, k, at) {
  const mesh = body.getMesh(),
    a = mesh.vertProperties,
    idx = mesh.triVerts;
  let area = 0;
  const u = (k + 1) % 3,
    v = (k + 2) % 3;
  for (let i = 0; i < idx.length; i += 3) {
    const x = idx[i] * mesh.numProp,
      y = idx[i + 1] * mesh.numProp,
      z = idx[i + 2] * mesh.numProp;
    if ([x, y, z].some((j) => Math.abs(a[j + k] - at) > 1e-4)) continue;
    area +=
      Math.abs(
        (a[y + u] - a[x + u]) * (a[z + v] - a[x + v]) - (a[y + v] - a[x + v]) * (a[z + u] - a[x + u]),
      ) / 2;
  }
  return area;
}
export function build(K, m, parts, p) {
  const M = K.Manifold,
    owned = new Set(),
    hold = (o) => {
      owned.add(o);
      return o;
    };
  const { cuts, zones } = plan(m, parts, p),
    size = m.fit.size;
  check(
    [p.width, p.length, p.wall].every((x) => Number.isFinite(x) && x > 0) &&
      Number.isFinite(p.gap) &&
      p.gap >= 0,
    'Check joint size, wall and clearance',
  );
  try {
    const original = hold(inputMesh(K, m.kind === 'camera' ? joined(parts, m.dimensions) : parts));
    function valid(a, label) {
      check(
        a.status() === 'NoError' && !a.isEmpty() && a.volume() > 1e-7,
        label + ' needs a closed solid with positive volume',
      );
    }
    valid(original, 'Source');
    const sourceVolume = original.volume(),
      tol = Math.max(1e-5, sourceVolume * 1e-8);
    let rows = [{ body: original, index: [0, 0, 0] }];
    for (const k of ids) {
      const planes = cuts.filter((c) => c.axis === axes[k]);
      for (const [j, c] of planes.entries()) {
        const at = c.at - size[k] / 2,
          next = [];
        for (const row of rows) {
          if (row.index[k] !== j) {
            next.push(row);
            continue;
          }
          const b = row.body.boundingBox();
          if (at <= b.min[k] + 1e-6) {
            row.index[k]++;
            next.push(row);
            continue;
          }
          if (at >= b.max[k] - 1e-6) {
            next.push(row);
            continue;
          }
          const [right, left] = row.body.splitByPlane(unit(k), at).map(hold);
          valid(left, c.name);
          valid(right, c.name);
          const index = [...row.index];
          index[k]++;
          next.push({ body: left, index: row.index }, { body: right, index });
        }
        rows = next;
      }
    }
    rows.sort((a, b) => a.index[2] - b.index[2] || a.index[1] - b.index[1] || a.index[0] - b.index[0]);
    const byCell = new Map();
    rows.forEach((r, i) => {
      r.name = 'S' + (i + 1);
      r.box = r.body.boundingBox();
      byCell.set(r.index.join(), r);
    });
    const seams = [],
      jigs = [],
      pockets = [],
      keySolids = [],
      plugs = [],
      traps = [],
      warnings = [],
      steps = [];
    for (const low of rows)
      for (const k of ids) {
        const neighbor = [...low.index];
        neighbor[k]++;
        const high = byCell.get(neighbor.join());
        if (!high) continue;
        const c = cuts.filter((c) => c.axis === axes[k])[low.index[k]],
          at = c.at - size[k] / 2;
        const area = faceArea(low.body, k, at);
        if (area < 1e-6 || faceArea(high.body, k, at) < 1e-6) continue;
        const id = 'J' + (seams.length + 1),
          a = p.reverse ? high : low,
          b = p.reverse ? low : high;
        const style = !p.seam || id === p.seam || p.seam === c.name ? p.style : 'straight';
        seams.push({
          id,
          plane: c.name,
          axis: c.axis,
          at,
          area: fmt(area),
          a: a.name,
          b: b.name,
          style,
          from: a,
          to: b,
          k,
        });
      }
    check(
      !p.seam || seams.some((s) => s.id === p.seam || s.plane === p.seam),
      'Unknown seam. Use a plane name, J number or blank for all.',
    );
    for (const c of cuts)
      check(
        seams.some((s) => s.plane === c.name),
        'Plane ' + c.name + ' misses the solid',
      );
    const sign = p.reverse ? -1 : 1;
    for (const seam of seams) {
      const { from: a, to: b, id, k, style, at } = seam;
      if (style === 'straight') continue;
      const sides = ids.filter((i) => i !== k).sort((i, j) => sizeOf(a.box)[j] - sizeOf(a.box)[i]);
      const [u, v] = sides;
      const mid = ids.map(
        (i) => (Math.max(a.box.min[i], b.box.min[i]) + Math.min(a.box.max[i], b.box.max[i])) / 2,
      );
      mid[k] = at;
      const w = p.width,
        gap = p.gap,
        L = p.length,
        web = Math.max(p.wall, m.printer.nozzle);
      const reachA = Math.abs((sign > 0 ? a.box.min[k] : a.box.max[k]) - at),
        reachB = Math.abs((sign > 0 ? b.box.max[k] : b.box.min[k]) - at);
      const loose = style === 'loose',
        bolt = style === 'bolt',
        round = bolt || style === 'pin';
      const before = loose ? L : bolt ? reachA : Math.min(w, reachA / 2),
        after = bolt ? reachB : L;
      check(
        bolt || (after + gap + web < reachB && (!loose || before + gap + web < reachA)),
        id + ' socket breaks through the end wall',
      );
      function shape(start, end, extra) {
        const h = end - start,
          center = [...mid];
        center[k] += (sign * (end + start)) / 2;
        if (round) {
          const cylinder = hold(M.cylinder(h, w / 2 + extra, w / 2 + extra, 48, true));
          return hold(
            hold(cylinder.rotate(k === 0 ? [0, 90, 0] : k === 1 ? [90, 0, 0] : [0, 0, 0])).translate(
              center,
            ),
          );
        }
        const dims = ids.map((i) => (i === k ? h : i === u ? 2 * w + 2 * extra : w + 2 * extra));
        return hold(hold(M.cube(dims, true)).translate(center));
      }
      const key = shape(-before, after, 0);
      const pocket = shape(bolt ? -before : loose ? -before - gap : 0, bolt ? after : after + gap, gap);
      const guard = shape(
        bolt ? -before : loose ? -before - gap - web : -before,
        bolt ? after : after + gap + web,
        web + gap,
      );
      const guardBox = guard.boundingBox();
      for (const z of zones) {
        const zone = {
          min: z.min.map((x, i) => x - size[i] / 2 - web),
          max: z.max.map((x, i) => x - size[i] / 2 + web),
        };
        check(!overlaps(guardBox, zone), id + ' conflicts with ' + z.name);
      }
      check(
        hold(guard.subtract(original)).volume() < 1e-5,
        id + ' has insufficient wall or crosses a hole. Move the cut or reduce the joint.',
      );
      check(
        !jigs.some((j) => overlaps(j, guardBox)),
        id + ' conflicts with another joint. Limit the joint to one seam.',
      );
      jigs.push(guardBox);
      const cutA = hold(a.body.intersect(pocket)),
        cutB = hold(b.body.intersect(pocket));
      check(
        volume(cutB) > 1e-6 && ((!loose && !bolt) || volume(cutA) > 1e-6),
        id + ' cannot pair both sides',
      );
      check(
        hold(pocket.subtract(hold(M.union([a.body, b.body])))).volume() < 1e-5 || bolt,
        id + ' pocket leaves the chosen neighbors',
      );
      pockets.push(pocket);
      if (!bolt) keySolids.push(key);
      if (loose || bolt) {
        a.body = hold(a.body.subtract(pocket));
        if (loose) {
          plugs.push({ body: key, name: 'K' + id.slice(1), index: a.index, loose: true });
          if (p.late)
            traps.push(id + ' loose key is trapped after closing the seam. Insert it before joining.');
        } else {
          seam.hardware = 'Through bolt Ø' + fmt(w) + ' mm · grip ' + fmt(reachA + reachB) + ' mm';
          const back = shape(-before - size[k], -before, web);
          const ray = shape(after, after + size[k], web);
          if (volume(hold(ray.intersect(original))) > 1e-5 || volume(hold(back.intersect(original))) > 1e-5)
            traps.push(id + ' bolt or nut access is obstructed');
        }
      } else {
        a.body = hold(a.body.add(key));
        seam.projection = after;
      }
      b.body = hold(b.body.subtract(pocket));
      seam.center = mid;
      seam.clearance = gap;
      valid(a.body, id);
      valid(b.body, id);
      check(volume(hold(a.body.intersect(b.body))) < 1e-6, id + ' has interference');
      if (w < 2 * m.printer.nozzle) warnings.push(id + ' feature below two nozzle widths');
    }
    for (const k of ids) {
      const selected = seams.filter((s) => s.k === k);
      if (!selected.length) continue;
      const order = selected.sort((a, b) => sign * (a.at - b.at));
      steps.push(
        'Join ' +
          axes[k] +
          ' groups along ' +
          (sign > 0 ? '+' : '−') +
          axes[k] +
          ' · ' +
          order.map((s) => s.id + ' ' + s.a + ' → ' + s.b).join(', '),
      );
    }
    if (plugs.length)
      steps.unshift('Seat ' + plugs.map((o) => o.name).join(', ') + ' before closing their seams');
    if (seams.some((s) => s.hardware)) steps.push('Insert the listed bolts through the aligned bores');
    const cells = [...rows, ...plugs];
    const assembled = hold(M.union(cells.map((r) => r.body)));
    valid(assembled, 'Assembly');
    const removals = hold(original.subtract(assembled));
    const outsiders = hold(assembled.subtract(original));
    let intentional = 0,
      unexpected = volume(removals),
      interference = 0,
      unfilled = 0;
    if (pockets.length) {
      const intended = hold(original.intersect(hold(M.union(pockets))));
      const gap = keySolids.length ? hold(intended.subtract(hold(M.union(keySolids)))) : intended;
      intentional = volume(gap);
      unexpected = volume(hold(removals.subtract(gap)));
      unfilled = volume(hold(gap.subtract(removals)));
    }
    const span = sizeOf(assembled.boundingBox());
    const axisError = ids.map((k) =>
      Math.abs(centerOf(original.boundingBox())[k] - centerOf(assembled.boundingBox())[k]),
    );
    check(
      axisError.every((e) => e < 0.001),
      'The assembled center changed',
    );
    const output = cells.map((piece, i) => {
      const n = piece.body.decompose().map(hold).length;
      check(
        n === 1,
        piece.name + ' contains disconnected bodies. Adjust the cut or split the source first.',
      );
      const mesh = displayMesh(piece.body, i),
        box = piece.body.boundingBox();
      return {
        mesh,
        name: piece.name,
        position: centerOf(box),
        size: sizeOf(box).map(fmt),
        volume: volume(piece.body),
        material: m.printer.pieces[piece.name] || m.printer.material,
      };
    });
    interference = Math.max(0, output.reduce((s, o) => s + o.volume, 0) - assembled.volume());
    const outside = volume(outsiders);
    check(
      unexpected <= tol &&
        outside <= tol &&
        interference <= tol &&
        unfilled <= tol &&
        span.every((v, k) => Math.abs(v - size[k]) < 0.001),
      'Reassembly mismatch. Check voids, overlap and envelope.',
    );
    return {
      output,
      cuts,
      seams: seams.map(({ from, to, ...s }) => s),
      steps,
      traps,
      warnings,
      count: rows.length,
      loose: plugs.length,
      span: span.map(fmt),
      sourceVolume,
      added: Math.max(
        0,
        assembled.volume() -
          sourceVolume +
          (pockets.length ? volume(hold(original.intersect(hold(M.union(pockets))))) : 0),
      ),
      intentional,
      unexpected,
      interference,
      outside,
      unfilled,
    };
  } finally {
    for (const o of owned) o.delete();
  }
}
