"""Fresh E4 controls and E5 predictions for the same E3 catalogue."""
from solver import np,e,correct,one_reading
from protocol import SEED,bending,TESTS,corners,cover
from experiment import predict
from e5.linear import arm_batch,arm_cases
from models import produce,render

def search(task,k,m):
    """Update the frontier with each batch instead of rescanning dominated candidates."""
    rng=np.random.default_rng(SEED)
    seen=set()
    prev=None
    f=np.array([],int)
    elapsed=0.
    history=[]
    for step in range(e.ROUNDS):
        batch=e.generate(task,rng,seen,prev,step,'adaptive')
        start=e.now()
        new=arm_batch(batch,k,m) if task=='arm' else e.evaluate(task,batch,k,m)
        elapsed+=e.elapsed(start)
        q=batch if not step else np.vstack([q,batch])
        v=new if not step else np.vstack([v,new])
        # Every previously dominated design is still dominated. Keep generation order for ties.
        ids=np.r_[f,np.arange(len(q)-len(batch),len(q))]
        _,front,indices=e.decide(task,v[ids])
        f=ids[front]
        picks=ids[indices].tolist()
        valid=np.flatnonzero((v[:,4:].round(6)>=0).all(1))
        history.append([len(valid),len(f),round(float((v[picks[-1],:4]/e.SCALE[task]).mean()),10)])
        prev=q,v,f
    lo,hi=e.BOUNDS[task]
    e.check(len(seen)==len(q)==e.BATCH*e.ROUNDS and (q>=lo).all() and (q<=hi).all(),'search coverage')
    return q,v,valid,f,picks,elapsed,history

def motion(q,k,m):
    # The path depends only on the four lengths. Section dimensions enter the beam and gap limit.
    spec=(q[:,None,:]/10+corners(6)).reshape(-1,6)
    _,indices,rev=np.unique(spec[:,:4],axis=0,return_index=True,return_inverse=True)
    reduced=spec[indices]
    if k=='xel':
        y=e.original(reduced,257)
        y['geometry']=e.Batch(m,reduced,257).run('geometry')['geometry']
    else:
        y=e.Batch(m,reduced,257).run()
    gap,travel=e.features(y)[rev.ravel(),3:].T
    beam,revb=np.unique(spec[:,[1,4,5]],axis=0,return_inverse=True)
    dy,strain=bending(k,m,*beam.T,8.,2150.)[revb.ravel()].T
    margins=np.column_stack([.2-dy,.012-strain,gap-np.maximum(11.55,spec[:,4]/2+4.5),travel-19])
    return dict(inputs=spec,values=np.column_stack([dy,strain,gap,travel]),margins=margins,
                distinct=np.array([len(reduced),len(beam)]))

def capacity(sweep):
    # Standalone inversion of the constant-radius bias that reaches either fill limit.
    x=sweep['inputs'][::9]
    h=x[:,2]
    r=x[:,3::4]
    a,b=r[:,:-1],r[:,1:]
    c=np.pi*h*np.sum(a*a+a*b+b*b,axis=1)/12000
    slope=np.pi*h*(a+b).mean(1)/1000
    curve=np.pi*h/1000
    delta=np.array([85.,85.5])-c[:,None]
    roots=2*delta/(slope[:,None]+np.sqrt(slope[:,None]**2+4*curve[:,None]*delta))
    # With r <= R, integral(r) >= integral(r^2)/R. A fixed-height radius span of
    # +/- 0.1 therefore changes capacity by at least 0.4 V/R.
    return dict(radial_band=roots,minimum_span_ml=.4*c/r.max(1))

def fresh(k,m,mode,prior,beta,coupons,pool,folder):
    """Time one entire outcome. All archive comparisons and disk capture happen afterwards."""
    fast=mode=='E5'
    raw={}
    log={}
    pending={}
    caches={t:{} for t in e.TASKS}
    start=e.now()
    for task in e.TASKS:
        t=e.now()
        r=search(task,k,m) if fast else e.search(task,k,m,SEED)
        q,v,valid,f,picks,calc,history=r
        mixed=cover(task,v,f)
        phase=dict(search_ms=e.elapsed(t),kernel_ms=calc,history=history,fixed=picks,mixed=mixed)
        t=e.now()
        a=prior[task]
        sub=q[a['ids']]
        if not fast:
            e.verified(task,r)
        dense=e.evaluate(task,sub,'ref',None,True)
        e.check(dense[:,4:].min()>=-1.e-7 and np.max(abs(dense[:,:4]-v[a['ids'],:4]))<.002,'dense')
        e.check(picks==a['fixed'] and mixed==a['mixed'],'selector changed')
        phase['verify_ms']=e.elapsed(t)
        chosen=q[mixed].tolist()
        if fast:
            # Submit a fresh build for every selected geometry. No prebuilt models.
            pending[task]=[pool.submit(produce,(task,item,False,folder/f'{task}-{i}.step',None))
                           for i,item in enumerate(chosen)]
        t=e.now()
        if fast and task=='motion':tests=motion(sub,k,m)
        elif fast and task=='arm':tests=arm_cases(sub,k,m)
        else:tests=TESTS[task](sub,k,m)
        if task=='arm':
            tests['coupons']=predict(k,m,coupons)
            if fast:
                tests.update(correct(tests,beta))
                tests['first_reading']=one_reading(coupons[3],coupons[4])
        if fast and task=='vessel':
            tests.update(capacity(tests))
        phase['scenarios_ms']=e.elapsed(t)
        raw[task]=dict(genes=q,metrics=v,feasible=valid,front=f,dense=dense,**tests)
        log[task]=phase
        if not fast:
            phase['records']=render(pool,folder,task,chosen,'new',caches[task])
    if fast:
        for task,futures in pending.items():
            items=[j.result() for j in futures]
            log[task]['records']=[row for row,_ in items]
            for i,(_,blob) in enumerate(items):
                param=tuple(raw[task]['genes'][log[task]['mixed'][i]])
                caches[task][(task,param,False,'e3-v1')]=blob
    ms=e.elapsed(start)
    return ms,raw,log,caches
