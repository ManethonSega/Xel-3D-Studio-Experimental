"""One complete timed comparison, storing all model bytes and numerical results."""
import concurrent.futures as cf
import multiprocessing as mp
import csv, random, tempfile, time, zipfile, hashlib
from protocol import (e,np,archived,cover,agree,SEED,TESTS,check_sweep,ROOT,Path,os,bending)
from models import render,negative_controls

def specimens():
    rows=list(csv.reader((ROOT/'e4/coupons.csv').read_text().splitlines()))
    f=np.tile([float(v[2:-2])/1000 for v in rows[0][3:]],10)
    ids=np.repeat([r[0] for r in rows[1:]],5)
    raw=np.array([r[1:] for r in rows[1:]],float)
    b,h=raw[:,:2].T
    d=raw[:,2:].ravel()
    b,h=np.repeat(b,5),np.repeat(h,5)
    x=f*100**3/(3*b*h**3/12)
    mod=np.empty(len(d))
    fit=[]
    for name in sorted(set(ids)):
        use=(np.char.startswith(ids,name[0])) & (ids!=name) & (d<=10)
        value=float((x[use]@x[use])/(x[use]@d[use]))
        mod[ids==name]=value
        fit.append(dict(held_out=name,trained_on=sorted(set(ids[use].tolist())),E_MPa=value))
    e.check(len(fit)==10 and (d<=10).sum()==40,'specimen data')
    return ids,b,h,f,d,x,mod,fit

def predict(lang,call,data):
    ids,b,h,f,d,x,mod,fit=data
    # E1 has a rigid last 5 mm. Restore the missing curvature integral on [95,100].
    estimates=[]
    for elastic in [np.full_like(f,2150.),mod]:
        dy=bending(lang,call,95.,h,b,f,elastic)[:,0]+4*f*5**3/(elastic*b*h**3)
        estimates.append(dy)
    return np.column_stack(estimates)

def wake(_):
    time.sleep(.15)
    return os.getpid()

def sample(folder,task,store,known):
    hashes=[]
    for i in range(5):
        body=(folder/f'{task}-{i}.step').read_bytes()
        digest=hashlib.sha256(body).hexdigest()
        if digest not in known:
            store.writestr(digest+'.step',body)
            known.add(digest)
        hashes.append(digest)
    return hashes

def run(pool,folder,store):
    methods={k:e.method(k) for k in e.LANGS}
    prior=archived()
    e.save('finalists',prior)
    data=specimens()
    ids,b,h,f,d,x,mod,fit=data
    e.save('calibration',fit)
    gold=np.column_stack([x/2150.,x/mod])
    refs={}
    sweeps={}
    choices={}
    for task,a in prior.items():
        r=e.search(task,'ref',None,SEED)
        e.check(e.digest(r[0])==a['candidates'] and r[4]==a['fixed'] and
                cover(task,r[1],r[3])==a['mixed'] and r[0][a['ids']].tolist()==a['params'],'E3 replay')
        refs[task]=r
        choices[task]=r[0][a['mixed']].tolist()
        sweeps[task]=TESTS[task](np.array(a['params']),'ref',None)
        np.savez_compressed(e.OUT/(task+'-reference.npz'),genes=r[0],metrics=r[1],feasible=r[2],
                            front=r[3],**sweeps[task])
    e.save('rejected',negative_controls(folder,choices))
    rows=[]
    known=set()
    start=e.now()
    pids=set(pool.map(wake,range(8)))
    for task in e.TASKS:
        render(pool,folder,task,choices[task],'new',{})
    e.save('startup',dict(pids=sorted(pids),ms=e.elapsed(start)))
    for turn in range(4):
        order=[(k,t) for k in e.LANGS for t in e.TASKS]
        random.Random(4200+turn).shuffle(order)
        for k,task in order:
            m=methods[k]
            a=prior[task]
            start=e.now()
            r=e.search(task,k,m,SEED)
            picked=cover(task,r[1],r[3])
            search_ms=e.elapsed(start)
            audit=e.verified(task,r)
            q=r[0][a['ids']]
            dense=e.evaluate(task,q,'ref',None,True)
            e.check(np.min(dense[:,4:])>=-1.e-7,'dense infeasible')
            check_ms=e.elapsed(start)-search_ms
            tests,clock=e.timer(lambda:TESTS[task](q,k,m))
            extra={}
            if task=='arm':
                predictions,pclock=e.timer(lambda:predict(k,m,data))
                np.testing.assert_allclose(predictions,gold,rtol=0,atol=1.e-9)
                extra['coupons']=predictions
            else:
                pclock={'ms':0.}
            deviation=agree(r,refs[task])
            e.check(picked==a['mixed'],'coverage mismatch')
            errors=check_sweep(tests,sweeps[task])
            name=f'{turn}-{k}-{task}'
            np.savez_compressed(e.OUT/(name+'.npz'),genes=r[0],metrics=r[1],feasible=r[2],front=r[3],
                                dense=dense,**tests,**extra)
            row=dict(lang=k,task=task,round=turn,file=name+'.npz',mixed=picked,audit=audit,
                     deviation=deviation,sweep_error=errors,search_ms=search_ms,check_ms=check_ms,
                     sweep=clock,coupon_ms=pclock['ms'],cad={})
            cache={}
            for phase in ('new','repeat','edit'):
                records,c=e.timer(lambda:render(pool,folder,task,r[0][picked].tolist(),phase,cache))
                volumes=np.array([s['volume'] for s in records])
                hashes=sample(folder,task,store,known)
                row['cad'][phase]=dict(clock=c,records=records,sha256=hashes)
                if phase=='new':
                    np.testing.assert_allclose(volumes,r[1][picked,0],atol=.0001,rtol=0)
                    base=volumes
                elif phase=='repeat':
                    e.check(hashes==row['cad']['new']['sha256'],'cache bytes')
                else:
                    e.check(abs(volumes[0]-base[0])>1 and hashes[1:]==row['cad']['new']['sha256'][1:],'edit')
            row['ms']=search_ms+check_ms+clock['ms']+pclock['ms']+row['cad']['new']['clock']['ms']
            rows.append(row)
            e.save('trials',rows)
            print(name,round(row['ms'],3),flush=True)
    e.check(len(rows)==72,'missing trial')

if __name__=='__main__':
    e.save('host',e.host())
    with tempfile.TemporaryDirectory() as work, cf.ProcessPoolExecutor(2,mp_context=mp.get_context('spawn')) as workers:
        with zipfile.ZipFile(e.OUT/'models.zip','w',zipfile.ZIP_DEFLATED) as z:
            run(workers,Path(work),z)
