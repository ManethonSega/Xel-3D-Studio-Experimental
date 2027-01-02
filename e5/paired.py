"""E5 target and E4 control. Both build and inspect the same 15 fresh models."""
import random,zipfile,tempfile,hashlib,io,json,os
from solver import np,e,ROOT,fit,correct,factors,one_reading
import sys
sys.path.insert(0,str(ROOT))
from e5.pipeline import fresh,capacity
from e5.linear import probe,arm_batch
from protocol import archived,SEED,TESTS,cover,SYSTEM
from experiment import specimens,wake,cf,mp,Path,sample
from models import render,negative_controls
from holdout import designs

REPS=6
VARIANTS=('E4','E5')
def schedule():
    for turn in range(REPS+1):
        order=list(e.LANGS)
        random.Random(5431+turn).shuffle(order)
        for k in order:
            variants=VARIANTS if (turn+e.LANGS.index(k))%2 else VARIANTS[::-1]
            for mode in variants:
                yield turn,k,mode

def reference(prior):
    base={}
    for task,a in prior.items():
        q,v,valid,f,picks,_,_=e.search(task,'ref',None,SEED)
        e.check(e.digest(q)==a['candidates'] and picks==a['fixed'] and cover(task,v,f)==a['mixed'] and
                q[a['ids']].tolist()==a['params'],'E3 identity')
        sub=q[a['ids']]
        base[task]=dict(genes=q,metrics=v,feasible=valid,front=f,dense=e.evaluate(task,sub,'ref',None,True),
                        **TESTS[task](sub,'ref',None))
    _,_,_,f,y,x,mod,_=specimens()
    base['arm']['coupons']=np.column_stack([x/2150.,x/mod])
    return base

def compare(raw,gold):
    peak=0.
    for field,ref in gold.items():
        a=raw[field]
        e.check(a.shape==ref.shape and np.isfinite(a).all(),field)
        diff=float(np.max(abs(a-ref)))
        e.check(diff<1e-7,(field,diff))
        peak=max(peak,diff)
        if 'margins' in field:
            e.check(np.array_equal(a>=-1.e-7,ref>=-1.e-7),'decision change across adapters')
    return peak

def prediction_set(q,k,m,beta):
    values=e.evaluate('arm',q,k,m) if k=='ref' else arm_batch(q,k,m)
    scale=factors(q,beta)
    return dict(params=q,metrics=values,factors=scale,updated=values[:,1:3]*scale)

def store_arrays(raw):
    buf=io.BytesIO()
    np.savez_compressed(buf,**raw)
    blob=buf.getvalue()
    sha=hashlib.sha256(blob).hexdigest()
    p=e.OUT/'arrays'/(sha+'.npz')
    if not p.exists():p.write_bytes(blob)
    return sha

def run(pool,folder,z):
    prior=archived()
    e.save('finalists',prior)
    params=fit()
    beta=params['beta']
    e.save('fit',params)
    methods={k:e.method(k) for k in e.LANGS}
    data=specimens()
    gold=reference(prior)
    extra={'arm':dict(**correct(gold['arm'],beta),first_reading=one_reading(data[3],data[4])),
           'vessel':capacity(gold['vessel']),'motion':{}}
    # Independent designs. The timing job has no need to read their mesh responses.
    q=np.array(designs())
    hold=prediction_set(q,'ref',None,beta)
    for k,m in methods.items():
        np.savez_compressed(e.OUT/f'linearity-{k}.npz',**probe(k,m))
        test,clk=e.timer(lambda:prediction_set(q,k,m,beta))
        compare(test,hold)
        np.savez_compressed(e.OUT/f'predictions-{k}.npz',**test,elapsed_ms=clk['ms'])
    (e.OUT/'arrays').mkdir(exist_ok=True)
    for task in e.TASKS:
        np.savez_compressed(e.OUT/(task+'-reference.npz'),**gold[task],**extra[task])
    choices={t:gold[t]['genes'][a['mixed']].tolist() for t,a in prior.items()}
    e.save('rejected',negative_controls(folder,choices))
    rows=[]
    known=set()
    pids=set(pool.map(wake,range(8)))
    e.save('workers',sorted(pids))
    for turn,k,mode in schedule():
        ms,raw,log,caches=fresh(k,methods[k],mode,prior,beta,data,pool,folder)
        for t,values in raw.items():
            tasklog=log[t]
            ref=gold[t] if mode=='E4' else dict(**gold[t],**extra[t])
            tasklog['deviation']=compare(values,ref)
            tasklog['npz']=store_arrays(values)
            tasklog['sha256']=sample(folder,t,z,known)
            vols=[entry['volume'] for entry in tasklog['records']]
            expected=values['metrics'][tasklog['mixed'],0]
            np.testing.assert_allclose(vols,expected,rtol=0,atol=.0001)
            e.check(not any(s['reused'] for s in tasklog['records']),'fresh')
            # Repeat and single-edit regression checks are separate from the speed measurement.
            if turn==1:
                for phase in ('repeat','edit'):
                    rec,clk=e.timer(lambda:render(pool,folder,t,choices[t],phase,caches[t]))
                    hashes=sample(folder,t,z,known)
                    old=tasklog['sha256']
                    e.check(hashes[1:]==old[1:] and (hashes[0]==old[0])==(phase=='repeat'),'edit identity')
                    tasklog[phase]=dict(records=rec,sha256=hashes,ms=clk['ms'])
        rows.append(dict(turn=turn,lang=k,mode=mode,ms=ms,tasks=log))
        e.save('trials',rows)
        print(turn,k,mode,round(ms,2),flush=True)
    e.check(len(rows)==(REPS+1)*len(methods)*2,'trial coverage')

if __name__=='__main__':
    e.save('host',e.host())
    with tempfile.TemporaryDirectory() as work, cf.ProcessPoolExecutor(2,mp_context=mp.get_context('spawn')) as pool:
        with zipfile.ZipFile(e.OUT/'models.zip','w',zipfile.ZIP_DEFLATED) as z:
            run(pool,Path(work),z)
