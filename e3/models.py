"""Profile-based CAD, analytical checks and E2 reuse, shared by every implementation."""
from search import *
from combined import layout
from cases import edges
import cadquery as cq
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

def section_profile(q):
    k=int(q[0]);w,h,t=np.array(q[1:])/5
    x=w/2;y=h/2
    wp=cq.Workplane('XY')
    if k==0:return wp.rect(w,h)
    if k==1:
        points=[(-x,-y),(x,-y),(x,-y+t),(t/2,-y+t),(t/2,y-t),(x,y-t),(x,y),(-x,y),(-x,y-t),(-t/2,y-t),(-t/2,-y+t),(-x,-y+t)]
        return wp.polyline(points).close()
    if k==2:return wp.rect(w,h).rect(w-2*t,h-2*t)
    if k==3:return wp.rect(w,h).pushPoints([(-(w-t)/4,0),((w-t)/4,0)]).rect((w-3*t)/2,h-2*t)
    if k==4:
        return wp.polyline([(-t,-y),(t,-y),(t,-t),(x,-t),(x,t),(t,t),(t,y),(-t,y),(-t,t),(-x,t),(-x,-t),(-t,-t)]).close()
    raise ValueError(k)

def vessel_spec(q,edit):
    # Derive the precise inner height independently from four conical frusta.
    radii=np.r_[np.array(q)/10.,16.]
    a,b=radii[:-1],radii[1:]
    coef=math.pi*np.sum(a*a+a*b+b*b)/12.
    h=math.ceil(round(85000*5/coef,8))/5.
    return radii,h,2.0 if edit else 1.8

def build(task,q,edit):
    if task=='arm':
        return section_profile(q).extrude(82. if edit else 80.).val()
    r,h,t=vessel_spec(q,edit)
    z=np.linspace(2.4,h+2.4,5)
    pts=[(0.,0.),(r[0]+t,0.)]+list(zip(r+t,z))+list(zip(r[::-1],z[::-1]))+[(0.,2.4)]
    return cq.Workplane('XZ').polyline(pts).close().revolve(360,(0,0),(0,1)).val()

def inspect_part(task,q,edit,shape):
    check(shape.isValid() and len(shape.Solids())==1,'STEP topology')
    box=shape.BoundingBox()
    dims=np.array([box.xlen,box.ylen,box.zlen])
    props=GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped,props,1.e-8)
    vol=props.Mass()
    if task=='arm':
        w,h,_=np.array(q[1:])/5
        a,ix,iy=section(np.array([q]))[:,0]
        length=82. if edit else 80.
        expected=a*length
        matrix=props.MatrixOfInertia()
        measured=np.array([matrix.Value(i,i) for i in [1,2]])/length-a*length*length/12
        np.testing.assert_allclose(measured,[ix,iy],rtol=1.e-7,atol=.00001)
        target=[w,h,length]
        data=dict(inertia=measured.tolist())
    else:
        r,h,t=vessel_spec(q,edit)
        target=[2*(r.max()+t)]*2+[h+2.4]
        inner=0.;shell=math.pi*(r[0]+t)**2*2.4
        for a,b in zip(r,r[1:]):
            inner+=math.pi*h/12*(a*a+a*b+b*b)
            shell+=math.pi*h/4*(t*(a+b)+t*t)
        expected=shell
        check(85000-1e-6<=inner<=85500+1e-6,'capacity')
        # Reconstruct the inner profile from circular STEP edges. Allow OCCT to merge collinear spans.
        rings=[(e.Center().z,e.radius()) for e in shape.Edges() if e.geomType()=='CIRCLE']
        def has_ring(i,rad):
            return any(abs(z-(2.4+h*i/4))<1e-5 and abs(radius-rad)<1e-5 for z,radius in rings)
        for i,rad in enumerate(r):
            if i in (0,4) or abs(2*r[i]-r[i-1]-r[i+1])>1e-8:
                # With a vertical first span, OCCT merges the outer wall into the base cylinder.
                straight=i==0 and abs(r[0]-r[1])<1e-8
                outer=has_ring(i,rad+t) or (straight and any(abs(z)<1e-5 and abs(radius-rad-t)<1e-5 for z,radius in rings))
                check(has_ring(i,rad) and outer,('radial section',i,rad,rings))
        data=dict(capacity_ml=inner/1000,mouth=32.,radial_wall=t)
    np.testing.assert_allclose(dims,target,rtol=0,atol=.00001)
    check(abs(vol-expected)<1e-4,('volume',task,vol,expected))
    return dict(volume=vol,volume_error=abs(vol-expected),**data)

def motion_input(q):
    spec=np.array(q)/10
    return spec,reference(spec[None,:],2)['motion'][0]

def produce(job):
    task,q,edit,dest,prior=job
    if task=='motion':
        spec,pose=motion_input(q)
        d,blob=layout((spec,pose,3. if edit else 2.5,dest,True,prior))
    else:
        start=now()
        if prior is None: part=build(task,q,edit)
        build_ms=elapsed(start)
        start=now()
        if prior is None: part.exportStep(str(dest))
        else: dest.write_bytes(prior)
        blob=dest.read_bytes()
        write_ms=elapsed(start)
        start=now()
        d=inspect_part(task,q,edit,cq.importers.importStep(str(dest)).val())
        d.update(build_ms=build_ms,write_ms=write_ms,recheck_ms=elapsed(start),bytes=len(blob),reused=prior is not None)
    return d,blob

def render(pool,folder,task,params,phase,cache):
    jobs=[];keys=[]
    for i,params_i in enumerate(params):
        edit=phase=='edit' and i==0
        key=(task,tuple(params_i),edit,'e3-v1')
        keys.append(key)
        jobs.append((task,params_i,edit,folder/f'{task}-{i}.step',cache.get(key)))
    out=list(pool.map(produce,jobs)) if pool else list(map(produce,jobs))
    for k,(_,blob) in zip(keys,out):cache[k]=blob
    stats=[r for r,_ in out]
    check([s['reused'] for s in stats]==[phase=='repeat' or (phase=='edit' and i>0) for i in range(5)],'cache identity')
    return stats

def negative_controls(folder,choices):
    # Verify that a stale file fails independently of a cache-key comparison.
    rejected=[]
    for task,params in choices.items():
        dest=folder/'bad.step'
        for reverse in [False,True]:
            d,blob=produce((task,params[0],reverse,dest,None))
            try:produce((task,params[0],not reverse,dest,blob))
            except (ValueError,AssertionError) as err:
                rejected.append(dict(task=task,reverse=reverse,reason=str(err)[:160]))
            else:raise AssertionError('stale geometry accepted')
    return rejected
