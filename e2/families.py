"""Ten generated CAD stress fixtures for E2. Dimensions in mm, not production part definitions."""
from common import *
import math,traceback,tempfile,zipfile
import cadquery as cq
import numpy as np
from geometry import solid
from cases import original_beam

def bracket(large,edit):
    n=8 if large else 2
    length=n*12
    body=cq.Workplane('YZ').polyline([(0,0),(26,0),(26,4),(4,4),(4,28),(0,28)]).close().extrude(length).val()
    r=2.7 if edit else 2.5
    drills=[cq.Solid.makeCylinder(r,8,cq.Vector(6+i*12,15,-2)) for i in range(n)]
    result=body.cut(*drills)
    check(abs(result.Volume()-(length*(26*4+24*4)-n*math.pi*r*r*4))<.0001,'bracket cut')
    return [result],dict(holes=n)

def vent(large,edit):
    nx,ny=(40,25) if large else (10,10)
    r=1.6 if edit else 1.5
    holes=[(2.5+5*i,2.5+5*j) for i in range(nx) for j in range(ny)]
    face=(cq.Workplane('XY').moveTo(2.5*nx,2.5*ny).rect(5*nx,5*ny).pushPoints(holes).circle(r))
    part=face.extrude(2.).val()
    check(abs(part.Volume()-2.*nx*ny*(25.-math.pi*r*r))<.0001,'vent volume')
    return [part],dict(holes=len(holes))

def threaded(large,edit):
    # Both external and internal surfaces follow an actual helical sweep.
    turns=8 if large else 3
    pitch=3.25 if edit else 3.
    length=turns*pitch
    def helix(extra):
        r=5.+extra
        path=cq.Wire.makeHelix(pitch,length,r)
        return (cq.Workplane('XZ').polyline([(r,-.85),(r+1.1,0),(r,.85)]).close()
                .sweep(path,isFrenet=True).val().translate((0,0,1.3)))
    screw=cq.Solid.makeCylinder(5.2,length+2.6).fuse(helix(0.))
    blank=cq.Workplane('XY').polygon(6,21.).extrude(length+2.6).val()
    cutter=cq.Solid.makeCylinder(5.48,length+4.6,cq.Vector(0,0,-1)).fuse(helix(.28))
    nut=blank.cut(cutter).translate((22,0,0))
    check(screw.Volume()>math.pi*5.2**2*(length+2.6),'thread missing')
    return [screw,nut],dict(turns=turns,pitch=pitch)

def gear(large,edit):
    # Simplified tooth flanks isolate geometric workload from transmission design.
    n=5 if large else 3
    depth=5.5 if edit else 5.
    def teeth(k,r):
        profile=[]
        for i in range(k):
            for f,dr in [(0,-.55),(.22,.55),(.56,.55),(.78,-.55)]:
                a=(i+f)*math.tau/k
                profile.append(((r+dr)*math.cos(a),(r+dr)*math.sin(a)))
        return cq.Workplane().polyline(profile).close().extrude(depth).val()
    def wheel(k):
        return teeth(k,k).cut(cq.Solid.makeCylinder(1.7,depth+2,cq.Vector(0,0,-1)))
    sun=wheel(4*n);planet=wheel(2*n)
    ring=cq.Solid.makeCylinder(8*n+5,depth).cut(teeth(8*n,8*n+2.6))
    return [sun,ring]+[planet.translate((6*n+1.25,0,0)).rotate((0,0,0),(0,0,1),i*360/n) for i in range(n)],dict(planets=n,sun_teeth=4*n)

def iris(large,edit):
    n=12 if large else 6
    leaf=(cq.Workplane('XY').moveTo(0,-4).threePointArc((18,-8),(32,0))
          .threePointArc((13,1),(0,4)).threePointArc((-4,0),(0,-4)).close().extrude(.8).val())
    leaf=leaf.cut(cq.Solid.makeCylinder(1.6 if edit else 1.4,3,cq.Vector(0,0,-1)))
    ring=cq.Workplane().circle(42).circle(30).extrude(2).val()
    parts=[leaf.rotate((0,0,0),(0,0,1),145.).translate((36,0,2.2+i*.9))
           .rotate((0,0,0),(0,0,1),i*360/n) for i in range(n)]
    return [ring]+parts,dict(leaves=n)

