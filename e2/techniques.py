"""Paired trials. Both arms must pass the same external checks before a time counts."""
from common import *
from geometry import (np,cq,solid,check_solid,volume,stl_bytes,stl_read,printable,exchange,load_engines,ENGINES,CAD)
import concurrent.futures as cf
import multiprocessing as mp
import math, traceback, tempfile, struct, zipfile, os, subprocess, cProfile, pstats, io
from xml.etree import ElementTree as ET
from manufacture import write_plate
from OCP.BRepTools import BRepTools
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.gp import gp_Vec
from OCP.TopLoc import TopLoc_Location

SPEC=(32.,10.,4.)
def example(i):
    return (28.+(i%13)*.75,9.+(i%4)*.5,4.+(i%5)*.25)
def control_signature(a,b):
    if isinstance(a,str): check(a==b,(a,b))
    else: np.testing.assert_allclose(a,b,rtol=1.e-10,atol=1.e-5)
def pair(title,fn,compare=control_signature):
    rows=[]
    for r in range(4):
        values={}
        for flag in ([False,True] if r%2==0 else [True,False]):
            gc.collect()
            (signature,details),t=timer(lambda:fn(flag))
            values[flag]=signature
            rows.append(dict(round=r,variant='trial' if flag else 'control',output=signature,**details,**t))
        compare(values[False],values[True])
    a,b=[median([x for x in rows if x['variant']==label and x['round']]) for label in ('control','trial')]
    return dict(title=title,control_ms=a,trial_ms=b,saved_pct=100*(1-b/a),records=rows)

def profiling(level,folder,pool):
    count=(2,6)[level]
    def trial(flag):
        profile=cProfile.Profile()
        if flag: profile.enable()
        records=[exchange('cadquery',example(i),folder/f'prof{i}.step') for i in range(count)]
        if flag: profile.disable()
        d={k:sum(r[k] for r in records) for k in ('build_ms','write_ms','reopen_ms','verify_ms')}
        if flag:
            stats=io.StringIO()
            pstats.Stats(profile,stream=stats).strip_dirs().sort_stats('cumulative').print_stats(30)
            (OUT/f'profile-{level}.txt').write_text(stats.getvalue(),encoding='utf8')
        return [r['error_mm3'] for r in records],d
    return pair('01 CAD profiling overhead and stage breakdown',trial)

def cache(level,folder,pool):
    keys=[('cadquery',example(i%3),2.5) for i in range((9,24)[level])]
    # Mutate both a diameter and a length while reusing other requests.
    keys[-2]=('cadquery',example(0),3.)
    keys[-1]=('cadquery',(35.5,10.,4.),2.5)
    def trial(flag):
        stored={}; values=[]; builds=0
        for key in keys:
            name,s,r=key
            if flag and key in stored: part=stored[key]
            else:
                builds+=1
                part=solid(name,s,r)
                if flag: stored[key]=part
            values.append(check_solid(part,s,r))
        check(builds==(len(set(keys)) if flag else len(keys)),'cache misses')
        return values,dict(builds=builds,hits=len(keys)-builds)
    return pair('02 Dimension-keyed geometry cache',trial)

def make_unit(i,r):
    plate=solid('profile',example(i),r).translate((i*60.,0,0))
    pin=cq.Solid.makeCylinder(r-.25,9.,cq.Vector(i*60.,0,-1))
    return plate,pin
def incremental(level,folder,pool):
    n=(6,75)[level]; target=n//2
    state=[make_unit(i,2.5) for i in range(n)]
    def trial(flag):
        affected={target} if flag else set(range(n))
        t=now()
        model=[make_unit(i,3. if i==target else 2.5) if i in affected else state[i] for i in range(n)]
        build_ms=elapsed(t)
        sig=[]
        for i,(plate,pin) in enumerate(model):
            r=3. if i==target else 2.5
            v=check_solid(plate.translate((-i*60.,0,0)),example(i),r)
            check(abs(pin.Volume()-math.pi*(r-.25)**2*9)<1e-5 and pin.isValid(),'pin size')
            check(abs(pin.Center().x-i*60.)<1e-6 and abs(pin.Center().y)<1e-6,'alignment')
            if flag and i!=target: check(plate is state[i][0] and pin is state[i][1],'unnecessary rebuild')
            sig.extend([v,pin.Volume()])
        return sig,dict(parts=n*2,rebuilt=len(affected)*2,build_ms=build_ms,verified=n*2)
    return pair('03 Dependent plate and pin rebuild',trial)
