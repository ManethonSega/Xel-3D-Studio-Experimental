import { inventionPreview } from './invention.js';
import { check, encode, read } from './geometry.js';
import { packageDownload } from './assembly.js';
import layout from './explore.html';

export function exploration(open, guard) {
  document.body.insertAdjacentHTML('beforeend',layout);
  const el = key => document.getElementById('idea'+key);
  const panel = el('Dialog');
  const message = text => {el('Status').textContent=text;};
  let study;
  const placeholder=el('Brief').placeholder;
  function method(){
    const invent=el('Method').value==='invent';
    el('Help').hidden=el('Examples').hidden=invent;
    el('Goal').hidden=el('Targets').hidden=!invent;
    el('Label').textContent=invent?'Functional goal':'Fit requirements in mm';
    el('Brief').placeholder=invent?'Deflect a tab 3 mm under 2 N':placeholder;
    el('Run').textContent=invent?'Invent and save':'Generate three concepts';
  }
  el('Method').onchange=()=>{method();el('Result').hidden=true;message('');};
  el('Pick').onchange=()=>inventionPreview(el,study);
  el('Start').onclick=()=>panel.showModal();
  el('Close').onclick=()=>panel.close();
  function choice() {
    return {proposal:study.proposal,image:study.concept,pick:Number(el('Pick').value)};
  }
  async function invoke(args) {
    let reply=(await call('assembly',args)).structuredContent;
    while(reply.ready===false) {
      reply=(await call('assembly',{action:'status',job:reply.job})).structuredContent;
    }
    check(reply.passed!==false,reply.reason || 'Could not verify the study.');
    return reply;
  }
  function bind(key,fn) {
    el(key).onclick=async()=>{
      el('Inputs').disabled=true;
      try {await fn();}
      catch(error){message(error.message);}
      finally {el('Inputs').disabled=false;}
    };
  }
  async function display(next) {
    const data=await read(next.concept);
    el('Photo').src='data:image/png;base64,'+encode(data);
    study=next;
    el('Method').value=study.objective?'invent':'explore';
    method();
    el('Brief').value=study.brief;
    el('Pick').replaceChildren(...study.candidates.map((c,i)=>
      new Option('Concept '+(i+1)+' · '+(c.slicing.filamentMM/1000).toFixed(2)+' m filament',i)));
    el('Pick').value=String(study.preferred);
    el('Back').hidden=!study.revisionOf;
    el('Result').hidden=false;
    el('Note').value='';
    el('Key').value=study.proposal;
    inventionPreview(el,study);
    if(study.objective){
      message('Checked '+study.candidates.length+' design(s). The selected STEP is saved to Projects. Keep the study ID to reopen all exports.');
      return;
    }
    message('Checked STEP, mesh and 0.2 mm slice. Test fit and loads physically.');
  }
  bind('Run',async()=>{
    const brief=el('Brief').value.trim();
    check(brief,'Enter what the product must fit.');
    guard();
    const action=el('Method').value;
    message('Checking local engines…');
    while(!(await call('cad_setup',{})).structuredContent.ready)message('Installing local engines…');
    message('Searching, testing and slicing. This can take several minutes.');
    await display(await invoke({action,brief}));
  });
  el('Brief').oninput=()=>{el('Result').hidden=true;};
  bind('Load',async()=>display(await invoke({action:'recall',proposal:el('Key').value.trim()})));
  bind('Back',async()=>display(await invoke({action:'recall',proposal:study.revisionOf.proposal})));
  bind('Revise',async()=>{
    const critique=el('Note').value.trim();
    check(critique.length>=8,'Describe what to improve in this view.');
    message('Rebuilding with the same fit and position checks…');
    await display(await invoke({action:'refine',...choice(),critique,change:el('Change').value}));
  });
  bind('Zip',async()=>{
    const pick=choice().pick;
    message(await packageDownload({title:'Concept '+(pick+1),mechanism:study.candidates[pick]}));
  });
  bind('Save',async()=>{
    guard();
    const model=study.project&&choice().pick===study.preferred?
      (await call('design_model',{action:'open',project:study.project,revision:study.revision})).structuredContent:
      await invoke({action:'adopt',...choice(),title:el('Title').value.trim()||'Product study'});
    await open(model);
    panel.close();
  });
}
