import { centers } from './geometry.js';
// An orthographic depth buffer also stores the triangle under each pointer pixel.
// This keeps picking and sectioning available without a GPU or a WebGL context.
export function viewport(canvas, picked, thumbnail = false) {
  const ctx = canvas.getContext('2d');
  let model,
    parts = [],
    az = -0.48,
    el = 0.62,
    zoom = 1,
    panX = 0,
    panY = 0,
    panning = false,
    highlight = -1,
    axis = -1,
    slice = 0.5,
    explode = 0,
    selected = '',
    ids,
    drag,
    frame;
  function render() {
    if (!parts.length || !canvas.clientWidth) return;
    const w = (canvas.width = Math.min(1550, Math.round(canvas.clientWidth * 1.5))),
      h = (canvas.height = Math.round((canvas.clientHeight * w) / canvas.clientWidth));
    const buffer = ctx.createImageData(w, h),
      pixels = buffer.data,
      zbuf = new Float32Array(w * h).fill(-Infinity);
    ids = new Int32Array(w * h).fill(-1);
    const c = Math.cos(az),
      s = Math.sin(az),
      u = Math.sin(el),
      v = Math.cos(el);
    const spans = [0, 0, 0];
    for (const { xyz } of parts)
      for (let i = 0; i < xyz.length; i++) spans[i % 3] = Math.max(spans[i % 3], Math.abs(xyz[i]));
    const mag =
      ((model.kind === 'assembly' ? 0.48 : 0.435) * Math.min(w, h) * zoom) /
      (Math.hypot(...spans) * (1 + explode * 0.7));
    const project = (x, y, z) => [
      w * (0.5 + panX) + mag * (x * c - y * s),
      h * (0.5 + panY) - mag * ((x * s + y * c) * u + z * v),
      z * u - (x * s + y * c) * v,
    ];
    const limit = (2 * slice - 1) * spans[axis];
    for (const { xyz: a, center, id, groups } of parts) {
      const delta = center.map(
        (val, i) =>
          explode *
          (val ||
            (!i && parts.length > 1 && model.kind !== 'camera' && model.kind !== 'assembly'
              ? (id - (parts.length - 1) / 2) * spans[0]
              : 0)),
      );
      for (let i = 0; i < a.length; i += 9) {
        const at = (k) => project(a[i + k] + delta[0], a[i + k + 1] + delta[1], a[i + k + 2] + delta[2]);
        const [x, y, z] = at(0),
          [x1, y1, z1] = at(3),
          [x2, y2, z2] = at(6);
        const ax = x1 - x,
          ay = y1 - y,
          bx = x2 - x,
          by = y2 - y,
          det = ax * by - ay * bx;
        if (Math.abs(det) < 1e-8) continue;
        const nx = (ay * (z2 - z) - by * (z1 - z)) * mag,
          ny = (bx * (z1 - z) - ax * (z2 - z)) * mag,
          nz = det;
        const light = 0.45 + 0.58 * Math.abs((nx * 0.28 + ny * 0.52 - nz * 0.8) / Math.hypot(nx, ny, nz));
        const key = 'face-' + id + '-' + groups[i / 9];
        const color =
          id === highlight || selected === key
            ? [255, 185, 69]
            : model.protected.includes(key)
              ? [245, 98, 36]
              : id % 2
                ? [61, 175, 187]
                : [67, 204, 182];
        const l = Math.max(0, Math.ceil(Math.min(x, x1, x2))),
          r = Math.min(w - 1, Math.max(x, x1, x2)),
          top = Math.max(0, Math.ceil(Math.min(y, y1, y2))),
          bot = Math.min(h - 1, Math.max(y, y1, y2));
        for (let py = top; py <= bot; py++)
          for (let px = l; px <= r; px++) {
            const a1 = ((px - x) * by - (py - y) * bx) / det,
              a2 = ((py - y) * ax - (px - x) * ay) / det,
              a0 = 1 - a1 - a2;
            if (
              Math.min(a0, a1, a2) < -1e-7 ||
              (axis >= 0 && a0 * a[i + axis] + a1 * a[i + 3 + axis] + a2 * a[i + 6 + axis] > limit)
            )
              continue;
            const n = py * w + px,
              depth = a0 * z + a1 * z1 + a2 * z2;
            if (depth <= zbuf[n]) continue;
            zbuf[n] = depth;
            ids[n] = id * 1000000 + groups[i / 9];
            for (let k = 0; k < 3; k++) pixels[n * 4 + k] = color[k] * light;
            pixels[n * 4 + 3] = 255;
          }
      }
    }
    ctx.putImageData(buffer, 0, 0);
    if (model.kind === 'panel') {
      const [x, y, z] = spans,
        d = model.dimensions;
      const stroke = (id, pts) => {
        if (!model.protected.includes(id)) return;
        ctx.beginPath();
        for (const [a, b] of pts) {
          const [px, py] = project(a, b, z);
          ctx.lineTo(px, py);
        }
        ctx.lineWidth = 4;
        ctx.strokeStyle = '#e65c16';
        ctx.stroke();
      };
      for (const [i, [cx, cy]] of centers(d).entries())
        stroke(
          'hole-' + (i + 1),
          Array.from({ length: 65 }, (_, n) => [
            cx + (d.hole / 2) * Math.cos((n * Math.PI) / 32),
            cy + (d.hole / 2) * Math.sin((n * Math.PI) / 32),
          ]),
        );
      stroke('edge-left', [
        [-x, -y],
        [-x, y],
      ]);
      stroke('edge-right', [
        [x, -y],
        [x, y],
      ]);
      stroke('edge-front', [
        [-x, -y],
        [x, -y],
      ]);
      stroke('edge-back', [
        [-x, y],
        [x, y],
      ]);
    }
  }
  function paint() {
    cancelAnimationFrame(frame);
    frame = requestAnimationFrame(render);
  }
  if (thumbnail) return { set(m, p) { model=m; parts=p; zoom=1.15; render(); } };
  new ResizeObserver(paint).observe(canvas);
  canvas.onpointerdown = (e) => {
    drag = [e.clientX, e.clientY, az, el, panX, panY, panning || e.shiftKey || e.button === 1];
    canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove = (e) => {
    if (!drag) return;
    if (drag[6]) {
      panX = drag[4] + (e.clientX - drag[0]) / canvas.clientWidth;
      panY = drag[5] + (e.clientY - drag[1]) / canvas.clientHeight;
      paint();
      return;
    }
    az = drag[2] + (e.clientX - drag[0]) * 0.012;
    el = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, drag[3] + (e.clientY - drag[1]) * 0.012));
    paint();
  };
  canvas.onpointercancel = () => (drag = null);
  canvas.onpointerup = (e) => {
    if (drag && Math.hypot(e.clientX - drag[0], e.clientY - drag[1]) < 4 && ids) {
      const r = canvas.getBoundingClientRect(),
        n =
          ids[
            Math.floor(((e.clientY - r.top) * canvas.height) / r.height) * canvas.width +
              Math.floor(((e.clientX - r.left) * canvas.width) / r.width)
          ];
      selected = n >= 0 ? 'face-' + Math.floor(n / 1000000) + '-' + (n % 1000000) : '';
      picked(selected);
      paint();
    }
    drag = null;
  };
  canvas.tabIndex = 0;
  canvas.setAttribute(
    'aria-description',
    'Arrows orbit. Shift and arrows pan. Plus and minus zoom. Home resets.',
  );
  function scale(f) {
    zoom = Math.max(0.35, Math.min(15, zoom * f));
    paint();
  }
  function fit() {
    zoom = 1;
    panX = panY = 0;
    paint();
  }
  canvas.onkeydown = (e) => {
    const x = +(e.key === 'ArrowRight') - +(e.key === 'ArrowLeft'),
      y = +(e.key === 'ArrowDown') - +(e.key === 'ArrowUp');
    if (e.altKey || e.metaKey || e.ctrlKey) return;
    if (x || y) {
      if (e.shiftKey) {
        panX += x * 0.05;
        panY += y * 0.05;
      } else {
        az += x * 0.12;
        el = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, el + y * 0.12));
      }
    } else if (['+', '=', '-'].includes(e.key)) scale(e.key === '-' ? 0.8 : 1.25);
    else if (e.key === 'Home') fit();
    else return;
    e.preventDefault();
    paint();
  };
  canvas.onwheel = (e) => {
    e.preventDefault();
    zoom = Math.max(0.35, Math.min(15, zoom * Math.exp(-e.deltaY * 0.002)));
    paint();
  };
  return {
    fit,
    scale,
    pose: () => ({ az, el, zoom, panX, panY }),
    restore(p) {
      ({ az, el, zoom, panX, panY } = p);
      paint();
    },
    pan(enabled) {
      panning = enabled;
      canvas.style.cursor = enabled ? 'move' : 'grab';
    },
    highlight(id) {
      highlight = id;
      selected = '';
      paint();
    },
    select(key) {
      selected = key;
      paint();
    },
    set(m, p) {
      model = m;
      parts = p;
      selected = '';
      render();
    },
    orient(a, b) {
      az = a;
      el = b;
      fit();
      paint();
    },
    inspect(a, s, x) {
      axis = a;
      slice = s;
      explode = x;
      paint();
    },
  };
}
