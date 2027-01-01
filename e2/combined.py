"""15. Search 1,000 in each E1 implementation, then build, edit and recheck five full layouts."""
from common import *
import math, tempfile, multiprocessing as mp, concurrent.futures as cf, zipfile,random
import numpy as np
from matrix import LANG, results
from cases import fixtures,reference,features,ranking,verify,screen,edges,engine
from selection import numpy_engine
import cadquery as cq

def layout(job):
    spec,path,radius,dest,profile,prior=job
    d,x,y,u,v=path
    w,t=spec[4:]
    pts=np.array([(0.,0.),(d,0.),(x,y),(u,v)])
    parts=[]; expected=[]; bores=[]
    start=now()
    for layer,(i,j) in enumerate(edges):
        dx,dy=pts[j]-pts[i]
        length=math.hypot(dx,dy)
        z=layer*(t+.5)
        r=radius if layer==0 else 2.5
        plane=cq.Plane(origin=(*pts[i],z),xDir=(dx,dy,0.),normal=(0.,0.,1.))
        if prior is None:
            base=cq.Workplane(plane).moveTo(length/2,0).rect(length+w,w)
            if profile:
                link=base.pushPoints([(0,0),(length,0)]).circle(r).extrude(t).val()
            else:
                link=base.extrude(t).cut(cq.Workplane(plane).pushPoints([(0,0),(length,0)]).circle(r).extrude(t)).val()
            parts.append(link)
        expected.append(((length+w)*w-2*math.pi*r*r)*t)
        bores.append([(*pts[k],z+t/2) for k in (i,j)])
    build_ms=elapsed(start)
    start=now()
    if prior is None: cq.Compound.makeCompound(parts).exportStep(str(dest))
    else: dest.write_bytes(prior)
    blob=dest.read_bytes()
    write_ms=elapsed(start)
    start=now()
    obj=cq.importers.importStep(str(dest)).val()
    solids=sorted(obj.Solids(),key=lambda x:x.Center().z)
    check(obj.isValid() and len(solids)==3,'body count')
    err=0.;pos=0.
    for j,s in enumerate(solids):
        err=max(err,abs(s.Volume()-expected[j]))
        cylinders=[f for f in s.Faces() if f.geomType()=='CYLINDER']
        check(len(cylinders)==2,'bore count')
        for q in bores[j]:
            f=min(cylinders,key=lambda f:(f.Center()-cq.Vector(*q)).Length)
            pos=max(pos,(f.Center()-cq.Vector(*q)).Length)
            check(abs(f.Area()-math.tau*(radius if j==0 else 2.5)*t)<1e-5,'stale bore')
    check(err<1e-5 and pos<1e-5,(err,pos))
    return dict(build_ms=build_ms,write_ms=write_ms,recheck_ms=elapsed(start),volume_error=err,axis_error=pos,
                volume=obj.Volume(),reused=prior is not None,bytes=len(blob)),blob

def trial(lang,method,arm,phase,store,pool,folder,spec,ref,expect):
    t=now()
    y=results(lang,method,spec)
    compute=elapsed(t)
    verify(y,ref)
    ranks=ranking(features(y),spec)
    check(ranks==expect,'selection')
    ids=ranks['selected']
    check(screen(features(reference(spec[ids],1025))).all(),'sweep')
    t=now()
    batch=[]; keys=[]
    caching=arm.endswith('reuse')
    for i in ids:
        radius=3.0 if phase=='edit' and i==ids[0] else 2.5
        params=tuple(spec[i])
        path=tuple(y['motion'][i*65])
        key=(params,path,radius,'e2-profile-v1')
        keys.append(key)
        batch.append((params,path,radius,folder/f'{i}.step',arm!='original',store.get(key) if caching else None))
    outputs=list(pool.map(layout,batch)) if arm.startswith('pool') else list(map(layout,batch))
    if caching:
        for key,(_,blob) in zip(keys,outputs): store[key]=blob
    records=[x for x,b in outputs]
    hits=sum(x['reused'] for x in records)
    necessary={'new':0,'repeat':5,'edit':4}
    check(hits==(necessary[phase] if caching else 0),'invalidation')
    return dict(lang=lang,arm=arm,phase=phase,compute_ms=compute,cad_ms=elapsed(t),
                selected=ids,reused=hits,layouts=records)

def main():
    save('host',host())
    methods={k:(numpy_engine() if k in ('numpy','xel') else engine(k)) for k in LANG}
    spec=fixtures();ref=reference(spec);expect=ranking(features(ref),spec)
    rows=[]; signatures={}
    # Original, fused profile, two-process creation and validation, isolated reuse and combined.
    configs=[(k,'original') for k in LANG]+[(k,'pool-reuse') for k in LANG]+[('numpy','profile'),('numpy','serial-reuse')]
    with cf.ProcessPoolExecutor(2,mp_context=mp.get_context('spawn')) as pool,tempfile.TemporaryDirectory() as work:
        folder=Path(work)
        for turn in range(4):
            random.Random(551+turn).shuffle(configs)
            for k,arm in configs:
                cache={}
                for phase in ('new','repeat','edit'):
                    result,metrics=timer(lambda:trial(k,methods[k],arm,phase,cache,pool,folder,spec,ref,expect))
                    vols=[x['volume'] for x in result['layouts']]
                    previous=signatures.setdefault(phase,vols)
                    np.testing.assert_allclose(vols,previous,atol=.00001,rtol=0.)
                    if phase=='edit':
                        check(vols[0]<signatures['new'][0],'first bore stale')
                        np.testing.assert_allclose(vols[1:],signatures['new'][1:],atol=.00001,rtol=0.)
                    rows.append(dict(round=turn,**metrics,**result))
                    if k=='numpy' and arm=='pool-reuse' and turn==1 and phase!='repeat':
                        with zipfile.ZipFile(OUT/(phase+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
                            for p in sorted(folder.glob('*.step')): z.write(p,p.name)
                print(turn,k,arm,'ok',flush=True)
                save('combined',rows)
        check(len(rows)==168,'incomplete')
if __name__=='__main__': main()
