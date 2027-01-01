import { baseRecipe, plan, kernel, build } from './sections.js';
import { download, packing, sources } from './packing.js';
import { viewport } from './viewport.js';
import { check, stl } from './geometry.js';
import { fmt, readPrinter, requireField } from './print.js';
const el = (id) => document.getElementById(id);
const xyz = 'XYZ';
function number(id) {
  const v = el(id).valueAsNumber;
  requireField(el(id), Number.isFinite(v), 'Enter a number in ' + id);
  return v;
}
function drawCuts(cuts, size, onChange) {
  const list = el('planes');
  list.replaceChildren();
  for (const c of cuts) {
    const row = document.createElement('div');
    row.className = 'row cutRow';
    row.innerHTML =
      '<input aria-label="Plane name" class="cutName" maxlength="72"><select class="cutAxis" aria-label="Axis"><option>X</option><option>Y</option><option>Z</option></select><input class="cutAt" aria-label="Cut position" type="number" step="any"><input class="dragCut" aria-label="Drag plane" type="range" min=".01" step=".01"><label><input class="lockCut" type="checkbox"> Lock</label><button class="removeCut" aria-label="Remove cut">×</button>';
    const [name, axis, at, drag, lock, remove] = row.querySelectorAll('input,select,button');
    name.value = c.name;
    axis.value = c.axis;
    at.value = c.at;
    lock.checked = c.locked;
    const sync = () => {
      drag.max = size[xyz.indexOf(axis.value)] - 0.01;
      drag.value = at.value;
      at.disabled = drag.disabled = axis.disabled = remove.disabled = lock.checked;
    };
    sync();
    row.oninput = (e) => {
      if (e.target === drag) at.value = drag.value;
      sync();
      onChange();
    };
    remove.onclick = () => {
      row.remove();
      onChange();
    };
    list.append(row);
  }
}
function getCuts() {
  return [...el('planes').children].map((row) => {
    const [name, axis, at, , lock] = row.querySelectorAll('input,select');
    return { name: name.value.trim(), axis: axis.value, at: at.valueAsNumber, locked: lock.checked };
  });
}
function form() {
  const p = baseRecipe();
  for (const k of ['mode', 'style', 'seam']) p[k] = el('split-' + k).value.trim();
  for (const k of ['width', 'length', 'wall', 'gap', 'target']) p[k] = number('split-' + k);
  for (const k of ['reverse', 'late']) p[k] = el('split-' + k).checked;
  p.grid = [...'XYZ'].map((a) => number('count' + a));
  p.cuts = getCuts();
  p.regions = el('reserves')
    .value.split('\n')
    .filter((s) => s.trim())
    .map((s) => {
      const [kind, values] = s.split('=');
      check(kind.trim() && values, 'Use one named region per line, for example Thread=10 20 0 25 32 8');
      return { kind: kind.trim(), bounds: values.trim().split(/[, ]+/).map(Number) };
    });
  return p;
}
export function planner({ workspace, btn, request, edit, get, notify }) {
  const wrap = el('splitLab');
  wrap.innerHTML =
    '<summary>Sections &amp; joints · <span id="splitTitle">Plan a split</span></summary>' +
    '<div class="row"><select id="split-mode" aria-label="Method"><option value="auto">Automatic</option><option value="grid">Locked grid</option><option value="target">Target count</option><option value="manual">Manual planes</option></select>' +
    '<label id="targetBox">Target <input type="number" min="1" id="split-target"></label><div id="gridBox" class="row">' +
    [...'XYZ']
      .map((a) => '<label>' + a + ' <input type="number" min="1" id="count' + a + '"></label>')
      .join('') +
    '</div>' +
    '<button id="generateCuts">Generate planes</button><button id="plusCut">Add plane</button><button id="resetCuts">Reset plan</button></div>' +
    '<details id="junctions"><summary>Advanced cuts and joints</summary><small>Positions are measured in mm from the minimum model corner. Unlock a plane to drag it. Generation preserves locked planes.</small><div id="planes"></div>' +
    '<details id="protectedRegions"><summary>Keep cuts away from features</summary><small>Protected Design marks are included. Add a box for each mating face, thread, finish or load path. Use name=Xmin Ymin Zmin Xmax Ymax Zmax in mm.</small><label for="reserves">Protected regions</label><textarea id="reserves" rows="2" placeholder="Load path=90 20 0 110 50 8"></textarea></details>' +
    '<div class="row"><select id="split-style" aria-label="Joint"><option value="straight">Straight seam</option><option value="keyed">Integral key</option><option value="pin">Round pin</option><option value="loose">Separate key</option><option value="bolt">Through bolt</option></select>' +
    '<label for="split-seam">Seam</label><input id="split-seam" type="text" placeholder="All seams, or enter J1 or a plane name"><label><input type="checkbox" id="split-reverse"> Reverse insertion</label></div>' +
    '<div class="row" id="jointFields"><label>Reach <input type="number" id="split-length" step="any"></label><label>Key thickness / Ø <input type="number" id="split-width" step="any"></label><label>Clearance per side <input type="number" id="split-gap" step="any"></label><label id="lateBox"><input id="split-late" type="checkbox"> Insert key last</label></div>' +
    '<details id="repairJoint"><summary>Improve fit and packing</summary><p>Measure clearance per side. Enter negative values for interference. Leave measured blank to correct reach only.</p><div class="row"><label>Measured mm <input type="number" step="any" id="measuredGap"></label><label>Target mm <input type="number" value="0.2" min="0" step="any" id="desiredGap"></label></div><label>Shortest permitted reach (mm) <input id="minimumReach" type="number" value="6" step="any" min="0.01"></label><label><input id="allowLoose" type="checkbox">Allow a separate key</label><button id="repairSeam">Find a fitting joint</button><p role="status" id="repairResult"></p></details>' +
    '<div class="row"><label>Min. wall / protection <input id="split-wall" type="number" step="any"></label></div></details><div class="row"><button id="buildSplit" class="primary">Check sections</button><button id="inspectBuilds" hidden>Inspect saved assembly</button><button id="commitSplit" disabled>Save plan</button><button id="forgetSplit">Remove saved plan</button></div>' +
    '<div id="splitState" role="status"></div><div id="splitOutput" hidden><div class="scene"><canvas id="cutView" aria-label="Section assembly preview"></canvas></div>' +
    '<div class="row"><label>Explode <input id="cutExplode" type="range" value="35"></label><button id="cutHome">Reset view</button><select id="partPick" aria-label="Piece"></select><button id="singlePiece">Isolate</button><button id="downloadPiece">Section STL</button></div>' +
    '<div id="fitLedger"></div><details><summary>Reassembly check</summary><div id="audit"></div></details>' +
    '<details><summary>Assembly order and interfaces</summary><div id="sequence"></div><div id="mates"></div></details></div>';
  el('assemblyScene').append(el('cutView').parentNode);
  el('choose').append(...el('partPick').parentNode.children);
  el('diagnosis').append(el('splitState'));
  let pending = false,
    chosen = 0,
    risk = [],
    draftName = '';
  function updateChoice() {
    const o = result.output[chosen];
    el('partPick').value = String(chosen);
    el('selectedSize').textContent = o.name + ' · ' + o.size.join(' × ') + ' mm · ' + o.material;
    for (const id of ['downloadPiece', 'exportSelected']) {
      el(id).textContent = 'Export ' + o.name + ' STL';
      el(id).disabled = risk.length > 0;
    }
    const p = get().m.printer;
    el('stockPick').replaceChildren(
      new Option('Default · ' + p.material, ''),
      ...[...new Set(['PLA', 'PETG', 'ASA', 'ABS', 'TPU', o.material])].map((m) => new Option(m, m)),
    );
    el('stockPick').value = p.pieces[o.name] || '';
    for (const [i, b] of [...el('pieceList').children].entries())
      b.setAttribute('aria-pressed', String(i === chosen));
    view.highlight(o.mesh.id);
  }
  function choose(i) {
    if (!result || !result.output[i]) return;
    chosen = i;
    if (isolated) redraw();
    else updateChoice();
  }
  const view = viewport(el('cutView'), (key) => {
    if (key) choose(+key.split('-')[1]);
    else if (result) updateChoice();
  });
  btn('applyStock', async () => {
    const p = readPrinter(),
      o = result.output[chosen];
    if (el('stockPick').value) p.pieces[o.name] = el('stockPick').value;
    else delete p.pieces[o.name];
    await edit({ printer: p });
  });
  let result,
    recipe,
    lastKey = 0,
    isolated = false;
  function clear(message = 'Changes pending · Check sections again') {
    el('repairResult').textContent = '';
    for (const node of el('pieceList').children) node.style.outline = '';
    el('splitState').className = message.startsWith('Plan blocked') ? 'blocked' : '';
    lastKey++;
    result = null;
    el('exportSelected').hidden = true;
    el('downloadPiece').disabled = true;
    el('adjustJoint').hidden = el('separate').hidden = true;
    notify();
    el('splitOutput').hidden = true;
    el('commitSplit').disabled = true;
    el('splitState').textContent = message;
    el('splitTitle').textContent = 'Plan a split';
    el('suggest').hidden = !!get().m?.split || !!get().m?.fit?.fits;
  }
  function sync() {
    const mode = el('split-mode').value,
      style = el('split-style').value;
    el('gridBox').hidden = mode !== 'grid';
    el('targetBox').hidden = mode !== 'target';
    el('jointFields').hidden = style === 'straight';
    el('lateBox').hidden = style !== 'loose';
    el('split-length').disabled = style === 'bolt';
  }
  function manual() {
    pending = true;
    el('split-mode').value = 'manual';
    sync();
    clear();
  }
  function fill(p) {
    for (const k of ['mode', 'target', 'style', 'seam', 'width', 'length', 'gap', 'wall'])
      el('split-' + k).value = p[k] ?? '';
    for (const k of ['reverse', 'late']) el('split-' + k).checked = p[k];
    p.grid.forEach((v, i) => (el('count' + xyz[i]).value = v));
    el('reserves').value = p.regions.map((r) => r.kind + '=' + r.bounds.join(' ')).join('\n');
    drawCuts(p.cuts, get().m.fit.size, manual);
    sync();
  }
  function redraw() {
    if (!result) return;
    const list = isolated ? [result.output[+el('partPick').value]] : result.output;
    view.set(
      { kind: 'assembly', protected: [] },
      list.map((piece) =>
        isolated
          ? {
              ...piece.mesh,
              center: [0, 0, 0],
              xyz: piece.mesh.xyz.map((x, i) => x - piece.position[i % 3]),
            }
          : piece.mesh,
      ),
    );
    view.inspect(-1, 0.5, isolated ? 0 : el('cutExplode').value / 100);
    el('singlePiece').textContent = isolated ? 'Show all' : 'Isolate';
    updateChoice();
  }
  function report(r, checks) {
    const { m } = get(),
      problems = [...r.traps],
      rows = [];
    for (const [i, o] of r.output.entries()) {
      const fit = checks[i],
        best = fit.options[Math.max(0, fit.selected)];
      const reason = fit.fits ? 'Fits ' + best.orientation : best.reasons.join(', ');
      if (!fit.fits) problems.push(o.name + ' · ' + reason);
      rows.push(o.name + ' · ' + o.material + ' · ' + o.size.join(' × ') + ' mm · ' + reason);
    }
    const quantity = (n, thing) => n + ' ' + thing + (n === 1 ? '' : 's');
    const label =
      quantity(r.count, 'section') +
      ' · ' +
      quantity(r.seams.length, 'seam') +
      ' · ' +
      quantity(r.loose, 'separate key');
    el('suggest').hidden = true;
    el('prepareTools').scrollTop = 0;
    el('splitTitle').textContent = label;
    risk = problems;
    el('adjustJoint').hidden = !risk.length;
    el('separate').hidden = !risk.length || !['keyed', 'pin'].includes(recipe.style);
    el('exportSelected').hidden = false;
    chosen = Math.min(chosen, r.output.length - 1);
    el('pieceList').replaceChildren(
      ...r.output.map((o, i) => {
        const b = document.createElement('button');
        b.textContent = o.name;
        b.title = rows[i];
        b.onclick = () => choose(i);
        if (!checks[i].fits) b.className = 'blocked';
        return b;
      }),
    );
    el('splitState').textContent =
      (problems.length
        ? problems.join('\n') +
          '\nReview blocked items. Try a recessed separate key, another cut or a different orientation.'
        : 'All final envelopes fit · ' +
          r.output.length +
          ' of ' +
          r.output.length +
          ' pieces · No detected reassembly conflict') +
      (r.warnings.length ? '\n' + r.warnings.join('\n') : '');
    el('splitState').className = problems.length ? 'blocked' : 'ok';
    el('fitLedger').textContent = rows.join('\n');
    el('audit').textContent =
      'Assembled ' +
      r.span.join(' × ') +
      ' mm · ' +
      fmt(r.sourceVolume) +
      ' mm³ original\nJoint material ' +
      fmt(r.added) +
      ' mm³ · Intended gaps and bores ' +
      fmt(r.intentional) +
      ' mm³\nUnplanned void ' +
      fmt(r.unexpected) +
      ' mm³ · Interference ' +
      fmt(r.interference) +
      ' mm³ · External addition ' +
      fmt(r.outside) +
      ' mm³ · Filled clearance ' +
      fmt(r.unfilled) +
      ' mm³';
    el('sequence').textContent = r.steps.map((s, i) => i + 1 + '. ' + s).join('\n') || 'Keep whole';
    el('mates').textContent = r.seams
      .map(
        (s) =>
          s.id +
          ' · ' +
          s.plane +
          ' · ' +
          s.a +
          ' / ' +
          s.b +
          ' · ' +
          s.style +
          ' · ' +
          s.area +
          ' mm² contact before joints' +
          (s.hardware ? ' · ' + s.hardware : ''),
      )
      .join('\n');
    el('partPick').replaceChildren(...r.output.map((o, i) => new Option(o.name, i)));
    el('splitOutput').hidden = false;
    el('commitSplit').disabled = problems.length > 0;
    el('downloadPiece').disabled = problems.length > 0;
    isolated = false;
    notify();
    redraw();
    if (caps.updateModelContext)
      rpc('ui/update-model-context', {
        content: [
          {
            type: 'text',
            text: JSON.stringify({
              workspace: workspace(),
              project: m.project,
              revision: m.revision,
              label,
              problems: problems.slice(0, 12),
              span: r.span,
              gaps: r.intentional,
              interference: r.interference,
              unexpected: r.unexpected,
            }),
          },
        ],
      }).catch(() => {});
  }
  function safe() {
    const state = get();
    check(!state.dirty, 'Save or reset design and printer changes before splitting');
    return state;
  }
  async function calculate(p) {
    clear('Checking geometry and final printer envelopes…');
    const epoch = lastKey;
    try {
      const { m, parts } = safe(),
        K = await kernel();
      const r = build(K, m, parts, p);
      const { fits } = await request({
        action: 'fit',
        printer: m.printer,
        sizes: r.output.map((o) => o.size),
      });
      if (lastKey !== epoch) return;
      recipe = { ...p, mode: 'manual', cuts: r.cuts };
      result = r;
      drawCuts(r.cuts, m.fit.size, manual);
      draftName =
        ['X', 'Y', 'Z'].map((a) => 1 + r.cuts.filter((c) => c.axis === a).length).join('x') + '-' + p.style;
      el('partPick').value = String(Math.min(chosen, r.output.length - 1));
      report(r, fits);
    } catch (e) {
      if (epoch === lastKey) clear('Plan blocked · ' + e.message);
      throw e;
    }
  }
  wrap.oninput = (e) => {
    if (!['partPick', 'cutExplode'].includes(e.target.id)) {
      pending = true;
      sync();
      clear();
    }
  };
  el('cutExplode').oninput = redraw;
  el('cutHome').onclick = () => view.orient(-0.48, 0.62);
  el('partPick').onchange = () => choose(+el('partPick').value);
  el('singlePiece').onclick = () => {
    isolated = !isolated;
    redraw();
  };
  btn('generateCuts', () => {
    const { m, parts } = safe(),
      p = form();
    if (p.mode === 'manual') p.mode = 'auto';
    const data = plan(m, parts, p);
    drawCuts(data.cuts, m.fit.size, manual);
    manual();
  });
  btn('plusCut', () => {
    const { m } = safe(),
      cuts = getCuts();
    cuts.push({ axis: 'X', at: m.fit.size[0] / 2, name: 'Plane ' + (cuts.length + 1), locked: false });
    drawCuts(cuts, m.fit.size, manual);
    manual();
  });
  btn('resetCuts', () => {
    pending = true;
    clear();
    fill(baseRecipe());
  });
  function evaluate() {
    safe();
    pending = true;
    return calculate(form());
  }
  btn('buildSplit', evaluate);
  btn('repairSeam', async () => {
    const { m, parts } = safe(),
      p = form();
    check(['keyed', 'pin', 'loose'].includes(p.style), 'Select a keyed, pin or separate key joint first');
    const min = number('minimumReach');
    check(min > 0 && min <= p.length, 'Minimum reach must be positive and no longer than the current reach');
    const gap =
      el('measuredGap').value === ''
        ? p.gap
        : +(p.gap + number('desiredGap') - number('measuredGap')).toFixed(5);
    check(gap >= 0 && number('desiredGap') >= 0, 'Required clearance would be negative. Original kept.');
    const K = await kernel(),
      cuts = plan(m, parts, p).cuts;
    const valid = [],
      reasons = [];
    const styles = [p.style];
    if (el('allowLoose').checked && p.style === 'keyed') styles.push('loose');
    for (const style of styles) {
      for (const length of new Set([p.length, (min + p.length) / 2, min])) {
        try {
          const trial = { ...p, mode: 'manual', cuts, style, length, gap };
          const r = build(K, m, parts, trial);
          check(!r.traps.length, r.traps.join(' '));
          const rows = [],
            items = new Map();
          for (const a of sources(K, { ...m, split: trial }, parts, r)) {
            items.set(a.name, {
              ...a,
              key: a.name,
              family: JSON.stringify([a.material, a.grade, a.process]),
            });
          }
          const engine = packing(K, m.printer, items, false);
          for (const id of items.keys()) rows.push(engine.place(id, rows));
          engine.verify(rows);
          valid.push({ trial, plates: new Set(rows.map((v) => v.plate)).size });
        } catch (e) {
          reasons.push(e.message);
        }
      }
    }
    check(
      valid.length,
      'No feasible joint. Locked planes kept. ' + (reasons[0] || 'Check clearance and reach.'),
    );
    valid.sort((a, b) => a.plates - b.plates || b.trial.length - a.trial.length);
    const { trial, plates } = valid[0];
    fill(trial);
    pending = true;
    await calculate(trial);
    const changed = new Set();
    for (const j of result.seams.filter((j) => j.style !== 'straight')) {
      if (p.style !== trial.style || p.length !== trial.length) changed.add(j.a);
      if (gap !== p.gap || p.style !== trial.style || p.length !== trial.length) changed.add(j.b);
      if (j.style === 'loose') {
        changed.add(j.a);
        if (p.style !== trial.style || p.length !== trial.length) changed.add('K' + j.id.slice(1));
      }
    }
    for (const node of el('pieceList').children)
      if (changed.has(node.textContent)) node.style.outline = '2px solid #cb681c';
    el('repairResult').textContent =
      valid.length +
      ' feasible · ' +
      plates +
      ' plates · ' +
      trial.style +
      ' · ' +
      trial.length +
      ' mm reach · ' +
      gap +
      ' mm clearance per side. ' +
      (changed.size
        ? 'Reprint ' + [...changed].join(', ') + ' for the changed joint or socket.'
        : 'No joint change needed.') +
      ' Review before saving.';
  });
  btn('suggest', () => {
    wrap.open = true;
    return evaluate();
  });
  el('adjustJoint').onclick = () => {
    wrap.open = true;
    el('junctions').open = true;
    el('split-style').focus();
  };
  btn('separate', () => {
    el('split-style').value = 'loose';
    sync();
    return evaluate();
  });
  btn('forgetSplit', async () => {
    safe();
    await edit({ split: { mode: 'clear' } });
  });
  btn('commitSplit', async () => {
    safe();
    check(result && !el('commitSplit').disabled, 'Check sections first');
    await edit({ split: recipe });
  });
  async function exportPiece() {
    const { m } = safe();
    check(result && !risk.length, 'Check the sections before export');
    const o = result.output[chosen];
    await download(m, draftName + '-' + o.name, () => stl([o.mesh], { kind: 'section' }), 'stl');
  }
  btn('downloadPiece', exportPiece);
  btn('exportSelected', exportPiece);
  return {
    view,
    result: () => (risk.length ? null : result),
    visible: () => !!result,
    pending: () => pending,
    checked: () => (result && !risk.length ? recipe : null),
    invalidate: () => clear(),
    async update(m, retain = false) {
      if (!retain) {
        el('measuredGap').value = '';
        el('allowLoose').checked = false;
      }
      const keep = retain && pending;
      if (!keep) pending = false;
      clear('');
      el('forgetSplit').hidden = !m.split;
      if (keep) {
        wrap.open = true;
        el('splitState').textContent = 'Split draft kept · Check sections and save the plan';
        return;
      }
      fill(m.split || baseRecipe());
      if (m.split) {
        wrap.open = true;
        try {
          await calculate(m.split);
        } catch (e) {
          clear('Plan blocked · ' + e.message);
        }
      }
    },
  };
}