def flex(large,edit):
    count=3 if large else 1
    amp=4.5 if edit else 4.
    paths=[[(i*4.,j*14.+amp*math.sin(math.pi*i/16)) for i in range(17)] for j in range(-(count//2),count//2+1)]
    f=original_beam()
    gauge=2.2 if edit else 2.
    sol,strain,_=f(paths,gauge,5.,2150.,.12)
    arms=[]
    for path in paths:
        outline=[(x,y-gauge/2) for x,y in path]+[(x,y+gauge/2) for x,y in reversed(path)]
        arms.append(cq.Workplane().polyline(outline).close().extrude(5).val())
    ends=[cq.Solid.makeBox(8,14.*count,5.,cq.Vector(x,-7.*count,0.)) for x in (-7.5,63.5)]
    return [arms[0].fuse(*arms[1:],*ends)],dict(branches=count,linear_deflection_mm=float(sol[1]),peak_strain=float(strain))

def lamp(large,edit):
    n=10 if large else 5
    wp=cq.Workplane()
    for i in range(n):
        u=i/(n-1)
        if i: wp=wp.workplane(offset=70/(n-1))
        wp=wp.ellipse(22+7*math.sin(1.6*math.pi*u),19+5*math.sin(2.6*math.pi*u+.4))
    body=wp.loft(combine=False,ruled=False).val()
    core=cq.Solid.makeCylinder(10.5 if edit else 10.,74,cq.Vector(0,0,-2))
    return [body.cut(core)],dict(sections=n)

def weave(large,edit):
    n=10 if large else 6
    pitch=6.
    h=1.55 if edit else 1.4
    def strip(side):
        pts=[(x*.75,side*h*math.cos(math.pi*x/8)) for x in range(-4,8*n-3)]
        wall=.35 if edit else .32
        loop=[(x,z-wall) for x,z in pts]+[(x,z+wall) for x,z in reversed(pts)]
        return cq.Workplane('XZ').polyline(loop).close().extrude(2.4).val().translate((0,1.2,0))
    variants=[strip(1),strip(-1)]
    pieces=[]
    for i in range(n):
        pieces.append(variants[i%2].translate((0,i*pitch,0)))
        pieces.append(variants[(i+1)%2].rotate((0,0,0),(0,0,1),90.).translate((i*pitch,0,0)))
    return pieces,dict(strips=2*n,crossings=n*n)

def assembly(large,edit):
    n=150 if large else 15
    plate=solid('profile',(32.,10.,4.))
    other=solid('profile',(32.,10.,4.),3.) if edit else plate
    return [(plate if i else other).translate((i%15*50.,i//15*15.,0)) for i in range(n)],dict(components=n)

def packdock(large,edit):
    n=12 if large else 4
    width=75 if edit else 70
    shell=cq.Solid.makeBox(125,width+6,30).cut(cq.Solid.makeBox(119,width,32,cq.Vector(3,3,3)))
    vents=[cq.Solid.makeBox(5,width-12,7,cq.Vector(8+i*9,9,-2)) for i in range(n)]
    shell=shell.cut(*vents)
    rails=[cq.Solid.makeBox(115,3,4,cq.Vector(5,a,4)) for a in [-3,width+6]]
    tray=shell.fuse(*rails)
    dock=(cq.Workplane('YZ').polyline([(0,0),(0,46),(55,46),(55,41),(5,41),(5,5),(30,5),(30,0)])
          .close().extrude(90).val().translate((0,width+22,0)))
    return [tray,dock],dict(vents=n,inside_width=width)

FAMILIES=[bracket,vent,threaded,gear,iris,flex,lamp,weave,assembly,packdock]

def validate(path,volumes,boxes,metadata):
    body=cq.importers.importStep(str(path)).val()
    parts=body.Solids()
    check(body.isValid() and len(parts)==len(volumes),('invalid STEP bodies',len(parts),len(volumes)))
    measured=sorted(p.Volume() for p in parts)
    np.testing.assert_allclose(measured,volumes,rtol=1.e-5,atol=.0001)
    bounds=sorted([p.BoundingBox().xlen,p.BoundingBox().ylen,p.BoundingBox().zlen] for p in parts)
    np.testing.assert_allclose(np.sort(bounds,axis=0),np.sort(boxes,axis=0),rtol=0,atol=.001)
    if 'holes' in metadata:
        check(len([f for f in body.Faces() if f.geomType()=='CYLINDER'])==metadata['holes'],'hole count changed')
    return sum(measured),max(abs(x-y) for x,y in zip(volumes,measured))
def fixtures(fn,large,work):
    dest=work/'fixture.step'
    records=[]
    saved={}
    def one(edit,cached):
        key=(fn.__name__,large,edit)
        t=now()
        if cached and key in saved:
            data,v,b,meta=saved[key]
            dest.write_bytes(data)
            build=0.;export=elapsed(t)
        else:
            parts,meta=fn(large,edit)
            shape=cq.Compound.makeCompound(parts)
            build=elapsed(t)
            v=sorted(p.Volume() for p in parts)
            b=[[p.BoundingBox().xlen,p.BoundingBox().ylen,p.BoundingBox().zlen] for p in parts]
            check(len(shape.Solids())==len(parts) and shape.isValid(),'source bodies')
            t=now()
            shape.exportStep(str(dest))
            data=dest.read_bytes()
            export=elapsed(t)
            if not saved: saved[key]=(data,v,b,meta)
        t=now()
        volume,error=validate(dest,v,b,meta)
        return dict(build_ms=build,export_ms=export,check_ms=elapsed(t),bodies=len(v),volume=volume,
            error_mm3=error,bytes=len(data),parameters=meta)
    for r in range(4):
        for cached in ([False,True] if r%2==0 else [True,False]):
            gc.collect()
            result,clock=timer(lambda:one(False,cached))
            if records: check(abs(result['volume']-records[0]['volume'])<.001,'cached geometry drift')
            records.append(dict(round=r,cached=cached,**clock,**result))
        if r==0:
            with zipfile.ZipFile(OUT/f'{fn.__name__}-{int(large)}.zip','w',zipfile.ZIP_DEFLATED) as z:
                z.write(dest,fn.__name__+'.step')
    revised,clock=timer(lambda:one(True,True))
    check(revised['build_ms']>0 and abs(revised['volume']-records[0]['volume'])>1e-6,'unchanged edit')
    ctrl,reuse=[median([x for x in records if x['round'] and x['cached']==arm]) for arm in [False,True]]
    return dict(name=fn.__name__,level=int(large),control_ms=ctrl,reuse_ms=reuse,saved_pct=100*(1-reuse/ctrl),
                edited=dict(**clock,**revised),records=records)
def main():
    save('host',host())
    data=[];errors=[]
    choices=os.environ.get('E2_FAMILIES','').split()
    with tempfile.TemporaryDirectory() as work:
        for fn in FAMILIES:
            if choices and fn.__name__ not in choices: continue
            for large in [False,True]:
                print(fn.__name__,large,flush=True)
                try:
                    record=fixtures(fn,large,Path(work))
                    print('Verified',record['name'],record['level'],record['control_ms'],record['reuse_ms'],flush=True)
                    data.append(record)
                    save('families',data)
                except Exception:
                    errors.append(dict(name=fn.__name__,level=int(large),error=traceback.format_exc()))
                    traceback.print_exc()
                    save('errors',errors)
    check(not errors and len(data)==2*(len(choices) if choices else len(FAMILIES)),[(d['name'],d['level']) for d in errors])
if __name__=='__main__': main()
