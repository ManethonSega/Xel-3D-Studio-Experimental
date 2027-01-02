"""Reopen the measured E5 artifacts and validate the cross-platform comparison."""
from pathlib import Path
import sys,hashlib,subprocess,tempfile,zipfile,json
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'e5')]
from e5 import paired as p
from solver import np,e,fit,factors,correct,one_reading
from protocol import HOSTS,archived,cover
from experiment import specimens
from compare import independent_front
from models import produce

BASE=ROOT/'results'/'E5'
RUNS={'holdout':'53284601837-1','refine':'53285134780-1','bench':'53285859464-1'}
FROZEN='19541113f3e59eca21a492096cf51ab3d5bb068f'
check=e.check
def read(path):
    return json.loads(path.read_text(encoding='utf8'))

def digest(blob):
    return hashlib.sha256(blob).hexdigest()

def arrays(path):
    with np.load(path,allow_pickle=False) as rec:
        return {key:rec[key] for key in rec}

def verify_source(rev,files):
    for name in files:
        f='e5/'+name
        check((ROOT/f).read_bytes()==subprocess.check_output(['git','show',rev+':'+f]),('input changed',f))

def manifest(folder):
    files=sorted(f for f in folder.rglob('*') if f.is_file() and f.name!='SHA256SUMS')
    actual=''.join(f'{digest(f.read_bytes())}  {f.relative_to(folder)}\n' for f in files)
    check(actual==(folder/'SHA256SUMS').read_text(),('manifest',folder))
    state=read(folder/'run.json')
    check(state['GITHUB_RUN_ID']+'-'+state['GITHUB_RUN_ATTEMPT']==folder.name,'provenance')
    return dict(files=len(files),**state)

def sources():
    verify_source(FROZEN,['solver.py','plan.md'])
    evidence={d.name:manifest(d) for d in sorted(BASE.iterdir()) if (d/'run.json').is_file()}
    for lane,run in RUNS.items():
        info=evidence[run]
        check(info['STATUS']=='success' and info['LANE']==lane,'incomplete attempt')
        files=['holdout.py']
        if lane=='bench':files+=['paired.py','pipeline.py','solver.py','linear.py']
        if lane=='refine':files+=['refine.py']
        verify_source(info['GITHUB_SHA'],files)
        for host in HOSTS:
            path=BASE/run/(lane+'-'+host)
            machine=read(path/'host.json')
            check(machine['sha']==info['GITHUB_SHA']==(path/'commit.txt').read_text().splitlines()[0] and
                  machine['run']==info['GITHUB_RUN_ID'] and len(machine['affinity'])==2,'checkout')
            check(('Windows' if host==HOSTS[0] else 'Linux') in machine['os'],'host')
    return evidence

