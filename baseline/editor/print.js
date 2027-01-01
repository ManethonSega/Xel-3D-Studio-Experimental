import { check, joined } from './geometry.js';
import { Vector3, Ray } from 'three';
const el = (id) => document.getElementById(id);
export const fmt = (n) => +n.toFixed(4);
const labels = {
  x: 'X / diameter',
  y: 'Y',
  z: 'Z height',
  margin: 'Edge margin',
  nozzle: 'Nozzle Ø',
  spacing: 'Piece gap',
  brim: 'Brim per side',
  support: 'Support per side',
  raft: 'Raft height',
  density: 'Density g/cm³',
  shrink: 'Shrink %',
  overhang: 'Limit ° from vertical',
  bridgeLimit: 'Bridge limit (mm)',
};
const optional = ['density', 'shrink', 'overhang', 'bridgeLimit'];
export function requireField(input, valid, message) {
  if (valid) return;
  for (let node = input.parentElement; node; node = node.parentElement)
    if (node.tagName === 'DETAILS') node.open = true;
  const id = input.id + '-error';
  el(id)?.remove();
  const span = document.createElement('span');
  span.id = id;
  span.className = 'fieldError';
  span.textContent = message;
  input.after(span);
  input.setAttribute('aria-invalid', 'true');
  input.setAttribute('aria-describedby', id);
  input.addEventListener(
    'input',
    () => {
      span.remove();
      input.removeAttribute('aria-invalid');
      input.removeAttribute('aria-describedby');
    },
    { once: true },
  );
  input.removeAttribute('inert');
  input.focus();
  input.scrollIntoView({ block: 'center' });
  throw Error(message);
}
function matrix(id, n) {
  const s = el(id).value.trim();
  if (!s) return [];
  return s.split(';').map((r) => {
    const row = r.trim().split(/[ ,]+/).map(Number);
    requireField(
      el(id),
      row.length === n && row.every(Number.isFinite),
      'Enter ' + n + ' numbers per region, separated by spaces',
    );
    return row;
  });
}
export function readPrinter() {
  const p = { exclude: matrix('exclude', 4), pieces: {} };
  for (const k of Object.keys(labels)) {
    const input = el('pr-' + k),
      v = input.valueAsNumber;
    if (optional.includes(k) && input.value === '' && !input.validity.badInput) {
      p[k] = null;
      continue;
    }
    requireField(input, Number.isFinite(v), 'Enter ' + labels[k]);
    if (k === 'nozzle')
      requireField(input, v > 0 && v <= 10, 'Nozzle diameter must be above 0 and at most 10 mm.');
    else if (k === 'density')
      requireField(input, v > 0 && v <= 100, 'Density must be above 0 and at most 100 g/cm³.');
    else if (k === 'shrink') requireField(input, v >= 0 && v < 100, 'Enter shrinkage from 0 to below 100%.');
    else if (k === 'bridgeLimit') requireField(input, v >= 3 && v <= 80, 'Enter a tested span from 3 to 80 mm.');
    else if (k === 'overhang') requireField(input, v >= 0 && v <= 90, 'Enter an angle from 0 to 90°.');
    else requireField(input, v >= 0 && v <= 100000, 'Enter 0 to 100000 mm.');
    p[k] = v;
  }
  for (const k of ['shape', 'orientation', 'material', 'grade']) p[k] = el('pr-' + k).value.trim();
  if (p.shape === 'circle') p.y = p.x;
  for (const k of ['x', 'y', 'z'])
    requireField(
      el('pr-' + k),
      p[k] > (k === 'z' ? 0 : 2 * p.margin),
      'Allow room for a positive build volume after margins.',
    );
  requireField(
    el('pr-material'),
    p.material.length > 0 && p.material.length <= 72,
    'Choose a material or Unknown.',
  );
  requireField(
    el('exclude'),
    p.exclude.length <= 32 &&
      p.exclude.every(([x, y, w, h]) => x >= 0 && y >= 0 && w > 0 && h > 0 && x + w <= p.x && y + h <= p.y),
    'Use up to 32 rectangles inside the bed.',
  );
  if (el('pieceMaterials').value.trim())
    for (const part of el('pieceMaterials').value.split(';')) {
      const [id, value, ...extra] = part.split('=').map((t) => t.trim());
      requireField(
        el('pieceMaterials'),
        id && value && !extra.length && !['__proto__', 'constructor', 'prototype'].includes(id),
        'Use piece=material, separated by semicolons',
      );
      p.pieces[id] = value;
    }
  return p;
}
function fill(p) {
  for (const key of optional) el('pr-' + key).value = '';
  for (const [k, v] of Object.entries(p)) if (el('pr-' + k)) el('pr-' + k).value = v ?? '';
  el('pr-y').disabled = p.shape === 'circle';
  el('exclude').value = p.exclude.map((b) => b.join(' ')).join('; ');
  el('pieceMaterials').value = Object.entries(p.pieces)
    .map(([id, v]) => id + '=' + v)
    .join('; ');
}
// Screen a bounded sample of inward normal rays against the same triangle soup.
// A missed thin spot must never be treated as a measured minimum wall.
export function screen(parts, axis, limit, nozzle) {
  const a = new Vector3(),
    b = new Vector3(),
    c = new Vector3(),
    dir = new Vector3(),
    hit = new Vector3();
  const rays = [];
  let min = Infinity,
    down = 0,
    total = 0,
    thin = Infinity;
  for (const { xyz } of parts) {
    for (let i = axis; i < xyz.length; i += 3) min = Math.min(min, xyz[i]);
    total += xyz.length / 9;
  }
  const step = Math.ceil(total / Math.min(96, Math.max(4, Math.floor(1500000 / total))));
  let index = 0;
  for (const { xyz } of parts)
    for (let i = 0; i < xyz.length; i += 9) {
      a.fromArray(xyz, i);
      b.fromArray(xyz, i + 3);
      c.fromArray(xyz, i + 6);
      dir.crossVectors(b.sub(a), c.sub(a)).normalize();
      if (
        dir.getComponent(axis) < -Math.sin(((limit ?? 45) * Math.PI) / 180) - 1e-6 &&
        Math.max(xyz[i + axis], xyz[i + axis + 3], xyz[i + axis + 6]) > min + 1e-4
      )
        down++;
      if (index++ % step === 0 && dir.lengthSq())
        rays.push(
          new Ray(
            a
              .clone()
              .addScaledVector(b, 1 / 3)
              .addScaledVector(c, 1 / 3),
            dir.clone().negate(),
          ),
        );
    }
  for (const { xyz } of parts)
    for (let i = 0; i < xyz.length; i += 9) {
      a.fromArray(xyz, i);
      b.fromArray(xyz, i + 3);
      c.fromArray(xyz, i + 6);
      for (const ray of rays)
        if (ray.intersectTriangle(a, b, c, false, hit)) {
          const t = hit.distanceTo(ray.origin);
          if (t > 1e-4) thin = Math.min(t, thin);
        }
    }
  return [
    Number.isFinite(thin)
      ? 'Sampled wall span ' + fmt(thin) + ' mm' + (thin < 2 * nozzle ? ' · Below two nozzle widths' : '')
      : 'Wall thickness unknown',
    down +
      ' mesh faces to review at ' +
      (limit ?? '45 (screen only)') +
      '°' +
      (down ? ' · Check supports' : ''),
  ].join(' · ');
}
function bed(s, row, fit) {
  const c = el('bedMap'),
    g = c.getContext('2d'),
    [w, h] = row.required;
  const scale = Math.min(300 / s.X, 190 / s.Y);
  g.clearRect(0, 0, c.width, c.height);
  g.save();
  g.translate((c.width - s.X * scale) / 2, (c.height - s.Y * scale) / 2);
  g.scale(scale, scale);
  function rect(m, fill) {
    g.fillStyle = fill;
    g.beginPath();
    if (s.shape === 'circle') g.arc(s.X / 2, s.X / 2, s.X / 2 - m, 0, Math.PI * 2);
    else g.rect(m, m, s.X - 2 * m, s.Y - 2 * m);
    g.fill();
  }
  rect(0, '#afc4ce');
  rect(s.margin, '#e1eff1');
  g.fillStyle = '#bc603a';
  for (const b of s.exclude) g.fillRect(...b);
  const [x, y] = row.origin || [(s.X - w) / 2, (s.Y - h) / 2];
  g.lineWidth = 2 / scale;
  g.strokeStyle = fit ? '#00675e' : '#b02a14';
  g.fillStyle = fit ? '#28b6a574' : '#dc642b40';
  g.fillRect(x, y, w, h);
  g.strokeRect(x, y, w, h);
  g.restore();
}
export function printer({ btn, request, edit, get }) {
  const wrap = el('printer');
  wrap.innerHTML =
    '<summary>Printer &amp; material · <span id="fitTitle"></span></summary>' +
    '<div class="row"><label for="setupLabel">Preset name</label><input type="text" id="setupLabel" placeholder="Setup name" maxlength="72"><button id="saveSetup">Save reusable setup</button><button id="allSetups">List setups</button><select id="setupList" aria-label="Local setups"></select><button id="useSetup">Load settings</button></div>' +
    '<div class="row"><select id="pr-shape" aria-label="Bed"><option value="rectangle">Rectangular</option><option value="circle">Circular</option></select><select id="pr-orientation" aria-label="Orientations"><option value="fixed">As designed</option><option value="flat">Flat · XY turns</option><option value="any">All six axis orders</option></select><small>Dimensions in mm · XY margins apply on each side</small></div>' +
    '<div id="bedFields"></div><div class="row"><label for="exclude">Exclusions</label><input id="exclude" type="text" placeholder="X Y width depth; X Y width depth"></div><small>From the top left of the bed frame. Gap applies between pieces only.</small>' +
    '<div class="row"><input type="text" id="pr-material" aria-label="Family" list="families" placeholder="Material family"><datalist id="families"><option>PLA</option><option>PETG</option><option>ABS</option><option>ASA</option><option>TPU</option><option>Unknown</option></datalist><label for="pr-grade">Grade</label><input type="text" id="pr-grade" placeholder="Custom grade (optional)"></div><div id="stockFields"></div>' +
    '<div class="row"><label for="pieceMaterials">Per piece</label><input id="pieceMaterials" type="text" placeholder="S1=PETG; S2=PLA"></div><small>Use whole or a section ID. Other grades have unknown properties. Shrinkage is recorded without resizing.</small>' +
    '<div class="row"><button id="checkFit">Check whole part</button><button class="primary" id="applyPrinter">Save changes</button></div><div class="bedGrid"><canvas width="320" height="210" id="bedMap"></canvas><div><strong id="verdict"></strong><div id="fitReasons"></div><p id="screen"></p><small id="properties"></small></div></div>';
  for (const [k, label] of Object.entries(labels)) {
    const tag = document.createElement('label');
    tag.textContent = label;
    const input = document.createElement('input');
    input.type = 'number';
    input.step = 'any';
    input.min = 0;
    input.id = 'pr-' + k;
    input.placeholder = k === 'bridgeLimit' ? '30 default' : 'Unknown';
    tag.append(input);
    el(optional.includes(k) ? 'stockFields' : 'bedFields').append(tag);
  }
  const adv = document.createElement('details');
  adv.id = 'advancedPrinter';
  adv.innerHTML = '<summary>Advanced printer settings</summary><div id="allowances"></div>';
  const line = el('checkFit').parentNode;
  line.before(adv);
  const preset = document.createElement('details');
  preset.innerHTML = '<summary>Printer presets</summary>';
  el('setupLabel').parentNode.before(preset);
  preset.append(el('setupLabel').parentNode);
  for (const key of ['spacing', 'brim', 'support', 'raft'])
    el('allowances').append(el('pr-' + key).parentNode);
  for (const id of ['exclude', 'pr-grade', 'stockFields', 'pieceMaterials']) {
    const node = el(id),
      row = node.parentNode;
    if (id === 'pr-grade') {
      adv.append(node.previousElementSibling, node);
      continue;
    }
    if (id === 'stockFields') {
      adv.append(node);
      continue;
    }
    const help = row.nextElementSibling;
    adv.append(row, help);
  }
  let choices = [],
    modified = false;
  const mark = (settings = true) => {
    if (settings) modified = true;
    el('wholeStatus').textContent = 'Fit needs recheck';
    el('machine').textContent = '';
    el('fitTitle').className = 'warn';
    el('fitTitle').textContent = 'Fit needs recheck';
    el('verdict').textContent = 'Recheck settings';
    el('fitReasons').replaceChildren();
    el('screen').textContent = el('properties').textContent = '';
    el('bedMap').hidden = true;
  };
  wrap.oninput = (e) => {
    if (['setupLabel', 'setupList'].includes(e.target.id)) return;
    mark();
    el('pr-y').disabled = el('pr-shape').value === 'circle';
    if (['pr-material', 'pr-grade'].includes(e.target.id)) {
      for (const k of optional) el('pr-' + k).value = '';
      if (e.target.id === 'pr-material') el('pr-grade').value = '';
    }
  };
  function report(m, parts, p, fit, draft = false) {
    el('wholeStatus').textContent =
      (draft ? 'Draft · ' : '') + (fit.fits ? 'Whole model fits' : 'Whole model too large or blocked');
    el('wholeStatus').className = el('fitTitle').className = fit.fits ? '' : 'warn';
    el('machine').textContent = 'Usable ' + fit.usable.map(fmt).join(' × ') + ' mm · ' + p.material;
    el('suggest').hidden = fit.fits || !!m.split;
    const row = fit.options[Math.max(0, fit.selected)],
      key = row.orientation;
    el('fitTitle').textContent =
      (modified || draft ? 'Draft · ' : '') +
      (fit.fits ? 'Envelope fits' : 'No envelope fit') +
      ' · ' +
      (p.pieces.whole || p.material);
    el('verdict').textContent = 'Usable ' + fit.usable.map(fmt).join(' × ') + ' mm · ' + key;
    el('fitReasons').replaceChildren();
    for (const o of fit.options) {
      const line = document.createElement('div');
      line.textContent =
        o.orientation + ' · ' + o.required.map(fmt).join(' × ') + ' mm · ' + (o.reasons.join(', ') || 'Fits');
      el('fitReasons').append(line);
    }
    if (!fit.fits)
      el('fitReasons').append('Try another orientation, larger bed or split plan. Model kept at full size.');
    el('bedMap').hidden = false;
    bed(p, row, fit.fits);
    const known = !p.pieces.whole || p.pieces.whole === p.material;
    const wall =
      m.kind === 'camera'
        ? m.dimensions.wall
        : m.kind === 'panel'
          ? Math.min(
              m.dimensions.height,
              m.dimensions.inset - m.dimensions.hole / 2,
              Math.min(m.dimensions.width, m.dimensions.depth) - 2 * m.dimensions.inset - m.dimensions.hole,
            )
          : Infinity;
    el('screen').textContent =
      screen(
        m.kind === 'camera' ? joined(parts, m.dimensions) : parts,
        'XYZ'.indexOf(key[2]),
        known ? p.overhang : null,
        p.nozzle,
      ) + (wall < 2 * p.nozzle ? ' · Thin nominal feature ' + fmt(wall) + ' mm' : '');
    el('properties').textContent =
      optional.map((k) => labels[k] + ' ' + (known ? (p[k] ?? 'unknown') : 'unknown')).join(' · ') +
      ' · ' +
      (modified || draft ? 'Draft, studies need a new check' : m.materialStudies);
  }
  async function list(save = false) {
    const data = await request({
      action: 'setups',
      ...(save ? { printer: readPrinter(), title: el('setupLabel').value.trim() } : {}),
    });
    choices = data.setups;
    el('setupList').replaceChildren(
      ...choices.map((v) => new Option(v.label + ' · ' + v.id.slice(0, 5), v.id)),
    );
    if (data.saved) el('setupList').value = data.saved;
  }
  btn('allSetups', () => list());
  btn('saveSetup', () => list(true));
  btn('useSetup', () => {
    const v = choices.find((a) => a.id === el('setupList').value);
    check(v, 'List and choose a setup first');
    fill(v.setup);
    el('pr-x').dispatchEvent(new Event('input', { bubbles: true }));
  });
  btn('applyPrinter', () => edit({ printer: readPrinter() }));
  return {
    invalidate: () => mark(false),
    report,
    update(m, parts) {
      modified = false;
      fill(m.printer);
      report(m, parts, m.printer, m.fit);
    },
    dirty: () => modified,
  };
}
