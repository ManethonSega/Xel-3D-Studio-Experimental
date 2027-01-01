import { kernel } from './sections.js';
import { geometry, check } from './geometry.js';
import { sources, rotations, packing, make3mf, download, tag } from './packing.js';
import { strToU8, zipSync } from 'fflate';
const el = (id) => document.getElementById(id);
const show = (id, on) => (el(id).hidden = !on);
const num = (id) => el(id).valueAsNumber;
const quantity = (id) => {
  const n = num(id);
  check(Number.isSafeInteger(n) && n >= 1, 'Enter a positive whole quantity');
  return n;
};
const pages = (rows) => [...new Set(rows.map((r) => r.plate))].sort((a, b) => a - b);
export function plates({ workspace, btn, get, request, prepare }) {
  el('jobPanel').innerHTML = `
 <strong>Build plates</strong>
 <small id="jobVersion"></small>
 <div class="row"><label>Copies <input type="number" id="copies" value="1" min="1"></label>
 <label><input id="solo" type="checkbox"> One piece per plate</label></div>
 <details id="mix"><summary>Add saved parts</summary><button id="findParts">List designs</button>
 <div class="row"><select id="extra" aria-label="Additional design"></select><label>Copies <input id="extraCount" type="number" min="1" value="1"></label><button id="addExtra">Add</button></div><div id="mixList"></div></details>
 <div class="row"><button id="pack" class="primary">Arrange plates</button><button id="pausePack" hidden>Pause</button><button id="resumePack" hidden>Resume</button></div>
 <div role="status" id="jobStatus"></div><button hidden id="reviewCuts">Review split</button>
 <div id="packed" hidden><div class="row"><button id="prevSheet" aria-label="Previous plate">‹</button><select id="sheet" aria-label="Build plate"></select><button id="nextSheet" aria-label="Next plate">›</button></div>
 <div id="sheetSummary"></div><small id="orientationCheck"></small><div class="row"><button id="plateFile" class="primary">All plates 3MF</button><button id="jobZip">All plates ZIP</button><button id="manifestFile">Manifest</button></div>
 <label>Piece <select id="instance"></select></label>
 <details id="placement"><summary>Position and lock</summary><small>Upper left of reserved space, in mm</small><div class="row">
 <label>Plate <input type="number" min="1" id="sheetNumber"></label><label>X <input type="number" step="any" id="placeX"></label><label>Y <input type="number" step="any" id="placeY"></label>
 <label>Orientation <select id="turn"></select></label><label><input type="checkbox" id="locked"> Lock</label><button id="move">Apply position</button></div></details>
 <button id="reprint">Reprint selected piece</button><small>Reprints keep the original position and do not change production quantities. Open All plates 3MF as an OrcaSlicer project to repeat a full plate.</small></div>`;
  let job,
    engine,
    items,
    version,
    paused,
    model,
    extras = [],
    available = [],
    stale = false;
  const active = () => get().m;
  const storage = async (data) =>
    (await call('design_asset', { plan: model.project, revision: model.revision, ...data }))._meta;
  async function save() {
    const { generation } = await storage({ generation: version, checkpoint: JSON.stringify(job) });
    version = generation;
  }
  function changed() {
    stale = true;
    show('packed', false);
    show('resumePack', false);
    show('mapView', false);
    el('jobStatus').textContent = 'Settings changed · Arrange plates to apply';
  }
  function list() {
    el('mixList').replaceChildren(
      ...extras.map((a, i) => {
        const b = document.createElement('button');
        b.textContent = 'Remove ' + a.title + ' R' + a.revision + ' × ' + a.count;
        b.onclick = () => {
          extras.splice(i, 1);
          list();
          changed();
        };
        return b;
      }),
    );
  }
  btn('findParts', async () => {
    available = (await request({ action: 'list' })).designs.filter((a) => a.project !== model.project);
    el('extra').replaceChildren(...available.map((a, i) => new Option(a.title + ' · R' + a.revision, i)));
    check(available.length, 'Save a second design first');
  });
  btn('addExtra', () => {
    const a = available[el('extra').value];
    check(a && !extras.some((o) => o.project === a.project), 'Choose another saved project');
    extras.push({ title: a.title, project: a.project, revision: a.revision, count: quantity('extraCount') });
    list();
    changed();
  });
  for (const k of ['copies', 'solo']) el(k).oninput = changed;
  function safe() {
    check(
      model === active() && !get().dirty,
      'Save the design, printer and checked split before arranging plates',
    );
    check(!model.split || get().split, 'Resolve the split errors in Prepare first');
  }
  async function rebuild() {
    const K = await kernel(),
      p = model.printer;
    items = new Map();
    const add = async (m, parts, split, count) => {
      check(Number.isSafeInteger(count) && count > 0, 'Invalid quantity');
      for (const a of sources(K, m, parts, split)) {
        const key = m.project + '-R' + m.revision + '-' + a.name;
        const hash = await tag(new Uint8Array(a.xyz.buffer, a.xyz.byteOffset, a.xyz.byteLength));
        const family = JSON.stringify([a.material, a.grade, a.process]);
        check(
          JSON.stringify(a.process) === JSON.stringify([p.nozzle, p.raft, p.brim, p.support]),
          'Match nozzle, raft, brim and support settings before mixing projects',
        );
        for (let i = 1; i <= count; i++) {
          if (items.size % 1024 === 0)
            check(
              items.size * 180 < 7500000,
              'Local checkpoint budget reached. Reduce copies or split the production job.',
            );
          const id = key + '-' + i;
          check(!items.has(id), 'Duplicate piece identifier');
          items.set(id, { ...a, key, hash, family, copy: i });
        }
      }
    };
    await add(model, get().parts, get().split, job.count);
    for (const a of job.extras) {
      const m = await request({ action: 'open', project: a.project, revision: a.revision });
      check(m.revision === a.revision, 'Missing part revision');
      await add(m, await geometry(m), null, a.count);
    }
    engine = packing(K, p, items, job.solo);
    const identity = await tag(strToU8(JSON.stringify([...items].map(([id, a]) => [id, a.hash, a.family]))));
    check(!job.identity || job.identity === identity, 'Piece geometry changed. Review the saved revisions.');
    job.identity = identity;
  }
  const status = (s) => (el('jobStatus').textContent = s);
  const progress = () =>
    job.rows.length + ' of ' + items.size + ' pieces · ' + pages(job.rows).length + ' plates';
  el('pausePack').onclick = () => {
    paused = true;
  };
  el('reviewCuts').onclick = prepare;
  async function run() {
    safe();
    paused = false;
    show('packed', false);
    show('mapView', false);
    show('resumePack', false);
    show('pausePack', true);
    show('reviewCuts', false);
    try {
      engine.verify(job.rows, false);
      const done = new Set(job.rows.map((r) => r.id));
      for (const id of items.keys()) {
        if (done.has(id)) continue;
        if (paused) break;
        job.rows.push(engine.place(id, job.rows));
        if (job.rows.length % 4 === 0 || job.rows.length === 1) {
          status(progress());
          await save();
          await new Promise((resolve) => setTimeout(resolve, 35));
        }
      }
      const complete = job.rows.length === items.size;
      engine.verify(job.rows, complete);
      job.complete = complete;
      await save();
      if (complete) display();
      else {
        status('Paused · ' + progress());
        show('resumePack', true);
      }
    } catch (e) {
      job.complete = false;
      show('reviewCuts', true);
      status('Unfinished · ' + progress() + ' · ' + e.message);
      throw e;
    } finally {
      show('pausePack', false);
    }
  }
  btn('pack', async () => {
    safe();
    check(
      model.revision === model.base,
      'Use the saved production plan for an earlier revision. Restore as new to repack.',
    );
    const previous = job;
    job = {
      count: quantity('copies'),
      solo: el('solo').checked,
      extras: structuredClone(extras),
      rows: previous?.rows.filter((r) => r.locked) || [],
      complete: false,
    };
    changed();
    try {
      await rebuild();
      engine.verify(job.rows, false);
      await save();
    } catch (e) {
      job = previous;
      show('reviewCuts', true);
      status(e.message);
      throw e;
    }
    stale = false;
    await run();
  });
  btn('resumePack', run);
  function selected() {
    return job.rows.find((r) => r.id === el('instance').value);
  }
  function sheetRows() {
    return job.rows.filter((r) => r.plate === +el('sheet').value);
  }
  function display(n, id) {
    engine.verify(job.rows);
    const all = pages(job.rows);
    status('Checked · ' + progress());
    if (caps.updateModelContext)
      rpc('ui/update-model-context', {
        content: [
          {
            type: 'text',
            text: JSON.stringify({
              workspace: workspace(),
              project: model.project,
              revision: model.revision,
              job: version,
              plateCount: all.length,
              pieces: job.rows.length,
              status: 'Provisional placement checked, not sliced',
            }),
          },
        ],
      }).catch(() => {});
    show('packed', true);
    show('mapView', el('designer').dataset.tab === 'export');
    el('sheet').replaceChildren(...all.map((i) => new Option('Plate ' + i, i)));
    el('sheet').value = n || all[0];
    page(id);
  }
  function page(id) {
    const rows = sheetRows();
    el('prevSheet').disabled = el('sheet').selectedIndex === 0;
    el('nextSheet').disabled = el('sheet').selectedIndex === el('sheet').length - 1;
    el('instance').replaceChildren(
      ...rows.map((r) => {
        const a = items.get(r.id);
        return new Option(a.name + ' · ' + a.title + ' #' + a.copy + (r.locked ? ' · Locked' : ''), r.id);
      }),
    );
    if (id) el('instance').value = id;
    detail();
  }
  function detail() {
    const r = selected(),
      a = items.get(r.id);
    el('sheetNumber').value = r.plate;
    el('placeX').value = r.x;
    el('placeY').value = r.y;
    el('locked').checked = r.locked;
    el('turn').replaceChildren(...rotations(a, model.printer).map((s) => new Option(s, s)));
    el('turn').value = r.order;
    el('sheetSummary').textContent = [a.material, a.grade, r.order, sheetRows().length + ' on plate']
      .filter(Boolean)
      .join(' · ');
    el('orientationCheck').textContent = engine.geometry(r).inspection;
    el('plateFile').textContent = 'All plates 3MF (' + pages(job.rows).length + ')';
    el('reprint').textContent = 'Reprint ' + a.name + ' #' + a.copy;
    draw();
  }
  const canvas = el('sheetMap'),
    ctx = canvas.getContext('2d');
  function draw() {
    const p = model.printer;
    const scale = 760 / Math.max(p.x, p.y);
    canvas.width = 800;
    canvas.height = 800;
    ctx.setTransform(scale, 0, 0, scale, 400 - (p.x * scale) / 2, 400 - (p.y * scale) / 2);
    function bed(d) {
      ctx.beginPath();
      if (p.shape === 'circle') ctx.arc(p.x / 2, p.x / 2, p.x / 2 - d, 0, Math.PI * 2);
      else ctx.rect(d, d, p.x - 2 * d, p.y - 2 * d);
      ctx.fill();
    }
    ctx.fillStyle = '#cedde0';
    bed(0);
    ctx.fillStyle = '#f9fcfd';
    bed(p.margin);
    ctx.fillStyle = '#bc4d34';
    for (const b of p.exclude) ctx.fillRect(...b);
    for (const r of sheetRows()) {
      const g = engine.geometry(r);
      for (const loops of [g.shape, g.actual]) {
        ctx.beginPath();
        for (const loop of loops) {
          ctx.moveTo(r.x + loop[0][0], r.y + g.h - loop[0][1]);
          for (const [x, y] of loop) ctx.lineTo(r.x + x, r.y + g.h - y);
          ctx.closePath();
        }
        ctx.fillStyle = loops === g.shape ? '#bdced5' : r === selected() ? '#00675f' : '#8bd3c9';
        ctx.fill('evenodd');
      }
      ctx.fillStyle = r === selected() ? 'white' : '#133841';
      ctx.textAlign = 'center';
      ctx.font = 'bold ' + Math.min(26 / scale, g.w / 4, g.h / 2) + 'px sans-serif';
      ctx.fillText(items.get(r.id).name, r.x + g.w / 2, r.y + g.h / 2);
    }
  }
  canvas.onclick = (e) => {
    const b = canvas.getBoundingClientRect(),
      p = model.printer,
      k = Math.max(p.x, p.y) / 760;
    const x = p.x / 2 + (((e.clientX - b.left) / b.width) * 800 - 400) * k,
      y = p.y / 2 + (((e.clientY - b.top) / b.height) * 800 - 400) * k;
    const r = sheetRows().find((r) => {
      const g = engine.geometry(r);
      return x >= r.x && y >= r.y && x <= r.x + g.w && y <= r.y + g.h;
    });
    if (r) {
      el('instance').value = r.id;
      detail();
    }
  };
  el('sheet').onchange = () => page();
  el('instance').onchange = detail;
  for (const [id, d] of [
    ['prevSheet', -1],
    ['nextSheet', 1],
  ])
    el(id).onclick = () => {
      el('sheet').selectedIndex += d;
      page();
    };
  btn('move', async () => {
    safe();
    check(model.revision === model.base, 'Restore as new before rearranging an earlier revision');
    const row = selected(),
      next = {
        ...row,
        plate: quantity('sheetNumber'),
        x: num('placeX'),
        y: num('placeY'),
        order: el('turn').value,
        locked: el('locked').checked,
      };
    check(
      !row.locked || ['plate', 'x', 'y', 'order'].every((k) => next[k] === row[k]),
      'Unlock and apply before moving this piece',
    );
    const before = job.rows;
    job.rows = before.map((r) => (r === row ? next : r));
    try {
      engine.verify(job.rows);
      await save();
    } catch (e) {
      job.rows = before;
      throw e;
    }
    display(next.plate, next.id);
  });
  async function emit(mode) {
    safe();
    check(!stale && job?.complete, 'Arrange all pieces first');
    engine.verify(job.rows);
    const info = await storage();
    check(info.generation === version, 'Plate job changed. Refresh first.');
    const rows = mode === 'reprint' ? [selected()] : job.rows;
    const manifest = {
      status: 'provisional',
      purpose: mode === 'reprint' ? 'replacement' : 'production',
      project: model.project,
      revision: model.revision,
      job: version,
      printer: model.printer,
      layout: model.split,
      coordinates: 'mm from top left of bed, includes reservations',
      plates: pages(rows),
      pieces: rows.map((r) => {
        const { hash, material, grade, project, revision, copy, name } = items.get(r.id);
        const { w, h, z, inspection } = engine.geometry(r);
        return {
          ...r,
          hash,
          material,
          grade,
          project,
          revision,
          copy,
          name,
          inspection,
          reserved: [w, h, z],
        };
      }),
    };
    const json = strToU8(JSON.stringify(manifest, null, 2));
    if (mode === 'manifest') return download(model, 'manifest', json, 'json');
    const plate = (group) => make3mf(group, items, engine, model.printer);
    if (mode === 'zip') {
      return download(model, 'plates', async (progress) => {
        const files = { 'manifest.json': json };
        progress('Preparing one project for ' + manifest.plates.length + ' plates');
        await new Promise(resolve=>setTimeout(resolve,0));
        files['Xel.3mf'] = plate(rows);
        progress('Packing plates');
        return zipSync(files, { level: 0 });
      }, 'zip');
    }
    return download(
      model,
      mode === 'reprint' ? 'replacement-' + rows[0].id : 'all-plates',
      () => plate(rows),
      '3mf',
    );
  }
  for (const [id, mode] of Object.entries({
    plateFile: 'plate',
    manifestFile: 'manifest',
    jobZip: 'zip',
    reprint: 'reprint',
  }))
    btn(id, () => emit(mode));
  return {
    toggle() {
      show('mapView', el('designer').dataset.tab === 'export' && !el('packed').hidden);
    },
    invalidate() {
      show('packed', false);
      show('resumePack', false);
      show('mapView', false);
      status('Save changes before arranging plates');
    },
    async open(m) {
      model = m;
      job = null;
      stale = false;
      version = 0;
      extras = [];
      available = [];
      el('extra').replaceChildren();
      list();
      el('copies').value = 1;
      el('solo').checked = false;
      for (const id of ['packed', 'resumePack', 'reviewCuts', 'mapView']) show(id, false);
      el('pack').disabled = el('move').disabled = m.revision !== m.base;
      el('jobVersion').textContent =
        'R' +
        m.revision +
        (m.revision < m.base
          ? ' · Earlier geometry. Replacements may not fit the latest revision.'
          : ' · Assembly size preserved');
      status('No plates arranged for this revision');
      const data = await storage();
      version = data.generation;
      if (!data.checkpoint) return;
      job = JSON.parse(data.checkpoint);
      extras = structuredClone(job.extras);
      list();
      el('copies').value = job.count;
      el('solo').checked = job.solo;
      await rebuild();
      engine.verify(job.rows, job.complete);
      if (job.complete) display();
      else {
        status('Paused · ' + progress());
        show('resumePack', true);
      }
    },
  };
}
