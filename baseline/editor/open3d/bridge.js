import {connectPrint} from '../dfam.js';
// Adapt Xel's stored geometry to the two Open3DBuilds interfaces in the ChatGPT panel.
import { connectStudy } from '../structure.js';
import { brand } from '../brand.js';
import { bindMechanism } from '../assembly.js';
import { studio } from './studio.js';
import { replay } from './replay.js';
import studioPage from './viewer.html';
import studioStyle from './viewer.css';
import replayPage from './canvas.html';
import replayStyle from './canvas.css';
import { check, encode, read, upload } from '../geometry.js';
import { download } from '../packing.js';

const palette = ['#298c81', '#cf7745', '#527f9f', '#7d719c', '#76994f'];
function bounds(xyz) {
  const lo = [Infinity, Infinity, Infinity],
    hi = [-Infinity, -Infinity, -Infinity];
  xyz.forEach((v, i) => {
    const a = i % 3;
    lo[a] = Math.min(lo[a], v);
    hi[a] = Math.max(hi[a], v);
  });
  return [lo, hi];
}
const size = ([a, b]) => b.map((v, i) => v - a[i]);
const mid = ([a, b]) => b.map((v, i) => (v + a[i]) / 2);

function adapt(m, parts, split) {
  const cad = m.cad;
  const bodies = split ? split.output.map((p) => ({ ...p, xyz: p.mesh.xyz })) : parts;
  const meshes = {},
    whole = [
      [Infinity, Infinity, Infinity],
      [-Infinity, -Infinity, -Infinity],
    ];
  const editable = m.base === m.revision && !split;
  const solid = !!cad && !split && parts.length === 1;
  const components = bodies.map((body, i) => {
    const id = 'P' + (i + 1);
    // Xel's view is centered. Restore the CAD coordinate system for picking and sketches.
    const xyz =
      cad || (m.mechanism && !split) ? body.xyz.map((v, k) => v + parts[0].origin[k % 3]) : body.xyz;
    const box = bounds(xyz);
    for (let k = 0; k < 3; k++) {
      whole[0][k] = Math.min(whole[0][k], box[0][k]);
      whole[1][k] = Math.max(whole[1][k], box[1][k]);
    }
    meshes[id] = { vertices: xyz, faces: Uint32Array.from({ length: xyz.length / 3 }, (_, k) => k) };
    const volume = solid ? cad.report.volume : (body.volume ?? null);
    return {
      id,
      label: body.name || (bodies.length > 1 ? 'Body ' + (i + 1) : m.title),
      color: palette[i % palette.length],
      process: 'print',
      motion: {},
      material: body.material || m.printer.material,
      metallic: 0.04,
      roughness: 0.65,
      size: size(box),
      bounds: box,
      center: mid(box),
      volume,
      solidGrams: solid ? volume * 0.00124 : null,
      cad: solid && editable,
    };
  });
  const c = mid(whole);
  for (const p of components) p.explode = p.center.map((v, i) => v - c[i]);
  const values = editable && !m.mechanism ? (cad?.parameters ?? m.dimensions) : {};
  const params = Object.fromEntries(
    Object.entries(values).map(([k, value]) => [
      k,
      { label: k, value, unit: cad ? '' : 'mm', min: cad ? -1e9 : 0, max: cad ? 1e9 : 10000, step: 0.1 },
    ]),
  );
  const checks =
    cad?.history.at(-1).results.map((v, i) => ({
      label: i + 1 + '. ' + v.metric + ' · target ' + v.target + ' ± ' + v.tolerance,
      value: v.actual,
      unit: ['stock', 'empty', 'volume'].includes(v.metric) ? 'mm³' : 'mm',
    })) || [];
  const version = 'R' + m.revision;
  const report = {
    parts: components,
    title: m.title,
    version,
    revision: m.revision,
    sourceHash: m.asset,
    params,
    checks,
    editable,
    pins: split ? [] : (m.pins || []).filter((n) => components.some((c) => n.part === c.id)),
    rigid: solid,
    settings: { params: values, sketches: cad?.sketches || [], bed: [] },
    bed: [],
    notes: [],
    files: {},
    driver: {},
    studies: [],
    size: size(whole),
    bounds: whole,
    view: [0.8, -1, 0.78],
    summary: split
      ? 'Saved sections · assembly positions. Checks refer to the original model.'
      : cad
        ? 'Checked STEP · ' + checks.length + ' checks passed. Rebuilding resets section plans.'
        : 'Xel design. Surface measurements use the display mesh.',
  };
  if (m.mechanism && !split) {
    bindMechanism(report, m.mechanism);
    if (m.mechanism.artwork) {
      report.roll = JSON.parse(m.mechanism.spec.art).roll || 0;
      report.view = JSON.parse(m.mechanism.spec.art).eye || [1.1,-1.7,.93];
      report.summary = m.mechanism.limits;
    }
  }
  return { meshes, report, fields: [] };
}