def mechanics(hold,refine):
    records=read(hold/'holdout.json')
    finer=read(refine/'refine.json')
    qs=p.designs()
    check(qs==read(hold/'designs.json') and len(set(map(tuple,qs)))==15,'test inputs')
    check(not set(map(tuple,qs)).intersection(map(tuple,archived()['arm']['params'])),'training leak')
    check(np.bincount(np.array(qs)[:,0]).tolist()==[3]*5,'strata')
    out=[]
    peak=0.
    for i,(q,r,s) in enumerate(zip(qs,records,finer,strict=True)):
        name=f'H{i:02}'
        check(q==r['params']==s['params'] and r['id']==name==s['id'],'design ID')
        check([t['level'] for t in r['meshes']]==[1,2,4] and [t['level'] for t in s['meshes']]==[4,8],'levels')
        for folder,entry in [(hold,r),(refine,s)]:
            for m in entry['meshes']:
                raw=arrays(folder/f"{name}-{m['level']}.npz")
                u=raw['nodal_mm']
                check(np.isfinite(u).all() and np.max(abs(u[0]))<1.e-10 and
                      np.max(m['residual'])<1.e-5 and (np.array(m['tip_mm'])>0).all(),'fields')
                if folder==hold:
                    check(abs(raw['balance']).max()<1.e-5,'balance')
                    np.testing.assert_allclose(raw['loads'].T@raw['tip'],raw['work'],atol=1.e-9)
                    tip=raw['work'].diagonal()[:2]/[12.,6.]
                else:
                    # Recover displacement and rotation from the stored rigid plane, not the summary.
                    tip=[]
                    for axis,j in [(1,0),(0,1)]:
                        coords=raw['xy'][:,axis]
                        uz=u[-1,:,2,j]
                        slope=coords@uz/(coords@coords)
                        np.testing.assert_allclose(slope*coords,uz,atol=1e-10)
                        tip.append(u[-1,:,axis,j].mean()-5*slope)
                np.testing.assert_allclose(tip,m['tip_mm'],atol=1.e-9,rtol=0)
        a=np.array([v['tip_mm'] for v in r['meshes']])
        b=np.array([v['tip_mm'] for v in s['meshes']])
        peak=max(peak,float(abs(b[0]/a[-1]-1).max()))
        check(peak<1.e-7 and np.all(np.diff(np.vstack([a,b[-1]]),axis=0)>-1.e-8),'refinement')
        out.append(np.vstack([a,b[-1]]))
    return np.array(out),peak

def predictions(folder,beta):
    q=np.array(p.designs())
    ref=p.prediction_set(q,'ref',None,beta)
    stored={}
    for k in e.LANGS:
        trial=arrays(folder/f'predictions-{k}.npz')
        p.compare(trial,ref)
        check(trial['elapsed_ms']>0,'prediction timer')
        stored[k]=np.stack([trial['metrics'][:,1:3],trial['updated']])
    return stored

def check_scaling(folder):
    # Compare each direct and scaled response with a third, independent evaluation.
    peak=0.
    for k in e.LANGS:
        saved=arrays(folder/f'linearity-{k}.npz')
        check(saved['inputs'].shape==(256,4),'probe count')
        h,d,F,E=saved['inputs'].T
        from protocol import bending
        exact=bending('ref',None,80.,h,d,F,E)
        for field in ['direct','scaled']:
            np.testing.assert_allclose(saved[field],exact,rtol=1.e-10,atol=1.e-10)
            peak=max(peak,float(abs(saved[field]-exact).max()))
    return dict(count=256*len(e.LANGS),max_difference=peak)

def numeric_checks(raw,task,a,ref,extra,mode):
    target=ref if mode=='E4' else dict(**ref,**extra)
    peak=p.compare(raw,target)
    valid,front,chosen=e.decide(task,raw['metrics'])
    check(np.array_equal(valid,raw['feasible']) and np.array_equal(front,raw['front']) and
          chosen==a['fixed'] and cover(task,raw['metrics'],front)==a['mixed'],'fresh choice')
    if mode=='E5' and task=='motion':
        spec=raw['inputs']
        check(raw['distinct'].tolist()==[len(np.unique(spec[:,:4],axis=0)),
              len(np.unique(spec[:,[1,4,5]],axis=0))],'dependency keys')
    if mode=='E5' and task=='vessel':
        # Independently integrate the full 17-point perturbed profile at each recovered root.
        for column,goal in enumerate([85.,85.5]):
            r=raw['inputs'][::9,3:]+raw['radial_band'][:,column,None]
            z=raw['inputs'][::9,2,None]*np.linspace(0,1,17)
            np.testing.assert_allclose(e.integral('ref',None,r,z)/1000,goal,atol=1.e-9,rtol=0)
        check(raw['minimum_span_ml'].min()>.5,'radius bound')
    return peak

