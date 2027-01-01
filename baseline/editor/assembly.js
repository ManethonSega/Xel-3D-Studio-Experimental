import { unzipSync } from 'fflate';
import { check, read } from './geometry.js';
import { download } from './packing.js';

export async function buildMechanism(status, args = {}) {
  status('Checking local CAD engines…');
  for (;;) {
    const setup = (await call('cad_setup', {})).structuredContent;
    if (setup.ready) break;
    status('Installing local CAD engines…');
  }
  status('Building and testing the mechanism…');
  let reply = (await call('assembly', { action: 'correct', kind: 'vise', ...args })).structuredContent;
  while (reply.ready === false) {
    reply = (await call('assembly', { action: 'status', job: reply.job })).structuredContent;
  }
  check(reply.saved, reply.reason || 'Assembly checks failed. The saved design is unchanged.');
  return reply;
}

export async function packageDownload(model, project=false) {
  return download(model,project?'all-plates':'manufacturing',async progress=>{
    const blobs=[];
    const chunks=model.mechanism.archive;
    for(const [index,key] of chunks.entries()){
      blobs.push(await read(key,(n,total)=>progress('Reading package · '+(index+1)+' of '+chunks.length,n,total)));
    }
    progress('Assembling ZIP');
    const data=new Uint8Array(await new Blob(blobs).arrayBuffer());
    if(!project)return data;
    progress('Verifying all plates');
    const target=model.mechanism.printProject;
    const projectBytes=unzipSync(data,{filter:entry=>entry.name===target.file})[target.file];
    check(projectBytes,'Missing 3MF project');
    const sum=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',projectBytes)),b=>b.toString(16).padStart(2,'0')).join('');
    check(sum===target.sha256,'3MF project changed');
    return projectBytes;
  },project?'3mf':'zip');
}

// Bind by STEP name, then by measured global center. A missing match must never
// transfer a spindle constraint to another solid.
export function bindMechanism(report, assembly) {
  const available = [...assembly.components];
  check(available.length === report.parts.length, 'STEP component count changed');
  for (const p of report.parts) {
    const distance = (c) => Math.hypot(...p.center.map((v, i) => c.center[i] - v));
    const named = available.find((c) => c.name === p.label);
    const matches = available.filter((c) => distance(c) < 0.2);
    const found = named || (matches.length === 1 ? matches[0] : null);
    check(found && distance(found) < 0.2, 'Cannot uniquely match assembly body ' + p.label);
    available.splice(available.indexOf(found), 1);
    p.label = found.name;
    p.motion = assembly.motions[found.name] || {};
    p.volume = found.volume;
    p.color = assembly.colors?.[found.name] ?? (
      found.name.endsWith('Axle') ? '#304756' : found.name==='Chassis' ? '#e87936' : found.name === 'Wheel' || found.name.endsWith('Pad')
        ? '#f48932'
        : found.name === 'Screw'
          ? '#9caeb8'
          : found.name.endsWith('Jaw')
            ? '#248683'
            : '#36566b');
  }
  report.mechanism = assembly;
  report.driver = assembly.driver;
  if (assembly.iris || assembly.train) {
    report.view = assembly.iris ? [0,-0.04,1] : [0.82,-1.34,1.58];
    report.checks = [];
    report.summary = assembly.iris ? 'Turn the outer ring to drive the leaves.' : 'Input, carrier and gear mesh';
    return;
  }
  if (assembly.evaluation?.spatial) report.view=[.39,-1.3,1.43];
  if (assembly.evaluation?.network) report.view=[.36,-.84,1.58];
  report.notes = [assembly.limits];
  report.summary = assembly.evaluation?.spatial ? "Turn the input gear in Motion to inspect each slider and connecting rod." : assembly.evaluation?.network
    ? 'One input drives all moving links. Use Motion to check the output path.'
    : assembly.printInPlace
    ? 'Two captive wheel pairs. Drag Wheel rotation or press Play. Print the complete car roof down.'
    : assembly.poses
    ? 'Opposite threads move both jaws equally. Drag the opening slider or press Play. Test shows fit and assembly order.'
    : 'Verified assembly. Open Test for contacts and insertion order.';
  report.checks = [
    { label: 'Pairs checked', value: assembly.pairs.length, unit: '' },
    { label: 'Mating faces', value: assembly.mates.length, unit: 'pairs' },
    { label: 'Joint records', value: assembly.joints.length, unit: '' },
    { label: 'Print plates', value: assembly.plates.length, unit: '' },
  ];
  if (assembly.printInPlace) report.checks.push(
    {label:'Free rotation',value:assembly.rotation,unit:'°'},
    {label:'Radial gap',value:assembly.radialMin,unit:'mm'},
    {label:'Side gap',value:assembly.axialGap,unit:'mm'},
    {label:'Axle bridge',value:assembly.bridge,unit:'mm'});
  if (assembly.poses)
    report.checks.push(
      { label: 'Openings checked', value: assembly.poses, unit: '' },
      { label: 'Minimum radial gap', value: assembly.radialMin.toFixed(3), unit: 'mm' },
      { label: 'End clearance', value: assembly.endMargin.toFixed(2), unit: 'mm' },
      { label: 'Travel per turn', value: 2 * assembly.spec.lead, unit: 'mm' },
    );
}
