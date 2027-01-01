// The solver supplies checked joint coordinates, displacement fields or a
// measured cavity profile. All views share a fixed scale across the scrubber.
export function inventionPreview(el,study) {
  const panel=el('Proof');
  panel.hidden=!study.objective;
  el('Refinement').hidden=!panel.hidden;
  el('Save').textContent='Save as new design';
  if(panel.hidden)return;
  const idx=Number(el('Pick').value);
  const c=study.candidates[idx], p=c.proof, g=study.objective;
  const chosen=idx===study.preferred;
  if(chosen)el('Save').textContent='Open saved design';
  const plot=el('Plot'),ctx=plot.getContext('2d');
  const control=el('Phase');
  control.max=g.domain==='motion'?p.frames.length-1:100;
  control.value=control.max;
  const unit=(v,n=2)=>Number(v).toFixed(n);
  const labels={
    motion:'Kinematic path · input angle',
    grip:'Jaw opening · load per side',
    elastic:'Elastic estimate · applied force',
    capacity:'Section · fill height',
  };
  el('Axis').textContent=labels[g.domain];
  el('Evidence').textContent=(chosen?'Selected and saved. ':'Alternative. ')+
    c.parts.length+' part'+(c.parts.length===1?'':'s')+' · '+
    Object.values(c.dimensions).map(x=>unit(x,1)).join(' × ')+' mm · '+
    study.search.sampled+' options examined';
  el('Caution').textContent=study.review;
  el('Steps').replaceChildren(...c.instructions.map(text=>{
    const li=document.createElement('li');
    li.textContent=text;
    return li;
  }));
  function draw(){
    const t=Number(control.value),fraction=t/Number(control.max);
    ctx.clearRect(0,0,plot.width,plot.height);
    const mint='#51e4c0', dark='#467276', orange='#ffab56';
    let all;
    if(g.domain==='motion')all=p.frames.flat().concat(p.target);
    if(g.domain==='elastic')all=p.paths.flat().concat(p.loaded.flat());
    if(g.domain==='grip'){
      all=[1,-1].flatMap(sign=>p.paths.flat().concat(p.loaded.flat(),[[p.span+7,-p.offset]]).map(([x,y])=>[x,sign*(y+p.offset)]));
    }
    if(g.domain==='capacity')all=p.profile.concat(p.profile.map(([x,y])=>[-x,y]));
    const x=all.map(a=>a[0]),y=all.map(a=>a[1]);
    const lo=[Math.min(...x),Math.min(...y)], hi=[Math.max(...x),Math.max(...y)];
    const scale=Math.min((plot.width-60)/Math.max(1,hi[0]-lo[0]),(plot.height-50)/Math.max(1,hi[1]-lo[1]));
    const at=([u,v])=>[plot.width/2+(u-(hi[0]+lo[0])/2)*scale,plot.height/2-(v-(hi[1]+lo[1])/2)*scale];
    function line(path,color,width=4,fill=false){
      ctx.beginPath();
      path.forEach((v,i)=>i?ctx.lineTo(...at(v)):ctx.moveTo(...at(v)));
      ctx.lineWidth=width;ctx.lineJoin='round';ctx.lineCap='round';
      ctx.fillStyle=ctx.strokeStyle=color;
      if(fill)ctx.fill();else ctx.stroke();
    }
    function dot(point,color,r=6){
      ctx.beginPath();ctx.arc(...at(point),r,0,2*Math.PI);ctx.fillStyle=color;ctx.fill();
    }
    if(g.domain==='motion'){
      const joints=p.frames[t];
      line(p.target,orange,3);
      line(p.frames.map(f=>f.at(-1)),dark,2);
      p.bars.forEach(([a,b],i)=>line([joints[a],joints[b]],i?mint:orange,8));
      joints.forEach((j,i)=>dot(j,i<p.anchors?'white':(i===joints.length-1?orange:dark),7));
      el('Measure').textContent=unit(p.angles[t],2)+'° · peak error '+unit(p.maxError,3)+' mm · '+p.samples+' poses tested';
    }else if(g.domain==='grip'){
      for(const sign of [-1,1]){
        const place=([x,y])=>[x,sign*(y+p.offset)];
        p.paths.forEach((arm,j)=>{
          line(arm.map(place),dark,3);
          line(arm.map((v,k)=>place(v.map((q,m)=>q+fraction*(p.loaded[j][k][m]-q)))),mint,Math.max(3,scale*p.gauge));
          dot(place(arm[0]),orange);
        });
        const edge=p.freeGap/2+p.deflection*fraction;
        line([[p.span,sign*edge],[p.span+7,sign*edge]],orange,6);
      }
      el('Measure').textContent=unit(g.load*fraction)+' N per jaw · '+unit(p.freeGap+2*p.deflection*fraction)+' mm center gap';
    }else if(g.domain==='elastic'){
      p.paths.forEach((arm,j)=>{
        line(arm,dark,3);
        line(arm.map((v,k)=>v.map((q,m)=>q+fraction*(p.loaded[j][k][m]-q))),mint,Math.max(3,scale*p.gauge));
        dot(arm[0],orange);
      });
      el('Measure').textContent=unit(g.load*fraction)+' N · '+unit(p.deflection*fraction)+' mm · '+unit(100*p.peakStrain*fraction)+'% strain · '+g.modulus+' MPa'+(g.assumedModulus?' assumed':'');
    }else{
      const mirror=path=>[...path].reverse().map(([x,y])=>[-x,y]);
      const z=p.floor+fraction*(p.height-p.floor),wet=[p.profile[0]];
      let volume=0;
      for(let i=1;i<p.profile.length;i++){
        const [r,a]=p.profile[i-1],[s,b]=p.profile[i];
        if(z<=a)break;
        const level=Math.min(b,z),radius=r+(s-r)*(level-a)/(b-a);
        wet.push([radius,level]);
        volume+=Math.PI*(level-a)*(r*r+radius*r+radius*radius)/3000;
      }
      line([...wet,...mirror(wet)],'#267974',1,true);
      line([...mirror(p.profile),...p.profile],mint,4);
      line([[-g.opening/2,p.height],[g.opening/2,p.height]],orange,2);
      el('Measure').textContent=unit(volume,1)+' mL · '+unit(g.opening,1)+' mm opening';
    }
  }
  control.oninput=draw;
  draw();
}
