// Poses use the same local link frame as the spatial clearance calculation.
function sample(e,value) {
  const c=e.controls[0];
  return c.frames[Math.round((value-c.usable[0])/c.step)];
}
export function spatialPose(e,value,M,V) {
  const {chosen,bindings}=e.spatial, home=sample(e,0), now=sample(e,value);
  function basis(row) {
    const a=V(...row.slice(0,3)), dir=V(...row.slice(3,6)).sub(a).normalize();
    const side=V(0,0,1).cross(dir).normalize();
    return M().makeBasis(dir,side,V().crossVectors(dir,side)).setPosition(a);
  }
  const out=new Map();
  for(const [name,[kind,index]] of Object.entries(bindings)) {
    if(kind==='input'||kind==='rocker') {
      const cam=chosen.cam, shaft=kind==='input', c=e.controls[0];
      const p=shaft?chosen.centers[0]:cam.groups[index].pivot;
      const a=shaft?value:cam.groups[index].angles[Math.round((value-c.usable[0])/c.step)];
      const axis=shaft?V(...cam.axis):V(0,0,1);
      out.set(name,M().makeTranslation(...p).multiply(M().makeRotationAxis(axis,a*Math.PI/180))
        .multiply(M().makeTranslation(...p.map(v=>-v))));
    } else if(kind==='wheel') {
      const p=chosen.centers[index];
      out.set(name,M().makeTranslation(...p).multiply(M().makeRotationZ(value*chosen.rates[index]*Math.PI/180))
        .multiply(M().makeTranslation(-p[0],-p[1],-p[2])));
    } else if(kind==='slide') {
      out.set(name,M().makeTranslation(...now[index].slice(3,6).map((v,j)=>v-home[index][j+3])));
    } else out.set(name,basis(now[index]).multiply(basis(home[index]).invert()));
  }
  return out;
}

export function spatialReadout(e,value) {
  const now=sample(e,value), c=e.controls[0], chosen=e.spatial.chosen;
  return now.map((row,i)=>{
    const y=c.frames.flatMap(frame=>frame[i].slice(6));
    const lo=Math.min(...y), span=Math.max(...y)-lo||1;
    const px=x=>10+260*x,py=v=>82-70*(v-lo)/span;
    const point=j=>c.frames.map((f,k)=>px(k/(c.frames.length-1))+','+py(f[i][j])).join(' ');
    const color=i?'#7753a4':'#176e68';
    return '<div class="readout"><b>Slide '+(i+1)+(chosen.cam?' · Rocker ':' · Gear ')+(chosen.links[i].shaft+1)+'</b><b id="slidePos'+i+'">'+row[6].toFixed(2)+' mm</b></div>'+
      `<svg role="img" aria-label="Slide displacement versus input angle" viewBox="0 0 280 92" style="background:#eff5f5;border-radius:8px;display:block;width:100%">
        <path stroke="#b3c9c6" d="M10 ${py(0)} H270"/>
        <polyline fill="none" stroke="#f0aa53" stroke-width="5" points="${point(7)}"/>
        <polyline fill="none" stroke="${color}" stroke-width="2" points="${point(6)}"/>
        <circle cx="${px((value-c.usable[0])/(c.usable[1]-c.usable[0]))}" cy="${py(row[6])}" r="5" fill="${color}" stroke="white" stroke-width="2"/></svg>`+
      '<div class="readout"><span>Height</span><b>'+row[5].toFixed(2)+' mm</b><span>Error</span><b>'+Math.abs(row[6]-row[7]).toFixed(3)+' mm</b></div>';
  }).join('');
}
export function spatialPanel(e,value,{sub,btn,range,pair,items}) {
  const c=e.controls[0],{chosen,goal,meshes,alternatives,rejected}=e.spatial;
  return sub(chosen.cam?'Bevel and cam drive':'Spatial drive','<div class="readout"><label for="pose-0">Input rotation</label><b id="poseValue0">'+value+'°</b></div>'+
    range('pose-0',value,c.usable[1],c.step,c.usable[0],c.label)+
    '<div class="between">'+btn('planView','','Top','small')+btn('sideView','','Side','small')+btn('home','','Isometric','small')+btn('poseReset','','Reset','small')+'</div>'+
    '<p>Turn the '+(chosen.cam?'dial':'input gear')+' with the slider. Gold traces the target and the dot marks the calculated travel.</p><div id="outputs">'+spatialReadout(e,value)+'</div>')+
    sub('Selected layout · #'+chosen.id,pair('Graphs evaluated',alternatives.length)+
      pair('Gear teeth',chosen.teeth.join(' / '))+pair('Poses checked',e.samples)+pair(chosen.cam?'Nominal error':'Peak error',chosen.peak.toFixed(3)+' mm')+
      pair('Allowed error',goal.error+' mm')+
      (chosen.cam?pair('Cam tracks',chosen.cam.groups.length)+pair('Max shift to wall',chosen.cam.play.toFixed(3)+' mm')+
        pair('Error at wall',chosen.cam.contactError.toFixed(3)+' mm')+
        '<p>Nominal travel assumes a centered pin. The shift estimates groove play alone.</p>':'')+
      '<details><summary>Connections and checks</summary>'+items([
        ...(chosen.cam?chosen.cam.groups.map((g,i)=>'Track '+(i+1)+' · '+g.pressure.toFixed(1)+'° peak pressure angle · '+g.gap.toFixed(2)+' mm pin clearance'):[]),
        ...meshes.map(m=>chosen.cam?m.checks+' bevel checks across one tooth pitch':'Gear '+(m.driver+1)+' to '+(m.driven+1)+' · contact ratio '+m.contactRatio.toFixed(2)),
        ...chosen.links.map((k,i)=>'Link '+(i+1)+' · '+k.length.toFixed(2)+' mm between balls'),
        e.pairSamples+' moving pair checks',e.insertionPairSamples+' insertion checks',
        ...(e.contactPairSamples?[e.contactPairSamples+' pair checks at groove contact']:[]),
        ...rejected.map(k=>'#'+k.id+' · '+k.reason),
        ...alternatives.map(k=>'#'+k.id+' · '+k.reason+(k.peak===undefined?'':' · '+k.peak.toFixed(3)+' mm'))
      ])+'</details><p>Ideal motion. Check printed play and socket retention by hand.</p>');
}
