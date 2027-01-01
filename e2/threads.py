"""E2 follow-up: compare helical volumes with adaptive integration on both hosts."""
from common import OUT,ROOT,host,save,check,now,elapsed,Path
import tempfile,zipfile,math
from families import threaded, cq
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

def adaptive(shape,tol):
    props=GProp_GProps()
    error=BRepGProp.VolumeProperties_s(shape.wrapped,props,float(tol))
    v=props.Mass()
    check(math.isfinite(v) and v>0 and math.isfinite(error),(v,error))
    return v,error

def measure(shape):
    solids=sorted(shape.Solids(),key=lambda s:s.Center().x)
    check(len(solids)==2 and shape.isValid(),'thread bodies')
    simple=[s.Volume() for s in solids]
    start=now()
    first=[adaptive(s,1e-6) for s in solids]
    precise=[adaptive(s,1e-8) for s in solids]
    elapsed_ms=elapsed(start)
    check(all(abs(a[0]-b[0])<.002 for a,b in zip(first,precise)),'integration convergence')
    return dict(default=simple,coarse=[p[0] for p in first],fine=[p[0] for p in precise],
        estimated=[p[1] for p in precise],integration_ms=elapsed_ms,faces=[len(s.Faces()) for s in solids])

def compare(a,b):
    for x,y in zip(a['fine'],b['fine']):
        check(math.isclose(x,y,rel_tol=1.e-5,abs_tol=.001),('per-body adaptive volume',x,y))
    check(math.isclose(sum(a['fine']),sum(b['fine']),rel_tol=1.e-5,abs_tol=.001),'total adaptive volume')

def main():
    save('host',host())
    run=ROOT/'results'/'E2'/'53182474347-1'
    records=[]
    with tempfile.TemporaryDirectory() as w:
        dest=Path(w)/'threaded.step'
        for level in range(2):
            orig=[]
            for o in ['windows-2025','ubuntu-24.04']:
                d=run/('families-'+o)
                with zipfile.ZipFile(d/f'threaded-{level}.zip') as z: dest.write_bytes(z.read('threaded.step'))
                m=measure(cq.importers.importStep(str(dest)).val())
                orig.append(m)
                records.append(dict(level=level,source=o,edit=False,step=m))
                save('threads',records)
            compare(orig[0],orig[1])
            for edit in (False,True):
                parts,params=threaded(level,edit)
                shape=cq.Compound.makeCompound(parts)
                before=measure(shape)
                shape.exportStep(str(dest))
                after=measure(cq.importers.importStep(str(dest)).val())
                with zipfile.ZipFile(OUT/f'threaded-{level}-{int(edit)}.zip','w',zipfile.ZIP_DEFLATED) as z:
                    z.write(dest,dest.name)
                records.append(dict(level=level,source='rebuilt',edit=edit,parameters=params,step=after,model=before))
                save('threads',records)
                compare(before,after)
                if not edit: compare(orig[0],after)
                print(level,edit,'default',sum(after['default']),'adaptive',sum(after['fine']),flush=True)
    check(len(records)==8,'incomplete')
if __name__=='__main__':main()
