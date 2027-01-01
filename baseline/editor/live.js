import { viewport } from './viewport.js';
import { brand } from './brand.js';
import html from './live.html';
import css from './live.css';

const states = { waiting:'Planning',running:'Live build',pausing:'Pausing',paused:'Paused',
  saving:'Saving',complete:'Saved',review:'Review',failed:'Needs attention',cancelled:'Cancelled' };
const el = id => document.getElementById('live'+id);
const style = document.createElement('style');
style.textContent=css;
document.head.append(style);
const panel=document.createElement('section');
panel.id='liveBuild';
panel.hidden=true;
panel.innerHTML=html;
document.body.append(panel);
brand(panel);
const canvas=el('Canvas'), log=el('Log');
const view=viewport(canvas,()=>{});
let state, latest, selected, following=true, finished, control=false;
const meshes=new Map();

function visible(show){
  panel.hidden=!show;
  document.body.classList.toggle('showLive',show);
}
el('Fit').onclick=view.fit;
el('In').onclick=()=>view.scale(1.2);
el('Out').onclick=()=>view.scale(1/1.2);
el('Return').onclick=()=>{
  visible(false);
  if(!document.getElementById('studioHost') && document.getElementById('designer').hidden)
    window.launchXel(false);
};
function draw(event){
  const scene=[];
  for(const entry of state.events||[]){
    if(meshes.has(entry.frame)){
      if(!entry.add)scene.length=0;
      scene.push(meshes.get(entry.frame));
    }
    if(entry.frame===event.frame)break;
  }
  if(!scene.length)return;
  selected=event.frame;
  const lo=[Infinity,Infinity,Infinity], hi=lo.map(x=>-x);
  for(const xyz of scene)for(let i=0;i<xyz.length;i++){
    const j=i%3;
    lo[j]=Math.min(lo[j],xyz[i]);hi[j]=Math.max(hi[j],xyz[i]);
  }
  const mid=hi.map((x,i)=>(x+lo[i])/2);
  el('Empty').hidden=true;
  el('Nav').hidden=canvas.hidden=el('Help').hidden=false;
  el('Follow').hidden=following;
  el('Part').textContent='Draft · '+event.label+' · '+hi.map((x,i)=>+(x-lo[i]).toFixed(1)).join(' × ')+' mm';
  for(const b of log.querySelectorAll('button'))b.setAttribute('aria-current',String(b.dataset.frame===selected));
  view.set({kind:'assembly',protected:[]},scene.map((raw,id)=>({
    id,center:[0,0,0],groups:[],xyz:raw.map((v,i)=>v-mid[i%3])
  })));
}
el('Follow').onclick=()=>{following=true;draw(latest)};
async function frame(s,key){
  let bytes,offset=0;
  do{
    const out=await call('workspace_event',{action:'frame',workspace:s.workspace,run:s.run,frame:key,offset});
    const size=out.structuredContent.size;
    if(!size||size>4194304||size%36)throw Error('Invalid preview');
    bytes ||= new Uint8Array(size);
    const data=atob(out._meta.mesh);
    if(!data.length)throw Error('Empty preview');
    for(let i=0;i<data.length;i++)bytes[offset++]=data.charCodeAt(i);
  }while(offset<bytes.length);
  const coords=new Float32Array(bytes.buffer);
  if(!coords.every(Number.isFinite))throw Error('Invalid coordinates');
  return coords;
}
function row(item){
  const li=document.createElement('li');
  const link=meshes.has(item.frame);
  const text=document.createElement(link?'button':'span');
  text.textContent=item.label+(item.total?' · '+item.done+' / '+item.total:'');
  if(link){
    text.dataset.frame=item.frame;
    text.onclick=()=>{following=false;draw(item)};
  }
  li.append(text);log.append(li);
  if(following)log.scrollTop=log.scrollHeight;
}
async function command(action){
  if(control||!state)return;
  control=true;
  try{await call('live_build',{action,run:state.run})}
  catch{el('Note').textContent='Control unavailable. Reconnecting…'}
  finally{control=false}
}
el('Pause').onclick=()=>command(['paused','pausing'].includes(state.state)?'resume':'pause');
el('Cancel').onclick=()=>command('cancel');
export const receivedRun=()=>finished;
export const liveActive=()=>state&&!state.ready;
export function showLog(){if(state){visible(true);if(latest)draw(latest)}}
export function liveError(text){if(!panel.hidden)el('Note').textContent=text}
export async function updateLive(s,blocked=false){
  if(!s.run||finished===s.run)return;
  if(state?.run!==s.run){
    if(state?.ready && !state.project)view.orient(-0.48,0.62);
    meshes.clear();log.replaceChildren();selected=latest=null;following=true;
    canvas.hidden=el('Nav').hidden=el('Help').hidden=true;
    el('Empty').hidden=false;el('Title').textContent=s.brief;el('Part').textContent='Local workspace';
    row({label:'Request received'});
    visible(true);
  }
  state=s;
  panel.dataset.state=s.state;
  el('Badge').textContent=states[s.state];
  const phase=s.ready?(s.project?'Revision '+s.revision+' saved':states[s.state]):s.label;
  el('Stage').textContent=el('Phase').textContent=phase;
  el('Hint').textContent=s.ready?'':'The first solid will appear here as soon as Xel builds it.';
  el('Note').textContent=s.error||s.reason||({
    waiting:'Waiting for the local design operation.',
    saving:'Saving the checked result locally.',
    cancelled:'Build stopped. Earlier revisions are unchanged.',
    complete:blocked?'Finish or discard local edits to load this result.':'The saved design is available in your workspace.',
    review:'This operation did not save a new revision.',
    paused:'Paused at a checkpoint. Resume within 30 minutes.',
    pausing:'Waiting for the current operation to finish.'
  }[s.state]||'Draft geometry can change during checks. Pause or cancel takes effect at a checkpoint.');
  el('Pause').textContent=['paused','pausing'].includes(s.state)?'Resume':'Pause';
  el('Cancel').hidden=el('Pause').hidden=s.ready||s.state==='saving';
  el('Return').hidden=!s.ready;
  const events=s.events||[];
  for(let i=log.children.length-1;i<events.length;i++){
    const item=events[i];
    if(item.frame){
      try{meshes.set(item.frame,await frame(s,item.frame));latest=item}
      catch{row({label:item.label+' · preview unavailable'});continue}
    }
    row(item);
    if(item.frame&&following)draw(item);
  }
  if(!s.ready||blocked)return;
  finished=s.run;
  row({label:phase});
  if(s.state==='complete'){
    visible(false);
    return {request:{project:s.project,revision:s.revision},mode:s.mode,study:s.study,
      pose:latest?view.pose():null};
  }
}
