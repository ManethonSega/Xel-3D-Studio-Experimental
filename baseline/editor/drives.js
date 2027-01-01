// Presentation of Xel's solved states. All geometry comes from the checked STEP.
export function drivePanel(a, state, { sub, btn, pair, items }) {
  const i = a.iris,
    g = a.train,
    f = a.fabrication;
  const group = (...s) => '<div class="switch driveSet">' + s.join('') + '</div>';
  const read = (label, id) => '<div class="readout"><span>' + label + '</span><b id="' + id + '"></b></div>';
  const option = (key, label, on) => btn('mechanics:' + key, '', label, on ? 'on' : 'flat');
  const buttons = (...s) => '<div class="actions driveActions">' + s.join('') + '</div>';
  let out = '';
  if (i) {
    out += sub(
      'Aperture',
      '<div class="driveHero" id="apertureNow"></div>' +
        '<p>Drag the orange ring to change the opening, or use the slider.</p>' +
        group(option('shut', 'Close', false), option('mid', 'Midway', false), option('open', 'Open', false)) +
        buttons(btn('mechanics:cut', 'eye', state.cut ? 'Show bezel' : 'See blades', 'flat small')) +
        read('Ring rotation', 'ringNow') +
        read('Clear area', 'areaNow') +
        pair('Blades', i.leaves) +
        pair('Layer spacing', i.layerGap.toFixed(2) + ' mm'),
    );
    out += sub(
      'Travel checks',
      pair('Closed area', i.closedMM2 + ' mm²') +
        pair('Full opening', i.diameter + ' mm') +
        pair('End stops', i.stopTests + ' checked') +
        pair('Positions', 2 * i.samples.length - 1) +
        '<p>Diameter is the equivalent circle for the measured area. The actual opening changes shape.</p>',
    );
  } else {
    const low = g.ratio + ' : 1';
    out += sub(
      'Transmission',
      (g.direct
        ? group(option('low', 'Low · ' + low, !state.fast), option('high', 'Direct · 1 : 1', state.fast))
        : '<div class="driveHero">' + low + '</div>') +
        '<p>Shift only at rest, unloaded. Switching modes returns to the aligned position.</p>' +
        read('Input turns', 'crankNow') +
        read('Output turns', 'outputNow') +
        (a.ratchet ? read('Pawl', 'pawlNow') : '') +
        buttons(
          btn('mechanics:cut', 'eye', state.cut ? 'Show crank' : 'See gears', 'flat small'),
          a.ratchet
            ? btn('mechanics:brake', 'eye', state.brake ? 'All parts' : 'See pawl', 'flat small')
            : '',
          a.ratchet
            ? btn('mechanics:release', '', state.release ? 'Engage pawl' : 'Release pawl', 'flat small')
            : '',
        ),
    );
    out += sub(
      'Gear mesh',
      pair('Sun / planet / ring', [g.sun, g.planet, g.ring].join(' / ') + ' teeth') +
        pair('Planets', g.count + ' × ' + g.planet + 'T') +
        pair('Module', g.module + ' mm') +
        pair('Backlash', g.backlash + ' mm') +
        pair('Contact ratios', g.contactRatios.map((x) => x.toFixed(2)).join(' / ')) +
        pair('Flank checks', g.flankTests.toLocaleString('en-US')),
    );
    const l = a.load;
    out += sub(
      'Load estimate',
      pair('Tangential pull', l.pullN + ' N') +
        pair('Output torque', l.drumTorqueNmm + ' N·mm') +
        pair('Crank torque', (state.fast ? l.directInputNmm : l.lowInputNmm) + ' N·mm') +
        pair('Tooth root', l.face.stressMPa + ' MPa') +
        pair('Spindle bend', l.spindle.deflectionMM.toFixed(3) + ' mm') +
        pair('Base flex', l.base.deflectionMM.toFixed(3) + ' mm') +
        '<p>Static screening only. No suspended loads.</p>',
    );
  }
  return (
    out +
    sub(
      'Manufacturing',
      pair('Plates', f.plates.length) +
        pair('Filament', (f.filamentMM / 1000).toFixed(2) + ' m') +
        pair('Supports', f.supportMM3.toFixed(1) + ' mm³') +
        buttons(btn('printZip', 'download', 'Manufacturing ZIP', 'solid')) +
        items(f.warnings),
    )
  );
}
export function indicate(a, state, t, $) {
  const set = (k, v) => {
    if ($(k)) $(k).textContent = v;
  };
  if (a.iris) {
    const i = a.iris,
      j = Math.round((i.samples.length - 1) * t),
      s = i.samples[j];
    set('apertureNow', 'Ø ' + s[3].toFixed(1) + ' mm');
    set('areaNow', s[2].toFixed(1) + ' mm²');
    set('ringNow', (i.ringDegrees * t).toFixed(1) + '°');
  } else {
    set('crankNow', (t * a.train.ratio).toFixed(2));
    set('outputNow', (t * (state.fast ? a.train.ratio : 1)).toFixed(2));
    set('pawlNow', state.release ? 'Released' : 'Engaged');
  }
}
export function transmissionPose(a, state, key, t, m) {
  const g = a.train,
    u = t * 2 * Math.PI * g.ratio,
    c = state.fast ? u : u / g.ratio;
  const spin = (theta) => m.makeRotationZ(theta);
  if (['Crank', 'Sun', 'Thrust'].includes(key)) return spin(u);
  if (['Carrier', g.terminal].includes(key)) return spin(c);
  if (key.startsWith('Planet')) {
    const beta = ((Number(key.slice(6)) - 1) * Math.PI * 2) / g.count;
    const theta = c - ((u - c) * g.sun) / g.planet;
    return spin(theta).setPosition(
      g.center * (Math.cos(c + beta) - Math.cos(theta + beta)),
      g.center * (Math.sin(c + beta) - Math.sin(theta + beta)),
      0,
    );
  }
  if (key === 'Pawl') {
    const p = a.ratchet,
      idx = Math.round((((c * p.teeth) / (2 * Math.PI)) % 1) * (p.rise.length - 1));
    return m.makeTranslation(state.release ? p.strokeMM : p.rise[idx], 0, 0);
  }
  if (state.fast) {
    const [x, y] = g.parking,
      r = g.ringPin;
    if (key === 'Ring') return spin(c);
    if (key === 'Coupler') return m.makeTranslation(-r * Math.sin(c) - x, r * Math.cos(c) - y, 0);
    if (key === 'Lock')
      return spin((2 * Math.PI) / 3).setPosition(
        x + r * Math.sin((2 * Math.PI) / 3),
        y - r * Math.cos((2 * Math.PI) / 3),
        0,
      );
  }
  return m;
}
