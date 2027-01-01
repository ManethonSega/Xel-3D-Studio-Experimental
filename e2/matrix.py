"""Cross all six original E1 front ends with all five manufacturing routes."""
from common import *
import numpy as np
from cases import Batch,fixtures,reference,original,engine,features,ranking,verify,screen,edges
from selection import numpy_engine, evaluate
import geometry as geo
import math,tempfile,random,zipfile,traceback
LANG=('xel','python','numpy','go','rust','blood')
def results(lang,call,spec,n=65):
    if lang=='xel':
        y=original(spec,n)
        y['geometry']=Batch(call,spec,n).run('geometry')['geometry']
        return y
    return Batch(call,spec,n).run()
def test_cell(lang,call,route,spec,ref,expect,folder,nseg=96):
    t=now()
    y=results(lang,call,spec)
    nt=elapsed(t)
    t=now()
    errors=verify(y,ref)
    ranks=ranking(features(y),spec)
    check(ranks==expect,'IDs differ')
    selected=ranks['selected']
    check(screen(features(reference(spec[selected],1025))).all(),'dense sweep')
    select_ms=elapsed(t)
    rows=[]
    for i in selected:
        d,x,y0,a,b=y['motion'][i*65]
        pivots=np.array([(0.,0.),(d,0.),(x,y0),(a,b)])
        w,t=spec[i,4:]
        for j,(p,q) in enumerate(edges):
            length=math.dist(pivots[p],pivots[q])
            check(abs(length-spec[i,j+1])<1e-8,'pin spacing')
            file=folder/(f'{i}-{j}'+('.step' if route in geo.CAD else '.stl'))
            rows.append(geo.exchange(route,(length,w,t),file,nseg))
    stages={k:sum(r[k] for r in rows) for k in ('build_ms','write_ms','reopen_ms','verify_ms','bytes')}
    stages.update({k:max(r[k] for r in rows) for k in ('error_mm3','max_sag_mm')})
    return dict(numeric_ms=nt,selection_ms=select_ms,numerical_error=errors,selected=selected,links=len(rows),**stages)

def budgets(lang,call,spec,ref):
    # All six implement exactly the same per-ten admission gate and accuracy target.
    exp={n:reference(spec[:100],2*n-1)['motion'].reshape(100,-1,5)[:,1::2,3:] for n in (9,17,33,65,129)}
    fixed=[]; accuracy=[]; sizes=[]
    for r in range(4):
        count=admit=0
        start=now()
        for i in range(0,len(spec),10):
            val=results(lang,call,spec[i:i+10])
            verify(val,{k:v[i*len(v)//1000:(i+10)*len(v)//1000] for k,v in ref.items()})
            passed=int(screen(features(val)).sum())
            if elapsed(start)>50: break
            count+=10
            admit+=passed
        fixed.append(dict(round=r,processed=count,admitted=admit))
        start=now()
        for n,target in exp.items():
            path=results(lang,call,spec[:100],n)['motion'].reshape(100,n,5)[:,:,3:]
            deviation=float(np.linalg.norm((path[:,:-1]+path[:,1:])/2-target,axis=-1).max())
            if deviation<=.01: break
        accuracy.append(dict(round=r,poses=n,error_mm=deviation,ms=elapsed(start)))
        check(deviation<=.01,'path accuracy')
        for n in (10,100,1000):
            arr,times=timer(lambda:results(lang,call,spec[:n]))
            verify(arr,reference(spec[:n]))
            sizes.append(dict(n=n,round=r,**times))
    return dict(fixed_50ms=fixed,target_01mm=accuracy,batches=sizes)

def main():
    save('host',host())
    geo.load_engines()
    methods={k:(numpy_engine() if k in ('numpy','xel') else engine(k)) for k in LANG}
    spec=fixtures()
    ref=reference(spec)
    expect=ranking(features(ref),spec)
    save('decision',expect)
    data=[]; prior=[]; bad=[]; limits={}
    with tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        for k,fn in methods.items():
            limits[k]=budgets(k,fn,spec,ref)
            save('budgets',limits)
        pairs=[(k,v) for k in LANG for v in geo.ENGINES]
        for r in range(4):
            random.Random(227+r).shuffle(pairs)
            for k,route in pairs:
                if [k,route] in bad: continue
                try:
                    val,m=timer(lambda:test_cell(k,methods[k],route,spec,ref,expect,folder))
                    data.append(dict(round=r,lang=k,route=route,**m,**val))
                    if r==1 and k=='numpy':
                        ext='*.step' if route in geo.CAD else '*.stl'
                        with zipfile.ZipFile(OUT/(route+'-links.zip'),'w',zipfile.ZIP_DEFLATED) as z:
                            for p in sorted(folder.glob(ext)): z.write(p,p.name)
                except Exception:
                    traceback.print_exc()
                    bad.append([k,route])
                    save('errors',bad)
                save('matrix',data)
            print('Matrix round',r,len(data),'records',bad,flush=True)
        for r in range(4):
            for k in LANG[r:]+LANG[:r]:
                record=evaluate(k,spec,ref,expect,folder,methods[k],geo.cq)
                prior.append(dict(round=r,**record))
                save('e1-replay',prior)
        check(len(data)==120 and not bad,bad)
    print('All 30 combinations passed. Replayed all six E1 controls.')
if __name__=='__main__': main()
