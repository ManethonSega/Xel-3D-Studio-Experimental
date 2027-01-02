"""Build the chosen solids and inspect previously unseen views of reopened STEP files."""
from core6 import *
from designs import plate,profile,accepted
from scipy.ndimage import binary_erosion,distance_transform_edt
import cadquery as cq

def build(family,q):
    check(accepted(family,q),'invalid geometry')
    if family=='Vessel':
        r=18.5
        rim=profile(q)
        pts=[(0.,0.)]+rim+[(r,80.),(r,3.2),(0.,3.2)]
        body=cq.Workplane('XZ').polyline(pts).close().revolve(360,(0,0),(0,1)).val()
        v=math.pi*sum((z-y)*(a*a+a*b+b*b)/3 for (a,y),(b,z) in zip(rim,rim[1:]))
        return body,v-math.pi*r*r*76.8,dict(capacity_ml=math.pi*r*r*76.8/1000,bore_mm=37.,height_mm=80.,
                                          min_radial_wall_mm=min(x for x,_ in rim)-r,base_mm=3.2)
    outline,holes,slots=plate(family,q)
    def circle(x,y,r):
        return cq.Wire.makeCircle(r,cq.Vector(x,y,0),cq.Vector(0,0,1))
    if family=='Dial':
        outer=circle(0,0,outline)
        area=math.pi*outline**2
    else:
        outer=cq.Workplane('XY').polyline(outline).close().val()
        area=104*68-4*6*6/2
    cut=[circle(*v) for v in holes]
    area-=math.pi*sum(r*r for x,y,r in holes)
    for x,y,h,w in slots:
        cut.append(cq.Workplane('XY').slot2D(h,w,90).val().translate((x,y,0)))
        area-=(h-w)*w+math.pi*(w/2)**2
    body=cq.Solid.extrudeLinear(outer,cut,cq.Vector(0,0,5))
    return body,area*5,dict(thickness_mm=5.,circular_holes=holes,slots=slots)

def inspect(shape,family,q,expected):
    check(shape.isValid() and len(shape.Solids())==1,'reopened topology')
    vol=shape.Volume()
    check(abs(vol-expected)<.001,('reopened volume',family,vol,expected))
    box=shape.BoundingBox()
    check(abs(box.zlen-(80. if family=='Vessel' else 5.))<1e-4,'height')
    cylindrical=[f for f in shape.Faces() if f.geomType()=='CYLINDER']
    if family=='Vessel':
        check(any(abs(f.Area()-math.pi*37*76.8)<.001 and abs(f.Center().z-41.6)<1e-4
                  for f in cylindrical),'cavity')
        rings=[(edge.arcCenter().z,edge.radius()) for edge in shape.Edges() if edge.geomType()=='CIRCLE']
        path=profile(q)
        for i,(r,z) in enumerate(path):
            if 0<i<len(path)-1:
                a,y=path[i-1]
                b,t=path[i+1]
                if abs((r-a)*(t-z)-(b-r)*(z-y))<1e-7:continue
            check(any(abs(u-z)<1.e-4 and abs(v-r)<1.e-4 for u,v in rings),'profile changed')
    else:
        _,holes,slots=plate(family,q)
        # A semicircular edge has a displaced centroid. Its geometric centre is the slot endpoint.
        circles=[(edge.arcCenter(),edge.radius()) for edge in shape.Edges() if edge.geomType()=='CIRCLE']
        for x,y,r in holes:
            check(any(abs(p.x-x)+abs(p.y-y)+abs(rad-r)<1e-4 for p,rad in circles),'hole')
        for x,y,h,w in slots:
            for sign in (-1,1):
                check(any(abs(p.x-x)+abs(p.y-y-sign*(h-w)/2)+abs(rad-w/2)<1e-4 for p,rad in circles),'slot')
        top=max(shape.Faces(),key=lambda f:f.Center().z)
        check(len(top.Wires())==1+len(holes)+len(slots),'through features')
    return vol

def model(fam,q,colour,dest):
    dest.mkdir(parents=True,exist_ok=True)
    obj,expected,params=build(fam,q)
    step=dest/'solid.step'
    obj.exportStep(str(step))
    obj=cq.importers.importStep(str(step)).val()
    vol=inspect(obj,fam,q,expected)
    mesh=dest/'solid.stl'
    obj.exportStl(str(mesh),.035,.18,relative=False)
    tris=np.fromfile(str(mesh),dtype=[('n','<3f4'),('f','<9f4'),('a','<u2')],offset=84)['f'].reshape(-1,3,3).astype(float)
    a,b,c=tris.transpose(1,0,2)
    mesh_vol=(a*np.cross(b,c)).sum()/6
    check(np.isfinite(tris).all() and abs(mesh_vol/vol-1)<.01,'triangulation volume')
    eyes=[[1,-1.7,.74],[-1.2,-1,.28]] if fam=='Vessel' else [[0,-.55,1],[0,-1.12,1]]
    views=[]
    for j,eye in enumerate(eyes):
        im,sil=pose({'body':tris},{'body':colour},eye,210)
        im.save(dest/f'view{j}.png')
        sil.save(dest/f'sil{j}.png')
        views.append(np.asarray(sil)>0)
    return dict(params=list(q),family=fam,interfaces=params,volume_mm3=vol,analytic_mm3=expected,
                triangles=len(tris),mesh_mm3=float(mesh_vol),eyes=eyes,step_sha=sha(step.read_bytes())),views

def render_job(job):
    family,q,colour,dest=job
    meta,_=model(family,q,colour,dest)
    return meta

def contour_distance(a,b):
    # Symmetric average nearest-boundary distance in pixels, including internal holes.
    u=a^binary_erosion(a)
    v=b^binary_erosion(b)
    return float((distance_transform_edt(~v)[u].mean()+distance_transform_edt(~u)[v].mean())/2)

def assess(folder,target):
    metrics=[]
    for i in range(2):
        b=np.asarray(Image.open(folder/f'sil{i}.png'))>0
        # The rasterizer samples integer pixel centres, with the reflection axis at n / 2.
        a=np.roll(np.fliplr(b),1,axis=1) if target is None else np.asarray(Image.open(target/f'sil{i}.png'))>0
        metrics.append(dict(contour_px=contour_distance(a,b),overlap=float((a&b).sum()/(a|b).sum())))
    return metrics
