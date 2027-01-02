"""Read-only replay of E4 raw trials and every archived STEP object."""
import hashlib, subprocess, zipfile, tempfile, json
from protocol import e, np, archived, ROOT, HOSTS, TESTS, SEED, check_sweep, cover, Path
from experiment import specimens
from compare import independent_front
from models import produce
from physical import measurements,controls

BASE=ROOT/'results'/'E4'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
digest=lambda b:hashlib.sha256(b).hexdigest()
check=e.check

def archive(lane,identifier):
    folder=BASE/identifier
    info=read(folder/'run.json')
    sha=info['GITHUB_SHA']
    check(identifier==info['GITHUB_RUN_ID']+'-'+info['GITHUB_RUN_ATTEMPT'] and
          info['LANE']==lane and info['STATUS']=='success','incomplete archive')
    for f in ['e4/protocol.py','e4/'+lane+'.py']+(['e4/coupons.csv'] if lane=='experiment' else []):
        check((ROOT/f).read_bytes()==subprocess.check_output(['git','show',sha+':'+f]),'source mismatch')
    files=sorted(p for p in folder.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
    actual=''.join(f'{digest(p.read_bytes())}  {p.relative_to(folder)}\n' for p in files)
    check(actual==(folder/'SHA256SUMS').read_text(),'archive digest mismatch')
    for system in HOSTS:
        d=folder/(lane+'-'+system)
        h=read(d/'host.json')
        check(h['sha']==sha and h['run']==info['GITHUB_RUN_ID'] and len(h['affinity'])==2,'host provenance')
        check(('Windows' if system==HOSTS[0] else 'Linux') in h['os'],'platform')
        check((d/'commit.txt').read_text().splitlines()[0]==sha,'checkout')
    return folder,len(files)

def load_np(path):
    with np.load(path,allow_pickle=False) as rec:
        return {key:rec[key] for key in rec}

def reference():
    prior=archived()
    check(prior==archived(HOSTS[0]),'input host difference')
    data={}
    for task,a in prior.items():
        q,v,valid,f,p,_,_=e.search(task,'ref',None,SEED)
        check(np.array_equal(f,independent_front(v)),'frontier')
        check(p==a['fixed'] and cover(task,v,f)==a['mixed'] and e.digest(q)==a['candidates'],'selection')
        u=q[a['ids']]
        check(u.tolist()==a['params'],'E3 identity')
        data[task]=dict(genes=q,metrics=v,feasible=valid,front=f,dense=e.evaluate(task,u,'ref',None,True),
                        **TESTS[task](u,'ref',None))
        check((data[task]['dense'][:,4:]>=-1.e-7).all(),'nominal constraints')
    ids,b,h,f,d,x,mod,fit=specimens()
    for i,name in enumerate(ids):
        mask=(ids!=name)&(d<=10)&np.char.startswith(ids,name[0])
        beta=np.linalg.lstsq(x[mask,None],d[mask],rcond=None)[0][0]
        np.testing.assert_allclose(1/beta,mod[i],rtol=1.e-11)
    data['arm']['coupons']=np.column_stack([x/2150.,x/mod])
    return prior,data

def compare_arrays(record,reference,fields):
    error=0.
    for field in fields:
        a,b=record[field],reference[field]
        check(a.shape==b.shape and np.isfinite(a).all(),field)
        if b.dtype.kind in 'iu':
            check(np.array_equal(a,b),field)
        else:
            diff=float(abs(a-b).max())
            check(diff<1e-7,(field,diff))
            error=max(error,diff)
    return error

def recheck_trial(folder,prior,refs):
    rows=read(folder/'trials.json')
    expected={(turn,k,t) for turn in range(4) for k in e.LANGS for t in e.TASKS}
    verified={}
    count=0
    peak=0.
    check(len(read(folder/'rejected.json'))==6,'stale controls')
    check(read(folder/'finalists.json')==prior,'inputs')
    for actual,expected in zip(read(folder/'calibration.json'),specimens()[-1],strict=True):
        check(abs(actual.pop('E_MPa')-expected.pop('E_MPa'))<1.e-9 and actual==expected,'calibration')
    for task in e.TASKS:
        gold=load_np(folder/(task+'-reference.npz'))
        compare_arrays(gold,refs[task],set(refs[task])-{'dense','coupons'})
    with zipfile.ZipFile(folder/'models.zip') as store, tempfile.TemporaryDirectory() as work:
        for r in rows:
            turn,k,t=r['round'],r['lang'],r['task']
            expected.remove((turn,k,t))
            a=prior[t]
            check(r['file']==f'{turn}-{k}-{t}.npz' and r['mixed']==a['mixed'] and
                  r['audit']['picks']==a['fixed'],'trial')
            raw=load_np(folder/r['file'])
            ref=refs[t]
            peak=max(peak,compare_arrays(raw,ref,ref))
            check_sweep(raw,{field:ref[field] for field in ('inputs','values','margins')})
            check((raw['margins'].min(axis=1)>=-1e-7).tolist()==(ref['margins'].min(axis=1)>=-1e-7).tolist(),'decisions')
            valid,front,picks=e.decide(t,raw['metrics'])
            check(np.array_equal(valid,raw['feasible']) and np.array_equal(front,raw['front']) and
                  picks==a['fixed'] and cover(t,raw['metrics'],front)==a['mixed'],'regenerated selection')
            check(abs(r['ms']-sum([r['search_ms'],r['check_ms'],r['sweep']['ms'],r['coupon_ms'],
                                   r['cad']['new']['clock']['ms']]))<1e-7 and r['ms']>0,'timing')
            for phase in ('new','repeat','edit'):
                cell=r['cad'][phase]
                check(len(cell['records'])==len(cell['sha256'])==5,'model count')
                for i,(sha,stats) in enumerate(zip(cell['sha256'],cell['records'])):
                    edit=phase=='edit' and i==0
                    reused=phase!='new' and not edit
                    check(stats['reused']==reused and (not reused or sha==r['cad']['new']['sha256'][i]),'reuse')
                    q=raw['genes'][a['mixed'][i]].tolist()
                    key=(t,tuple(q),edit)
                    if sha not in verified:
                        blob=store.read(sha+'.step')
                        check(digest(blob)==sha,'model bytes')
                        result,_=produce((t,q,edit,Path(work)/'check.step',blob))
                        verified[sha]=(key,result)
                    label,meta=verified[sha]
                    check(label==key and meta['bytes']==stats['bytes'] and
                          abs(meta['volume']-stats['volume'])<.0001,'model mismatch')
                    count+=1
        check(set(store.namelist())=={s+'.step' for s in verified},'unmapped STEP')
    check(not expected and count==1080,'incomplete matrix')
    return rows,dict(max_difference=peak,step_records=count,unique_steps=len(verified))

def mechanics(folder,prior,refs):
    controls=read(folder/'pure_bending.json')
    check(len(controls)==5 and all(abs(x['moment_rotation']/x['expected']-1)<1.e-8 for x in controls),'patch')
    rows=read(folder/'elastic.json')
    check([r['id'] for r in rows]==prior['arm']['ids'],'missing mesh')
    for j,r in enumerate(rows):
        check(r['params']==prior['arm']['params'][j],'different arm')
        np.testing.assert_allclose(r['beam_mm'],refs['arm']['values'][j*54,:2],atol=1.e-10)
        check([s['level'] for s in r['meshes']]==[1,2,4],'refinement')
        for s in r['meshes']:
            raw=load_np(folder/f"arm-{r['id']}-{s['level']}.npz")
            check(s['residual']<1.e-6 and np.max(abs(raw['balance']))<1.e-5 and
                  np.isfinite(raw['nodal_mm']).all(),'FE residual')
            np.testing.assert_allclose((raw['loads'].T@raw['tip']),raw['work'],atol=1.e-10)
            np.testing.assert_allclose([raw['tip'][1,0]-5*raw['tip'][3,0],raw['tip'][0,1]+5*raw['tip'][4,1]],
                                       s['tip_mm'],atol=1.e-10)
        mid,fine=[np.array(s['tip_mm']) for s in r['meshes'][1:]]
        np.testing.assert_allclose(r['change_pct'],100*abs(fine-mid)/fine,atol=1e-8)
        np.testing.assert_allclose(r['beam_error_pct'],100*(r['beam_mm']/fine-1),atol=1e-8)
    motion=load_np(folder/'resolution.npz')
    np.testing.assert_allclose(motion['257'],refs['motion']['values'],atol=1.e-8,rtol=0)
    check(set(motion)=={'65','257','1025','4097'},'pose counts')
    return rows,motion

def validate(runs):
    prior,refs=reference()
    paths={}
    stats={}
    for lane,identifier in runs.items():
        paths[lane],stats[lane]=archive(lane,identifier)
    result={}
    for host in HOSTS:
        d=paths['experiment']/('experiment-'+host)
        trials,stats[host]=recheck_trial(d,prior,refs)
        fe,motion=mechanics(paths['elastic']/('elastic-'+host),prior,refs)
        result[host]=dict(trials=trials,fe=fe,motion=motion,host=read(d/'host.json'))
        print(host,stats[host],flush=True)
    a,b=result.values()
    for i,j in zip(a['fe'],b['fe']):
        np.testing.assert_allclose([s['tip_mm'] for s in i['meshes']],[s['tip_mm'] for s in j['meshes']],rtol=1e-7)
    compare_arrays(a['motion'],b['motion'],a['motion'])
    nominal={(t,i):refs[t]['values'].reshape(len(a['ids']),-1,refs[t]['values'].shape[1])[j,0]
             for t,a in prior.items() for j,i in enumerate(a['ids'])}
    stats['measurement_controls']=controls()
    return prior,refs,result,stats,measurements(nominal)
