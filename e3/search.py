"""E3. Fixed evaluation budget, deterministic feedback and identical E1 adapters."""
import ast, math, sys, os, hashlib, json, functools, time
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'e2'))
from common import OUT, check, now, elapsed, host, save, timer
from cases import original_beam, original, reference, features, engine, Batch, verify
from selection import numpy_engine

LANGS=('xel','python','numpy','go','rust','blood')
TASKS=('motion','arm','vessel')
SEEDS=(3101,3102,3103)
BATCH=1024
ROUNDS=4
TYPES=('solid','I','box','twin cell','cross')
# Parameters are integer ticks. This makes cache identity independent of floating point.
BOUNDS={'motion':([580,170,540,450,70,30],[700,250,660,600,130,70]),
        'arm':([0,50,50,6],[4,110,110,16]),
        'vessel':([115,110,110,110],[280,280,280,280])}
# All score dimensions are costs. Smaller is better. Normalisers are fixed before sampling.
SCALE={'motion':[5000,.2,25,25],'arm':[30000,1.5,1.5,.004],'vessel':[28000,95,60,30]}
PREFER={'motion':['least material','stiff crank','more clearance','more travel','balanced'],
        'arm':['least material','vertical stiffness','lateral stiffness','lower strain','balanced'],
        'vessel':['least material','shorter','narrower','wider foot','balanced']}
WEIGHTS=np.vstack((np.eye(4)*.80+.05,np.full(4,.25)))
# Alternative profiles for the next-generation breeding pool and for held-out regret scores.
PANEL=np.random.default_rng(815).dirichlet(np.ones(4),64)
def method(lang):
    if lang=='ref':return None
    return numpy_engine() if lang in ('numpy','xel') else engine(lang)

@functools.lru_cache(None)
def xel_frustum():
    # Isolate the frozen volume function from the GUI, slicer and CAD imports.
    p=ROOT/'baseline/native/invent.py'
    tree=ast.parse(p.read_text(encoding='utf8'))
    tree.body=[v for v in tree.body if isinstance(v,ast.FunctionDef) and v.name=='frustum']
    env={'np':np,'math':math}
    exec(compile(tree,str(p),'exec'),env)
    return env['frustum']

def section(q):
    """Symmetric envelopes minus rectangular voids, closed-form area and moments."""
    k=q[:,0]; w,h,t=q[:,1:].T/5
    def rect(b,d,x=0.,y=0.):
        a=b*d
        return np.array([a,a*(d*d/12+y*y),a*(b*b/12+x*x)])
    vals=rect(w,h)
    for i,void in enumerate((
          2*rect((w-t)/2,h-2*t,(w+t)/4),
          rect(w-2*t,h-2*t),
          2*rect((w-3*t)/2,h-2*t,(w-t)/4),
          4*rect((w-2*t)/2,(h-2*t)/2,(w+2*t)/4,(h+2*t)/4)),1):
        vals[:,k==i]-=void[:,k==i]
    return vals

def radial(q):
    # Four unconstrained radial degrees of freedom. The 32 mm mouth is fixed.
    knots=np.column_stack([q/10,np.full(len(q),16.)])
    a=np.arange(16)//4
    f=(np.arange(16)%4)/4
    return np.column_stack([knots[:,a]*(1-f)+knots[:,a+1]*f,knots[:,-1]])

def integral(lang,call,r,z):
    if lang=='ref':
        return np.sum(np.diff(z)*math.pi*(r[:,:-1]**2+(r[:,:-1]+r[:,1:])**2+r[:,1:]**2)/6,axis=1)
    if lang=='xel':
        fun=xel_frustum()
        return np.array([fun(x,y) for x,y in zip(r,z)])
    src=np.stack((r,z),axis=-1).reshape(len(r),34)
    dst=np.empty((len(r),1))
    call('frustum',src,dst)
    return dst[:,0]

def evaluate(task,q,lang,call,dense=False):
    """Return four minimisation objectives and signed constraint margins."""
    n=len(q)
    if task=='motion':
        spec=q/10
        turns=1025 if dense else 65
        if lang=='ref': y=reference(spec,turns)
        elif lang=='xel':
            y=original(spec,turns)
            y['geometry']=Batch(call,spec,turns).run('geometry')['geometry']
        else:y=Batch(call,spec,turns).run()
        d,a,b,c,w,t=spec.T
        blank,dy,strain,gap,travel=features(y).T
        vol=blank+((b+c+2*w)*w-6*math.pi*2.5**2)*t
        margins=[.2-dy,.012-strain,gap-np.maximum(11.55,w/2+4.5),travel-19]
        costs=[vol,dy,-gap,-travel]
    elif task=='arm':
        area,ix,iy=section(q)
        w,h=q[:,1:3].T/5
        inertia=np.r_[ix,iy]; width=np.r_[h,w]
        # Match bending inertia and outer fibre distance in each independent load plane.
        depth=12*inertia/width**3
        force=np.repeat([12.,6.],n)
        if lang=='ref':
            bend=force/(2150*inertia)
            y=np.column_stack([bend*((85.**3-5.**3)/3),bend*85*width/2])
        elif lang=='xel':
            fn=original_beam()
            def one(b,t,f):
                sol,eps,_=fn([[(0,0),(80.,0)]],b,t,2150.,f)
                return sol[1],eps
            y=np.array([one(b,t,f) for b,t,f in zip(width,depth,force)])
        else:
            src=np.column_stack([np.full(2*n,80.),width,depth,force,np.full(2*n,2150.)])
            y=np.empty((2*n,2))
            call('beam',src,y)
        v,l=y[:n,0],y[n:,0]
        strain=np.maximum(y[:n,1],y[n:,1])
        costs=[area*80,v,l,strain]
        margins=[1.5-v,1.5-l,.004-strain]
    elif task=='vessel':
        r=radial(q)
        z=np.broadcast_to(np.linspace(0,1,17),r.shape)
        unit=integral(lang,call,r,z)
        h=np.ceil(np.round(85000*5/unit,8))/5
        z=z*h[:,None]
        fill=integral(lang,call,r,z)
        outer=integral(lang,call,r+1.8,z)
        material=outer-fill+2.4*math.pi*(r[:,0]+1.8)**2
        foot=r[:,0]+1.8
        costs=[material,h+2.4,2*(r.max(1)+1.8),-foot]
        slope=np.abs(np.diff(r)).max(1)*16/h
        margins=[(fill-85000)/1000,(85500-fill)/1000,95-h-2.4,.75-slope,foot-.22*(h+2.4)]
    else: raise KeyError(task)
    vals=np.column_stack(costs+margins)
    check(np.isfinite(vals).all(),task)
    return vals

