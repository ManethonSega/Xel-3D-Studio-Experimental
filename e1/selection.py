"""One practical workload, 1,000 candidate linkages to five reopened STEP layouts."""
import os,math,sys,shutil,tempfile,time,zipfile
from pathlib import Path
import numpy as np
from bench import OUT,ns,save,Monitor
from cases import fixtures,features,reference,original,screen,verify,ranking,Batch,engine,edges

def numpy_engine():
    """Evaluate the same equations a column at a time."""
    from kernels import OPS
    rules={}
    for name,(ins,program,outs) in OPS.items():
        lines=['def fn(src,dst):']
        for idx,key in enumerate(ins): lines.append(f'    {key} = src[:,{idx}]')
        lines.extend('    '+stmt for stmt in program)
        for idx,key in enumerate(outs): lines.append(f'    dst[:,{idx}] = {key}')
        ns={'sqrt':np.sqrt,'min':np.minimum,'max':np.maximum}
        exec(compile('\n'.join(lines),name,'exec'),ns)
        rules[name]=ns['fn']
    return lambda op,s,d:rules[op](s,d)

def make_layout(cq,params,path,dest):
    """Three separate bored links at the first pose. No pins, load model or clearances inferred."""
    d,x,y,tx,ty=path
    w,t=params[4:]
    joints=np.array([(0.,0.),(d,0.),(x,y),(tx,ty)])
    parts=[]
    expected=0.
    for layer,(i,j) in enumerate(edges):
        dx,dy=joints[j]-joints[i]
        length=math.hypot(dx,dy)
        z=layer*(t+.5)
        plane=cq.Plane(origin=(*joints[i],z),xDir=(dx,dy,0.),normal=(0.,0.,1.))
        link=(cq.Workplane(plane).moveTo(length/2,0).rect(length+w,w).extrude(t)
            .cut(cq.Workplane(plane).pushPoints([(0,0),(length,0)]).circle(2.5).extrude(t))).val()
        parts.append(link)
        expected+=((length+w)*w-2*math.pi*2.5**2)*t
    cq.Compound.makeCompound(parts).exportStep(str(dest))
    obj=cq.importers.importStep(str(dest)).val()
    assert obj.isValid() and len(obj.Solids())==3
    assert abs(obj.Volume()-expected)<1e-5
    radii=[f for f in obj.Faces() if f.geomType()=='CYLINDER']
    assert len(radii)==6
    return dict(measured_mm3=obj.Volume(),error_mm3=abs(obj.Volume()-expected),bores=len(radii))

def evaluate(lang,spec,ref,expect,folder,call,cq):
    start=ns()
    if lang=='xel':
        y=original(spec)
        batch=Batch(call,spec)
        y['geometry']=batch.run('geometry')['geometry']
    else:
        y=Batch(call,spec).run()
    after_calc=ns()
    errors=verify(y,ref)
    scores=features(y)
    decisions=ranking(scores,spec)
    assert decisions==expect
    shortlist=decisions['selected']
    dense=features(reference(spec[shortlist],1025))
    assert screen(dense).all()
    after_select=ns()
    layouts={}
    for i in shortlist:
        layouts[i]=make_layout(cq,spec[i],y['motion'][i*65],folder/f'{i}.step')
    stop=ns()
    return dict(engine=lang,wall_ms=(stop-start)/1e6,kernels_ms=(after_calc-start)/1e6,
        review_ms=(after_select-after_calc)/1e6,cad_ms=(stop-after_select)/1e6,
        errors=errors,selected=shortlist,layouts=layouts,refined_checks=dense.tolist())

def main():
    import cadquery as cq
    spec=fixtures()
    ref=reference(spec)
    best=ranking(features(ref),spec)
    methods={k:engine(k) for k in ('python','rust','go','blood')}
    methods['numpy']=methods['xel']=numpy_engine()
    records=[]
    order=list(methods)
    with tempfile.TemporaryDirectory() as work:
        for turn in range(4):
            for lang in order[turn:]+order[:turn]:
                print('Shortlist',lang,turn,flush=True)
                with Monitor() as mon:
                    record=evaluate(lang,spec,ref,best,Path(work),methods[lang],cq)
                record.update(round=turn,resources=mon.summary)
                records.append(record)
                save('shortlist',records)
                if turn==1 and lang=='xel':
                    with zipfile.ZipFile(OUT/'five-layouts.zip','w',zipfile.ZIP_DEFLATED) as z:
                        for p in sorted(Path(work).glob('*.step')): z.write(p,p.name)
    save('selection',dict(outcome=best,designs=[dict(id=i,parameters=spec[i].tolist(),
         measures=features(ref)[i].tolist()) for i in best['selected']]))
if __name__=='__main__': main()
