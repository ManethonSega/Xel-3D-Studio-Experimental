"""Windows-only replay, independent scoring, physical model checks and publication."""
from core6 import *
from designs import briefs,picture,accepted
from search6 import trial,STEPS
from models6 import render_job,assess
from publish6 import publish
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import zipfile,random,subprocess,csv
from collections import Counter
import statistics

RUN='53289157376-1'
BASE=ROOT/'results'/'E6'
PRIOR=BASE/RUN
RAW=PRIOR

def read(f):
    return json.loads(f.read_text(encoding='utf8'))

def manifests():
    rows=[]
    for folder in sorted(BASE.iterdir()):
        if not (folder/'run.json').is_file():continue
        files=sorted((f for f in folder.rglob('*') if f.is_file() and f.name!='SHA256SUMS'),key=lambda f:f.as_posix())
        content=''.join(f'{sha(f.read_bytes())}  {f.relative_to(folder).as_posix()}\n' for f in files)
        check(content==(folder/'SHA256SUMS').read_text(encoding='utf8'),'archive checksum')
        rows.append(dict(folder=folder.name,files=len(files),**read(folder/'run.json')))
    g=BASE/'53289398195-1'
    guard=read(g/'guards.json')
    check(read(g/'run.json')['STATUS']=='success' and len(guard['models'])==len(guard['rejected'])==6 and guard['invalid_neck_rejected'],'geometry guards')
    state=read(PRIOR/'run.json')
    machine=read(RAW/'host.json')
    check(state['STATUS']=='success' and state['LANE']=='search6' and machine['os'].startswith('Windows')
          and machine['sha']==state['GITHUB_SHA'] and machine['run']==state['GITHUB_RUN_ID'],'source platform')
    for f in ['core6','search6','designs','compile6']:
        path='e6/'+f+'.py'
        check(subprocess.check_output(['git','show',machine['sha']+':'+path])==(ROOT/path).read_bytes(),'changed inputs')
    check(len(read(RAW/'probes.json'))==20*6,'probes')
    return rows

def independent(a,b):
    # Recompute using pixel counts and absolute differences, separately from all six paths.
    d=np.abs(a.astype(np.int16)-b.astype(np.int16))
    total=int(a.sum()+b.sum())
    mismatches=int(d.sum())
    iou=round((total-mismatches)/(total+mismatches),5)
    errors=[round(int(t.sum())/2025,5) for strip in np.vsplit(d,4) for t in np.hsplit(strip,4)]
    return iou,errors,round(iou-.25*max(errors),6)

def verify(cases):
    metadata=manifests()
    check(read(RAW/'briefs.json')==json.loads(json.dumps([asdict(c) for c in cases])),'case inputs')
    mapping=read(RAW/'map.json')
    keys={(v['case'],v['mode'],v['kernel']):v['sha'] for v in mapping}
    check(len(keys)==len(mapping)==len(cases)*2*6,'trace count')
    traces={}
    imgs={}
    with zipfile.ZipFile(RAW/'traces.zip') as archive:
        for i,c in enumerate(cases):
            target=picture(c.family,c.art) if c.art else None
            if target is not None:imgs[key(target)]=np.packbits(target).tobytes()
            for mode in ('critic','random'):
                names={keys[c.code,mode,k] for k in LANGS}
                check(len(names)==1,'adapter mismatch')
                h=next(iter(names))
                blob=archive.read(h+'.json')
                check(h==sha(blob),'invalid trace')
                recorded=json.loads(blob)
                result,_=trial(c.family,c.initial,target,independent,mode,61000+i,imgs)
                check(result==recorded,'independent trace mismatch')
                previous=result['initial']['score']
                for entry in result['rounds']:
                    check(len(entry['attempts'])==9,'candidate budget')
                    choice=next(v for v in result['all'] if v['q']==entry['winner'])
                    check(choice['score']>=previous,'bad acceptance')
                    previous=choice['score']
                if c.control:check(tuple(result['final']['q'])==c.initial,'control drift')
                traces[c.code,mode]=result
    with zipfile.ZipFile(RAW/'masks.zip') as archive:
        check(len(archive.namelist())==len(imgs),'mask coverage')
        for h,mask in imgs.items():check(archive.read(h+'.bin')==mask,'changed mask')
    times=read(RAW/'timings.json')
    check(Counter((r['turn'],r['kernel']) for r in times)==Counter((n,k) for k in LANGS for n in range(4)),'schedule')
    for row in times:
        check(row['ms']>row['score_ms']>0 and abs(row['ms']-sum(v['ms'] for v in row['cases']))<1e-6,'time total')
        for c,r in zip(cases,row['cases'],strict=True):
            check(c.code==r['case'] and r['sha']==keys[c.code,'critic',row['kernel']],'timed outcome')
    return traces,times,metadata,len(imgs)

def main():
    save('host',host())
    cases=list(briefs())
    traces,times,metadata,n_masks=verify(cases)
    print('Independent replay complete',n_masks,flush=True)
    jobs={}
    links={}
    for c in cases:
        choices=dict(before=c.initial,after=traces[c.code,'critic']['final']['q'],
                     random=traces[c.code,'random']['final']['q'])
        if c.art:choices['target']=c.art
        links[c.code]={}
        for role,q in choices.items():
            name=c.family+'-'+sha(json.dumps(list(q)).encode())[:16]
            path=OUT/'models'/name
            item=(c.family,tuple(q),c.colour,path)
            check(jobs.setdefault(name,item)==item,'model key')
            links[c.code][role]=name
    save('links',links)
    solids={}
    with ProcessPoolExecutor(2) as pool:
        for name,meta in zip(jobs,pool.map(render_job,jobs.values()),strict=True):
            solids[name]=meta
            print(name,round(meta['volume_mm3'],3),flush=True)
    save('solids',solids)
    rows=[]
    for c in cases:
        images={role:OUT/'models'/name for role,name in links[c.code].items()}
        metrics={role:assess(images[role],images.get('target')) for role in ['before','after','random']}
        rows.append(dict(case=c.code,mode=c.mode,family=c.family,control=c.control,views=metrics,
                         error={k:float(np.mean([m['contour_px'] for m in v])) for k,v in metrics.items()}))
    save('assessment',rows)
    publish(cases,traces,times,metadata,links,rows,n_masks,solids,RUN)

if __name__=='__main__':main()