def job_build(i):
    s=example(i)
    return check_solid(solid('cadquery',s),s)
def job_verify(item):
    path,i=item
    return check_solid(cq.importers.importStep(path).val(),example(i))
def parallel(level,folder,pool,reading=False):
    items=list(range((6,24)[level]))
    task=job_verify if reading else job_build
    if reading:
        for i in items: solid('cadquery',example(i)).exportStep(str(folder/f'p{i}.step'))
        items=[(str(folder/f'p{i}.step'),i) for i in items]
    def trial(flag):
        t=now()
        out=list(pool[int(flag)].map(task,items,chunksize=1))
        return out,dict(workers=1+int(flag),batch_ms=elapsed(t))
    return pair('14 Parallel STEP validation' if reading else '04 Parallel CAD creation',trial)
def verify_parallel(level,folder,pool): return parallel(level,folder,pool,True)

def booleans(level,folder,pool):
    n=(4,16)[level]
    wp=cq.Workplane('XY').box(n*6,10,3,centered=False).val()
    tools=[cq.Solid.makeCylinder(1.7,5,cq.Vector(3+6*i,5,-1)) for i in range(n)]
    def trial(flag):
        part=wp
        if flag: part=part.cut(*tools)
        else:
            for h in tools: part=part.cut(h)
        V=part.Volume()
        check(part.isValid() and len(part.Solids())==1 and abs(V-(n*60-n*math.pi*1.7**2)*3)<1e-5,'boolean')
        coords=sorted(f.Center().x for f in part.Faces() if f.geomType()=='CYLINDER')
        np.testing.assert_allclose(coords,3+6*np.arange(n),atol=1e-6)
        return [V,*coords],dict(holes=n,operations=1 if flag else n)
    return pair('05 Single Boolean cut with multiple tools',trial)

def batching(level,folder,pool):
    n=(6,16)[level]
    pts=[(30*math.cos(i*math.tau/n),30*math.sin(i*math.tau/n)) for i in range(n)]
    def trial(flag):
        p=cq.Workplane('XY').polyline(pts).close().extrude(4.)
        if flag: p=p.edges('|Z').fillet(1.)
        else:
            for x,y in pts:
                p=p.edges(cq.selectors.NearestToPointSelector((x,y,2.))).fillet(1.)
        shape=p.val()
        check(shape.isValid() and len([f for f in shape.Faces() if f.geomType()=='CYLINDER'])==n,'fillet count')
        expected=4*(n*450*math.sin(math.tau/n)-n*(math.tan(math.pi/n)-math.pi/n))
        check(abs(shape.Volume()-expected)<1e-5,(shape.Volume(),expected))
        return [shape.Volume(),shape.Area()],dict(edges=n)
    return pair('06 One fillet operation for all vertical edges',trial)
def link_face():
    return cq.Face.makeFromWires(cq.Workplane('XY').moveTo(16,0).rect(42,10).val(),
            [cq.Workplane('XY').moveTo(u,0).circle(2.5).val() for u in (0,32)])
def regenerate(level,folder,pool):
    face=link_face()
    n=(5,18)[level]
    def trial(flag):
        vv=[]
        for i in range(n):
            depth=2.5+i*.25
            f=face if flag else link_face()
            part=cq.Shape.cast(BRepPrimAPI_MakePrism(f.wrapped,gp_Vec(0,0,depth)).Shape())
            vv.append(check_solid(part,(32.,10.,depth)))
        return vv,dict(revisions=n)
    return pair('07 Reuse a sketch during thickness edits',trial)

