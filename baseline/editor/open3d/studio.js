import {spatialReadout} from "./spatial.js";
import {diagram} from './network.js';
import {coupledPose,coupledPanel,fitReadout} from './coupled.js';
import {drivePanel,indicate,transmissionPose} from '../drives.js';
import {printPanel} from '../dfam.js';
/* Open3DBuilds, Apache-2.0. Modified for Xel. See NOTICE. */
import { studyPanel } from '../structure.js';
import * as Engine from './engine.js';
export function studio(document, data, host) {
  const L = (_, en) => en;
  const many = (n, _, en) => n + ' ' + en + (n === 1 ? '' : 's');
  const $ = (id) => document.getElementById(id);
  const T = Engine,
    V = (x = 0, y = 0, z = 0) => new T.Vector3(x, y, z),
    M = () => new T.Matrix4();
  const { report: r, meshes, fields, machines = {}, printerGroups = [] } = data;
  for (const m of [machines.common, r.machine])
    if (m?.id === 'common' || (m === machines.common && m))
      m.name = L('全部内置机型的共用范围', 'Any listed printer');
  const live = true,
    stage = $('stage'),
    canvas = $('world'),
    panel = $('panel');
  const esc = (v) =>
    String(v ?? '').replace(
      /[&<>"']/g,
      (k) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[k],
    );
  const num = (x, n = 2) => Number(x.toFixed(n)).toString(),
    size = (v) => v.map((x) => num(x)).join(' × '),
    fmt = (b) => (b > 1048576 ? (b / 1048576).toFixed(1) + ' MB' : Math.max(1, Math.round(b / 1024)) + ' KB');
  const raw = (b) => Uint8Array.from(atob(b), (ch) => ch.charCodeAt(0)),
    floats = (b) => new Float32Array(raw(b).buffer),
    ints = (b) => new Uint32Array(raw(b).buffer);
  const proc = {
    print: L('打印', 'Print'),
    cut: L('切割', 'Cut'),
    buy: L('采购', 'Buy'),
    reference: L('参照', 'Reference'),
  };
  const icons = {
    design: 'M3 7 12 2 21 7 12 12Z M3 7V17L12 22 21 17V7 M12 12V22',
    try: 'M8 3H16 M10 3V9L3.8 19A1.5 1.5 0 0 0 5 21H19A1.5 1.5 0 0 0 20.2 19L14 9V3 M8 14H16',
    make: 'M3 10H21V21H3Z M8 10V4H16V10 M3 15H21 M10 14V17H14V14',
    down: 'M12 3V15 M7 10L12 15 17 10 M4 15V20H20V15',
    chevron: 'M6 9 12 15 18 9',
    x: 'M6 6L18 18M18 6 6 18',
    pointer: 'M5 3 20 12 13 13 10 20Z M13 13 19 20',
    measure: 'M2 16 16 2 22 8 8 22Z M6 12 9 15 M10 8 13 11 M14 4 17 7',
    pin: 'M20 10C20 15 12 22 12 22S4 15 4 10A8 8 0 1 1 20 10 M15 10a3 3 0 1 1-6 0a3 3 0 1 1 6 0',
    sketch: 'M3 20 4.5 14.5 16 3 21 8 9.5 19.5Z M13 6 18 11 M3 20 2.5 21 M13 21H22',
    explode: 'M3 6 12 2 21 6 12 10Z M3 12 12 16 21 12 M3 18 12 22 21 18',
    section:
      'M12 2 21 7V17L12 22 3 17V7Z M12 2V22 M3 7 12 12 21 7 M4 11 7 9 M4 15 10 11 M6 18 12 14 M9 20 12 18',
    dims: 'M3 6H21 M3 3V9 M21 3V9 M3 13H21V21H3Z M6 4 4 6 6 8 M18 4 20 6 18 8',
    edges: 'M3 7 12 2 21 7V17L12 22 3 17Z M3 7 12 12 21 7 M12 12V22 M3 17 12 12 M21 17 12 12 M12 2V12',
    plus: 'M12 5V19 M5 12H19',
    minus: 'M5 12H19',
    home: 'M4 9V4H9 M15 4H20V9 M4 15V20H9 M15 20H20V15 M9 9H15V15H9Z',
    download: 'M12 3V16M6 10L12 16L18 10M4 16V21H20V16',
    photo: 'M3 7H7L9 4H15L17 7H21V20H3Z M16 13A4 4 0 1 1 8 13A4 4 0 1 1 16 13',
    eye: 'M2 12Q12 -3 22 12Q12 27 2 12Z M15 12a3 3 0 1 1-6 0a3 3 0 1 1 6 0',
    off: 'M3 3 21 21M10 5Q17 5 22 12L19 16 M5 8 2 12Q8 21 16 18 M10 10A3 3 0 0 0 14 14',
    play: 'M7 4 20 12 7 20Z',
    pause: 'M7 5V19M17 5V19',
    reset: 'M4 10A8 8 0 1 1 5 17 M4 4V10H10',
    check: 'M4 12 9 17 20 6',
    clock: 'M21 12a9 9 0 1 1-18 0a9 9 0 1 1 18 0 M12 6V12L16 15',
    help: 'M21 12a9 9 0 1 1-18 0a9 9 0 1 1 18 0 M9 9a3 3 0 1 1 5 2l-2 2v1M12 17h.01',
  };
  const ico = (key, n = 17) =>
    `<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="${key === 'play' ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="${key === 'pause' ? 3.5 : 1.75}" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[key]}"/></svg>`;
  const btn = (act, icon, label = '', cls = 'flat', tip = label) =>
    `<button data-act="${esc(act)}" aria-label="${esc(tip)}" title="${esc(tip)}" class="${cls}${label ? '' : ' icon'}">${icon ? ico(icon) : ''}${esc(label)}</button>`;
  const sub = (title, content, right = '') =>
    `<div class="block"><div class="between"><h2>${esc(title)}</h2>${right}</div>${content}</div>`;
  const pair = (k, v) => `<div class="readout"><span>${esc(k)}</span><b>${esc(v)}</b></div>`;
  const swatch = (p) => `<i class="swatch" style="--c:${colorOf(p)}"></i>`;
  const warn = (t) => `<div class="warning">${esc(t)}</div>`;
  const fileButton = (name) =>
    r.files[name] || name === 'report.json'
      ? `<button class="download" data-act="file:${esc(name)}"><span>${esc(name.split('/').pop())}</span><small>${r.files[name] ? fmt(r.files[name].bytes) : ''}</small>${ico('down', 15)}</button>`
      : '';
  const items = (a) => (a.length ? `<ul>${a.map((v) => `<li>${esc(v)}</li>`).join('')}</ul>` : '');
  const range = (id, value, max = 100, step = 1, min = 0, label = L('位置', 'Position')) =>
    `<input type="range" id="${id}" min="${min}" max="${max}" value="${value}" step="${step}" aria-label="${esc(label)}">`;
  const parts = r.parts,
    find = (id) => parts.find((p) => p.id === id),
    physical = parts.filter((p) => p.process !== 'reference'),
    hasDrive = Boolean(r.driver.span);
  const state={fast:false,release:false,cut:false,brake:false};
  const trialPaths = [{ driver: r.driver, interference: r.interference }, ...(r.scenes || [])];
  let pathIndex = 0,
    spin = null,
    impulseGain = 1;
  const drive = () => trialPaths[pathIndex].driver;
  const moving = (p) => (pathIndex ? trialPaths[pathIndex].motions[p.id] || {} : p.motion);
  let settings = structuredClone(r.settings);
  settings.sketches ??= [];
  const printParts = parts.filter((p) => p.process === 'print');
  const colorOf = (p) => settings.colors?.[p.id] || p.color;
  const checked = (p) => !settings.printIds || settings.printIds.includes(p.id);
  let plan = null,
    planChanged = false,
    openParts = false;
  let tab = 'design',
    mode = 'pointer',
    hidden = new Set(),
    selected = '',
    group = [],
    comments = structuredClone(r.pins),
    points = [],
    dims = false,
    edges = false;
  let exploded = 0,
    section = false,
    sectionAxis = 1,
    sectionPos = 50,
    flip = true,
    travel = r.driver.initial ?? 0,
    playing = false,
    direction = 1,
    bed = 0;
  let jointIndex = 0, soloJoint = false;
  const coupled = r.mechanism?.evaluation;
  const values = coupled?.controls.map(()=>0);
  let poseMatrices;
  let trial = coupled ? 'coupled' : r.studies.length ? 'stress' : r.mechanism ? 'drive' : 'rigid',
    plot = 'stress',
    study = 0,
    scale = 1,
    forceFactor = 1;
  let frameTravel = false,
    hold,
    busy = false,
    zipData,
    sketch,
    motion,
    fieldObject,
    fieldGeom,
    fieldExtras = [],
    fieldLabels = [],
    markerCache = [],
    dirty = true;
  let last = performance.now(),
    frame = 0;
  const initialSize = V(...r.size),
    baseCenter = V(...r.bounds[0]).lerp(V(...r.bounds[1]), 0.5),
    span = initialSize.length();
  const toast = (message, duration = 3300) => {
    clearTimeout(hold);
    $('toast').textContent = message;
    $('toast').className = 'show';
    hold = setTimeout(() => ($('toast').className = ''), duration);
  };
  function dialog(title, body) {
    $('dcontent').innerHTML =
      `<div class="between"><h2>${esc(title)}</h2>${btn('close', 'x', '', 'flat', L('关闭', 'Close'))}</div>` +
      body;
    if (!$('dialog').open) $('dialog').showModal();
  }
  const changed = () =>
    Object.keys(r.params).some((k) => settings.params[k] !== r.params[k].value) ||
    JSON.stringify(settings.sketches) !== JSON.stringify(r.settings.sketches);
  async function perform(fn) {
    if (busy) return;
    busy = true;
    document.body.inert = true;
    try {
      await fn();
    } catch (e) {
      toast(e.message, 9000);
    } finally {
      busy = false;
      document.body.inert = false;
    }
  }
  async function savePins(pins) {
    await perform(async () => {
      await host.notes(pins);
      comments = pins;
      $('version').innerHTML = ico('clock', 15) + esc(r.version);
      $('dialog').close();
      renderPanel();
      dirty = true;
      toast('Saved with ' + r.version + '. Ask ChatGPT to review the pinned notes.');
    });
  }
  function leave(target) {
    if (busy) return;
    if (changed() || sketch?.points.length) {
      dialog(
        'Unapplied changes',
        '<p>Rebuild first to keep edits, or discard the draft.</p>' +
          btn('discard:' + target, 'reset', 'Discard draft'),
      );
      return;
    }
    if (target === 'timeline') toast('Preparing the local replay…', 90000);
    perform(() => host.leave(target));
  }
  $('download').onclick = () => leave('export');
  $('download').textContent = 'Export';
  $('version').innerHTML = ico('clock', 15) + esc(r.version) + ico('chevron', 13);
  stage.setAttribute('aria-label', L('三维工作区', '3D workspace'));
  canvas.setAttribute('aria-label', L('交互式三维模型', 'Interactive 3D model'));
  $('axis').title = L('点击坐标轴查看正交视图', 'Click an axis for a straight view');
  $('language').textContent = 'Replay';
  $('language').onclick = () => leave('timeline');
  $('back').hidden = false;
  $('back').onclick = (e) => {
    e.preventDefault();
    leave('design');
  };
  $('back').textContent = 'Home';
  $('version').title = 'Compare and restore in Xel';
  $('version').onclick = () => leave('history');
  $('meta').innerHTML =
    `<h1>${esc(r.title)}</h1><div class="spec">${size(r.size)} mm<i></i><span>${many(physical.length, '个零件', 'part')}</span></div>`;
  $('hint').textContent = L(
    '拖动旋转　滚轮缩放　右键平移',
    'Drag to rotate　Scroll to zoom　Right-drag to pan',
  );
  const plain = T.drawsWithoutCard();
  canvas.tabIndex = 0;
  function makeRenderer() {
    try {
      return new T.WebGLRenderer({ canvas, antialias: !plain, alpha: true, preserveDrawingBuffer: true });
    } catch (err) {
      $('failure').hidden = false;
      $('failure').textContent = L(
        '当前浏览器无法启动 WebGL 2。请在支持硬件加速的浏览器中打开。右上角仍可下载完整制作包。',
        'This browser cannot start WebGL 2. Open the page in a browser with hardware acceleration. The package can still be downloaded at the top right.',
      );
      throw err;
    }
  }
  const renderer = makeRenderer(),
    scene = new T.Scene(),
    camera = new T.OrthographicCamera(-1, 1, 1, -1, 0.01, span * 60);
  renderer.outputColorSpace = T.SRGBColorSpace;
  renderer.shadowMap.enabled = !plain;
  renderer.shadowMap.type = T.VSMShadowMap;
  renderer.localClippingEnabled = true;
  camera.up.set(0, 0, 1);
  const controls = new T.OrbitControls(camera, canvas);
  controls.enableDamping = false;
  controls.zoomToCursor = true;
  controls.screenSpacePanning = true;
  controls.addEventListener('change', () => (dirty = true));
  const env = new T.PMREMGenerator(renderer),
    room = new T.RoomEnvironment();
  scene.environment = env.fromScene(room, 0.04).texture;
  scene.environmentIntensity = 0.21;
  room.dispose();
  env.dispose();
  const sky = new T.HemisphereLight(0xf7fcff, 0xffefd8, 0.73);
  const sun = new T.DirectionalLight(0xfff6ec, 1.85);
  const fill = new T.DirectionalLight(0xe5f5ff, 0.36);
  fill.position.set(2, 1.5, 2);
  sun.castShadow = true;
  sun.shadow.mapSize.set(1024, 1024);
  sun.shadow.radius = 5;
  sun.shadow.blurSamples = 12;
  sun.shadow.normalBias = span * 0.001;
  sun.shadow.bias = -0.00022;
  scene.add(sky, sun, sun.target, fill);
  const floor = new T.Mesh(
    new T.PlaneGeometry(span * 30, span * 30),
    new T.ShadowMaterial({ color: 0x1b3837, opacity: exploded ? 0.055 : 0.14 }),
  );
  floor.receiveShadow = true;
  scene.add(floor);
  const plate = new T.Group();
  scene.add(plate);
  const lineMaterial = (color, opacity = 1) =>
    new T.LineBasicMaterial({ color, transparent: opacity < 1, opacity });
  function segments(values, material) {
    return new T.LineSegments(
      new T.BufferGeometry().setAttribute('position', new T.Float32BufferAttribute(values, 3)),
      material,
    );
  }
  const nodes = new Map(),
    clipPlane = new T.Plane(),
    clipMat = lineMaterial(0xd75c29);
  const contours = new T.Group();
  scene.add(contours);
  for (const p of parts) {
    const src = meshes[p.id];
    const geo = new T.BufferGeometry();
    geo.setAttribute('position', new T.BufferAttribute(src.vertices, 3));
    geo.setIndex(new T.BufferAttribute(src.faces, 1));
    geo.computeBoundingBox();
    const smooth = T.toCreasedNormals(geo, Math.PI * 0.24);
    const mat = new T.MeshStandardMaterial({
      color: p.color,
      roughness: p.roughness,
      metalness: p.metallic,
      side: T.DoubleSide,
    });
    if (r.mechanism?.spec.style === 'speedster') {
      // Colour moulded features using their original assembly coordinates.
      const pos = smooth.getAttribute('position'),
        shade = new Float32Array(pos.count * 3);
      for (let i = 0; i < pos.count; i += 3) {
        const avg = (fn) => (pos[fn](i) + pos[fn](i + 1) + pos[fn](i + 2)) / 3;
        const x = avg('getX'),
          y = Math.abs(avg('getY')),
          z = avg('getZ');
        const radius = Math.hypot(Math.abs(x) - 27, z - 15);
        const lamp = x > 44.001 && z > 9.6 && Math.hypot(y - 6.6, z - 12.6) < 2.78;
        const windshield = x > 13 && x < 25 && y < 10.1 && Math.abs(z - (20 + (25 - x) * 0.8226)) < 0.04;
        const paint =
          p.label === 'Chassis'
            ? lamp
              ? '#fff5bf'
              : Math.abs(x) > 42.1 && z < 8.5
                ? '#ffc449'
                : x > 42.5 && x < 43.95 && y < 4.5 && z > 8.3 && z < 11.4
                  ? '#5c3223'
                  : windshield
                    ? '#214554'
                    : '#ff6238'
            : y <= 12.81
              ? '#223342'
              : radius < 4.25
                ? '#ffc43c'
                : radius < 10.85
                  ? '#ffeed0'
                  : '#223342';
        const c = new T.Color(paint);
        for (let j = 0; j < 3; j++) c.toArray(shade, (i + j) * 3);
      }
      smooth.setAttribute('color', new T.BufferAttribute(shade, 3));
      mat.vertexColors = true;
    }
    if (p.process === 'reference') {
      mat.transparent = true;
      mat.opacity = 0.3;
      mat.depthWrite = false;
      // Where it touches another part, its own face goes behind. Otherwise both flicker.
      mat.polygonOffset = true;
      mat.polygonOffsetFactor = mat.polygonOffsetUnits = 3;
    }
    const mesh = new T.Mesh(smooth, mat);
    mesh.matrixAutoUpdate = false;
    mesh.name = p.id;
    mesh.castShadow = mesh.receiveShadow = p.process !== 'reference';
    const lines = new T.LineSegments(new T.EdgesGeometry(geo, 25), lineMaterial(0x163c37, 0.3));
    mesh.add(lines);
    scene.add(mesh);
    nodes.set(p.id, { p, mesh, lines, geo, mat });
  }
  function transform(p, t = travel, x = exploded) {
    if (tab==='try' && trial==='coupled') {
      poseMatrices ??= coupledPose(coupled,values,M,V);
      return poseMatrices.get(p.label)?.clone() || M();
    }
    const m = moving(p);
    if (soloJoint && trial==='connections') {
      const row = r.mechanism.connections[jointIndex];
      if (p.label!==row.parts[1] && p.label!==row.hub) t=0;
    }
    if (bed && plan.rows.get(p.id)?.plate === bed) return plan.rows.get(p.id).matrix.clone();
    const a = M();
    if(r.mechanism?.train) transmissionPose(r.mechanism,state,p.label,t,a);
    else if (m.axis) {
      const pivot = V(...m.pivot);
      let angle, trans;
      if (m.frames) {
        const f = m.frames;
        let j = 1;
        while (j < f.length - 1 && f[j][0] < t) j++;
        const lo = f[j - 1],
          hi = f[j],
          s = (t - lo[0]) / (hi[0] - lo[0]);
        angle = lo[1] + s * (hi[1] - lo[1]);
        trans = V(...lo.slice(2))
          .lerp(V(...hi.slice(2)), s)
          .add(pivot);
      } else {
        angle = m.degrees * t;
        trans = pivot.clone().addScaledVector(V(...m.slide), t);
      }
      a.makeTranslation(...trans.toArray())
        .multiply(M().makeRotationAxis(V(...m.axis), (angle * Math.PI) / 180))
        .multiply(M().makeTranslation(...pivot.negate().toArray()));
    }
    const delta = V(...p.explode).multiplyScalar(x);
    return M()
      .makeTranslation(...delta.toArray())
      .multiply(a);
  }
  function disposeObject(obj) {
    obj.traverse((v) => {
      if (v.geometry) v.geometry.dispose();
      if (v.material && v.material !== clipMat) v.material.dispose();
    });
    obj.removeFromParent();
  }
  function updateSection() {
    while (contours.children.length) disposeObject(contours.children[0]);
    const a = sectionAxis,
      normal = V().setComponent(a, flip ? 1 : -1),
      value = r.bounds[0][a] + (r.size[a] * sectionPos) / 100;
    clipPlane.set(normal, flip ? -value : value);
    for (const { mesh, lines, mat, geo } of nodes.values()) {
      mat.clippingPlanes = lines.material.clippingPlanes = section ? [clipPlane] : [];
      mat.clipShadows = true;
      if (!section || !mesh.visible) continue;
      const plane = clipPlane.clone().applyMatrix4(mesh.matrix.clone().invert()),
        v = geo.attributes.position,
        ix = geo.index.array;
      const coords = [],
        tri = [V(), V(), V()],
        dist = [0, 0, 0],
        point = V();
      for (let i = 0; i < ix.length; i += 3) {
        for (let j = 0; j < 3; j++) {
          tri[j].fromBufferAttribute(v, ix[i + j]);
          dist[j] = plane.distanceToPoint(tri[j]);
        }
        if (dist[0] < 0 === dist[1] < 0 && dist[1] < 0 === dist[2] < 0) continue;
        for (let j = 0; j < 3; j++) {
          const k = (j + 1) % 3;
          if (dist[j] < 0 !== dist[k] < 0) {
            point
              .copy(tri[j])
              .lerp(tri[k], dist[j] / (dist[j] - dist[k]))
              .applyMatrix4(mesh.matrix);
            coords.push(point.x, point.y, point.z);
          }
        }
      }
      contours.add(segments(coords, clipMat));
    }
    dirty = true;
  }
  function updateScene(sectionChanged = true) {
    plate.visible = !!bed;
    for (const { mesh, lines, mat, p } of nodes.values()) {
      mesh.visible = (!state.brake || ['Frame','Pawl',r.mechanism?.train?.terminal].includes(p.label)) && !(state.cut && ["Crank","Thrust","Bezel","Keeper1","Keeper2"].includes(p.label)) && !fieldObject && (bed ? plan.rows.get(p.id)?.plate === bed : !hidden.has(p.id));
      const usePaint = !!mesh.geometry.getAttribute('color') && !settings.colors?.[p.id] && !bed;
      if (mat.vertexColors !== usePaint) {
        mat.vertexColors = usePaint;
        mat.needsUpdate = true;
      }
      mat.color.set(usePaint ? '#ffffff' : (bed && plan.rows.get(p.id)?.color) || colorOf(p));
      const active = selected === p.id || group.includes(p.id);
      mat.emissive.setHex(active ? 0x753211 : 0);
      mat.emissiveIntensity = active ? 0.56 : 0;
      lines.visible = edges || active;
      lines.material.color.setHex(active ? 0x953917 : 0x183d39);
      lines.material.opacity = active ? 0.8 : 0.28;
      mesh.matrix.copy(transform(p));
      if (p.label==='Pawl' && r.mechanism?.ratchet) {
        // Keep the ends against the stops when moving the follower by hand.
        const dx = mesh.matrix.elements[12];
        for (const shape of [mesh.geometry,lines.geometry]){
          const attr=shape.getAttribute('position');
          const start=shape.userData.rest ??= attr.array.slice();
          for(let k=0;k<attr.count;k++){
            const t=Math.max(0,Math.min(1,(Math.abs(attr.getY(k))-4)/r.mechanism.ratchet.springLength));
            attr.setX(k,start[k*3]-dx*(1.5*t*t-.5*t**3));
          }
          attr.needsUpdate=true;
        }
      }
      mesh.matrixWorldNeedsUpdate = true;
    }
    if (sectionChanged) updateSection();
    dirty = true;
  }
  function boundsOfScene() {
    let b = new T.Box3();
    for (const { mesh, p, geo } of nodes.values()) {
      if (!mesh.visible) continue;
      b.union(geo.boundingBox.clone().applyMatrix4(mesh.matrix));
      if (hasDrive && frameTravel && !exploded && !bed && moving(p).axis) {
        for (let j = 0; j <= 12; j++) b.union(geo.boundingBox.clone().applyMatrix4(transform(p, j / 12, 0)));
      }
    }
    if (fieldObject) b.setFromObject(fieldObject).expandByScalar(span * 0.08);
    if (bed) b.expandByPoint(V()).expandByPoint(V(plan.bed[0], plan.bed[1], 0));
    return b.isEmpty() ? new T.Box3(V(...r.bounds[0]), V(...r.bounds[1])) : b;
  }
  function lightAt(center, rad, bottom) {
    sun.position.copy(center).add(V(-1.2, -1.65, 3.3).multiplyScalar(rad));
    sun.target.position.copy(center);
    Object.assign(sun.shadow.camera, {
      left: -rad,
      right: rad,
      bottom: -rad,
      top: rad,
      near: rad * 0.4,
      far: rad * 7,
    });
    sun.shadow.camera.updateProjectionMatrix();
    floor.position.set(center.x, center.y, bottom - span * 0.0015);
    floor.visible = !bed && !fieldObject;
    floor.material.opacity = exploded ? 0.045 : 0.16;
  }
  function fit(dir, resetZoom = true) {
    let w = stage.clientWidth,
      h = stage.clientHeight;
    if (!w || !h) return;
    const b = boundsOfScene(),
      c = b.getCenter(V()),
      rad = Math.max(1, b.getSize(V()).length());
    const eye = dir ? V(...dir).normalize() : camera.position.clone().sub(controls.target).normalize();
    if (eye.lengthSq() === 0) eye.copy(V(...r.view));
    if(dir || !r.roll) camera.up.copy(Math.abs(eye.z) > 0.999 ? V(0, eye.z > 0 ? 1 : -1, 0) : V(0, 0, 1));
    if(dir===r.view && r.roll) camera.up.applyAxisAngle(eye,-r.roll*Math.PI/180);
    camera.position.copy(c).addScaledVector(eye, rad * 4);
    controls.target.copy(c);
    camera.lookAt(c);
    camera.near = 0.001;
    camera.far = Math.max(rad * 40, span * 15);
    camera.updateMatrixWorld(true);
    const viewBox = new T.Box3();
    const local = M(),
      pt = V();
    function project(geo, mat, quick = false) {
      local.multiplyMatrices(camera.matrixWorldInverse, mat);
      const pos = geo.attributes.position;
      for (let i = 0; i < pos.count; i += quick ? Math.max(1, Math.floor(pos.count / 1600)) : 1)
        viewBox.expandByPoint(pt.fromBufferAttribute(pos, i).applyMatrix4(local));
    }
    if (fieldObject || bed || motion) viewBox.copy(b).applyMatrix4(camera.matrixWorldInverse);
    else
      for (const { mesh, p, geo } of nodes.values()) {
        if (!mesh.visible) continue;
        project(geo, mesh.matrix);
        if (hasDrive && frameTravel && !exploded && moving(p).axis)
          for (let j = 0; j <= 12; j++) project(geo, transform(p, j / 12, 0), true);
      }
    if (viewBox.isEmpty()) viewBox.copy(b).applyMatrix4(camera.matrixWorldInverse);
    const mob = matchMedia('(max-width:800px)').matches;
    const tall = h >= 520,
      availW = Math.max(w * 0.6, w - (mob ? 66 : Math.max(140, w * 0.2))),
      availH = Math.max(h * 0.4, h - (tall ? 245 : mob ? 185 : 170));
    const extent = viewBox.getSize(V()),
      mid = viewBox.getCenter(V());
    const ratio = Math.max(extent.x / availW, extent.y / availH, 0.0001);
    const centerX = mob ? 12 : 17,
      centerY = mob ? 10 : 11;
    camera.left = mid.x - ratio * (w / 2 + centerX);
    camera.right = camera.left + w * ratio;
    camera.top = mid.y + ratio * (h / 2 - centerY);
    camera.bottom = camera.top - h * ratio;
    if (resetZoom) camera.zoom = 1;
    camera.updateProjectionMatrix();
    controls.update();
    lightAt(c, rad * 0.83, motion ? r.bounds[0][2] : b.min.z);
    dirty = true;
  }
  function resize() {
    renderer.setPixelRatio(Math.min(devicePixelRatio, 2.5));
    renderer.setSize(stage.clientWidth, stage.clientHeight, false);
    fit(null, false);
  }

  const axis = $('axis'),
    brush = axis.getContext('2d');
  let directions = [];
  function drawAxis() {
    brush.clearRect(0, 0, 184, 184);
    const inv = camera.quaternion.clone().invert();
    directions = [];
    for (const [index, color] of ['#c56145', '#3f8865', '#517eab'].entries()) {
      for (const sign of [-1, 1]) {
        const dir = V().setComponent(index, sign);
        const { x, y, z } = dir.clone().applyQuaternion(inv);
        directions.push({ x: 92 + x * 62, y: 92 - y * 62, z, dir, color, label: 'XYZ'[index], sign });
      }
    }
    directions.sort((a, b) => a.z - b.z);
    for (const a of directions) {
      brush.strokeStyle = a.color;
      brush.lineWidth = 3;
      brush.globalAlpha = a.sign === 1 ? 0.86 : 0.35;
      brush.beginPath();
      brush.moveTo(92, 92);
      brush.lineTo(a.x, a.y);
      brush.stroke();
      brush.fillStyle = a.color;
      brush.beginPath();
      brush.arc(a.x, a.y, a.sign > 0 ? 16 : 7, 0, Math.PI * 2);
      brush.fill();
      if (a.sign > 0) {
        brush.font = '600 18px Arial';
        brush.textAlign = 'center';
        brush.textBaseline = 'middle';
        brush.fillStyle = '#fff';
        brush.fillText(a.label, a.x, a.y + 1);
      }
    }
  }
  axis.onclick = (e) => {
    const rect = axis.getBoundingClientRect();
    const q = [...directions]
      .reverse()
      .find(
        (a) =>
          Math.hypot(
            a.x - ((e.clientX - rect.left) * 184) / rect.width,
            a.y - ((e.clientY - rect.top) * 184) / rect.height,
          ) < 21,
      );
    fit(q ? q.dir.toArray() : r.view);
  };
  function screen(v) {
    const p = v.clone().project(camera);
    return [((1 + p.x) * stage.clientWidth) / 2, ((1 - p.y) * stage.clientHeight) / 2];
  }
  function worldPoint(pin) {
    return V(...pin.point).applyMatrix4(nodes.get(pin.part).mesh.matrix);
  }
  const overlay = $('overlay');
  let overlayKey = '';
  function overlayLabels() {
    let labels = [],
      lines = [],
      rings = [];
    function add(q, label, cls = '') {
      labels.push([screen(q), label, cls]);
    }
    function line(a, b, label, cls = '') {
      lines.push([screen(a), screen(b)]);
      add(a.clone().lerp(b, 0.5), label, cls);
    }
    if (dims && !motion && !fieldObject) {
      const b = new T.Box3();
      for (const n of nodes.values())
        if (n.mesh.visible && (!selected || n.p.id === selected))
          b.union(n.geo.boundingBox.clone().applyMatrix4(n.mesh.matrix));
      if (!b.isEmpty()) {
        const { min: lo, max: hi } = b,
          d = b.getSize(V()),
          o = d.length() * 0.065;
        const a = V(lo.x, lo.y - o, lo.z),
          c = V(hi.x, lo.y - o, lo.z);
        line(a, c, num(d.x) + ' mm', 'dim');
        line(V(hi.x + o, lo.y, lo.z), V(hi.x + o, hi.y, lo.z), num(d.y) + ' mm', 'dim');
        line(V(lo.x - o, lo.y, lo.z), V(lo.x - o, lo.y, hi.z), num(d.z) + ' mm', 'dim');
      }
    }
    if (mode === 'measure') {
      for (const [i, p] of points.entries()) add(worldPoint(p), 'AB'[i], 'pin');
      if (points.length === 2) {
        const [a, b] = points.map(worldPoint);
        line(a, b, num(a.distanceTo(b), 3) + ' mm');
      }
    }
    if (mode === 'pin')
      comments.forEach((q, i) => {
        if (!nodes.get(q.part)?.mesh.visible) return;
        const center = worldPoint(q);
        add(center, i + 1, 'pin');
        if (q.radiusMm > 0)
          rings.push([
            ...screen(center),
            (q.radiusMm * camera.zoom * stage.clientWidth) / (camera.right - camera.left),
          ]);
      });
    if (fieldObject) for (const [pos, label] of fieldLabels) add(pos, label);
    const key = labels.length + '_' + lines.length + '_' + rings.length + '_' + mode;
    if (key !== overlayKey) {
      overlayKey = key;
      overlay.innerHTML =
        `<svg width="100%" height="100%" style="position:absolute;inset:0">${lines.map(() => '<path stroke="#32716b" stroke-width="1.15" fill="none"/>').join('')}${rings.map(() => '<circle stroke="#DB5D28" stroke-width="1.8" stroke-dasharray="5 2" fill="#EE732E" fill-opacity=".13"/>').join('')}</svg>` +
        labels.map(() => '<span></span>').join('');
      markerCache = [...overlay.querySelectorAll('span')];
    }
    lines.forEach(([[ax, ay], [bx, by]], i) => {
      const length = Math.hypot(ax - bx, ay - by) || 1,
        dx = (5 * (by - ay)) / length,
        dy = (5 * (ax - bx)) / length;
      overlay.firstChild.children[i].setAttribute(
        'd',
        `M${ax} ${ay}L${bx} ${by}M${ax - dx} ${ay - dy}l${2 * dx} ${2 * dy}M${bx - dx} ${by - dy}l${2 * dx} ${2 * dy}`,
      );
    });
    rings.forEach(([x, y, r], i) => {
      const c = overlay.firstChild.children[lines.length + i];
      c.setAttribute('cx', x);
      c.setAttribute('cy', y);
      c.setAttribute('r', r);
    });
    labels.forEach(([[x, y], label, cls], i) => {
      const el = markerCache[i];
      el.style.left = x + 'px';
      el.style.top = y + 'px';
      el.textContent = label;
      el.className = 'marker ' + cls;
    });
  }
  const ray = new T.Raycaster();
  let press;
  if (r.mechanism?.iris) {
    let drag;
    const ring=[...nodes.values()].find(n=>n.p.label==='Control');
    const locate=e=>{
      const b=canvas.getBoundingClientRect();
      ray.setFromCamera(new T.Vector2((e.clientX-b.left)/b.width*2-1,1-(e.clientY-b.top)/b.height*2),camera);
    };
    canvas.addEventListener('pointerdown',e=>{
      if(e.button!==0||tab!=='try'||trial!=='drive'||section||exploded||!ring.mesh.visible)return;
      locate(e);
      const hit=ray.intersectObjects([...nodes.values()].map(n=>n.mesh).filter(m=>m.visible),false)[0];
      if(hit?.object!==ring.mesh)return;
      drag={id:e.pointerId,angle:Math.atan2(hit.point.y,hit.point.x),t:travel,plane:new T.Plane(V(0,0,1),-hit.point.z)};
      e.stopImmediatePropagation();press=null;canvas.setPointerCapture(e.pointerId);
      playing=false;renderContext();
    },true);
    canvas.addEventListener('pointermove',e=>{
      if(drag?.id!==e.pointerId)return;
      e.stopImmediatePropagation();locate(e);
      const p=ray.ray.intersectPlane(drag.plane,V());
      if(!p)return;
      const d=Math.atan2(p.y,p.x)-drag.angle;
      travel=Math.min(1,Math.max(0,drag.t+Math.atan2(Math.sin(d),Math.cos(d))*180/Math.PI/drive().span));
      updateScene(false);track();
    },true);
    for(const ev of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(ev,e=>{
      if(e.pointerId===drag?.id){e.stopImmediatePropagation();drag=null;}
    },true);
  }
  canvas.addEventListener('pointerdown', (e) => {
    press = [e.clientX, e.clientY, e.button];
  });
  canvas.addEventListener('pointerup', (e) => {
    if (
      !press ||
      press[2] !== 0 ||
      Math.hypot(e.clientX - press[0], e.clientY - press[1]) > 4 ||
      fieldObject ||
      motion ||
      bed
    )
      return;
    const box = canvas.getBoundingClientRect();
    ray.setFromCamera(
      new T.Vector2(
        ((e.clientX - box.left) / box.width) * 2 - 1,
        1 - ((e.clientY - box.top) / box.height) * 2,
      ),
      camera,
    );
    const hit = ray
      .intersectObjects(
        [...nodes.values()].map((x) => x.mesh).filter((m) => m.visible),
        false,
      )
      .find((h) => !section || clipPlane.distanceToPoint(h.point) >= 0);
    if (!hit) {
      if (mode === 'pointer') select('');
      return;
    }
    const part = hit.object.name;
    const point = hit.point
      .clone()
      .applyMatrix4(hit.object.matrix.clone().invert())
      .toArray()
      .map((x) => +x.toFixed(5));
    if (mode === 'measure') {
      if (points.length >= 2) points = [];
      points.push({ part, point });
      renderPanel();
      dirty = true;
    } else if (mode === 'pin') {
      dialog(
        L('标注修改位置', 'Mark a change'),
        `<p>${esc(find(part).label)} · ${size(point)} mm</p>${L('<textarea id="memo" maxlength="800" placeholder="希望这里怎么改？">', '<textarea id="memo" maxlength="800" placeholder="What should change here?">')}</textarea>${inputField('pinRadius', L('圈选半径', 'Radius'), 0, 'mm', 0, Math.ceil(span), 0.5)}<div class="note">${L('填 0 只标记一个点。半径指定以该点为球心的关注区域。', '0 marks a single point. A radius marks the area around it.')}</div><div class="actions">${btn('addNote', 'pin', L('保存标注', 'Save note'), 'solid')}</div>`,
      );
      $('memo').focus();
      $('dialog').querySelector('[data-act="addNote"]').onclick = () => {
        if (!$('memo').value.trim()) return $('memo').focus();
        const radiusMm = $('pinRadius').valueAsNumber;
        if (!$('pinRadius').reportValidity()) return;
        const normal = hit.face.normal.toArray().map((x) => +x.toFixed(6));
        const comment = { part, point, normal, radiusMm, text: $('memo').value.trim() };
        savePins([...comments, comment]);
      };
    } else select(part);
  });
  function select(id) {
    selected = selected === id ? '' : id;
    group = [];
    updateScene(false);
    renderPanel();
    const info = $('selection');
    if (info && tab === 'design') info.scrollIntoView({ block: 'nearest', behavior: 'smooth' });
  }
  function stopTrial() {
    playing = false;
    motion = null;
    spin = null;
    if (fieldObject) {
      disposeObject(fieldObject);
      fieldObject = null;
      fieldExtras.forEach(disposeObject);
      fieldExtras = [];
      fieldLabels = [];
      fieldGeom = null;
    }
  }
  function stressView() {
    stopTrial();
    const data = fields[study],
      def = r.studies[study];
    const src = floats(data.vertices),
      faces = ints(data.faces),
      disp = floats(plot === 'mode' ? data.mode : data.disp),
      values = floats(plot === 'mode' ? data.amplitude : data[plot]);
    const upper = plot === 'mode' ? 1 : plot === 'travel' ? def.displacement : def.peak;
    const positions = new Float32Array(faces.length * 3),
      colors = new Float32Array(faces.length * 3);
    const heat = ['#214e9b', '#2287c3', '#1ead9e', '#f7ca55', '#e34c31'].map((c) => new T.Color(c));
    const color = new T.Color();
    for (let i = 0; i < values.length; i++) {
      const u = Math.min(3.99999, (4 * values[i]) / Math.max(upper, 1e-12)),
        k = Math.floor(u);
      color.copy(heat[k]).lerp(heat[k + 1], u - k);
      for (let j = 0; j < 3; j++) color.toArray(colors, (i * 3 + j) * 3);
    }
    const g = new T.BufferGeometry();
    g.setAttribute('position', new T.BufferAttribute(positions, 3));
    g.setAttribute('color', new T.BufferAttribute(colors, 3));
    fieldGeom = { g, src, faces, disp, positions };
    fieldObject = new T.Mesh(g, new T.MeshBasicMaterial({ side: T.DoubleSide, vertexColors: true }));
    scene.add(fieldObject);
    const origin = V(...data.loadCenter),
      dir = V(...def.force).normalize(),
      length = span * 0.16;
    const start = origin.clone().addScaledVector(dir, -length);
    const arrow = new T.ArrowHelper(dir, start, length, 0xe26135, length * 0.32, length * 0.16);
    scene.add(arrow);
    fieldExtras = [arrow];
    fieldLabels = [
      [start, L('载荷', 'Load')],
      ...(def.supportCenters || [data.fixedCenter]).map((point) => [V(...point), L('固支', 'Fixed')]),
    ];
    updateField();
  }
  function updateField() {
    const { g, src, faces, disp, positions } = fieldGeom;
    for (let i = 0; i < faces.length; i++)
      for (let j = 0; j < 3; j++) {
        const index = faces[i] * 3 + j;
        positions[i * 3 + j] = src[index] + disp[index] * scale * forceFactor;
      }
    g.attributes.position.needsUpdate = true;
    g.computeBoundingBox();
    g.computeBoundingSphere();
    const c = r.studies[study];
    fieldLabels[0][1] = num(Math.hypot(...c.force) * forceFactor, 2) + ' N';
    dirty = true;
  }
  function rigidBody(push = 0, drop = 0) {
    stopTrial();
    const world = new T.World({ gravity: new T.Vec3(0, 0, -9.81), allowSleep: true });
    world.defaultContactMaterial.friction = 0.42;
    world.defaultContactMaterial.restitution = 0.1;
    world.solver.iterations = 20;
    const mass = physical.reduce((sum, p) => sum + p.solidGrams, 0) / 1000;
    const cg = physical.reduce(
      (s, p) => s.addScaledVector(V(...p.center), p.solidGrams / (mass * 1000)),
      V(),
    );
    const body = new T.Body({
      mass,
      position: new T.Vec3(0, 0, (cg.z - r.bounds[0][2] + drop) / 1000),
      linearDamping: 0.1,
      angularDamping: 0.2,
      allowSleep: true,
    });
    for (const p of physical) {
      const offset = V(...p.bounds[0])
        .lerp(V(...p.bounds[1]), 0.5)
        .sub(cg)
        .multiplyScalar(0.001);
      body.addShape(new T.Box(new T.Vec3(...p.size.map((x) => x * 0.0005))), new T.Vec3(...offset.toArray()));
    }
    const floorBody = new T.Body({ mass: 0, shape: new T.Ground() });
    world.addBody(floorBody);
    world.addBody(body);
    if (push)
      body.applyImpulse(new T.Vec3(push * mass, 0, 0), new T.Vec3(0, 0, (r.bounds[1][2] - cg.z) * 0.001));
    // Retain transients even when several physics steps fall within one display frame.
    const peaks = { travel: 0, speed: body.velocity.length() };
    world.addEventListener('postStep', () => {
      peaks.travel = Math.max(peaks.travel, Math.hypot(body.position.x, body.position.y) * 1000);
      peaks.speed = Math.max(peaks.speed, body.velocity.length());
    });
    motion = { world, body, cg, elapsed: 0, mass, peaks };
    updateRigid(0);
  }
  function updateRigid(dt) {
    const { world, body, cg } = motion;
    if (dt) world.step(1 / 240, Math.min(0.05, dt), 16);
    motion.elapsed += dt;
    const q = body.quaternion,
      p = body.position;
    const mat = M()
      .makeTranslation(cg.x + p.x * 1000, cg.y + p.y * 1000, r.bounds[0][2] + p.z * 1000)
      .multiply(M().makeRotationFromQuaternion(new T.Quaternion(q.x, q.y, q.z, q.w)))
      .multiply(M().makeTranslation(-cg.x, -cg.y, -cg.z));
    for (const { mesh } of nodes.values()) {
      mesh.matrix.copy(mat);
      mesh.matrixWorldNeedsUpdate = true;
    }
    if ($('simValue')) $('simValue').textContent = `${num(p.x * 1000, 1)} mm`;
    if ($('maxTravel')) $('maxTravel').textContent = num(motion.peaks.travel, 3) + ' mm';
    if ($('maxSpeed')) $('maxSpeed').textContent = num(motion.peaks.speed, 3) + ' m/s';
    if ($('simSpeed')) $('simSpeed').textContent = `${num(body.velocity.length(), 3)} m/s`;
    dirty = true;
  }
  function track() {
    if(r.mechanism?.fabrication)indicate(r.mechanism,state,travel,$);
    if ($('travel')) $('travel').value = travel * drive().span;
    if ($('driveDetail') && r.mechanism?.poses) {
      const gap = travel * drive().span;
      $('driveDetail').textContent =
        'Faces at ±' +
        num(gap / 2, 2) +
        ' mm · ' +
        num((24 - gap) / (2 * r.mechanism.spec.lead), 2) +
        ' turns from saved position';
    }
    if ($('angle')) $('angle').textContent = num(travel * drive().span, 1) + ' ' + drive().unit;
  }
  function animate(time) {
    const dt = Math.min(0.05, (time - last) / 1000);
    last = time;
    if (playing && hasDrive) {
      const a = drive();
      if (spin) {
        spin.time += dt;
        const m = a.spin,
          x = spin.time / m.tau;
        const omega = spin.start * Math.exp(-x);
        travel = spin.initial + (spin.start * m.tau * (1 - Math.exp(-x)) * 180) / (Math.PI * a.span);
        if ($('rpm')) $('rpm').textContent = num((omega * 30) / Math.PI, 1) + ' rpm';
        if (x > 6) {
          spin = null;
          playing = false;
          renderContext();
          renderPanel();
        }
      } else travel += (direction * dt) / a.seconds;
      if (a.loop) travel = ((travel % 1) + 1) % 1;
      else if (travel >= 1 || travel <= 0) {
        travel = Math.max(0, Math.min(1, travel));
        direction *= -1;
      }
      updateScene(false);
      track();
    }
    if (motion && motion.elapsed < 4) updateRigid(dt);
    if (dirty) {
      renderer.render(scene, camera);
      drawAxis();
      overlayLabels();
      dirty = false;
    }
    frame = requestAnimationFrame(animate);
  }

  function inputField(id, label, value, unit, low = -1e5, high = 1e5, step = 0.1) {
    return `<div class="picker"><label for="${id}">${esc(label)}</label><div class="field"><input id="${id}" type="number" required step="any" min="${low}" max="${high}" value="${value}" data-step="${step}"><span>${esc(unit)}</span></div></div>`;
  }
  function selectField(id, label, values, value) {
    return `<div class="picker"><label for="${id}">${esc(label)}</label><div class="field"><select id="${id}">${values.map(([k, name]) => `<option value="${esc(k)}" ${value == k ? 'selected' : ''}>${esc(name)}</option>`).join('')}</select></div></div>`;
  }
  function parameterPanel() {
    const form = Object.entries(r.params)
      .map(([key, p]) =>
        inputField('param-' + key, p.label, settings.params[key], p.unit, p.min, p.max, p.step),
      )
      .join('');
    const after = settings.sketches.length
      ? `<h3>${L('草图特征', 'Sketch features')}</h3>${settings.sketches.map((s, i) => `<div class="between"><span class="meta">${esc(find(s.part)?.label)} · ${s.op === 'add' ? L('加料', 'Add material') : L('切除', 'Cut away')} · ${esc(s.plane)}</span>${btn('removeSketch:' + i, 'x', '', 'flat', L('移除草图', 'Remove sketch'))}</div>`).join('')}`
      : '';
    return sub(
      L('设计参数', 'Parameters'),
      `<div style="height:9px"></div>${form || L('<p>本工程未开放数值参数，可使用草图修改实体。</p>', '<p>Use a sketch to change this solid.</p>')}${after}
    <div class="actions">${btn('apply', live ? 'check' : 'down', live ? L('应用并重建', 'Apply and rebuild') : L('导出修改单', 'Export change request'), live ? 'solid' : '')}${btn('revert', 'reset', '', '', L('重置未提交的修改', 'Reset unsent changes'))}${btn('help', 'help', '', 'flat', L('如何重建模型', 'How to rebuild the model'))}</div>
    <div class="note" id="pending">${live ? L('重建成功后保留旧版本。', 'A successful rebuild keeps the old version.') : L('修改单交给智能体重建。离线预览保留原尺寸。', 'Give the change request to your agent. The offline view keeps the original size.')}</div>`,
      `<span class="tag ${live ? 'live' : ''}"><i class="dot"></i>${live ? L('本地编辑', 'Local editing') : L('离线预览', 'Offline view')}</span>`,
    );
  }
  function partsPanel() {
    const p = find(selected);
    const info = p
      ? `<div id="selection" class="detail"><div class="between"><h3 class="row">${swatch(p)}${esc(p.label)}</h3>${btn('deselect', 'x', '', 'flat', L('取消选择', 'Clear selection'))}</div>
    ${pair(L('外包尺寸 · mm', 'Overall size · mm'), size(p.size))}${pair(L('材料 / 工艺', 'Material / process'), [p.material, proc[p.process]].filter(Boolean).join(' · '))}
    <div class="picker"><label for="partColor">${'Preview color'}</label><input type="color" id="partColor" data-id="${p.id}" value="${colorOf(p)}"></div>${pair('Volume estimate', p.volume == null ? 'Unknown' : num(p.volume / 1000) + ' cm³')}${p.solidGrams == null ? '' : pair(L('实心估重', 'Weight if solid'), num(p.solidGrams) + ' g')}
    ${p.note ? `<div class="note">${esc(p.note)}</div>` : ''}
    <div class="toolrow">${btn('isolate', 'eye', L('单独查看', 'Show only this'), 'small')}${p.cad ? btn('editSel', 'sketch', L('加减材料', 'Add or cut material'), 'small') : ''}</div>
    ${['step', 'stl', 'svg', 'dxf', 'pdf'].map((t) => fileButton('parts/' + p.id + '.' + t)).join('')}</div>`
      : '';
    return sub(
      L('零件', 'Parts'),
      info +
        `<div class="list">${parts
          .map(
            (
              q,
            ) => `<div class="partrow ${hidden.has(q.id) ? 'off' : ''} ${q.id === selected ? 'active' : ''}">
    <button class="flat" data-act="select:${q.id}">${swatch(q)}<span class="plabel">${esc(q.label)}</span><small class="muted">${esc(q.material)}</small></button>
    ${btn('eye:' + q.id, hidden.has(q.id) ? 'off' : 'eye', '', 'flat eye', hidden.has(q.id) ? L('显示 ', 'Show ') + q.label : L('隐藏 ', 'Hide ') + q.label)}</div>`,
          )
          .join('')}</div>`,
      hidden.size
        ? btn('all', '', L('全部显示', 'Show all'), 'flat small good')
        : `<span class="count">${parts.length === physical.length ? parts.length : `${many(physical.length, '件', 'part')} + ${parts.length - physical.length}${L(' 参照', ' reference')}`}</span>`,
    );
  }
  function connectorPanel() {
    const a = r.mechanism, rows = a.connections, j = rows[jointIndex], p = a.connectorProfile;
    const custom = !!a.spec.connections.sites;
    const measurement = (label, key, unit) => j[key] == null ? '' : pair(label, j[key] + ' ' + unit);
    const candidates = j.attempts?.filter(t => t.rejected.length) || [];
    const detail = j.style === 'snap' ?
      measurement('Arm length','armLength','mm') + measurement('Tip deflection','deflection','mm') +
      measurement('Root strain','strainPct','%') + measurement('Squeeze force','squeezeN','N') : '';
    return sub('Connections',
      selectField('jointIndex','Joint',rows.map((row,i)=>[i,row.parts.join(' / ')]),jointIndex) +
      '<div class="jointBadge">' + esc(j.retention) + '</div><p>' + esc(j.reason) + '</p>' +
      (j.bearing ? pair('Seat', j.bearing==='direct'?'Direct bore':'Keyed sleeve') : '') +
      measurement('Diameter','diameter','mm') + measurement('Fit allowance','clearance','mm') +
      measurement('Travel','travel','°') + measurement('Checked poses','poses','') +
      measurement('Stops checked','stopTests','') + measurement('Stop play','stopPlayDeg','°') +
      (j.printUp ? pair('Pin print axis',j.printUp+' up') : '') +
      (rows.length > 1 && j.travel ? '<div class="actions">'+btn('soloJoint','',soloJoint?'Move all':'Move selected only','small')+'</div>' : '') +
      (j.sample ? '<p>Fit coupon included in the manufacturing ZIP.</p>' : '')) +
      sub('Load estimates',
        pair('Material',p.material+' · '+p.nozzle+' mm nozzle') +
        (j.loads ? pair('Pull / shear / torque',j.loads[0]+' N / '+j.loads[1]+' N / '+j.loads[2]+' N mm') : '') +
        detail+measurement('Pull limit','pullLimitN','N')+measurement('Shear','shearMPa','MPa')+
        measurement('Torsion','torsionMPa','MPa')+measurement('Bearing','bearingMPa','MPa')+
        '<p>Static estimates. Print and test fit, flex and retention before use.</p>' +
        (candidates.length ? items(candidates.map(t=>t.style+' Ø'+t.diameter+' · '+t.rejected.join(', '))) : '')) +
      (custom && r.editable ? sub('Change this joint',
        selectField('jointStyle','Retention',[['auto','Automatic'],['snap','Split snap'],['solid','Solid + key']],
          a.spec.connections.sites[jointIndex].preference || (p.preference==='ask'?'auto':p.preference)) +
        (j.travel ? selectField('jointBearing','Bearing',[['auto','Automatic'],['direct','Direct bore'],['sleeve','Keyed sleeve']],
          a.spec.connections.sites[jointIndex].bearing || 'auto') : '') +
        selectField('jointCoupon','Fit coupon',[[0,'Skip'],[1,'Include']],+!!p.coupon) +
        '<p>Recheck all joints and save a new revision. The coupon setting applies to the whole assembly.</p>' +
        '<div class="actions">'+btn('jointRebuild','','Rebuild and check','solid')+'</div>') : '');
  }

  function assemblyPanel() {
    const a = r.mechanism;
    const corrections = (a.corrections || []).map((c) => c.reason + ' · ' + c.before + ' → ' + c.after);
    return (
      (a.poses ? sub('Synchronized travel', '<p id="driveDetail"></p>') : '') +
      sub(
        a.printInPlace ? 'Print in place' : 'Assembly order',
        '<ol>' + a.sequence.map((s) => '<li>' + esc(s) + '</li>').join('') + '</ol>',
      ) +
      sub(
        'Joints',
        items(
          a.joints.map(
            (j) => j.parts.join(' / ') + ' · ' + j.kind + (j.lead ? ' ' + num(j.lead, 2) + ' mm' : ''),
          ),
        ),
      ) +
      (corrections.length ? sub('Automatic corrections', items(corrections)) : '')
    );
  }
  function checkPanel() {
    return sub(
      'Geometry checks',
      '<p>' + esc(r.summary) + '</p>' + r.checks.map((q) => pair(q.label, q.value + ' ' + q.unit)).join(''),
    );
  }
  function rigidPanel() {
    return `<p>${L('将装配体视为一个刚体，从小高度释放，或对顶端施加沿 X 轴的水平冲量。', 'Treats the assembly as one rigid body. Drop it from a small height, or push its top along the X axis.')}</p>
    <div class="toolrow">${btn('push', '', L('轻推', 'Push'), 'solid')}${btn('drop', '', L('释放', 'Drop'), '')}${btn('rest', 'reset', L('复位', 'Reset'), '')}</div>
    ${pair(L('假设实心质量', 'Mass if solid'), num(physical.reduce((sum, p) => sum + p.solidGrams, 0)) + ' g')}
    ${pair(L('重力加速度', 'Gravity'), '9.81 m/s²')}${pair(L('摩擦 / 回弹系数', 'Friction / restitution'), '0.42 / 0.1')}
    ${pair(L('释放高度', 'Drop height'), num(dropHeight()) + ' mm')}${pair(L('初始水平速度', 'Initial speed'), num(pushSpeed(), 3) + ' m/s')}
    <div class="readout">${L('水平位移 ', 'Displacement ')}<b id="simValue">0 mm</b></div><div class="readout">${L('质心速度 ', 'Speed ')}<b id="simSpeed">0 m/s</b></div>
    <div class="readout">Peak horizontal travel<b id="maxTravel">0 mm</b></div>
    <div class="readout">Peak speed<b id="maxSpeed">0 m/s</b></div>
    ${warn(L('使用各零件包围盒近似接触，锁定所有活动件。只能看整体趋势，不能预测跌落破坏或真实稳定性。', 'Contacts use a box around each part and moving parts are locked. Shows the overall tendency only, not damage from a fall or real stability.'))}`;
  }
  const dropHeight = () => Math.min(25, span * 0.12),
    pushSpeed = () => Math.min(0.35, Math.sqrt(span * 0.0008));
  const exterior = r.mechanism?.outside;
  const visual = exterior?.direction;
  const evaluation=visual?.evaluation, brief=evaluation?.brief;
  function intentCard(){
    if(!brief)return '';
    return `<section class="xelReview" id="designBrief"><div class="reviewBadge">${esc(brief.mode)} · ${esc(brief.freedom || 'medium')} freedom</div>
      <h3>Design brief</h3><p>${esc(brief.request)}</p>
      ${['keep','explore','assumptions','avoid'].filter(k=>brief[k]?.length).map(k=>`<p><b>${k[0].toUpperCase()+k.slice(1)}</b><br>${esc(brief[k].join(' · '))}</p>`).join('')}
      <p>Assembled #${visual.fitted.index} · ${esc(visual.fitted.construction)}</p>
      ${evaluation.controls.map(c=>`<p><b>${esc(c.control)}</b> · ${Number(c.actual.toFixed(3))} ${esc(c.unit)}${c.pinned?' · Locked':c.met===null?'':' · '+(c.met?'Met':'Revise')+' (goal '+c.target+')'}</p>`).join('')}
      <div class="artTools">${btn('editIntent','','Edit brief')}${btn('taste','','Preferences')}</div>
      <p>${visual.selection.shortlist.length} candidate(s) tested · ${evaluation.targetsMet?'Control targets met':'Control targets missed'}. Visual review ${visual.critique?'recorded':'pending'}.</p></section>`;
  }
  const still = r.mechanism?.render;
  const art = r.mechanism?.artwork;
  const chosen = art?.concepts[art.chosen-1];
  function artCard(c, active, full=false) {
    if (!c.image) return warn(c.name+' · '+c.reason);
    const caption = c.referenceOverlap == null ? 'Outline fill '+Math.round(c.fill*100)+'%' : 'Reference overlap '+Math.round(c.referenceOverlap*100)+'%';
    return `<article class="artCard ${active?'artActive':''}">
      <button class="artImage" data-act="compareArt" aria-label="Compare concepts"><img alt="${esc(c.name)} · three CAD views" src="${host.previews.get(c.image)}"></button>
      <div class="artLabel"><strong>${esc(c.name)}</strong><small>${esc(caption)} · W/H ${c.aspect}</small>
      ${c.flag?warn(c.flag):''}
      ${full?'':active?'<b>✓ Current design</b>':btn('chooseArt:'+c.index,'','Use this design','flat')}</div></article>`;
  }
  const review = art?.studio;
  function artPanel() {
    const fit=art.fidelity, plan=r.mechanism.breakaway;
    if(fit) return sub("Reference review",`<div id="concepts" class="xelReview">
      <div class="reviewBadge">Geometry checked · ${esc(fit.state)}</div>
      ${fit.score!=null?`<p>Visual review · ${fit.score} / 100</p>`:''}
      <p>${esc(art.brief)}</p>
      ${artCard(chosen,true)}
      <div class="artTools">${btn('compareArt','','Compare outlines')}${plan?btn('finEdit','','Breakaway fins'):''}</div>
      <p>${Math.round(chosen.aspectError*100)}% aspect difference · ${plan?plan.count+' print-only fins':'Clean plates'}</p>
      ${(plan?.warnings||[]).map(t=>warn(t)).join('')}
      ${fit.features.map((f,i)=>`<p><b>${esc(f)}</b><br>${fit.feedback?esc((fit.feedback[i].match?'Matches · ':'Revise · ')+fit.feedback[i].why):'Pending visual review'}</p>`).join('')}
      <p>${fit.state==='Rebuild'?'Change the construction in chat. This revision missed the reference.':fit.visual?'Visual review recorded. Confirm physical fit before use.':'Review the comparison in chat before accepting.'}</p>
    </div>`);
    if(review) {
      const pairs = review.pairs || [];
      const last = review.history.at(-1);
      const opts = ['restrained','balanced','expressive'].map(s=>`<option value="${s}" ${review.preference===s?'selected':''}>${s}</option>`).join('');
      return sub('Design review',`<div id="concepts" class="xelReview">
        <div class="reviewBadge">${esc(review.state)} · ${review.round < 2 ? review.round+" of 2 required" : review.round+" refinements"}</div>
        <p>${esc(art.brief)}</p>
        ${last?`<strong>${esc(chosen.name)}</strong>
          <p>${esc(last.critique)}</p>
          <div class="artTools">${btn('historyArt','','Revisions')}${btn('compareArt','','Finalists')}</div>`:
          `<p>Preview only. Compare the three finalists in chat before refining.</p>
          <label>Direction<select id="artMood">${opts}</select></label>
          <div class="artTools">${btn('resampleArt','','Rebuild shortlist')}${btn('compareArt','','Finalists')}</div>`}
        ${btn('studiesArt','',review.studies.length+' construction studies')}
        ${last?`<details open><summary>Reasons for this revision</summary>${['silhouette','proportion','detail'].map(k=>`<p><b>${k}</b> ${esc(last[k])}</p>`).join('')}</details>
          <details><summary>Pair comparisons</summary>${pairs.map(p=>`<p><b>${esc(art.concepts[p.winner-1].name)}</b> ${esc(p.why)}</p>`).join('')}${esc(review.override||'')}</details>`:''}
        </div>`,esc(r.version));
    }
    return sub('Design concepts', `<div id="concepts">
      <p>${esc(art.brief)}</p>
      ${art.concepts.map(c=>artCard(c,c===chosen)).join('')}
      <div class="artTools">${btn('compareArt','','Compare')}${btn('editArt','','Refine')}</div>
      ${art.critique?'<p>'+esc(art.critique)+'</p>':''}
      <small>${art.automatic?'Closest to the shape targets':'Selected manually'} · All views from CAD</small>
      </div>`, esc(r.version));
  }
  function editArt() {
    const d=JSON.parse(r.mechanism.spec.art), c=d.concepts[art.chosen-1];
    const fields=Object.entries({...d.parameters,...c.parameters}).map(([k,v])=>
      `<label>${esc(k)}<input data-param="${esc(k)}" type="number" step="any" value="${v}"></label>`).join('');
    dialog('Refine '+chosen.name,`<div class="artEdit">${fields}
      <label>Part<select id="artPart">${Object.keys(chosen.colors).map(k=>'<option>'+esc(k)+'</option>').join('')}</select></label>
      <label>Colour<input type="color" id="artColor"></label>
      <label>Material label<input maxlength="28" id="artStock"></label>
      <label>Design note<input maxlength="420" id="artNote" value="${esc(art.critique)}"></label>
      <p>Optional front silhouette on a plain background. A new picture replaces the reference in this revision.</p>
      <input type="file" id="artFile" accept="image/png,image/jpeg">
      ${btn('saveArt','','Recheck and save revision','primary')}</div>`);
    const update=()=>{const k=$('artPart').value;$('artColor').value=chosen.colors[k];$('artStock').value=chosen.materials[k]};
    $('artPart').onchange=update;
    update();
  }
  function revise(i, edits, file) {
    if(changed()) return toast('Finish pending edits first');
    $('dialog').close();
    perform(async()=>{
      toast('Building shapes and rechecking the assembly…',600000);
      await host.choose(i,edits,file);
    });
  }
  function renderPanel() {
    const prev = panel.parentElement.scrollTop;
    let body = '';
    if (tab === 'design') {
      if (mode === 'measure') {
        body = sub(
          L('两点测量', 'Measure between two points'),
          L(
            '<p>依次点击模型的两个表面位置，读取当前姿态下的直线距离。第三次点击重新开始。</p>',
            '<p>Click two points on the surface to read the straight distance in the current pose. A third click starts over.</p>',
          ) +
            points
              .map((p, i) => pair('AB'[i] + ' · ' + find(p.part).label, size(worldPoint(p).toArray())))
              .join('') +
            (points.length === 2
              ? `<div class="detail"><div class="big mono">${num(worldPoint(points[0]).distanceTo(worldPoint(points[1])), 3)} mm</div>${pair('ΔX / Y / Z', size(worldPoint(points[1]).sub(worldPoint(points[0])).toArray()))}</div>`
              : '') +
            L(
              '<p>点位来自三角网格。精密配合请核对 CAD 尺寸。</p>',
              '<p>Points come from the triangle mesh. Use CAD dimensions for precise fits.</p>',
            ),
          btn('clear', 'reset', L('清空', 'Clear'), 'small'),
        );
      } else if (mode === 'pin') {
        body = sub(
          L('定位修改', 'Point at a change'),
          L(
            '<p>点击模型表面并写下修改意见，可用半径圈选区域。修改单包含零件 ID、原始装配坐标、法向与版本。</p>',
            '<p>Click the surface and write what should change. A radius marks an area. The change request contains part ID, assembly coordinates, normal and version.</p>',
          ) +
            comments
              .map(
                (q, i) =>
                  `<div class="detail"><div class="between"><b>${i + 1} · ${esc(find(q.part).label)}</b>${btn('rmNote:' + i, 'x', '', 'flat', L('删除标注', 'Delete note'))}</div><p>${esc(q.text)}</p>${q.radiusMm ? pair(L('关注半径', 'Radius'), q.radiusMm + ' mm') : ''}</div>`,
              )
              .join('') +
            `<div class="actions">${btn('changes', 'down', L('导出标注与修改单', 'Export notes and change request'), 'solid')}</div>`,
        );
      } else if (mode === 'sketch') body = sketchPanel();
      else
        body = sub(
          L('设计说明', 'About this design'),
          `<p>${esc(r.summary)}</p>` +
            (r.notes.length
              ? `<details><summary class="muted">${L('查看设计条件', 'Show design conditions')}${ico('chevron', 14)}</summary>${items(r.notes)}</details>`
              : ''),
        );
      body +=
        (Object.keys(r.params).length || parts.some((p) => p.cad) ? parameterPanel() : '') + partsPanel();
      if (art) body=artPanel()+body;
      if (still && host.previews.get(still.image)) body=sub('Studio render',
        `<button class="artImage" data-act="studioImage" aria-label="Enlarge studio render"><img alt="Checked assembly" src="${host.previews.get(still.image)}"></button>
        <p class="muted">Blender Cycles · ${still.parts} parts · Click to enlarge</p>`)+body;
    }
    if (tab==='design' && exterior && host.previews.get(exterior.image)) {
      const match = Object.entries(exterior.views).map(([v,n])=>esc(v)+' '+(n*100).toFixed(1)+'%').join(' · ');
      body=sub('Exterior fit',`<div class="xelReview">
        <div class="reviewBadge">Locked exterior · Fit checked</div>
        <p>${esc(exterior.intent)}</p>
        <button class="artImage" data-act="outsideImage" aria-label="Compare locked exterior"><img alt="Exterior study, fitted parts and aligned silhouettes" src="${host.previews.get(exterior.image)}"></button>
        <p>${match}</p>
        <details><summary>Layout and clearances</summary>
          <p>${esc(exterior.decision)}</p>
          <p>Minimum margin by axis (mm) · ${exterior.margins.map(x=>x.toFixed(2)).join(' / ')}</p>
          <p>${exterior.spaces} reserved spaces · ${exterior.rejected.length} rejected layouts</p>
          ${exterior.rejected.map(t=>warn(t.reason)).join('')}
        </details></div>`)+body;
    }
    if (tab==='design' && visual && host.previews.get(visual.visual)) {
      const selection=visual.selection, rating=visual.critique;
      body=sub('Visual review',`<div class="xelReview">
        <div class="reviewBadge">${esc(visual.state)} · ${rating ? rating.score+' / 100' : 'Awaiting critique'}</div>
        <p>${esc(exterior.intent)}</p>
        <button class="artImage" data-act="matchViews" aria-label="Inspect reference differences"><img alt="Reference, CAD and regional differences" src="${host.previews.get(visual.visual)}"></button>
        ${visual.views.map((v,i)=>`<p><b>View ${i+1}</b> · ${(v.overlap*100).toFixed(1)}% of ${(v.minimum*100).toFixed(0)}% target · ${v.passed?'Met':'Revise'}</p>`).join('')}
        <div class="artTools">${visual.overlay?btn('fitOverlay','','Overlay'):''}${btn('matchViews','','Compare views')}${btn('viewConcepts','','Alternatives')}</div>
        ${visual.reconstruction?`<div class="artTools">${btn('rebuildLog','','Construction history')}<span>${esc(visual.fitted.method || 'Original')} · #${visual.fitted.index}</span></div>`:''}
        <details><summary>Feature checks · ${visual.cues.length}</summary>
        ${visual.cues.map((s,i)=>`<p><b>${esc(s)}</b><br>${rating?esc((rating.checks[i].match?'Met · ':'Revise · ')+rating.checks[i].why):'Pending'}</p>`).join('')}
        ${visual.views.flatMap((v,i)=>(v.landmarks||[]).map(r=>`<p>View ${i+1} · ${esc(r.name)} · ${r.actual.length!==r.expected.length?'Different edge count':(r.error*100).toFixed(1)+'% edge shift'} · ${r.passed?'Met':'Revise'}</p>`)).join('')}
        ${visual.views.flatMap((v,i)=>v.regions.map(r=>`<p>View ${i+1} · ${esc(r.name)} · ${Math.round(100*r.error)}% mismatch</p>`)).join('')}
        </details><p>Selected ${selection.index} of ${selection.cards.length} · ${selection.manual?'By request':brief?'By design brief':'By outline'}</p></div>`)+body;
    }
    if (tab==='design' && brief) body=intentCard()+body;
    if(tab==='design' && visual?.geometry){
      const g=visual.geometry,t=g.transaction;
      body=`<section class="xelReview" id="geometryCard"><div class="reviewBadge">Geometry · ${g.solids} solids</div>
      <h3>Shape review</h3><p>${esc(t.effect)}</p>
      <button data-act="inspectShape" style="border:1px solid #b9cdca;border-radius:8px;overflow:hidden;padding:0;width:100%;background:#f4f8f7;color:#124c49"><img style="display:block;width:100%" alt="STEP views and changed sections" src="${host.previews.get(g.image)}">Inspect sections</button>
      <p>${g.checks.length} checked probes · ${t.locks?.length||0} protected regions</p>
      <details><summary>Feature changes</summary>${g.features.map(f=>`<p><b>${esc(f.name)}</b> · ${esc(f.part)}<br>${f.edited?(f.deltaMM3>0?'+':'')+f.deltaMM3+' mm³':'No local edit'}</p>`).join('')}</details></section>`+body;
    }
    if (tab === 'try') {
      const choices = [
        ...(coupled ? [['coupled','Motion']] : []),
        ...(r.mechanism ? [['drive', 'Mechanism']] : []),
        ...(r.mechanism?.connections ? [['connections', 'Joints']] : []),
        ...(r.rigid ? [['rigid', 'Rigid body']] : []),
        ...(r.analysis ? [['stress', 'Structure']] : []),
        ...(r.printKind ? [['dfam', 'DfAM']] : []),
      ];
      body = choices.length
        ? '<div class="block"><div class="switch feaPlots">' +
          choices
            .map(([key, name]) => btn('trial:' + key, '', name, trial === key ? 'on' : 'flat'))
            .join('') +
          '</div></div>'
        : '';
      if (trial === 'coupled') body += coupledPanel(coupled,values,{sub,btn,range,pair,esc,items});
      else if (trial === 'connections') body += connectorPanel();
      else if (trial === 'stress' && r.analysis)
        body += studyPanel(r, plot, scale, { sub, btn, selectField, inputField, range, pair, items, esc });
      else if (trial==='dfam') body+=printPanel(r,{sub,btn,selectField,inputField,pair,items,esc});
      else if (r.mechanism?.fabrication) body += drivePanel(r.mechanism,state,{sub,btn,pair,items})+assemblyPanel();
      else if (r.mechanism) body += checkPanel() + assemblyPanel();
      else
        body +=
          sub(
            'Test bench',
            r.rigid
              ? '<p>Illustration using uniform density of 1.24 g/cm³ and rigid bounding boxes. No strength result.</p>' +
                  rigidPanel()
              : '<p>For structural analysis open a checked CAD solid or assembly.</p>',
          ) + checkPanel();
      if (r.notes.length) body += sub(L('设计条件', 'Design conditions'), items(r.notes));
    }

    panel.innerHTML = body;
    if (hasDrive) track();
    panel.parentElement.scrollTop = prev;
    if ($('sketchCanvas')) bindSketch();
    if ($('pending')) updatePending();
  }
  function renderTools() {
    $('tabs').innerHTML = [
      ['design', L('设计', 'Design')],
      ['try', L('试验', 'Test')],
      ['make', 'Prepare'],
    ]
      .map(([id, name]) => btn('tab:' + id, id, name, tab === id ? 'current' : ''))
      .join('');
    const tools = [
      ['pointer', L('选择零件', 'Select parts')],
      ['measure', L('两点测量', 'Measure between two points')],
      ['pin', L('定位修改', 'Point at a change')],
      ['sketch', L('在基准面画草图', 'Sketch on a base plane')],
      null,
      ['explode', L('爆炸视图', 'Exploded view')],
      ['section', L('剖切', 'Section')],
      ['dims', L('显示外包尺寸', 'Show overall dimensions')],
      ['edges', L('显示棱线', 'Show edges')],
    ];
    $('toolbar').innerHTML = tools
      .filter((v) => v?.[0] !== 'pin' || r.editable)
      .filter((v) => v?.[0] !== 'explode' || parts.some((p) => p.explode.some((x) => x !== 0)))
      .filter((v) => v?.[0] !== 'sketch' || parts.some((p) => p.cad))
      .map((v) =>
        !v
          ? '<hr>'
          : btn(
              'tool:' + v[0],
              v[0],
              '',
              'flat ' + (mode === v[0] || { explode: exploded, section, dims, edges }[v[0]] ? 'on' : ''),
              v[1],
            ),
      )
      .join('');
    $('toolbar').hidden = tab !== 'design';
    $('camera').innerHTML =
      btn('home', 'home', '', 'flat', L('回到初始视角', 'Back to the first view')) +
      btn('zoomIn', 'plus', '', 'flat', L('放大', 'Zoom in')) +
      btn('zoomOut', 'minus', '', 'flat', L('缩小', 'Zoom out')) +
      '<hr>' +
      btn('capture', 'photo', '', 'flat optional', L('保存当前三维视图', 'Save this view as a picture'));
    canvas.classList.toggle('pick', mode === 'pin' || mode === 'measure');
    $('status').textContent =
      tab === 'design'
        ? {
            pin: L('点击模型，标注希望修改的位置', 'Click the model to mark what should change'),
            measure: L('选取两个表面点 · 单位 mm', 'Pick two points on the surface · mm'),
            sketch: L('在侧栏绘制草图，重建后生效', 'Draw in the side panel. Takes effect after a rebuild'),
          }[mode] || ''
        : bed
          ? `${L('第 ', 'Plate ')}${bed}${L(' 盘 · 网格 10 mm', ' · 10 mm grid')}`
          : fieldObject
            ? L('单件静力 · 线弹性估算', 'Single part · linear elastic estimate')
            : '';
    renderContext();
  }
  function renderContext() {
    const ctx = $('context');
    if (exploded)
      ctx.innerHTML =
        L('爆炸距离', 'Explode distance') +
        range('explode', exploded * 100, 150, 1, 1, L('爆炸距离', 'Explode distance')) +
        `<output id="explodeValue">${num(exploded * 100)}%</output>` +
        btn('explodeClose', 'x', '', 'flat', L('收合', 'Collapse'));
    else if (section)
      ctx.innerHTML =
        `${L('<select id="cutAxis" aria-label="剖切法向">', '<select id="cutAxis" aria-label="Section normal">')}${[0, 1, 2].map((i) => `<option value="${i}" ${i === sectionAxis ? 'selected' : ''}>${'XYZ'[i]}${L(' 轴', ' axis')}</option>`).join('')}</select>` +
        range('slice', sectionPos, 99, 1, 1, L('截面位置', 'Section position')) +
        btn('flip', '', L('反向', 'Flip'), 'flat small') +
        btn('sliceClose', 'x', '', 'flat', L('退出剖切', 'Leave section'));
    else if (
      !bed &&
      hasDrive &&
      ((tab === 'try' && ['drive','connections'].includes(trial)) || (tab === 'design' && mode === 'pointer'))
    ) {
      ctx.innerHTML =
        btn(
          'toggle',
          playing ? 'pause' : 'play',
          '',
          'solid',
          playing ? L('暂停运动', 'Pause motion') : L('播放运动', 'Play motion'),
        ) +
        `<span>${esc(drive().label)}</span>` +
        range('travel', travel * drive().span, drive().span, r.mechanism?.iris?'any':0.5, 0, drive().label) +
        '<output id="angle"></output>' +
        btn('zero', 'reset', '', 'flat', L('行程归零', 'Restore saved position'));
      track();
    } else ctx.innerHTML = '';
  }

  function initSketch(part, plane = 'XY') {
    const p = find(part) || parts.find((p) => p.cad);
    if (!p || !p.cad) {
      sketch = null;
      return;
    }
    const [a, b, c, sign] = { XY: [0, 1, 2, 1], XZ: [0, 2, 1, -1], YZ: [1, 2, 0, 1] }[plane];
    let bottom = Math.min(...p.bounds.map((q) => q[c] * sign));
    sketch = {
      part: p.id,
      plane,
      kind: 'circle',
      op: 'cut',
      points: [],
      offset: +(bottom - 1).toFixed(4),
      depth: +(p.size[c] + 2).toFixed(4),
      a,
      b,
    };
  }
  function sketchPanel() {
    if (!sketch) initSketch(selected && find(selected).cad ? selected : undefined);
    if (!sketch)
      return sub(
        L('基准面草图', 'Sketch on a base plane'),
        L(
          '<p>网格零件不能使用实体草图。请导入 STEP。</p>',
          '<p>Mesh parts cannot take solid sketches. Import a STEP file instead.</p>',
        ),
      );
    const s = sketch;
    return sub(
      L('基准面草图', 'Sketch on a base plane'),
      L(
        '<p>按原始装配坐标绘制。背景线条是所选零件在基准面上的投影。</p>',
        '<p>Draw in the original assembly coordinates. The background shows the selected part projected onto the plane.</p>',
      ) +
        selectField(
          'skPart',
          L('目标零件', 'Part'),
          parts.filter((p) => p.cad).map((p) => [p.id, p.label]),
          s.part,
        ) +
        selectField(
          'skPlane',
          L('平面 / 正方向', 'Plane / positive direction'),
          [
            ['XY', 'XY / +Z'],
            ['XZ', 'XZ / −Y'],
            ['YZ', 'YZ / +X'],
          ],
          s.plane,
        ) +
        selectField(
          'skKind',
          L('轮廓', 'Profile'),
          [
            ['circle', L('圆', 'Circle')],
            ['rect', L('矩形', 'Rectangle')],
            ['polygon', L('多边形', 'Polygon')],
          ],
          s.kind,
        ) +
        L(
          '<canvas id="sketchCanvas" class="sketch" width="810" height="600" aria-label="草图画板"></canvas>',
          '<canvas id="sketchCanvas" class="sketch" width="810" height="600" aria-label="Sketch pad"></canvas>',
        ) +
        `<div class="between"><span class="note" id="skPt">${L('点击画板描点', 'Click the pad to place points')}</span>${btn('skUndo', 'reset', L('撤销点', 'Undo point'), 'flat small')}</div><div class="note">${s.kind === 'polygon' ? L('依次点击顶点，至少三点，自动闭合。', 'Click the corners one after another, at least three. The shape closes itself.') : s.kind === 'rect' ? L('依次点击两个对角。', 'Click two opposite corners.') : L('先点圆心，再点圆周。', 'Click the center, then a point on the circle.')}${L(' 位置吸附到 0.5 mm。', ' Points snap to 0.5 mm.')}</div>` +
        selectField(
          'skOp',
          L('操作', 'Operation'),
          [
            ['cut', L('切除', 'Cut away')],
            ['add', L('加料', 'Add material')],
          ],
          s.op,
        ) +
        inputField('skOffset', L('起始偏移', 'Start offset'), s.offset, 'mm') +
        inputField('skDepth', L('有向深度', 'Signed depth'), s.depth, 'mm') +
        `<div class="actions">${btn('addSketch', 'plus', L('加入修改单', 'Add to change request'), '')}</div><div class="note">${L('加料须与原件相连，切除须保留单个实体。加入后在设计参数中提交。', 'Added material must touch the part, and a cut must leave one solid. Submit it under Parameters afterwards.')}</div>`,
    );
  }
  function bindSketch() {
    const c = $('sketchCanvas'),
      ctx = c.getContext('2d'),
      s = sketch,
      p = find(s.part),
      a = s.a,
      b = s.b;
    const u = (p.bounds[0][a] + p.bounds[1][a]) / 2,
      v = (p.bounds[0][b] + p.bounds[1][b]) / 2,
      k = Math.min(710 / p.size[a], 500 / p.size[b]);
    const pos = ([x, y]) => [405 + (x - u) * k, 300 - (y - v) * k];
    const lines = nodes.get(p.id).lines.geometry.attributes.position.array;
    function draw() {
      ctx.clearRect(0, 0, 810, 600);
      ctx.lineWidth = 2;
      ctx.strokeStyle = '#ced8d4';
      ctx.beginPath();
      const tick = Math.pow(10, Math.round(Math.log10(65 / k))) * k;
      for (let x = (((405 - u * k) % tick) + tick) % tick; x < 810; x += tick) {
        ctx.moveTo(x, 0);
        ctx.lineTo(x, 600);
      }
      for (let y = (((300 + v * k) % tick) + tick) % tick; y < 600; y += tick) {
        ctx.moveTo(0, y);
        ctx.lineTo(810, y);
      }
      ctx.stroke();
      ctx.strokeStyle = '#527b74';
      ctx.lineWidth = 2.5;
      ctx.beginPath();
      for (let i = 0; i < lines.length; i += 6) {
        ctx.moveTo(...pos([lines[i + a], lines[i + b]]));
        ctx.lineTo(...pos([lines[i + 3 + a], lines[i + 3 + b]]));
      }
      ctx.stroke();
      ctx.strokeStyle = '#d75322';
      ctx.fillStyle = '#ee673448';
      ctx.lineWidth = 4;
      const pts = s.points.map(pos);
      ctx.beginPath();
      if (pts.length >= 2) {
        const [[x, y], [j, l]] = pts;
        if (s.kind === 'circle') ctx.arc(x, y, Math.hypot(j - x, l - y), 0, Math.PI * 2);
        else if (s.kind === 'rect') ctx.rect(x, y, j - x, l - y);
        else {
          ctx.moveTo(x, y);
          for (const q of pts.slice(1)) ctx.lineTo(...q);
          ctx.closePath();
        }
        ctx.fill();
        ctx.stroke();
      }
      ctx.fillStyle = '#d75322';
      for (const [x, y] of pts) {
        ctx.beginPath();
        ctx.arc(x, y, 7, 0, Math.PI * 2);
        ctx.fill();
      }
      $('skPt').textContent = s.points.length
        ? s.points.map((q) => q.join(', ')).join('  |  ') + ' mm'
        : L('点击画板描点', 'Click the pad to place points');
      if (s.kind === 'circle' && s.points.length === 2)
        $('skPt').textContent =
          L('直径 ', 'Diameter ') +
          num(Math.hypot(...s.points[0].map((v, i) => v - s.points[1][i])) * 2) +
          ' mm';
    }
    c.onclick = (e) => {
      if (s.points.length >= 2 && s.kind !== 'polygon') s.points = [];
      const round = (x) => Math.round(x * 2) / 2;
      if (s.points.length < 128)
        s.points.push([
          round(((e.offsetX / c.clientWidth) * 810 - 405) / k + u),
          round((300 - (e.offsetY / c.clientHeight) * 600) / k + v),
        ]);
      draw();
    };
    draw();
  }
  function updatePending() {
    const changed =
      planChanged ||
      Object.entries(r.params).some(([k, v]) => settings.params[k] !== v.value) ||
      settings.bed.some((n, i) => n !== r.bed[i]) ||
      JSON.stringify(settings.sketches) !== JSON.stringify(r.settings.sketches || []);
    if ($('pending'))
      $('pending').textContent = changed
        ? L(
            '有未应用的修改。当前画面和制作包仍为 ',
            'Some changes are not applied. The view and the package still show ',
          ) +
          r.version +
          L('。', '.')
        : live
          ? L('重建成功后保留旧版本。', 'A successful rebuild keeps the old version.')
          : L(
              '修改单交给智能体重建。离线预览保留原尺寸。',
              'Give the change request to your agent. The offline view keeps the original size.',
            );
  }
  function valid() {
    for (const [key, p] of Object.entries(r.params)) {
      const n = settings.params[key];
      if (!Number.isFinite(n) || n < p.min || n > p.max || (p.integer && !Number.isInteger(n))) {
        toast(
          `${p.label}${L(' 需要在 ', ' must be between ')}${p.min}${L(' 到 ', ' and ')}${p.max}${L(' 之间', ' ')}${p.integer ? L('，且为整数', ', as a whole number') : ''}`,
        );
        return false;
      }
    }
    if (settings.bed.some((x) => !Number.isFinite(x) || x < 1 || x > 5000)) {
      toast(L('请检查成型空间', 'Check the print volume'));
      return false;
    }
    return true;
  }
  const request = () => {
    const { pinned, ...changes } = settings; // the engine works out what differs from the design

    return {
      base: r.revision,
      sourceHash: r.sourceHash,
      version: r.version,
      changes,
      comments,
    };
  };
  function rebuild() {
    if (!valid()) return;
    if (sketch?.points.length) return toast('Add the sketch to the change request or undo its points.');
    if (!changed()) return toast('No parameter or sketch changes');
    toast('Rebuilding and checking geometry…', 90000);
    perform(() => host.rebuild(settings));
  }
  function resetState() {
    stopTrial();
    state.cut=false;state.brake=false;state.fast=false;state.release=false;
    frameTravel = false;
    travel = r.driver.initial ?? 0;
    direction = 1;
    mode = 'pointer';
    exploded = 0;
    section = false;
    bed = 0;
    selected = '';
    group = [];
    hidden.clear();
    dims = false;
    edges = false;
    points = [];
  }
  function changeTab(key) {
    if (sketch?.points.length) return toast('Add the sketch or undo the remaining points first');
    resetState();
    tab = key;
    if (tab !== 'try' || trial !== 'drive') pathIndex = 0;
    frameTravel = tab === 'try' && ['drive','connections'].includes(trial);
    updateScene();
    if (tab === 'try' && trial === 'stress' && r.studies.length) stressView();
    if (tab === 'make' && r.beds) bed = 1;
    updateScene();
    renderTools();
    renderPanel();
    fit(bed ? [0, -0.36, 1] : r.view);
    panel.parentElement.scrollTop = 0;
  }
  function setTool(key) {
    if (sketch?.points.length) return toast('Add the sketch or undo the remaining points first');
    playing = false;
    if (key === 'edges') edges = !edges;
    else if (key === 'dims') dims = !dims;
    else if (key === 'explode') {
      section = false;
      exploded = exploded ? 0 : 0.8;
      mode = 'pointer';
      travel = r.driver.initial ?? 0;
      frameTravel = false;
    } else if (key === 'section') {
      section = !section;
      exploded = 0;
      mode = 'pointer';
      travel = r.driver.initial ?? 0;
      frameTravel = false;
    } else {
      mode = mode === key ? 'pointer' : key;
      if (mode === 'sketch') {
        section = false;
        exploded = 0;
        travel = r.driver.initial ?? 0;
        initSketch(selected && find(selected).cad ? selected : undefined);
      }
      if (mode === 'measure') points = [];
    }
    updateScene();
    renderTools();
    renderPanel();
    if (['explode', 'section', 'sketch'].includes(key)) fit();
    if (['sketch', 'measure', 'pin'].includes(key)) panel.parentElement.scrollTop = 0;
  }
  document.addEventListener('click', (e) => {
    const action = e.target.closest('[data-act]')?.dataset.act;
    if (!action || busy) return;
    const [key, ...bits] = action.split(':'),
      id = bits.join(':');
    switch (key) {
      case 'discard':
        $('dialog').close();
        perform(() => host.leave(id));
        return;
      case 'tab':
        if (id === 'make') return leave('prepare');
        changeTab(id);
        return;
      case 'tool':
        setTool(id);
        return;
      case 'select':
        select(id);
        return;
      case 'deselect':
        select('');
        return;
      case 'eye':
        if (hidden.has(id)) hidden.delete(id);
        else {
          hidden.add(id);
          if (selected === id) selected = '';
        }
        break;
      case 'all':
        hidden.clear();
        break;
      case 'isolate':
        hidden = new Set(parts.filter((p) => p.id !== selected).map((p) => p.id));
        break;
      case 'editSel':
        mode = 'pointer';
        setTool('sketch');
        return;
      case 'rmNote':
        return savePins(comments.filter((_, i) => i !== +id));
      case 'clear':
        points = [];
        break;
      case 'home':
        fit(bed ? [0, -0.36, 1] : r.view);
        return;
      case 'zoomIn':
      case 'zoomOut':
        camera.zoom = Math.min(50, Math.max(0.1, camera.zoom * (key === 'zoomIn' ? 1.22 : 1 / 1.22)));
        camera.updateProjectionMatrix();
        dirty = true;
        return;
      case 'capture': {
        const c = document.createElement('canvas');
        c.width = canvas.width;
        c.height = canvas.height;
        const g = c.getContext('2d');
        g.fillStyle = '#f4f6f4';
        g.fillRect(0, 0, c.width, c.height);
        g.drawImage(canvas, 0, 0);
        c.toBlob((blob) => perform(() => host.capture(blob)));
        return;
      }
      case 'spin': {
        const q = drive().spin;
        if (!q) return;
        spin = { start: q.omega * impulseGain * (id === 'back' ? -1 : 1), initial: travel, time: 0 };
        playing = true;
        direction = 1;
        if (!frameTravel) {
          frameTravel = true;
          fit();
        }
        renderContext();
        renderPanel();
        return;
      }
      case 'toggle':
        spin = null;
        playing = !playing;
        if (playing && !frameTravel) {
          frameTravel = true;
          fit();
        }
        if (direction < 0 && travel === 0) direction = 1;
        renderContext();
        if (tab === 'try') renderPanel();
        return;
      case 'zero':
        spin = null;
        playing = false;
        travel = r.driver.initial ?? 0;
        direction = 1;
        frameTravel = false;
        updateScene();
        fit();
        break;
      case 'explodeClose':
        setTool('explode');
        return;
      case 'sliceClose':
        setTool('section');
        return;
      case 'flip':
        flip = !flip;
        updateSection();
        return;
      case 'mechanics': {
        playing=false;
        if(id==='cut'){state.cut=!state.cut;state.brake=false;}
        if(id==='brake'){state.brake=!state.brake;state.cut=false;}
        if(id==='release')state.release=!state.release;
        if(id==='low'||id==='high'){ state.fast=id==='high';travel=0;direction=1;state.release=false;}
        if(['open','shut','mid'].includes(id)){travel=id==='open'?1:id==='shut'?0:.5;direction=travel===1?-1:1;}
        updateScene();
        fit(state.cut||state.brake?[0,-.035,1]:r.view);
        renderContext();
        renderPanel();
        return;
      }
      case 'printZip':
        perform(()=>data.printPackage());
        return;
      case 'sliceCheck': {
        if(changed())return toast('Rebuild pending edits first');
        const q={};
        for(const [k,id] of [['layer','dfLayer'],['foot','dfFoot'],['bridgeLimit','dfSpan'],['overhang','dfAngle']]){
          if(!$(id).reportValidity())return;
          q[k]=$(id).valueAsNumber;
        }
        if($('dfAdapt')) q.adapt=$('dfAdapt').checked;
        if($('dfHole')) q.hole=$('dfHole').value;
        if($('dfAxis')) {q.loadAxis=$('dfAxis').value;q.finish=$('dfFace').value;}
        if($('dfSplit')) q.segment=$('dfSplit').checked;
        perform(async()=>{
          const progress=(v)=>{if($('sliceProgress'))$('sliceProgress').textContent=v;};
          progress('Preparing local slicer…');
          try{
            const next=await data.preparePrint(q,progress);
            if(next.saved) await host.improved(next);
            else {renderPanel(); panel.parentElement.scrollTop=0;}
          }catch(e){progress(e.message);throw e;}
        });
        return;
      }
      case 'optimize': {
        if (changed()) return toast('Rebuild pending edits first');
        const q = {
          action: id,
          priority: $('optPriority').value,
          maxAddedPercent: $('optBudget').valueAsNumber,
          minGainPercent: $('optGain').valueAsNumber,
        };
        if (!$('optBudget').reportValidity() || !$('optGain').reportValidity()) return;
        if ($('optVariable')) {
          q.parameter = $('optVariable').value;
          q.values = $('optValues').value.trim().split(/[, ]+/).filter(Boolean).map(Number);
          if (!q.values.length || q.values.length > 5 || !q.values.every(Number.isFinite))
            return toast('Enter one to five permitted numbers');
        }
        perform(async () => {
          const progress = (message) => {
            $('optProgress').textContent = message;
          };
          progress('Checking the saved study…');
          try {
            const next = await data.improve(q, progress);
            if (next.saved) {
              await host.improved(next);
              return;
            }
            if (next.improvement) {
              r.improvement = next.improvement;
              renderPanel();
              panel.parentElement.scrollTop = 0;
            }
            toast(next.reason || 'Comparison only. Original kept', 9000);
            progress(next.reason || 'Comparison only. Original kept');
          } catch (e) {
            if ($('optProgress')) progress(e.message);
            throw e;
          }
        });
        return;
      }
      case 'studyFile':
        perform(data.exportStudy);
        return;
      case 'plot':
        plot = id;
        scale = plot === 'mode' ? 3 : 1;
        changeTab('try');
        return;
      case 'solve': {
        if (changed()) return toast('Rebuild pending edits before solving');
        const q = {};
        for (const node of $('feaForm').querySelectorAll('input,select')) {
          if (node.closest('[hidden]')) continue;
          if (!node.reportValidity()) return;
          q[node.id.slice(4)] = node.type === 'number' ? node.valueAsNumber : node.value;
        }
        perform(async () => {
          toast('Refining mesh and checking stability…', 180000);
          await data.solve(q);
          plot = 'stress';
          scale = 1;
          changeTab('try');
          toast('Component study saved');
        });
        return;
      }
      case 'soloJoint':
        soloJoint=!soloJoint;
        renderPanel();
        updateScene();
        return;
      case 'chooseArt': return revise(Number(id));
      case 'editArt': return editArt();
      case 'saveArt': return revise(art.chosen,{
        params:[...$('dcontent').querySelectorAll('[data-param]')].map(el=>[el.dataset.param,el.valueAsNumber]),
        part:$('artPart').value, color:$('artColor').value, material:$('artStock').value, note:$('artNote').value
      },$('artFile').files[0]);
      case 'resampleArt': {
        const pref=$('artMood').value;
        if(pref===review.preference) return toast('Choose another direction first');
        return perform(async()=>{
          toast('Sampling and checking three new finalists…',1800000);
          await host.resample(pref);
        });
      }
      case 'studiesArt':
        dialog('Construction studies',`<div class="reviewSheet"><img src="${host.previews.get(review.sheet)}" alt="Preliminary geometry studies"><p>Outlined forms advanced to assembly checks. Copper shows cutting tools. Shared mechanisms are hidden.</p></div>`);
        return;
      case 'historyArt': {
        const stages=[...review.history.map(h=>h.before),chosen.image];
        dialog('Design history',`<div class="artGrid">${stages.map((im,i)=>`<article class="artCard"><img style="width:100%" alt="Design stage ${i+1}" src="${host.previews.get(im)}"><div class="artLabel"><strong>${i?'Refinement '+i:'Original finalist'}</strong>${esc(review.history[i]?.critique||review.state)}</div></article>`).join('')}</div>`);
        return;
      }
      case 'finEdit': {
        const plan=r.mechanism.breakaway, spec=JSON.parse(r.mechanism.spec.art).breakaway;
        dialog('Breakaway fins',`<div class="artEdit"><p>${esc(plan.profile.printer)} · ${esc(plan.profile.material)} · ${plan.profile.calibrated?'Calibrated':'Trial settings'}</p>
          <label>Neck (mm)<input type="number" step=".05" id="finNeck" value="${plan.profile.neck}"></label>
          <label><input id="finMeasured" type="checkbox"> I printed this neck and verified clean release for these settings</label>
          <label>Spacing (mm)<input type="number" min="5" max="40" id="finPitch" value="${plan.profile.pitch}"></label>
          <p>Each row gives X and Y in mm from the centre of the oriented part. Edit, add or delete rows. Blank removes all fins on the part. Automatic placement uses spacing instead.</p>
          ${Object.keys(spec.parts).map(k=>`<label>${esc(k)}<textarea data-fin="${esc(k)}" rows="4" style="color:#172e31;background:white;width:100%">${plan.contacts.filter(p=>p.part===k).map(p=>p.x+', '+p.y).join('\n')}</textarea></label>`).join('')}
          <p>Review the alternate plates in a slicer. Keep all objects in their saved positions.</p>
          ${btn('finAuto','','Place automatically')}${btn('finApply','','Check positions','primary')}</div>`);return;
      }
      case 'finAuto':
      case 'finApply': {
        const settings=JSON.parse(r.mechanism.spec.art).breakaway;
        settings.pitch=$('finPitch').valueAsNumber;
        settings.neck=$('finNeck').valueAsNumber;
        if($('finMeasured').checked){
          const {printer,material,nozzle,layer,neck}=settings;
          settings.calibration=[...(settings.calibration||[]).slice(-63),{printer,material,nozzle,layer,neck,clean:true}];
        }
        for(const box of $('dcontent').querySelectorAll('[data-fin]')){
          const part=settings.parts[box.dataset.fin];
          if (key==='finAuto') delete part.positions;
          else {
            const rows=box.value.trim()?box.value.trim().split(/\n/).map(row=>row.split(',').map(t=>t.trim()?Number(t):NaN)):[];
            if(rows.some(row=>row.length!==2||!row.every(Number.isFinite))) return toast('Enter X, Y on each row');
            part.positions=rows;
          }
        }
        return revise(art.chosen,{breakaway:settings});
      }
      case 'rebuildLog': {
        const {baseline,attempts,selected} = visual.reconstruction;
        const percent = row => row.overlap?.map(v=>(v*100).toFixed(1)+'%').join(' / ') || 'No fit';
        const chosen = [baseline,...attempts].find(row=>row.index===selected);
        dialog('Construction history', `<div class="reviewSheet">
          <div class="reviewBadge">${esc(chosen?.method || 'Original construction')} selected</div>
          <p>Overlap in reference view order. Close fits favour fewer faces and control points.</p>
          <table id="rebuildTable" style="border-collapse:collapse;width:100%;text-align:left;font-size:13px">
            <thead><tr><th>Construction</th><th>Views</th><th>Faces</th><th>Result</th></tr></thead>
            <tbody>${attempts.map(row=>`<tr style="border-top:1px solid #84979266"><td style="padding:10px 4px 10px 0">${esc(row.method)}<br><small>From #${row.parent}</small></td>
              <td>${esc(percent(row))}</td><td>${esc(row.complexity?.faces ?? "·")}</td><td>${row.reason?'Rejected':selected===row.index?'Selected':row.adopted?'Superseded':'Skipped'}</td></tr>`).join('')}</tbody>
          </table>
          <p>Original #${baseline.index} · ${esc(percent(baseline))} ${baseline.complexity ? "· "+esc(baseline.complexity.faces)+" faces" : ""}</p>
          ${attempts.map(row=>`<details><summary>#${row.index} · ${esc(row.method)}</summary><p>${esc(row.reason || row.declined || (row.adopted?'Improved the assembled fit':'No improvement in the combined comparison'))}</p>
          ${Object.entries(row.edits||{}).map(([name,v])=>`<p><b>${esc(name)}</b> · ${esc(v.skipped || ((v.construction==='revolution'?'Revolved wall, ':'')+(v.stations ? v.stations+' sections, ' : 'Adjusted dimension, ')+(100*v.volumeRatio).toFixed(1)+'% of previous volume'+(v.evidence?' · bend '+v.evidence.bendMM+' mm · end radius ratio '+v.evidence.taper+(v.evidence.symmetry?' · radial order '+v.evidence.symmetry:''):'')))}</p>`).join('')}</details>`).join('')}
        </div>`);
        return;
      }
      case 'fitOverlay': {
        const n = visual.views.length;
        const layer = (id, x) => `<div id="${id}" style="position:absolute;inset:0;background-size:300% ${n*100}%;background-position:${x}% 0%"></div>`;
        dialog('Compare fitted geometry', `<div class="reviewSheet">
          <div class="between"><label>View <select id="fitView">${visual.views.map((v,i)=>`<option value="${i}">${i+1} · ${(v.overlap*100).toFixed(1)}% overlap</option>`).join('')}</select></label>
          <label><input id="fitHeat" type="checkbox"> Show differences</label></div>
          <div style="width:min(100%,48vh);aspect-ratio:1;margin:8px auto;position:relative">${layer('fitArt',0)}${layer('fitCad',50)}${layer('fitDelta',100)}</div>
          <label>Artwork <input type="range" min="0" max="100" value="50" style="width:60%" id="fitAlpha" aria-label="Model opacity"> CAD</label>
          <p id="fitLegend"></p><p id="fitStats"></p>
          <p>Assembled candidate ${visual.fitted.index} · ${visual.iterations.length} fits tried</p></div>`);
        const redraw = () => {
          const i = Number($('fitView').value), heat = $('fitHeat').checked, v = visual.views[i];
          for (const id of ['fitArt','fitCad','fitDelta']) {
            $(id).style.backgroundImage = 'url("' + host.previews.get(visual.overlay) + '")';
            $(id).style.backgroundPositionY = (i*100/(n-1))+'%';
          }
          $('fitCad').style.opacity = $('fitAlpha').value/100;
          $('fitDelta').hidden = !heat;
          $('fitAlpha').disabled = heat;
          $('fitLegend').textContent = heat ? 'Orange · missing     Blue · excess     Purple · unmatched edges' : 'Slide to blend the artwork and the fitted assembly.';
          $('fitStats').textContent = 'Edge similarity '+Math.round(v.quality.detail*100)+'%  ·  Openings '+v.reference.voids+' in art, '+v.cad.voids+' in CAD. '+v.components.map(c=>c.name+' '+Math.round(c.coverage*100)+'%').join(' · ');
        };
        for (const id of ['fitView','fitHeat','fitAlpha']) $(id).oninput = redraw;
        redraw();
        break;
      }
      case 'taste':
        perform(async()=>{
          const note=await host.taste();
          dialog('Design preferences',`<p>Optional style notes for future projects on this PC. Current instructions always take priority.</p>
            <textarea id="tasteNote" maxlength="400" style="width:100%;min-height:110px" aria-label="Local style notes">${esc(note)}</textarea>
            <div class="artTools">${btn('saveTaste','','Remember on this PC')}${btn('resetTaste','','Forget')}</div>`);
        });return;
      case 'saveTaste':
      case 'resetTaste':
        perform(async()=>{
          const value=await host.taste(key==='resetTaste'?'':$('tasteNote').value.trim());
          $('dialog').close();toast(value?'Preferences saved locally':'Local preferences cleared');
        });return;
      case 'inspectShape': {
        const g=visual.geometry,t=g.transaction;
        dialog('Inspect geometry',`<div class="reviewSheet"><p>${esc(t.evidence)}</p><img src="${host.previews.get(g.image)}" alt="Assembled STEP inspection"><p>Orange shows the source exterior. Teal shows the local edit. The dark section includes assembly cuts. Gold indicates protected areas at this height.</p>
          <p>${esc(t.effect)}</p>
          ${g.features.filter(f=>f.edited).map(f=>`<p>${esc(f.name)} · ${f.deltaMM3>0?'+':''}${Number(f.deltaMM3).toFixed(2)} mm³</p>`).join('')}
          <details><summary>Sampled STEP sections</summary>${(g.samples||[]).map(r=>`<p>${esc(t.axis||'Z')} = ${Number(r.at).toFixed(2)} mm · ${r.span?r.span.map(n=>Number(n).toFixed(2)).join(' × ')+' mm':'No intersection'}</p>`).join('')}</details>          ${(visual.views||[]).some(v=>v.discrepancy?.length)?`<details><summary>Where the views differ</summary><p>Visible parts only. Check a second angle before changing depth. Shading can affect internal edges.</p>${visual.views.map((v,i)=>`<p>View ${i+1} · ${(v.discrepancy||[]).map(d=>esc(d.part)+' ('+Number(d.excess)+' outline, '+Number(d.detail)+' detail pixels)').join(', ')}</p>`).join('')}</details>`:''}
<p>Unverified · ${esc(t.uncertainty)}</p><details><summary>Local controls and protected volumes</summary><pre style="white-space:pre-wrap">${esc(JSON.stringify(t,null,2))}</pre></details></div>`);
        return;
      }
      case 'editIntent':
        dialog('Edit design brief',`<p>${esc(brief.request)}</p><p>Change dimensions here. For a different description or mode, ask ChatGPT to revise the brief.</p>
          <label>Freedom <select id="freedom">${['low','medium','high'].map(f=>`<option ${f===(brief.freedom||'medium')?'selected':''}>${f}</option>`).join('')}</select></label>
          ${evaluation.controls.map((c,i)=>`<p><label>${esc(c.control)} (${esc(c.unit)}) <input type="number" step="any" id="goal${i}" value="${c.target}" min="${visual.design.variables[i].range[0]}" max="${visual.design.variables[i].range[1]}"></label> <label><input id="pin${i}" type="checkbox" ${c.pinned?'checked':''}> Lock at ${+c.actual.toFixed(4)}</label></p>`).join('')}
          <p>Rebuild reruns fit checks and keeps the previous revision.</p>${btn('applyIntent','','Rebuild as revision')}`);
        return;
      case 'applyIntent': {
        const edit={goals:[],pins:Object.create(null),freedom:$('freedom').value};
        for(const [i,c] of evaluation.controls.entries()){
          const input=$('goal'+i);
          if($('pin'+i).checked)edit.pins[c.control]=c.actual;
          else if(!input.value || !input.reportValidity())return;
          else if(c.phrase || +input.value!==c.target)edit.goals.push({control:c.control,phrase:c.phrase||'Manual dimension',direction:'target',value:+input.value,unit:c.unit});
        }
        $('dialog').close();toast('Rebuilding and checking fit…',6000);perform(()=>host.restudy(edit));return;
      }
      case 'matchViews':
        if(!visual.views.length){dialog('Study and assembly',`<div class="reviewSheet"><img src="${host.previews.get(visual.visual)}" alt="Fitted geometry"><p>Checked against the written brief. No reference image supplied.</p></div>`);return;}
        dialog('Compare views',`<div class="reviewSheet"><img src="${host.previews.get(visual.visual)}" alt="View comparison"><p>Teal shows overlap, orange shows missing areas and blue shows extra material. Percentages beside numbered regions measure mismatched pixels.</p></div>`);
        break;
      case 'selectIntent':
        $('dialog').close();perform(()=>host.restudy({pins:brief.pins||{},pick:Number(id)}));return;
      case 'viewConcepts':
        dialog('Exterior alternatives',`<div class="reviewSheet"><img alt="Compared designs" src="${host.previews.get(visual.selection.choices)}"><p>Green marks the exterior study. ${visual.overlay?'Amber marks other finalists. Assembled choice '+visual.fitted.index+'.':''} ${brief?'Compare neutral geometry. Select a finalist to check it as a new revision.':'Rank reflects silhouette and regional error.'} Ask in chat to fit another option as a new study.</p>${brief?visual.selection.shortlist.map(c=>btn('selectIntent:'+c.index,'','Fit #'+c.index)).join(''):''}${visual.selection.cards.map((v,i)=>v.error?warn((i+1)+' · '+v.error):'').join('')}</div>`);
        break;
      case 'outsideImage':
        dialog('Exterior fit',`<div class="reviewSheet"><img src="${host.previews.get(exterior.image)}" alt="Aligned exterior comparison"><p>${esc(exterior.intent)}</p><p>Each pair uses the same scale and position. Minimum overlap ${Math.round(exterior.minimum*100)}% per view. Fit checks apply to the saved pose.</p></div>`);
        break;
      case 'studioImage':
        dialog('Studio render',`<div class="reviewSheet"><img src="${host.previews.get(still.image)}" alt="Rendered assembly"><p>Blender ${esc(still.version)} · ${still.triangles.toLocaleString()} triangles · STEP ${esc(still.step.slice(0,12))}</p></div>`);
        break;
      case 'compareArt':
        if(art.fidelity) {
          dialog('Reference and CAD',`<div class="reviewSheet"><img src="${host.previews.get(chosen.image)}" alt="Reference and CAD with outline comparison"><p>${esc(art.fidelity.state)} · ${(chosen.referenceOverlap*100).toFixed(1)}% outline overlap. Compare proportions and details separately.</p></div>`);
          return;
        }
        dialog('Compare shapes',`<div class="artGrid">${art.reference?'<article class="artCard"><img style="width:100%;aspect-ratio:1.5;object-fit:contain" alt="Reference" src="'+host.previews.get(art.reference)+'"><div class="artLabel">Reference · front</div></article>':''}${art.concepts.map(c=>artCard(c,c===chosen,true)).join('')}</div>
          <p>Axonometric, front and top views. Each shape is fitted to the frame. Outline scores measure proportions, not artistic quality.</p>
          ${r.revision>1?btn('priorArt','','Compare with previous revision'):''}`);
        return;
      case 'priorArt':
        $('dialog').close();
        return perform(async()=>{
          const prev=await host.previous();
          dialog('R'+(r.revision-1)+' and '+r.version,`<div class="artGrid">${artCard(prev.concepts[prev.chosen-1],false,true)}${artCard(chosen,true,true)}</div>`);
        });
      case 'jointRebuild': {
        if(changed()) return toast('Finish pending edits first');
        const style=$('jointStyle').value, coupon=$('jointCoupon').value==='1';
        perform(async()=>{
          toast('Checking the joint and rebuilding the assembly…',180000);
          await host.reconnect(jointIndex,style,coupon,$("jointBearing")?.value || "auto");
        });
        return;
      }
      case "sideView": fit([0,-1,.1]); return;
      case 'planView':
        fit([0,0,1]);
        return;
      case 'fitLoop': {
        const s=coupled.controls[coupled.design.control];
        const keep=new Set(s.parts);
        for (const k of coupled.order) {
          const base=coupled.parents[k];
          if (base!==s.parts[0] && keep.has(base)) keep.add(k);
        }
        for (const p of parts) if (!keep.has(p.label)) hidden.add(p.id);
        updateScene();
        fit(s.axis);
        return;
      }
      case 'fitWhole':
        hidden.clear();
        updateScene();
        fit(r.view);
        return;
      case 'poseReset':
        values.fill(0);
        poseMatrices=null;
        changeTab('try');
        return;
      case 'trial':
        soloJoint=false;
        trial = id;
        scale = 1;
        forceFactor = 1;
        changeTab('try');
        return;
      case 'push':
      case 'drop':
      case 'rest':
        stopTrial();
        updateScene();
        if (key === 'rest') {
          renderPanel();
          fit(r.view);
          return;
        }
        rigidBody(key === 'push' ? pushSpeed() : 0, key === 'drop' ? dropHeight() : 0);
        fit(r.view);
        camera.zoom = 0.77;
        camera.updateProjectionMatrix();
        return;
      case 'close':
        $('dialog').close();
        return;
      case 'apply':
        rebuild();
        return;
      case 'help':
        dialog(
          'Editing a part',
          '<p>Change a parameter, then choose Apply and rebuild. A CAD part must pass its saved checks. A successful edit creates a revision and resets its section plan.</p><p>To sketch, choose the pencil, select a plane and place points. Set Cut away or Add material, choose Add to change request, then Apply and rebuild.</p><p>Use the pin to mark a change for ChatGPT. Surface measurements come from triangles. Use the checked STEP for precise dimensions.</p>',
        );
        return;
      case 'changes':
        perform(() => host.changes(request()));
        return;
      case 'revert':
        settings = structuredClone(r.settings);
        settings.sketches ??= [];
        sketch = null;
        mode = 'pointer';
        break;
      case 'skUndo':
        sketch.points.pop();
        break;
      case 'removeSketch':
        settings.sketches.splice(+id, 1);
        break;
      case 'addSketch': {
        if (
          sketch.points.length < (sketch.kind === 'polygon' ? 3 : 2) ||
          !Number.isFinite(sketch.depth) ||
          !Number.isFinite(sketch.offset) ||
          !sketch.depth
        )
          return toast(
            L('请补全轮廓，并检查深度和偏移。', 'Complete the profile and check depth and offset.'),
          );
        const { a, b, ...patch } = sketch;
        settings.sketches.push(structuredClone(patch));
        sketch.points = [];
        toast(
          L(
            '已加入修改单。重建后更新几何。',
            'Added to the change request. The geometry updates after a rebuild.',
          ),
        );
        break;
      }
      default:
        return;
    }
    updateScene();
    renderTools();
    renderPanel();
    if (['isolate', 'plate', 'step', 'all'].includes(key)) fit(bed ? [0, -0.36, 1] : r.view);
  });
  document.addEventListener('input', (e) => {
    const k = e.target.id,
      x = e.target.valueAsNumber;
    if (k.startsWith('pose-') && coupled) {
      const i=Number(k.slice(5));
      values[i]=x;
      if (coupled.spatial) $("outputs").innerHTML=spatialReadout(coupled,x);
      if (coupled.network) $('routeView').innerHTML=diagram(coupled,x);
      if (coupled.design) $('fitReadout').innerHTML=fitReadout(coupled,values);
      poseMatrices=null;
      $('poseValue'+i).textContent=x+(coupled.controls[i].type==='slide'?' mm':'°');
      updateScene(false);
      return;
    }
    if (k.startsWith('param-')) {
      settings.params[k.slice(6)] = x;
      updatePending();
    }
    if (k === 'impulse') {
      impulseGain = x / 100;
      $('jValue').textContent = num(drive().spin.impulse * impulseGain * 1e6, 2) + ' μN·m·s';
    }
    if (k === 'travel') {
      spin = null;
      if (!frameTravel) {
        frameTravel = true;
        fit();
      }
      if (playing) {
        playing = false;
        const toggle = $('context').querySelector('[data-act=toggle]');
        toggle.innerHTML = ico('play');
        toggle.title = L('播放运动', 'Play motion');
        toggle.setAttribute('aria-label', L('播放运动', 'Play motion'));
        if (tab === 'try') renderPanel();
      }
      travel = Math.max(0,Math.min(1,x / drive().span));
      direction = travel === 1 ? -1 : 1;
      updateScene(false);
      track();
    }
    if (k === 'explode') {
      exploded = x / 100;
      $('explodeValue').textContent = x + '%';
      updateScene(false);
    }
    if (k === 'slice') {
      sectionPos = x;
      updateSection();
    }
    if (k === 'partColor') {
      settings.colors ??= {};
      settings.colors[e.target.dataset.id] = e.target.value;
      updateScene(false);
    }
    if (k === 'skOffset') sketch.offset = x;
    if (k === 'skDepth') sketch.depth = x;
    if (k === 'mag' && fieldGeom) {
      scale = x;
      $('magValue').textContent = '×' + scale;
      updateField();
    }
  });
  document.addEventListener('change', (e) => {
    const k = e.target.id,
      v = e.target.value;
    if (k === 'fea-case') {
      $('feaCustom').hidden = v !== 'solid';
      $('feaPreset').hidden = v === 'solid';
    }
    if (k === 'partColor') {
      {
        renderPanel();
        updateScene(false);
      }
    }
    if (k === 'cutAxis') {
      sectionAxis = +v;
      updateSection();
    }
    if (k === 'explode') fit();
    if (k === 'motionScene') {
      pathIndex = +v;
      changeTab('try');
    }
    if (k === 'study') {
      study = +v;
      changeTab('try');
    }
    if ((k === 'skPlane' || k === 'skPart' || k === 'skKind') && sketch?.points.length) {
      renderPanel();
      return toast('Add the sketch or undo the remaining points first');
    }
    if (k === 'skPart' || k === 'skPlane') {
      initSketch($('skPart').value, $('skPlane').value);
      renderPanel();
    }
    if (k === 'skKind') {
      sketch.kind = v;
      sketch.points = [];
      renderPanel();
    }
    if (k === 'skOp') sketch.op = v;
  });
  document.addEventListener('keydown', (e) => {
    if ($('dialog').open || e.target.matches('input,textarea,select,option,optgroup,button')) return;
    if (e.key === 'Escape') {
      mode = 'pointer';
      if (sketch) sketch.points = [];
      selected = '';
      section = false;
      exploded = 0;
      spin = null;
      playing = false;
      updateScene();
      renderPanel();
      renderTools();
      fit();
    }
    if (e.key.toLowerCase() === 'f') fit(r.view);
  });
  $('dialog').onclick = (e) => {
    if (e.target === $('dialog') && !busy) $('dialog').close();
  };
  updateScene();
  document.body.addEventListener('change', e=>{
    if(e.target.id!=='jointIndex') return;
    jointIndex=Number(e.target.value);
    renderPanel();
    updateScene();
  });
  renderTools();
  renderPanel();
  resize();
  if (art || still || exterior) changeTab('design');
  else if (r.studies.length) changeTab('try');
  else if (coupled) changeTab('try');
  else if (r.mechanism?.fabrication) {trial='drive'; changeTab('try');}
  else if (r.printResult) { trial='dfam';changeTab('try'); }
  if (r.livePose) {
    const {az,el,zoom,panX,panY}=r.livePose;
    fit([-Math.sin(az)*Math.cos(el),-Math.cos(az)*Math.cos(el),Math.sin(el)]);
    camera.zoom=zoom;
    const shift=V().setFromMatrixColumn(camera.matrixWorld,0).multiplyScalar(-panX*(camera.right-camera.left)/zoom)
      .addScaledVector(V().setFromMatrixColumn(camera.matrixWorld,1),panY*(camera.top-camera.bottom)/zoom);
    camera.position.add(shift);
    controls.target.add(shift);
    camera.updateProjectionMatrix();
    controls.update();
  } else fit(r.view);
  let firstResize=!!r.livePose;
  const observer = new ResizeObserver(()=>{if(!firstResize)resize();firstResize=false});
  observer.observe(stage);
  animate(performance.now());

  return {
    changed: () => busy || changed() || !!sketch?.points.length,
    dispose() {
      cancelAnimationFrame(frame);
      clearTimeout(hold);
      observer.disconnect();
      controls.dispose();
      for (const n of nodes.values()) n.geo.dispose();
      scene.traverse((n) => {
        n.geometry?.dispose();
        n.material?.dispose?.();
      });
      scene.environment?.dispose();
      renderer.dispose();
      renderer.forceContextLoss();
    },
  };
}
