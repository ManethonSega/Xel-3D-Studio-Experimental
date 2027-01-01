"""E3 follow-up. Score the same frozen catalogues with a coverage-based shortlist."""
from search import *
import tempfile, zipfile

BASE=ROOT/'results'/'E3'/'53214054485-1'

def panel(seed):
    rng=np.random.default_rng(seed)
    # Half broad preferences, half stronger emphasis on one or two objectives.
    return np.vstack([rng.dirichlet(np.full(4,a),128) for a in (1.,.4)])

TRAIN=panel(3782)
TEST=panel(9634)

def cover(task,v,f):
    norm=v[f,:4].round(6)/SCALE[task]
    scores=np.round(TRAIN@norm.T,11)
    first=int(np.round(norm.mean(axis=1),11).argmin())
    chosen=[first]
    best=scores[:,first].copy()
    while len(chosen)<5:
        loss=np.round(np.minimum(best[:,None],scores).sum(axis=0),9)
        loss[chosen]=np.inf
        take=int(loss.argmin())
        chosen.append(take)
        best=np.minimum(best,scores[:,take])
    return f[chosen].tolist()

def evaluate_five(task,v,f,picks,chosen):
    table=np.round(TEST@(v[:,:4].round(6)/SCALE[task]).T,10)
    best=table[:,f].min(1)
    old=table[:,picks].min(1)
    new=table[:,chosen].min(1)
    check(np.all(new>=best) and np.all(old>=best),'frontier loss')
    return dict(front=best.tolist(),fixed=old.tolist(),coverage=new.tolist(),
                fixed_gap=float((old-best).mean()),coverage_gap=float((new-best).mean()),
                better=int((new<old).sum()),equal=int((new==old).sum()),worse=int((new>old).sum()))

def replay(system):
    archive=BASE/('compare-'+system)
    data=[]
    for task in TASKS:
        for seed in SEEDS:
            for mode in ('random','adaptive'):
                with np.load(archive/f'{task}-{seed}-{mode}.npz',allow_pickle=False) as rec:
                    f,old,x,v=rec['pareto'],rec['picks'],rec['genes'],rec['reference']
                    chosen=cover(task,v,f)
                    check(len(set(chosen))==5 and set(chosen)<=set(f),'shortlist')
                    for lang in LANGS:
                        check(cover(task,rec[lang],f)==chosen,('selection mismatch',lang))
                    fine=evaluate(task,x[chosen],'ref',None,True)
                    check(fine[:,4:].min()>=-1.e-7 and abs(fine[:,:4]-v[chosen,:4]).max()<.002,'dense')
                    scores=evaluate_five(task,v,f,old,chosen)
                    data.append(dict(task=task,mode=mode,seed=seed,params=x[chosen].tolist(),
                        costs=v[chosen,:4].tolist(),refined=fine.tolist(),picks=chosen,original=old.tolist(),**scores))
    check(len(data)==18,'coverage')
    return data

def export(data):
    from models import produce
    from slicing import plate,estimate,CONFIG
    from slicing import slicer_executable
    slicer_exe=slicer_executable()
    records=[]
    (OUT/'E3.ini').write_text(CONFIG,encoding='ascii')
    for row in data:
        if row['mode']!='adaptive' or row['seed']!=SEEDS[0]:continue
        task=row['task']
        with zipfile.ZipFile(OUT/f'{task}-models.zip','w',zipfile.ZIP_DEFLATED) as z:
            for i,q in enumerate(row['params']):
                with tempfile.TemporaryDirectory() as w:
                    dest=Path(w)/f'{task}-{i}.step'
                    meta,_=produce((task,q,False,dest,None))
                    check(abs(meta['volume']-row['costs'][i][0])<.0001,'analytical volume')
                    path,mesh=plate(task,dest,q)
                    stats,t=timer(lambda:estimate(slicer_exe,path))
                    for f in sorted(dest.parent.iterdir()):
                        if f.suffix in ('.step','.stl','.3mf'):
                            z.write(f,f'{i}/{f.name}')
                    z.writestr(f'{i}/slicer.txt','\n'.join(stats['source']))
                    records.append(dict(task=task,index=i,id=row['picks'][i],slice_ms=t['ms'],**mesh,**stats,**meta))
                    save('slices',records)
                    print(task,i,q,stats['seconds'],flush=True)
    check(len(records)==15,'follow-up slices')

if __name__=='__main__':
    save('host',host())
    data=replay('windows-2025' if os.name=='nt' else 'ubuntu-24.04')
    save('cover',data)
    for r in data:print(r['task'],r['seed'],r['mode'],r['picks'],r['fixed_gap'],r['coverage_gap'],flush=True)
    export(data)