def placed(master,i):
    return master.moved(cq.Location(cq.Vector(i%15*50.,i//15*15.,0)))
def assembly_check(bodies,n):
    check(len(bodies)==n,'assembly count')
    centres=sorted((round(s.Center().x,5),round(s.Center().y,5)) for s in bodies)
    check(centres==sorted((16.+i%15*50.,i//15*15.) for i in range(n)),'assembly locations')
    total=sum(b.Volume() for b in bodies)
    check(abs(total-n*volume(SPEC))<.0001,'assembly material')
    return total
def step(level,folder,pool):
    n=(6,24)[level]
    # Both files contain the same located components. One shares the source shape.
    master=solid('profile',SPEC)
    models=[cq.Compound.makeCompound([placed(master if flag else master.copy(),i) for i in range(n)]) for flag in (False,True)]
    def trial(flag):
        dest=folder/'set.step'
        t=now()
        models[int(flag)].exportStep(str(dest))
        write=elapsed(t)
        t=now()
        shape=cq.importers.importStep(str(dest)).val()
        read=elapsed(t)
        check(shape.isValid(),'invalid STEP assembly')
        return assembly_check(shape.Solids(),n),dict(items=n,bytes=dest.stat().st_size,write_ms=write,read_ms=read)
    return pair('08 Shared STEP representations and reimport',trial)
def assembly(level,folder,pool):
    n=(15,150)[level]
    def trial(flag):
        master=solid('profile',SPEC) if flag else None
        shape=cq.Compound.makeCompound([placed(master if flag else solid('profile',SPEC),i) for i in range(n)])
        check(shape.isValid(),'bad repeated part')
        return assembly_check(shape.Solids(),n),dict(parts=n,builds=1 if flag else n)
    return pair('11 Located assembly instances',trial)

def mesh_data(part,tol=.02,ang=.11):
    BRepTools.Clean_s(part.wrapped)
    v,f=part.tessellate(tol,ang)
    return np.array([a.toTuple() for a in v])[np.asarray(f)]
def mesh_export(level,folder,pool):
    count=(2,10)[level]
    tri=mesh_data(solid('profile',SPEC))
    a=folder/'set.stl'; b=folder/'set.3mf'
    def trial(flag):
        sig=hashlib.sha256()
        for i in range(count):
            # One identical tessellation feeds both output formats.
            a.write_bytes(stl_bytes(tri))
            loaded=stl_read(a.read_bytes())
            first=printable('link',loaded,False,write=False)
            indexed=first if flag else printable('link',loaded,False,write=False)
            write_plate(b,[('link',25,25)],{'link':indexed})
            with zipfile.ZipFile(b) as z:
                model=z.read('3D/3dmodel.model')
                root=ET.fromstring(model)
                check(len(root.findall('.//{*}triangle'))==len(first[1]),'3MF face count')
                check(len(root.findall('.//{*}vertex'))==len(first[0]),'3MF vertex count')
            check(abs(first[2]-volume(SPEC))<.25,'mesh volume')
            sig.update(model);sig.update(a.read_bytes())
        return sig.hexdigest(),dict(triangles=len(tri),exports=count*2,stl_bytes=a.stat().st_size,threemf_bytes=b.stat().st_size)
    rec=pair('09 Share a checked mesh index between STL and 3MF',trial)
    if level:
        (OUT/'link.stl').write_bytes(a.read_bytes())
        (OUT/'link.3mf').write_bytes(b.read_bytes())
    return rec

def preview(level,folder,pool):
    radius=(15.,40.)[level]
    part=cq.Solid.makeCylinder(radius,12)
    def trial(flag):
        start=now()
        mesh=mesh_data(part,.18 if flag else .004,.32 if flag else .04)
        preview_ms=elapsed(start)
        # Chord sag is evaluated on actual tessellated edges of the cylindrical wall.
        def sag(t):
            side=t[np.ptp(t[:,:,2],axis=1)>1.]
            xy=side[:,:,:2]
            return float(max(0,radius-np.linalg.norm((xy+np.roll(xy,1,axis=1))/2,axis=2).min()))
        pre=sag(mesh)
        check(pre<.25,'preview sag')
        final=mesh_data(part,.004,.04)
        err=sag(final)
        check(err<.01,'manufacturing sag')
        printable('final',final,False,write=False)
        return hashlib.sha256(stl_bytes(final)).hexdigest(),dict(preview_ms=preview_ms,preview_faces=len(mesh),
            final_faces=len(final),preview_sag_mm=pre,final_sag_mm=err)
    return pair('10 Adaptive preview with independent full-resolution export',trial)
def memory_worker(count,stream):
    obj=cq.Solid.makeCylinder(20.,6.)
    # An actual fine solid is placed many times. Export one binary STL per instance.
    template=mesh_data(obj,.001,.012)
    printable('master',template,False,write=False)
    gc.collect()
    origin=peak=rss()
    start=now()
    def make(i): return template+np.array([(i%15)*50.,(i//15)*50.,0.])
    parts=(make(i) for i in range(count)) if stream else [make(i) for i in range(count)]
    digest=hashlib.sha256()
    for part in parts:
        data=stl_bytes(part)
        digest.update(data)
        peak=max(peak,rss())
    return dict(peak_mib=peak,increment_mib=max(0.,peak-origin),before_mib=origin,processing_ms=elapsed(start),parts=count,
            bytes_per_part=len(data),digest=digest.hexdigest())
def memory(level,folder,pool):
    def trial(flag):
        # Independent spawned children prevent a previous arm's allocator from contaminating RSS.
        with cf.ProcessPoolExecutor(1,mp_context=mp.get_context('spawn')) as proc:
            m=proc.submit(memory_worker,(30,150)[level],flag).result()
        return m.pop('digest'),m
    out=pair('12 Stream placed STL instances instead of retaining the batch',trial)
    for k in ['peak_mib','increment_mib','processing_ms']:
        ref,new=[median([x for x in out['records'] if x['round'] and x['variant']==label],k) for label in ('control','trial')]
        out[k]=dict(control=ref,trial=new,saved_pct=100*(1-new/ref) if ref else None)
    return out

def alternatives(level,folder,pool):
    load_engines()
    size=(64,128)[level]
    rows=[]
    for r in range(4):
        for name in ENGINES[r:]+ENGINES[:r]:
            info,clock=timer(lambda:exchange(name,example(level),folder/('single.step' if name in CAD else 'single.stl'),size))
            check(info['max_sag_mm']<.004,'radial tolerance')
            rows.append(dict(route=name,round=r,**clock,**info))
    return dict(title='13 Five geometry routes, separated by output format',records=rows,
                route_ms={k:median([x for x in rows if x['round'] and x['route']==k]) for k in ENGINES})

TESTS=(profiling,cache,incremental,parallel,booleans,batching,regenerate,step,mesh_export,preview,assembly,memory,alternatives,verify_parallel)
def main():
    save('host',host())
    data=[];errors=[]
    with tempfile.TemporaryDirectory() as name,contextlib.ExitStack() as stack:
        folder=Path(name)
        pools=[stack.enter_context(cf.ProcessPoolExecutor(k,mp_context=mp.get_context('spawn'))) for k in (1,2)]
        for idx,fn in enumerate(TESTS,1):
            for level in (0,1):
                try:
                    print('Trial',idx,fn.__name__,level,flush=True)
                    value=fn(level,folder,pools)
                    print(value['title'],value.get('saved_pct',''),flush=True)
                    data.append(dict(id=idx,level=level,**value))
                except Exception:
                    errors.append(dict(id=idx,level=level,reason=traceback.format_exc()))
                    traceback.print_exc()
                    save('errors',errors)
                save('techniques',data)
    check(not errors and len(data)==28,[(x['id'],x['level']) for x in errors])
if __name__=='__main__': main()