async function recording(m, data) {
  const meshes = {},
    events = [{ type: 'design', title: m.title + ' · R' + m.revision, summary: data.report.summary }];
  const frames = m.cad
    ? (await call('design_asset', { timeline: m.project, revision: m.revision }))._meta.frames
    : [];
  function stage(part, xyz, label) {
    const key = 'frame' + events.length;
    meshes[key] = xyz;
    events.push({ type: 'op', part, mesh: key, op: 'edit', info: { stage: label }, label });
  }
  for (const p of data.report.parts) {
    events.push({
      type: 'part',
      id: p.id,
      label: p.label,
      color: p.color,
      process: p.process,
      material: p.material,
      size: p.size,
      status: 'done',
    });
    if (data.report.parts.length === 1) {
      for (const f of frames) {
        const xyz = new Float32Array(Uint8Array.from(atob(f.mesh), (c) => c.charCodeAt(0)).buffer);
        stage(p.id, xyz, f.label);
      }
    }
    stage(p.id, data.meshes[p.id].vertices, m.cad ? 'Checked STEP' : p.label);
  }
  const message = frames.length
    ? 'Recipe replay. Named stages include construction tools. The final frame is the saved STEP.'
    : 'Saved geometry by body.';
  events.unshift({ type: 'say', text: message });
  return { events, meshes };
}

// Shadow DOM keeps the original panels, keyboard shortcuts and element IDs separate.
function surface(container, play) {
  const shadow = container.attachShadow({ mode: 'open' });
  const style = document.createElement('style');
  // Shadow roots cannot inherit the document's option selectors.
  style.textContent = (play ? replayStyle : studioStyle) + '\n' + document.getElementById('xelMenus').textContent;
  const page = document.createElement('div');
  page.className = 'page';
  page.innerHTML = play ? replayPage : studioPage;
  brand(page);
  shadow.append(style, page);
  return {
    body: page,
    documentElement: page,
    get activeElement() {
      return shadow.activeElement;
    },
    createElement: document.createElement.bind(document),
    getElementById: shadow.getElementById.bind(shadow),
    querySelector: shadow.querySelector.bind(shadow),
    addEventListener: shadow.addEventListener.bind(shadow),
  };
}

let active;
export const studioBusy = () => !!active?.changed();
export function closeStudio() {
  check(!active?.changed(), 'Finish or discard the current Studio draft first.');
  active?.dispose();
  active = null;
  document.getElementById('studioHost')?.remove();
  document.getElementById('root').hidden = false;
}