def frontier(cost,valid):
    """Lexicographic skyline. Keep equal, non-dominated vectors with different geometry."""
    ids=np.flatnonzero(valid)
    ids=ids[np.lexsort(cost[ids,::-1].T)]
    kept=np.empty(0,dtype=int)
    for start in range(0,len(ids),96):
        block=ids[start:start+96]
        allids=np.r_[kept,block]
        # Only earlier blocks or other points in this block can dominate.
        a=cost[allids];b=cost[block]
        le=a[:,0,None]<=b[:,0]
        same=a[:,0,None]==b[:,0]
        for j in (1,2,3):
            le&=a[:,j,None]<=b[:,j]
            same&=a[:,j,None]==b[:,j]
        kept=np.r_[kept,block[~np.any(le&~same,axis=0)]]
    return np.sort(kept)

def decide(task,vals):
    # Six decimal places make ties explicit before any selection or breeding decision.
    x=np.round(vals,6)
    valid=(x[:,4:]>=0).all(1)
    f=frontier(x[:,:4],valid)
    check(len(f)>=5,('insufficient feasible alternatives',task,len(f)))
    norm=x[f,:4]/SCALE[task]
    scores=np.round(WEIGHTS@norm.T,11)
    chosen=[]
    # Reserve the balanced selection first. Break ties in generation order.
    for j in [4,0,1,2,3]:
        idx=next(int(f[i]) for i in np.argsort(scores[j],kind='stable') if int(f[i]) not in chosen)
        chosen.append(idx)
    return np.flatnonzero(valid),f,chosen[1:]+chosen[:1]

def generate(task,rng,seen,previous,step,mode):
    low,high=map(np.array,BOUNDS[task])
    pool=[]
    while len(pool)<BATCH:
        size=max(64,BATCH-len(pool))
        x=rng.integers(low,high+1,size=(size,len(low)))
        if step and mode=='adaptive':
            q,v,f=previous
            # 20% fresh exploration. The rest refine or recombine non-dominated parents.
            chosen=rng.random(size)<.8
            n=int(chosen.sum())
            score=np.round(rng.dirichlet(np.ones(4),24)@(np.round(v[f,:4],6)/SCALE[task]).T,11)
            elite=f[score.argmin(1)]
            i=rng.choice(np.r_[f,elite],n)
            j=rng.choice(f,n)
            base=np.where(rng.random((n,len(low)))<.75,q[i],q[j])
            delta=np.rint(rng.normal(size=base.shape)*(high-low)*(.18/step)).astype(int)
            x[chosen]=np.clip(base+delta,low,high)
        if task=='arm':x[x[:,0]==0,3]=6  # Wall is irrelevant to a solid.
        for row in x:
            key=tuple(row)
            if key not in seen:
                seen.add(key);pool.append(row)
                if len(pool)==BATCH:break
    return np.array(pool,dtype=np.int64)

def search(task,lang,call,seed,mode='adaptive'):
    rng=np.random.default_rng(seed)
    xs=[];ys=[];previous=None;seen=set();history=[]
    calc=0.
    for step in range(ROUNDS):
        batch=generate(task,rng,seen,previous,step,mode)
        start=now()
        metrics=evaluate(task,batch,lang,call)
        calc+=elapsed(start)
        xs.append(batch);ys.append(metrics)
        q=np.vstack(xs);v=np.vstack(ys)
        valid,f,picks=decide(task,v)
        history.append([len(valid),len(f),round(float((v[picks[-1],:4]/SCALE[task]).mean()),10)])
        previous=q,v,f
    return q,v,valid,f,picks,calc,history

def digest(q):
    return hashlib.sha256(np.ascontiguousarray(q,dtype='<i8').tobytes()).hexdigest()

def verified(task,result):
    q,v,valid,f,picks,calc,history=result
    check(len(q)==BATCH*ROUNDS and len(set(map(tuple,q)))==len(q),'duplicates')
    low,high=BOUNDS[task]
    check((q>=low).all() and (q<=high).all(),'gene bounds')
    # Re-evaluate the finalists with the independent reference, refining motion to 1,025 poses.
    dense=evaluate(task,q[picks],'ref',None,True)
    check(np.min(dense[:,4:])>=-1.e-7,('refined constraint failure',task,picks,dense.tolist()))
    check(np.max(np.abs(dense[:,:4]-v[picks,:4]))<.002,'finalists changed')
    return dict(candidates=digest(q),feasible=len(valid),feasible_hash=digest(valid),pareto=len(f),
        pareto_hash=digest(f),picks=picks,params=q[picks].tolist(),costs=v[picks,:4].tolist(),
        refined=dense.tolist(),calc_ms=calc,history=history)
