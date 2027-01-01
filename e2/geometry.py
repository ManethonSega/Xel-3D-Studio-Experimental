"""One common two-bore link. B-rep and mesh exchange are deliberately separate."""
from common import *
import math, struct, tempfile
import numpy as np
import cadquery as cq
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder, BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.gp import gp_Pnt, gp_Dir, gp_Ax2
from manufacture import printable
CAD=('occt','cadquery','build123d')
MESH=('manifold','cgal')
ENGINES=CAD+MESH
def load_engines():
    global bd,mf,Point_2,CDT
    import build123d as bd
    import manifold3d as mf
    from CGAL.CGAL_Kernel import Point_2
    from CGAL.CGAL_Triangulation_2 import Constrained_Delaunay_triangulation_2 as CDT

def volume(spec,r=2.5):
    L,w,t=spec
    return ((L+w)*w-2*math.pi*r*r)*t

def solid(name,spec,r=2.5):
    L,w,t=map(float,spec)
    if name=='occt':
        x=BRepPrimAPI_MakeBox(gp_Pnt(-w/2,-w/2,0),L+w,w,t).Shape()
        for u in (0.,L):
            tool=BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(u,0,-1),gp_Dir(0,0,1)),r,t+2).Shape()
            op=BRepAlgoAPI_Cut(x,tool)
            check(op.IsDone(),'OCCT cut')
            x=op.Shape()
        return cq.Shape.cast(x)
    if name=='cadquery':
        blank=cq.Workplane('XY').moveTo(L/2,0).rect(L+w,w).extrude(t)
        holes=cq.Workplane('XY').pushPoints([(0,0),(L,0)]).circle(r).extrude(t)
        return blank.cut(holes).val()
    if name=='build123d':
        blank=bd.Pos(L/2,0,t/2)*bd.Box(L+w,w,t)
        tools=[bd.Pos(x,0,t/2)*bd.Cylinder(r,t+2) for x in (0,L)]
        obj=blank-tools[0]-tools[1]
        return cq.Shape.cast(obj.wrapped)
    if name=='profile':
        return (cq.Workplane('XY').moveTo(L/2,0).rect(L+w,w)
                .pushPoints([(0,0),(L,0)]).circle(r).extrude(t).val())
    raise ValueError(name)

def cgal(spec,n):
    L,w,t=map(float,spec)
    ct=CDT()
    loops=[[(-w/2,-w/2),(L+w/2,-w/2),(L+w/2,w/2),(-w/2,w/2)]]
    loops.extend([[(u+2.5*math.cos(-2*math.pi*i/n),2.5*math.sin(-2*math.pi*i/n)) for i in range(n)] for u in [0,L]])
    group={}
    tris=[]
    for idx,loop in enumerate(loops):
        handles=[ct.insert(Point_2(x,y)) for x,y in loop]
        for j,q in enumerate(loop):
            group[q]=idx
            ct.insert_constraint(handles[j-1],handles[j])
            p=loop[j-1]
            tris.extend([[(p[0],p[1],0),(*q,0),(*q,t)],[(*p,0),(*q,t),(*p,t)]])
    # Each convex hole's discarded faces have all three vertices on that hole.
    for face in ct.finite_faces():
        pts=[face.vertex(k).point() for k in range(3)]
        xy=[(p.x(),p.y()) for p in pts]
        gids={group[v] for v in xy}
        if len(gids)==1 and 0 not in gids: continue
        tris.extend([[(*p,t) for p in xy],[(*p,0) for p in reversed(xy)]])
    return np.asarray(tris,float)

def mesh(name,spec,n):
    L,w,t=map(float,spec)
    if name=='cgal': return cgal(spec,n)
    check(name=='manifold',name)
    part=mf.Manifold.cube((L+w,w,t)).translate((-w/2,-w/2,0.))
    for u in (0.,L):
        part=part-mf.Manifold.cylinder(t+2,2.5,2.5,n).translate((u,0.,-1.))
    m=part.to_mesh()
    return np.asarray(m.vert_properties,dtype=float)[m.tri_verts,:3]