export async function openStudio(m, parts, split, mode, api) {
  const data = adapt(m, parts, split);
  if(m.livePose) data.report.livePose=m.livePose;
  const play = mode === 'timeline';
  if (!play) connectPrint(m,data,split);
  if (!play) await connectStudy(m, data, split);
  const record = play ? await recording(m, data) : null;

  const shell = document.createElement('section');
  shell.id = 'studioHost';
  shell.style.cssText = 'height:clamp(580px, 96dvh, 1050px);width:100%;display:block;';
  const doc = surface(shell, play);
  const head = () => ({ project: m.project, base: m.base });
  function replace() {
    active?.dispose();
    active = null;
    document.getElementById('studioHost')?.remove();
    document.getElementById('root').hidden = false;
  }
  const previews = new Map();
  async function loadImages(art) {
    if (art?.reference && !previews.has(art.reference)) {
      const bytes=await read(art.reference);
      previews.set(art.reference,'data:image/'+(bytes[0]===137?'png':'jpeg')+';base64,'+encode(bytes));
    }
    const history=art?.studio?.history || [];
    const images=art?.studio?[{image:art.studio.sheet},...history.map(h=>({image:h.before}))]:[];
    for (const c of [...images,...(art?.concepts || [])]) {
      if (c.image && !previews.has(c.image))
        previews.set(c.image, 'data:image/png;base64,' + encode(await read(c.image)));
    }
  }
  const critique=m.mechanism?.outside?.direction;
  if (!play && critique) await loadImages({concepts:[...(critique.geometry?[critique.geometry]:[]),{image:critique.visual},...(critique.overlay?[{image:critique.overlay}]:[]),{image:critique.selection.choices}]});
  if (!play && m.mechanism?.outside?.image) await loadImages({concepts:[m.mechanism.outside]});
  if (!play && m.mechanism?.render?.image) await loadImages({concepts:[m.mechanism.render]});
  if (!play) await loadImages(m.mechanism?.artwork);
  const host = {
    previews,
    async taste(preferenceNote) {
      return (await call('assembly', { action:'taste', ...(preferenceNote===undefined?{}:{preferenceNote}) })).structuredContent.preferenceNote;
    },
    async restudy(edit) {
      check(m.revision===m.base && !split && !m.pins?.length, 'Open the latest unmarked revision first');
      const parent=m.mechanism.outside.envelope;
      const plan=JSON.parse(new TextDecoder().decode(await read(parent)));
      const d=plan.direction.design;
      plan.forms=plan.sourceForms || plan.forms;
      for(const field of ['sourceForms','selection','concept','study']) delete plan[field];
      delete d.brief.resolved;
      delete d.brief.pick;
      Object.assign(d.brief,edit);
      plan.parent=parent;
      for(const variable of d.variables){
        const fixed=edit.pins[variable.name];
        if(fixed===undefined)continue;
        for(const [name,path] of variable.targets){
          const form=plan.forms.find(f=>f.name===name);
          let target=form.shape;
          for(const k of path.slice(0,-1))target=target[k];
          target[path.at(-1)]=fixed;
        }
      }
      async function run(args) {
        let q=(await call('assembly',args)).structuredContent;
        while(q.ready===false)q=(await call('assembly',{action:'status',job:q.job})).structuredContent;
        check(q.passed,q.reason || 'No fit. The previous revision is unchanged.');
        return q;
      }
      const study=await run({action:'study',outside:JSON.stringify(plan),...(plan.reference?{reference:plan.reference}:{})});
      const next=await run({action:'correct',...head(),envelope:study.envelope});
      check(next.saved,'The revision could not be saved');
      await host.improved(next);
    },
    async previous() {
      const prior = (await call('assembly', { action:'review', project:m.project, base:m.revision-1 })).structuredContent.artwork;
      await loadImages(prior);
      return prior;
    },
    async resample(preference) {
      check(m.revision===m.base && !split && !m.pins?.length, 'Open the latest unmarked revision first');
      const images=m.mechanism.artwork.concepts.map(c=>c.image);
      let next=(await call('assembly',{action:'correct', ...head(),appraisal:JSON.stringify({images,preference})})).structuredContent;
      while(next.ready===false) next=(await call('assembly',{action:'status',job:next.job})).structuredContent;
      check(next.saved,next.reason || 'Could not verify the new direction');
      await host.improved(next);
    },
    async choose(pick, edits, file) {
      check(m.revision===m.base && !split && !m.pins?.length, 'Open the latest unmarked revision first');
      const design = JSON.parse(m.mechanism.spec.art);
      if (edits?.breakaway) design.breakaway=edits.breakaway;
      else if (edits) {
        const c = design.concepts[pick-1];
        for (const [k,v] of edits.params) {
          check(Number.isFinite(v), 'Use a number for '+k);
          (c.parameters ??= {})[k] = v;
        }
        (c.colors ??= {})[edits.part] = edits.color;
        (c.materials ??= {})[edits.part] = edits.material;
        design.critique = edits.note;
      }
      const params = {action:'correct', ...head(), pick, art:JSON.stringify(design)};
      if (file) params.reference = await upload(new Uint8Array(await file.arrayBuffer()));
      let next = (await call('assembly',params)).structuredContent;
      while (next.ready===false) next=(await call('assembly',{action:'status',job:next.job})).structuredContent;
      check(next.saved,next.reason || 'Could not verify this choice');
      await host.improved(next);
    },
    async leave(target) {
      if (['timeline', 'studio', 'sections'].includes(target)) {
        return api.open(target);
      }
      replace();
      api.leave(target);
    },
    async capture(blob) {
      check(blob, 'Could not capture this view');
      await download(m, 'view', new Uint8Array(await blob.arrayBuffer()), 'png');
    },
    async changes(request) {
      await download(
        m,
        'changes',
        new TextEncoder().encode(JSON.stringify({ ...request, project: m.project }, null, 2)),
        'json',
      );
    },
    async notes(pins) {
      check(!split && m.revision === m.base, 'Pin notes on the latest full model.');
      const next = await api.edit({ action: 'edit', ...head(), pins });
      m = next;
      delete data.report.studyResult;
      data.report.studies.length = 0;
      data.fields.length = 0;
      await connectStudy(m, data, split);
      data.report.revision = m.revision;
      data.report.version = 'R' + m.revision;
      await api.show(m);
    },
    async reconnect(index,preference,coupon,bearing) {
      check(m.revision===m.base && !split && !m.pins?.length, 'Open the latest unmarked revision first');
      const connections = structuredClone(m.mechanism.spec.connections);
      connections.sites[index].preference=preference;
      connections.sites[index].bearing=bearing;
      connections.coupon=coupon;
      let next=(await call('assembly',{action:'correct',...head(),connections})).structuredContent;
      while(next.ready===false) next=(await call('assembly',{action:'status',job:next.job})).structuredContent;
      check(next.saved,next.reason || 'Could not verify this choice');
      await host.improved(next);
    },
    async improved(next) {
      await api.show(next);
      await api.open('studio');
    },
    async rebuild(settings) {
      check(m.revision === m.base && !split, 'Restore the current full design to edit');
      const next = m.cad
        ? (
            await call('cad_part', {
              action: 'build',
              ...head(),
              parameters: settings.params,
              sketches: settings.sketches,
            })
          ).structuredContent
        : await api.edit({ action: 'edit', ...head(), dimensions: settings.params });
      if (m.cad && !next.saved) {
        const f = next.history.at(-1).results.find((v) => !v.passed);
        throw Error(
          'Check failed · ' +
            f.metric +
            ' · ' +
            (f.reason || 'measured ' + f.actual + ', expected ' + f.target) +
            ' · ' +
            data.report.version +
            ' kept',
        );
      }
      await api.show(next);
      await api.open('studio');
    },
  };
  replace();
  document.body.append(shell);
  document.getElementById('root').hidden = true;
  try {
    active = play ? replay(doc, record, host) : studio(doc, data, host);
  } catch (e) {
    replace();
    throw e;
  }
}