def benchmark(folder,prior,gold,extra):
    rows=read(folder/'trials.json')
    check(len(read(folder/'rejected.json'))==6,'stale model controls')
    check(read(folder/'finalists.json')==prior,'prior choices')
    fit_data=read(folder/'fit.json')
    for key,value in fit().items():
        np.testing.assert_allclose(fit_data[key],value,atol=1.e-9,rtol=0)
    for t in e.TASKS:
        p.compare(arrays(folder/(t+'-reference.npz')),dict(**gold[t],**extra[t]))
    checked={}
    loaded={}
    records=0
    peak=0.
    with zipfile.ZipFile(folder/'models.zip') as archive,tempfile.TemporaryDirectory() as tmp:
        for r,(turn,k,mode) in zip(rows,p.schedule(),strict=True):
            check((r['turn'],r['lang'],r['mode'])==(turn,k,mode) and 0<r['ms']<1.e6,'schedule')
            for task,a in prior.items():
                cell=r['tasks'][task]
                check(cell['mixed']==a['mixed'] and cell['fixed']==a['fixed'],'shortlist')
                sha=cell['npz']
                if sha not in loaded:
                    path=folder/'arrays'/(sha+'.npz')
                    check(digest(path.read_bytes())==sha,'numerical archive address')
                    raw=arrays(path)
                    peak=max(peak,numeric_checks(raw,task,a,gold[task],extra[task],mode))
                    loaded[sha]=(task,mode)
                check(loaded[sha]==(task,mode),'array association')
                for phase in (['new','repeat','edit'] if turn==1 else ['new']):
                    batch=cell if phase=='new' else cell[phase]
                    check(len(batch['records'])==len(batch['sha256'])==5,'missing model')
                    for j,(meta,key) in enumerate(zip(batch['records'],batch['sha256'])):
                        changed=phase=='edit' and j==0
                        reused=phase!='new' and not changed
                        check(meta['reused']==reused and (not reused or cell['sha256'][j]==key),'cache use')
                        q=gold[task]['genes'][a['mixed'][j]].tolist()
                        identity=(task,tuple(q),changed)
                        if key not in checked:
                            blob=archive.read(key+'.step')
                            check(digest(blob)==key,'model content')
                            obj,_=produce((task,q,changed,Path(tmp)/'model.step',blob))
                            checked[key]=(identity,obj)
                        label,obj=checked[key]
                        check(label==identity and meta['bytes']==obj['bytes'] and
                              abs(meta['volume']-obj['volume'])<.0001,'model mismatch')
                        records+=1
        check(set(archive.namelist())=={s+'.step' for s in checked},'extra STEP')
        check({s.stem for s in (folder/'arrays').glob('*.npz')}==set(loaded),'extra NPZ')
    return rows,dict(records=records,reopened=len(checked),arrays=len(loaded),max_difference=peak)

def validate():
    info=sources()
    prior=archived()
    check(prior==archived(HOSTS[0]),'input host difference')
    gold=p.reference(prior)
    for t in e.TASKS:
        check(np.array_equal(independent_front(gold[t]['metrics']),gold[t]['front']),'Pareto')
    beta=fit()['beta']
    _,_,_,f,y,*_=specimens()
    extra={'arm':dict(**correct(gold['arm'],beta),first_reading=one_reading(f,y)),
           'vessel':p.capacity(gold['vessel']),'motion':{}}
    data={}
    for host in HOSTS:
        folders={lane:BASE/run/(lane+'-'+host) for lane,run in RUNS.items()}
        fe,peak=mechanics(folders['holdout'],folders['refine'])
        predictions_by_kernel=predictions(folders['bench'],beta)
        rows,checklist=benchmark(folders['bench'],prior,gold,extra)
        checklist['linearity']=check_scaling(folders['bench'])
        data[host]=dict(fe=fe,domain_error=peak,pred=predictions_by_kernel,rows=rows,stats=checklist,
                        host=read(folders['bench']/'host.json'))
        print(host,checklist,flush=True)
    a,b=data.values()
    np.testing.assert_allclose(a['fe'],b['fe'],rtol=1e-7,atol=1e-10)
    for k in e.LANGS:
        np.testing.assert_allclose(a['pred'][k],b['pred'][k],rtol=0,atol=1e-8)
    return prior,gold,extra,data,info
