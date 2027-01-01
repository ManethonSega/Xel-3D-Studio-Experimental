import {spatialPose,spatialPanel} from "./spatial.js";
import {networkPose,networkPanel} from './network.js';
// The solver supplies the closed branch at each half degree. Compose child
// transforms in the same parent order as the collision tests.
export function coupledPose(result, values, M, V) {
  if (result.spatial) return spatialPose(result,values[0],M,V);
  if (result.network) return networkPose(result,values[0],M);
  const relative = new Map(), world = new Map();
  const move = v => M().makeTranslation(...v);
  const rotate = (axis,p,a) => move(p)
    .multiply(M().makeRotationAxis(V(...axis),a*Math.PI/180))
    .multiply(move(p.map(x=>-x)));
  result.controls.forEach(({type,parts,axis,pivot,pivots,frames,usable},i)=>{
    const value = values[i];
    if (type==='fourbar') {
      const [link,out,...delta] = frames[Math.round((value-usable[0])*2)];
      relative.set(parts[1], rotate(axis,pivots[0],value));
      relative.set(parts[2], move(delta).multiply(rotate(axis,pivots[1],link)));
      relative.set(parts[3], rotate(axis,pivots[2],out));
    } else relative.set(parts[1], type==='slide'
      ? move(axis.map(n=>n*value)) : rotate(axis,pivot,value));
  });
  for (const k of result.order) {
    const parent=world.get(result.parents[k]);
    world.set(k,(parent ? parent.clone() : M()).multiply(relative.get(k)||M()));
  }
  return world;
}

export function coupledPanel(e,values,{sub,btn,range,pair,esc,items}) {
  if (e.spatial) return spatialPanel(e,values[0],{sub,btn,range,pair,items});
  if (e.network) return networkPanel(e,values[0],{sub,btn,range,pair,items});
  const sliders = spin => e.controls.map((s,i)=>{
    if ((s.type==='spin')!==spin) return '';
    const [min,max]=s.usable||s.range;
    const unit=s.type==='slide'?' mm':'°';
    return '<div style="margin:12px 0">'+
      '<div class="readout"><label for="pose-'+i+'">'+esc(s.label)+'</label><b><output id="poseValue'+i+'">'+values[i]+unit+'</output></b></div>'+
      range('pose-'+i,values[i],max,spin?'any':0.5,min,s.label)+'</div>';
  }).join('');
  const stops=Object.entries(e.limits).map(([k,[v,parts]])=>{
    const ctrl=e.controls[Number(k.slice(0,-1))];
    return ctrl.label+' at '+v+(ctrl.type==='slide'?' mm':'°')+' · '+parts.join(' / ');
  });
  const spins=sliders(true);
  const d=e.design;
  const focus=d ? sub(d.axes?'Axis alignment':'Target curve',
    '<div id="fitReadout" aria-live="polite">'+fitReadout(e,values)+'</div>'+
    '<p>Solid = measured · Dashed = target</p>'+
    '<div class="between">'+btn('fitLoop','','View linkage','small')+btn('fitWhole','','Full assembly','small')+'</div>'):'';
  const audit=d ? sub('Design search',pair('Candidates',d.candidates.length)+
    (Array.isArray(d.selected)?d.variables.map((k,i)=>pair(k,d.initial[i]+' → '+d.selected[i])).join(''):pair(d.parameter,d.initial+' → '+d.selected))+pair('Original peak error',d.baseline.toFixed(3)+'°')+
    pair('Fitted peak error',d.fitPeak.toFixed(3)+'°')+pair('Full travel error',d.peak.toFixed(3)+'°')+
    pair('Allowed error',d.tolerance+'°')):'';
  return focus+sub('Coupled motion' ,'<p>Move several controls together. Ranges include the specified stop margins.</p>'+
    sliders(false)+btn('poseReset','','Reset position','wide'))+
    audit+(spins?sub('Independent rotation',spins):'')+
    sub('Motion checks',pair('Combined poses',e.coupledPoses)+pair('Independent rotations',e.independentRoll)+
    pair('Travel combinations',e.assemblyExtremes)+pair('Moving pair tests',e.pairSamples)+
    (e.controls.some(s=>s.frames)?pair('Loop error',e.maxLoopError.toExponential(2)+' mm'):'')+
    '<p>Sampled positions only. Check fit on a printed prototype.</p>')+
    (stops.length?sub('First contact or travel limit',items(stops)):'');
}

// Show measured output alongside the design goal. The plot shows the difference
// between the two rotating members, so small departures from parallel stay legible.
export function fitReadout(e,values) {
  const d=e.design, s=e.controls[d.control], rows=d.curve;
  const index=Math.round((values[d.control]-s.usable[0])*2);
  const [input,out,target,error]=rows[index];
  const extent=Math.max(.01,...rows.flatMap(([a,b,c])=>[Math.abs(b-a),Math.abs(c-a)]));
  const x=i=>8+264*i/(rows.length-1), y=v=>43-34*v/extent;
  const line=k=>rows.map((row,i)=>x(i)+','+y(row[k]-row[0])).join(' ');
  return `<div style="display:flex;justify-content:space-between;font-variant-numeric:tabular-nums">
   <div>Input<br><b style="font-size:18px">${input.toFixed(1)}°</b></div>
   <div>Output<br><b style="font-size:18px;color:#15675e" id="solvedAngle">${out.toFixed(2)}°</b></div>
   <div>Target<br><b style="font-size:18px">${target.toFixed(2)}°</b></div></div>
   <svg viewBox="0 0 280 86" role="img" aria-label="Output minus input across travel. Peak deviation from target ${d.peak.toFixed(3)} degrees" style="width:100%;display:block;margin:8px 0;background:#f3f7f6;border-radius:8px">
    <path d="M8 43H272" stroke="#bccbc7"/><polyline points="${line(1)}" stroke="#12655e" stroke-width="3" fill="none"/>
    <polyline points="${line(2)}" stroke="#f79453" stroke-width="1.8" stroke-dasharray="4 3" fill="none"/>
    <path d="M${x(index)} 6V80" stroke="#627673" stroke-dasharray="3 3"/>
    <circle cx="${x(index)}" cy="${y(out-input)}" r="5" fill="#12655e" stroke="#fff" stroke-width="2"/>
   </svg><div class="readout"><span>Output minus input</span><b>${(out-input).toFixed(2)}°</b></div>
   <div class="readout"><span>Error from target</span><b>${Math.abs(error).toFixed(3)}°</b></div>`;
}
