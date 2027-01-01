import { check } from './geometry.js';
import { packageDownload } from './assembly.js';

export function connectPrint(m, data, split) {
  const r = data.report;
  if (!split && m.mechanism?.fabrication) {data.printPackage=()=>packageDownload(m);return;}
  if (split || (!m.cad && !['car', 'vise'].includes(m.mechanism?.spec.kind))) return;
  r.printKind = m.cad ? 'part' : m.mechanism.spec.kind;
  r.printResult = m.mechanism?.dfam;
  r.nozzle = m.printer?.nozzle ?? 0.4;
  r.bridgeLimit = m.printer?.bridgeLimit ?? 30;
  r.overhang = m.printer?.overhang ?? 45;
  let bundle = m.mechanism;
  data.printPackage = () => packageDownload({ ...m, mechanism: bundle });
  data.preparePrint = async (q, progress) => {
    check(r.editable, 'Open the latest revision to prepare it.');
    let res = (await call('assembly', { action: 'prepare', project: m.project, base: m.revision, ...q }))
      .structuredContent;
    let elapsed = 0;
    while (res.ready === false) {
      progress('Checking geometry and slicing locally · ' + ++elapsed * 9 + ' s');
      res = (await call('assembly', { action: 'status', job: res.job })).structuredContent;
    }
    check(res.passed, res.reason || 'Print check failed. The original is unchanged.');
    if (r.printKind === 'part') {
      check(res.stepHash === m.asset && res.archiveHash, 'Print package does not match this revision');
      bundle = res;
      r.printResult = res.dfam;
    } else check(res.saved && res.mechanism?.dfam, 'No checked print revision');
    return res;
  };
}

export function printPanel(r, { sub, btn, selectField, inputField, pair, items, esc }) {
  const d = r.printResult,
    p = d?.profile ?? {},
    single = r.printKind === 'part',
    car = r.printKind === 'car';
  let out = '';
  if (d) {
    const b = d.before.supportMM3,
      a = d.after.supportMM3;
    const bar = (name, v, color) =>
      '<div class="supportBar">' +
      pair(name, v.toFixed(1) + ' mm³') +
      '<div><span style="background:' +
      color +
      ';width:' +
      (100 * v) / Math.max(a, b, 1) +
      '%"></span></div></div>';
    out =
      sub(
        'Support material',
        '<div id="printEvidence" class="sliceResult"><strong>' +
          esc(
            d.savedMM3 === 0 && a ? 'Unchanged' : d.reduction === null
              ? a
                ? 'Support added'
                : 'No support paths'
              : Math.abs(d.reduction).toFixed(1) + '% ' + (d.reduction < 0 ? 'more' : 'less'),
          ) +
          '</strong><small>' +
          esc(d.engine) +
          '</small></div>' +
          bar(single ? 'Reference' : 'Previous', b, '#8997a5') +
          bar('Selected', a, '#148477') +
          pair('Filament', (d.after.filamentMM / 1000).toFixed(2) + ' m') +
          pair('Print plates', d.after.plates.length) +
          (car
            ? pair('Axle bores', d.holes === 'round' ? 'Circular' : 'Legacy relief') +
              pair('Axle bridge', d.bridgeSpan.toFixed(1) + ' mm') +
              pair('Bearing support paths', d.after.bearingHits ?? 'Review')
            : d.thread
              ? pair('Thread depth', d.thread.depth + ' mm') +
                pair('Flank angle', d.thread.maximumFromVertical + '°')
              : '<p>' + esc(d.selected) + '</p>') +
          '<div class="actions">' +
          btn('printZip', 'download', 'Manufacturing ZIP', 'solid') +
          '</div>',
      ) +
      (d.warnings.length ? sub('Before printing', items(d.warnings)) : '') +
      sub(
        'Slice details',
        pair('First-layer relief', p.foot + ' mm') +
          pair('Layer height', p.layer + ' mm') +
          pair('Longest bridge move', d.after.longestBridgeMove + ' mm') +
          '<p>A bridge move may cross internal infill. Check the actual unsupported span in the slice preview.</p>' +
          (d.trials
            ? items(d.trials.map((t) => t.plan + ' · ' + t.supportMM3.toFixed(1) + ' mm³'))
            : d.thread
              ? items(Object.entries(d.orientations).map(([k, v]) => k + ' · ' + v[0].up + ' up'))
              : ''),
      );
  }
  if (!r.editable) return out + '<p>Open the latest revision to prepare a print.</p>';
  const axis = ['none', 'X', 'Y', 'Z'].map((v) => [v, v === 'none' ? 'No preference' : v]);
  const face = ['none', '+X', '-X', '+Y', '-Y', '+Z', '-Z'].map((v) => [
    v,
    v === 'none' ? 'No preference' : v,
  ]);
  const controls =
    '<p>' +
    esc(r.nozzle + ' mm nozzle · Support allowed where needed') +
    '</p>' +
    inputField('dfLayer', 'Layer height', p.layer ?? 0.2, 'mm', 0.1, 0.32, 0.02) +
    inputField('dfFoot', 'Elephant foot', p.foot ?? 0.15, 'mm', 0, 0.35, 0.05) +
    inputField('dfSpan', 'Bridge limit', r.bridgeLimit, 'mm', 3, 80, 1) +
    inputField('dfAngle', 'Overhang from vertical', r.overhang, '°', 30, 60, 1) +
    (single ? '' : '<label class="splitOption"><input id="dfAdapt" type="checkbox">' +
      (car ? 'Allow body and wheel width changes' : 'Allow matched thread redesign') + '</label>') +
    (car
      ? selectField(
          'dfHole',
          'Decorative wheel openings',
          [
            ['round', 'Round'],
            ['teardrop', 'Teardrop'],
            ['diamond', 'Diamond'],
          ],
          'round',
        )
      : selectField('dfAxis', 'Load axis', axis, p.loadAxis ?? 'none') +
        selectField('dfFace', 'Finish face', face, p.finish ?? 'none')) +
    (single
      ? '<label class="splitOption"><input id="dfSplit" type="checkbox">Allow a bonded cut</label>'
      : '') +
    '<p>' +
    (single
      ? 'Compare orientations and optional cuts. The original solid stays intact.'
      : car
        ? 'Axle bores stay round. Keep supports clear of the moving parts.'
        : 'Keep both threads unless redesign is selected. Verify support removal.') +
    ' First use downloads PrusaSlicer locally.</p>' +
    '<div class="actions">' +
    btn('sliceCheck', '', single ? 'Compare slices' : 'Slice & save revision', 'solid') +
    '</div><p role="status" id="sliceProgress"></p>';
  return out + sub(d ? 'Run again' : 'Design for printing', controls);
}
