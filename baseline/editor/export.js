import { check, encode } from './geometry.js';
import html from './export.html';
import css from './export.css';

const sheet=document.createElement('style');
sheet.textContent=css;
document.head.append(sheet);
const dialog=document.createElement('dialog');
dialog.id='saveDialog';
dialog.setAttribute('aria-labelledby','saveTitle');
dialog.setAttribute('aria-describedby','saveDetail');
dialog.innerHTML=html;
document.body.append(dialog);
const el=id=>document.getElementById('save'+id);
const browser=window.xelBrowser;
const receiver=window.xelStandalone?'browser':'ChatGPT';
if(browser){
  el('Host').className='primary';
  if(window.xelStandalone)el('Host').textContent='Download';
}
const mime={png:'image/png',step:'model/step',stl:'model/stl',json:'application/json','3mf':'model/3mf',zip:'application/zip'};
const kind={manufacturing:'Manufacturing ZIP',checked:'Checked STEP',whole:'Full model STL',plates:'Build plates',manifest:'Plate manifest',view:'Snapshot',analysis:'Structural report',changes:'Design changes'};
const clean=s=>s.normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^a-zA-Z0-9]+/g,'-').replace(/^-+|-+$/g,'');
function filename(m,name,ext){
  const title=clean((m.title||'').split(/\s+[-–—]\s+/)[0]).slice(0,40).replace(/-+$/,'')||'Xel';
  const rev=m.revision?'-R'+m.revision:'';
  const suffix=['manufacturing','checked','whole','calibration'].includes(name)?'':'-'+clean(name).slice(-48);
  return title+rev+suffix+'.'+ext;
}
const size=n=>n>=1048576?(n/1048576).toFixed(2)+' MiB':n>=1024?(n/1024).toFixed(1)+' KiB':n+' B';
const invoke=async(action,args)=>(await call('export_file',{action,...args}))._meta;
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
function progress(label,n,total){
  el('Stage').textContent=label;
  el('Size').textContent=total?(n===total?size(total):size(n)+' / '+size(total)):'';
  if(total){el('Bar').max=total;el('Bar').value=n}
  else el('Bar').removeAttribute('value');
}
export async function download(m,name,source,ext){
  check(!dialog.open,'Finish the current export first.');
  const file=filename(m,name,ext);
  const title=kind[name]||ext.toUpperCase()+' export';
  el('Kind').textContent=title+(m.revision?' · R'+m.revision:'');
  el('Name').textContent=file;
  el('Path').value='';
  el('Location').hidden=true;
  let bytes,hash,active,action,resolve,summary='Export cancelled';
  const closed=new Promise(done=>{resolve=done});
  function display(state,heading,detail,buttons){
    dialog.dataset.state=state;
    el('Title').textContent=heading;
    el('Detail').textContent=detail;
    el('Alert').textContent='';
    for(const id of ['Local','Host','Close','Retry','Folder']){
      el(id).hidden=!buttons.includes(id)||(browser&&id==='Local')||(id==='Host'&&!caps.downloadFile);
    }
    el('Close').textContent=state==='ready'?'Cancel':'Close';
    el('Bar').hidden=['failed','cancelled','host'].includes(state);
    if(dialog.open)dialog.querySelector('button.primary:not([hidden]),button:not([hidden])')?.focus();
  }
  function finish(){
    if(el('Close').hidden)return;
    dialog.close();
    for(const id of ['Local','Host','Close','Retry','Folder'])el(id).onclick=null;
    dialog.oncancel=null;
    resolve(summary);
  }
  dialog.oncancel=e=>{e.preventDefault();finish()};
  el('Close').onclick=finish;
  async function attempt(fn){
    action=fn;
    try{await fn()}
    catch(e){
      if(active){try{await invoke('abandon',{id:active})}catch{} active=null}
      el('Retry').textContent='Retry';
      summary='Export not confirmed';
      display('failed','Export not confirmed','Retry using the same revision, or choose another save method.',
        ['Close','Retry',...(bytes&&hash?[fn===host?'Local':'Host']:[])]);
      progress('Export interrupted');
      el('Alert').textContent=e.message||'The file could not be saved.';
    }
  }
  async function prepare(){
    display('preparing','Preparing export','Checking the file before saving.',[]);
    hash=null;bytes=null;
    progress('Preparing file');
    if(!dialog.open)dialog.showModal();
    await delay(0);
    bytes=typeof source==='function'?await source(progress):source;
    check(bytes instanceof Uint8Array && bytes.length,'This export is empty.');
    progress('Checking file integrity');
    const digest=new Uint8Array(await crypto.subtle.digest('SHA-256',bytes));
    hash=Array.from(digest,b=>b.toString(16).padStart(2,'0')).join('');
    if(name==='manufacturing' && hash!==m.mechanism.archiveHash){hash=null;throw Error('The saved assembly package is damaged.')}
    progress('File prepared',bytes.length,bytes.length);
    if(browser)check(caps.downloadFile,'This host has downloads disabled. Open the project in Xel standalone to export.');
    display('ready','Save your file',browser?'Download the file through your '+receiver+'.':'Choose Save As to select a folder and verify the saved file on this PC.',['Local','Host','Close']);
    el(browser?'Host':'Local').focus();
  }
  async function local(){
    display('transfer','Saving locally','Transferring the prepared file to Xel on this PC.',[]);
    progress('Transferring',0,bytes.length);
    const {id}=await invoke('begin',{name:file,size:bytes.length,hash});
    active=id;
    for(let offset=0;offset<bytes.length;){
      const piece=bytes.subarray(offset,offset+196608);
      const ack=await invoke('chunk',{id,offset,blob:encode(piece)});
      offset+=piece.length;
      check(ack.done===offset,'The transfer was interrupted.');
      progress('Transferring',offset,bytes.length);
    }
    display('choosing','Choose a location','Select a folder and filename in the system Save As window. Check behind ChatGPT if needed.',[]);
    progress('Waiting for Save As');
    let job=await invoke('save',{id});
    const started=Date.now();
    while(['choosing','writing','verifying'].includes(job.state)){
      if(job.state!=='choosing'){
        const verify=job.state==='verifying';
        display(job.state,verify?'Verifying saved file':'Writing file',job.path||file,[]);
        progress(verify?'Reading back':'Writing',job.done,job.size);
      }else if(Date.now()-started>15000){
        // A non-interactive desktop session may never show its dialog.
        el('Retry').hidden=false;
        el('Retry').textContent='Stop waiting';
      }
      await delay(200);
      job=await invoke('status',{id});
    }
    active=null;
    el('Retry').textContent='Retry';
    if(job.state==='cancelled'){
      summary='Save cancelled';
      display('cancelled','Save cancelled','No file was saved. You can choose another location.',['Retry','Host','Close']);
      progress('Cancelled');
      return;
    }
    check(job.state==='saved' && job.path && job.done===bytes.length,job.message||'The system did not confirm the save.');
    summary='Saved and verified · '+job.path;
    el('Path').value=job.path;
    el('Location').hidden=false;
    progress('Verified',bytes.length,bytes.length);
    display('saved','Saved and verified','The file on disk matches the prepared export.',['Folder','Close']);
    el('Folder').onclick=async()=>{
      try{await invoke('folder',{id});el('Alert').textContent=''}
      catch(e){el('Alert').textContent=e.message;el('Path').select()}
    };
    el('Folder').focus();
  }
  async function host(){
    display('sending',browser?'Download':'ChatGPT download',browser?'Check your downloads for this file.':'Confirm the download in ChatGPT. Save As is available if you need a verified path.',[]);
    progress('Waiting for '+receiver);
    await rpc('ui/download-file',{contents:[{type:'resource',resource:{uri:'file:///'+file,mimeType:mime[ext],blob:encode(bytes)}}]});
    summary=ext.toUpperCase()+' download accepted by '+receiver+' · location unconfirmed';
    progress('Sent to '+receiver,bytes.length,bytes.length);
    display('host','Download requested',browser?'Check Downloads for the filename above.':'ChatGPT did not confirm a folder or file on disk. Search Downloads for the filename above, or use Save As for a verified copy.',['Local','Close']);
    el('Close').focus();
  }
  el('Retry').onclick=async()=>{
    if(dialog.dataset.state==='choosing'){
      el('Retry').hidden=true;
      try{await invoke('abandon',{id:active})}catch{}
      return;
    }
    await attempt(action);
  };
  el('Host').onclick=()=>attempt(host);
  el('Local').onclick=()=>attempt(local);
  await attempt(prepare);
  return closed;
}
window.exportCalibration=async(info,title,revision,piece)=>{
  const data=Uint8Array.from(atob(info.blob),c=>c.charCodeAt(0));
  return download({title,revision},piece==='part'?'calibration':piece,data,'step');
};
