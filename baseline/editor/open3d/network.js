/* Each bar receives a rigid map between its two measured endpoints. */
function frameAt(e,angle) {
  const c=e.controls[0];
  return Math.round((angle-c.usable[0])/c.step);
}
export function networkPose(e,angle,M) {
  const {home,bindings,chosen}=e.network;
  const row=e.controls[0].frames[frameAt(e,angle)];
  const maps=chosen.bars.map(([a,b])=>{
    const dir=p=>Math.atan2(p[b][1]-p[a][1],p[b][0]-p[a][0]);
    return M().makeTranslation(...row[a],0)
      .multiply(M().makeRotationZ(dir(row)-dir(home)))
      .multiply(M().makeTranslation(-home[a][0],-home[a][1],0));
  });
  return new Map(Object.entries(bindings).map(([k,j])=>[k,maps[j]]));
}
export function diagram(e,angle) {
  const {goal,target,chosen}=e.network;
  const sel=frameAt(e,angle),points=e.controls[0].frames[sel],pos=points.at(-1);
  const [w,h]=goal.envelope,scale=Math.min(272/w,174/h);
  const project=([x,y])=>[144+(x-w/2)*scale,95-(y-h/2)*scale];
  const point=([x,y],r,fill)=>`<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" stroke="#fff" stroke-width="1"/>`;
  const line=(dots,color,width)=>`<polyline points="${dots.map(project).join(' ')}" fill="none" stroke="${color}" stroke-width="${width}" stroke-linecap="round"/>`;
  const err=Math.hypot(pos[0]-target[sel][0],pos[1]-target[sel][1]);
  return `<svg viewBox="0 0 288 190" role="img" aria-label="Plan view of moving links with output path" style="background:#eff5f5;border-radius:9px;width:100%;display:block">
    ${line(target,'#efac51',7)}
    ${chosen.bars.map(([a,b],i)=>line([points[a],points[b]],i?'#28675f':'#e9752b',4)).join('')}
    ${line(e.controls[0].frames.map(p=>p.at(-1)),'#173948',1.5)}
    ${points.map((p,i)=>point(project(p),i<chosen.anchors?5:3,i<chosen.anchors?'#314553':'#1f857b')).join('')}
    ${point(project(pos),6,'#ed8622')}</svg>
    <div class="readout"><span>Output X / Y</span><b id="routeXY">${pos.map(v=>v.toFixed(2)).join(' / ')} mm</b></div>
    <div class="readout"><span>Path error</span><b>${err.toFixed(3)} mm</b></div>`;
}
export function networkPanel(e,value,{sub,btn,range,pair,items}) {
  const {chosen,alternatives,goal}=e.network;
  const c=e.controls[0];
  const details=alternatives.slice().sort((a,b)=>(a.peak??Infinity)-(b.peak??Infinity)).map(k=>
    '#'+k.id+' · '+k.bars.length+' bars · '+(k.reason|| (k.id===chosen.id?'Selected':'Lower rank'))+
    (k.peak===undefined?'':' · '+k.peak.toFixed(3)+' mm'));
  return sub('Output path','<div id="routeView">'+diagram(e,value)+'</div>'+
    '<div class="readout"><label for="pose-0">Input rotation</label><b id="poseValue0">'+value+'°</b></div>'+
    range('pose-0',value,c.usable[1],c.step,c.usable[0],c.label)+
    '<div class="between">'+btn('planView','','Top view','small')+btn('home','','Isometric','small')+btn('poseReset','','Reset','small')+'</div>'+
    '<p>Move the orange bar. The amber collar follows the highlighted path.</p>')+
    sub('Selected layout · #'+chosen.id,
      pair('Graphs evaluated',alternatives.length)+pair('Moving bars',chosen.bars.length)+
      pair('Fixed pivots',chosen.anchors)+pair('Coordinates fitted',chosen.parameters.length)+
      pair('Peak error',chosen.peak.toFixed(3)+' mm')+pair('Allowed error',goal.error+' mm')+
      pair('Poses checked',e.samples)+pair('Degrees of freedom',e.network.mobility)+
      '<details><summary>Compare layouts</summary>'+items(details)+'</details>');
}