def check_mesh(tri,spec,n):
    L,w,t=spec
    v,f,V=printable('link',tri,False,write=False)
    check(len(f)==len(tri) and len(v)-len(f)/2==-2,'two-bore topology')
    check(np.max(abs(np.ptp(v,axis=0)-[L+w,w,t]))<.00005,'mesh bounds')
    # Validate bore vertices and chord lengths on the upper surface independently.
    for cx in (-L/2,L/2):
        xy=v[np.isclose(v[:,2],t,atol=2e-5),:2].astype(float)-[cx,0]
        ring=xy[abs(np.linalg.norm(xy,axis=1)-2.5)<.00003]
        ang=np.sort(np.arctan2(ring[:,1],ring[:,0]))
        check(len(ang)==n and np.max(np.diff(np.r_[ang,ang[0]+2*math.pi]))<2*math.pi/n+.00002,'bore polygon')
    poly=((L+w)*w-n*2.5**2*math.sin(2*math.pi/n))*t
    check(abs(V-poly)<max(.003,poly*2e-6),(V,poly))
    return V
def check_solid(part,spec,r=2.5):
    L,w,t=spec
    check(part.isValid() and len(part.Solids())==1,'invalid solid')
    box=part.BoundingBox()
    check(max(abs(x-y) for x,y in zip((box.xlen,box.ylen,box.zlen),(L+w,w,t)))<1e-5,'link size')
    cylinders=sorted([f for f in part.Faces() if f.geomType()=='CYLINDER'],key=lambda f:f.Center().x)
    check(len(cylinders)==2,'missing bore')
    for f,u in zip(cylinders,[0,L]):
        check((f.Center()-cq.Vector(u,0,t/2)).Length<1e-5 and abs(f.Area()-math.tau*r*t)<1e-5,'bore position or area')
    V=part.Volume()
    check(abs(V-volume(spec,r))<1e-5,'link volume')
    return V
DT=np.dtype([('normal','<3f4'),('f','<9f4'),('flag','<u2')])
def stl_bytes(tri):
    rec=np.zeros(len(tri),DT)
    rec['f']=tri.reshape(-1,9)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    rec['normal']=normal/np.linalg.norm(normal,axis=1)[:,None]
    return bytes(80)+struct.pack('<I',len(tri))+rec.tobytes()
def stl_read(data):
    check(len(data)==84+50*struct.unpack_from('<I',data,80)[0],'STL length')
    return np.frombuffer(data,dtype=DT,offset=84)['f'].reshape(-1,3,3).astype(float)
def exchange(name,spec,path,n=96):
    iscad=name in CAD
    start=now()
    x=solid(name,spec) if iscad else mesh(name,spec,n)
    build=elapsed(start)
    start=now()
    if iscad: x.exportStep(str(path))
    else: path.write_bytes(stl_bytes(x))
    output=elapsed(start)
    start=now()
    back=cq.importers.importStep(str(path)).val() if iscad else stl_read(path.read_bytes())
    reopen=elapsed(start)
    start=now()
    V=check_solid(back,spec) if iscad else check_mesh(back,spec,n)
    return dict(build_ms=build,write_ms=output,reopen_ms=reopen,verify_ms=elapsed(start),
        bytes=path.stat().st_size,error_mm3=abs(V-volume(spec)),max_sag_mm=0 if iscad else 2.5*(1-math.cos(math.pi/n)))
if __name__=='__main__':
    import sys
    if len(sys.argv)==1: load_engines()
    with tempfile.TemporaryDirectory() as work:
        for name in (ENGINES if len(sys.argv)==1 else ['occt','cadquery','build123d','profile']):
            if name=='build123d': import build123d as bd
            if name=='profile':
                print(name,check_solid(solid(name,(30.,9.,4.)),(30.,9.,4.)))
            else: print(name,exchange(name,(30.,9.,4.),Path(work)/('a.step' if name in CAD else 'a.stl')))
