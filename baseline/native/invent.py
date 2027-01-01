"""Goal-driven synthesis. All geometry is generated locally from functional targets."""
import hashlib
import json
import math
from pathlib import Path
import random
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).parent))
import cadquery as cq
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import LineString, MultiPoint, box
from shapely.affinity import scale, translate
from shapely.ops import unary_union
import architect
from dfam import slice_plate
from explore import render
from manufacture import mesh_of, printable, plates
from mechanics import require

NUM = r"(\d{1,4}(?:\.\d{1,3})?)"
ITEM = r"(?: [a-z][a-z -]{0,48}?)? "
MOTION = re.compile(
    r"(?:move|slide|shift|travel|drive)" + ITEM + NUM + r" *mm"
    r"(?: (right|left|up|down))?(?: (?:with|over|in) " + NUM + r" *(?:degrees|deg|°))?"
    r"(?: within " + NUM + r" *mm)?"
)
FLEX = re.compile(
    r"(?:deflect|bend|flex|press)" + ITEM + NUM + r" *mm (?:under|with|at) "
    + NUM + r" *n(?: (?:using|at) " + NUM + r" *mpa)?"
)
GRIP = re.compile(
    r"(?:grip|clamp)" + ITEM + NUM + r" *mm(?: thick)? (?:with|at) "
    + NUM + r" *n per side(?: (?:using|at) " + NUM + r" *mpa)?"
)
VOLUME = re.compile(
    r"(?:contain|hold|store|fit)" + ITEM + NUM + r" *ml"
    r"(?: with (?:a |an )?" + NUM + r" *mm (?:mouth|opening))?"
    r"(?: (?:under|below) " + NUM + r" *mm(?: tall)?)?"
)


def parse(text):
    """Match the entire request. Never silently discard a constraint."""
    line = " ".join(text.lower().strip().rstrip(".").split())
    m = MOTION.fullmatch(line)
    if m:
        stroke, direction, swing, tol = m.groups()
        stroke = float(stroke)
        swing = float(swing) if swing else round(max(20, min(48, stroke * 1.4)))
        limit = float(tol) if tol else min(2, stroke * .08)
        require(8 <= stroke <= 50 and 12 <= swing <= 80 and float(swing).is_integer()
                , "Use 8 to 50 mm of travel and 12 to 80 whole degrees.")
        require(.05 <= limit <= min(5,stroke*.15), "Check the path tolerance in mm.")
        return dict(domain="motion", travel=stroke, direction=direction or "right",
                    swing=swing, tolerance=limit)
    m = GRIP.fullmatch(line)
    if m:
        width,load,modulus=m.groups()
        width,f,e=float(width),float(load),float(modulus or 1800)
        require(6<=width<=80 and .2<=f<=15 and 400<=e<=6000,
                "Use 6 to 80 mm stock, 0.2 to 15 N per side and 400 to 6000 MPa.")
        travel = min(3.,max(.65,.055*width))
        return dict(domain="grip", stock=width,travel=travel,load=f,modulus=e,
                    assumedModulus=modulus is None,opening=width-2*travel)
    m = FLEX.fullmatch(line)
    if m:
        stroke, load, modulus = m.groups()
        d, f, e = float(stroke), float(load), float(modulus or 1800)
        require(.5 <= d <= 10 and .2 <= f <= 20 and 400 <= e <= 6000,
                "Use 0.5 to 10 mm of deflection, 0.2 to 20 N and 400 to 6000 MPa.")
        return dict(domain="elastic", travel=d, load=f, modulus=e, assumedModulus=modulus is None)
    m = VOLUME.fullmatch(line)
    if m:
        ml, mouth, ceiling = m.groups()
        v = float(ml)
        r = (v*1000/(2.5*math.pi))**(1/3)
        opening, limit = float(mouth or round(1.7*r)), float(ceiling or 200)
        require(20 <= v <= 2500 and 12 <= opening <= 165 and 24 <= limit <= 350,
                "Use 20 to 2500 mL, 12 to 165 mm mouth and 24 to 350 mm maximum height.")
        return dict(domain="capacity", volumeML=v, opening=opening, maxHeight=limit)
    raise ValueError("No complete supported objective. Use travel in mm, deflection in mm under N, "
                     "or capacity in mL. Do not omit other requirements to force a match.")


def beam_frame(paths, width, depth, modulus, force):
    """Assemble a 2D frame with clamped roots and a shared, movable end block.

    Condense every branch tip onto three rigid pad DOFs. N, mm, MPa.
    The applied transverse load is at the pad center, not at a beam end.
    """
    n = len(paths[0])-2
    size = 3*(1+n*len(paths))
    k = np.zeros((size,size))
    records = []
    center = (paths[0][-1][0]+5,0.)
    for j,path in enumerate(paths):
        coords = np.array(path,float)
        maps = np.zeros((len(path),3,size))
        for i in range(n):
            col = 3*(1+j*n+i)
            maps[i+1,:,col:col+3] = np.eye(3)
        x,y = coords[-1]-center
        maps[-1,:,:3] = [[1,0,-y],[0,1,x],[0,0,1]]
        pieces = []
        for i,(dx,dy) in enumerate(np.diff(coords,axis=0)):
            length = math.hypot(dx,dy)
            c,s = dx/length,dy/length
            rotate = np.array([[c,s,0],[-s,c,0],[0,0,1]])
            t = np.vstack([rotate@maps[i],rotate@maps[i+1]])
            ea = modulus*depth*width
            ei = ea*width**2/12
            a,b,u,v = ea/length,12*ei/length**3,6*ei/length**2,ei/length
            ke = np.array([[a,0,0,-a,0,0],[0,b,u,0,-b,u],[0,u,4*v,0,-u,2*v],
                           [-a,0,0,a,0,0],[0,-b,-u,0,b,-u],[0,u,2*v,0,-u,4*v]])
            k += t.T@ke@t
            pieces.append(ke@t)
        records.append((maps,pieces))
    loads = np.zeros(size)
    loads[1] = force
    sol = np.linalg.solve(k,loads)
    strain = 0.
    displaced = []
    for path,(maps,pieces) in zip(paths,records):
        for matrix in pieces:
            reaction = matrix@sol
            strain = max(strain, abs(reaction[0])/ea +
                         max(abs(reaction[2]),abs(reaction[5]))*width/(2*ei))
        displaced.append((np.array(path)+(maps@sol)[:,:2]).tolist())
    require(np.isfinite(sol).all() and np.linalg.norm(k@sol-loads)<1e-5, "Unstable frame.")
    return sol[:3],float(strain),displaced


def flexures(g,bed,stats):
    rng = random.Random(351)
    pools = {1:[],2:[],3:[]}
    for _ in range(270):
        stats["sampled"] += 1
        count = rng.choice([1,2,3])
        travel = g["travel"]
        span = rng.uniform(max(28,travel*12),min(165,bed[0]-36))
        if span < max(26,travel*11) or span+32>bed[0]:
            continue
        sep = rng.uniform(8,16)
        depth = rng.choice([4,5,6,8,10,12])
        wave = rng.uniform(-.135,.135)*span
        phase = rng.uniform(-1,1)*span*.04
        x = np.linspace(0,span,9)
        paths = []
        for j in range(count):
            offset = j-(count-1)/2
            y = (offset*sep + wave*np.sin(math.pi*x/span) +
                 phase*np.sin(2*math.pi*x/span) + offset*rng.uniform(-2,3)*np.sin(math.pi*x/span))
            paths.append(np.stack([x,y],axis=-1).tolist())
        # Correct the loaded displacement by solving for beam gauge.
        left,right = 1.22,min(5.,sep*.48)
        for iteration in range(11):
            width = (left+right)/2
            result,strain,deformed = beam_frame(paths,width,depth,g["modulus"],g["load"])
            if not iteration:
                before = float(result[1])
            if result[1]>travel:
                left = width
            else:
                right = width
        drift,actual,angle = map(float,result)
        if (abs(actual-travel)>travel*.015 or abs(drift)>.15*travel or strain>.012
                or abs(angle)>.15 or travel/span>.09):
            continue
        # Reject self-contact at intermediate load levels as well as at rest.
        clear = math.inf
        for alpha in np.linspace(0,1,9):
            lines = [LineString(np.array(a)*(1-alpha)+np.array(b)*alpha)
                     for a,b in zip(paths,deformed)]
            for j,line in enumerate(lines):
                for other in lines[:j]:
                    clear = min(clear, line.distance(other)-width)
        if clear<1.5:
            continue
        half = sep*(count-1)/2+7
        root = box(-12,-half,0,half)
        pad = box(span,-half,span+10,half)
        lines = [LineString([(-1,p[0][1]),*p,(span+1,p[-1][1])]) for p in paths]
        outline = unary_union([root,pad]+[line.buffer(width/2,quad_segs=3) for line in lines])
        if outline.geom_type!="Polygon" or len(outline.interiors)!=count-1:
            continue
        if g["domain"]=="grip":
            offset = half+g["opening"]/2
            # Fit the free and displaced branch centerlines on one side of the
            # workpiece, then mirror them about the insertion axis.
            if (abs(angle)>.035 or min(np.array([paths,deformed])[:,:,:,1].flat)
                    +offset-width/2<1.5 or outline.bounds[1]+offset<1.0):
                continue
            upper=translate(outline,yoff=offset)
            bridge=box(-12,-offset,0,offset)
            outline=unary_union([upper,scale(upper,xfact=1,yfact=-1,origin=(0,0)),bridge])
            if outline.geom_type!="Polygon" or len(outline.interiors)!=2*(count-1):
                continue
        if outline.bounds[3]-outline.bounds[1]+2*travel>bed[1]-10:
            continue
        stats["feasible"] += 1
        score = (outline.area*depth/12000 + abs(drift)/travel + strain*42 +
                 abs(angle)*1.3 + abs(actual-travel)/travel)
        proof = dict(branches=count, paths=paths, loaded=deformed, gauge=width, depth=depth,
                     span=span, mountPitch=2*half-9, deflection=actual, drift=drift,
                     initialDeflection=before, padRadians=angle, peakStrain=strain,
                     maxStrain=.012, iterations=11, clearance=None if count==1 else clear,
                     method="Linear 2D beam frame. Ideal clamps and rigid pad. No fatigue or creep prediction.")
        if g["domain"]=="grip":
            proof.update(offset=offset,mountPitch=2*(offset+half)-9,
                         loadedGap=g["opening"]+2*actual,freeGap=g["opening"],
                         forcePerSide=g["load"]*travel/actual)
        pools[count].append((score,outline,proof))
    return pools


def flex_body(option):
    _,shape,data = option
    def wire(ring):
        return cq.Wire.makePolygon([cq.Vector(x,y,0) for x,y in list(ring.coords)[:-1]],close=True)
    part = cq.Solid.extrudeLinear(wire(shape.exterior),[wire(r) for r in shape.interiors],
                                  cq.Vector(0,0,data["depth"]))
    for s in (-1,1):
        part = part.cut(cq.Solid.makeCylinder(1.8,data["depth"]+2,(-6,s*data["mountPitch"]/2,-1)))
    require(len(part.Solids())==1,"Spring branches must share a root.")
    if "offset" in data:
        return {"Gripper":part.Solids()[0]},data,[
            "Print flat with continuous walls. Clamp the left bridge rigidly through the two mounting holes.",
            "Spread both free pads equally and insert the flat sample only between their tips.",
            "The calculated force is per side at mid-pad. Check with a force gauge before use.",
            "Do not use as a lifting or safety clamp. Creep and fatigue are untested."]
    return {"Flexure":part.Solids()[0]},data,[
        "Print flat with continuous walls along the spring arms. Use the specified material modulus.",
        "Fix the two holes in the left block to a rigid support. Leave space under the free arms.",
        "Apply the test force in the positive Y direction at the center of the right pad. Test incrementally.",
        "Validate with a coupon and measure travel before use. The strain estimate excludes local stress concentrations."]


def frustum(r,z):
    return float(np.sum(np.diff(z)*(r[:-1]**2+r[:-1]*r[1:]+r[1:]**2))*math.pi/3)


def shells(g,bed,stats):
    # Optimize free radial fields. The mouth is an invariant, not a scale factor.
    rng = np.random.default_rng(358)
    target = g["volumeML"]*1000
    mouth = g["opening"]/2
    pool = {}
    limit = min(bed[2],g["maxHeight"])
    x = np.linspace(0,1,17)
    for _ in range(460):
        stats["sampled"] += 1
        h = float(rng.uniform(21,limit-.4))
        z = 3+x*(h-3)
        base = math.sqrt(target/(math.pi*(h-3)))
        coeff = rng.uniform(-1,1,4)
        field = sum(c*np.sin((i+1)*math.pi*x)/(i+1)**1.5 for i,c in enumerate(coeff))
        field += rng.uniform(-.6,.6)*(1-x)**2
        radius = base*(1+field*.32)
        radius += (mouth-base)*x**2
        initial = frustum(radius,z)
        weight = (1-x**3)
        # Capacity is quadratic in the correction. Keep the positive radius branch.
        plus,minus = frustum(radius+weight,z),frustum(radius-weight,z)
        a,b = (plus+minus)/2-initial,(plus-minus)/2
        disc = b*b-4*a*(initial-target)
        if disc<=0:
            continue
        radius += weight*((-b+math.sqrt(disc))/(2*a))
        slope = float(np.max(np.abs(np.diff(radius)/np.diff(z))))
        wall = 2.2*math.sqrt(1+slope**2)
        rmax = float(radius.max()+wall)
        if (min(radius)<6 or slope>.78 or 2*rmax>min(bed[:2])-10 or
                radius[0]<.52*radius.max() or radius[0]<h*.15):
            continue
        capacity = frustum(radius,z)
        stats["feasible"] += 1
        volume = frustum(radius+wall,z)-capacity+math.pi*3*(radius[0]+wall)**2
        smooth = float(np.linalg.norm(np.diff(radius,2)))/base
        score = float(volume/target + .35*smooth + .025*h/rmax)
        data = dict(profile=np.stack([radius,z],axis=-1).tolist(), wall=wall, floor=3,
                    initialML=initial/1000, capacityML=capacity/1000,
                    height=h, maxSlope=slope, expectedVolume=float(volume),
                    minimumWall=2.2, iterations=1)
        pool.setdefault(round(h/rmax,1),[]).append((score, None, data))
    return pool


def shell_body(option):
    data = option[2]
    inner = data["profile"]
    outer = [(r+data["wall"],z) for r,z in inner]
    path = [(0,0),(outer[0][0],0),*outer,*reversed(inner),(0,3)]
    part = cq.Workplane("XZ").polyline(path).close().revolve().val()
    return {"Shell":part},data,[
        "Print upright on the flat base. Volume is measured to the rim with no headroom.",
        "Verify wall continuity, fit and stability before use. Liquid tightness and food contact are untested."]


def choose(pool):
    """Diverse viable alternatives, then reserve candidates for manufacturing failures."""
    top = sorted((min(v,key=lambda x:x[0]) for v in pool.values() if v),key=lambda x:x[0])
    selected = []
    def signature(p):
        d = p[2]
        if "profile" in d:
            return np.r_[np.array(d["profile"])[::4,0],d["height"]]
        return np.r_[d["branches"]*200,d["span"],d["depth"]*3,d["paths"][0][4][1]]
    remaining = list(top)
    while remaining and len(selected)<3:
        if not selected:
            winner = remaining[0]
        else:
            winner = max(remaining,key=lambda p:min(np.linalg.norm(signature(p)-signature(s))
                                                   for s in selected)/(1+p[0]))
        selected.append(winner)
        remaining = [p for p in remaining if p is not winner]
    rest = sorted((p for group in pool.values() for p in group if all(p is not s for s in selected)),
                  key=lambda p:p[0])
    for p in selected+rest:
        yield p


def mechanisms(g,bed,stats):
    """Infer input location, output path and linkage connectivity from travel alone."""
    stroke = g["travel"]
    sweep = g["swing"]
    side = min(134, min(bed[:2])-12)
    require(side>=80 and bed[2]>=35, "Insufficient build envelope for the linkage search.")
    unit = dict(right=1,left=-1,up=1j,down=-1j)[g["direction"]]
    mid = complex(side/2,side/2)-unit*1j*side*.155
    seen = []
    for trial,(dx,dy) in enumerate(((.65,.34),(-.65,.34),(0,.32),(.45,.22),(-.5,.4))):
        pivot = mid+unit*(dx*stroke+1j*side*dy)
        goal = dict(envelope=[side,side,36], input=architect.xy(pivot),
                    path=[[sweep*t,*architect.xy(mid+unit*t*stroke)] for t in (-.5,0,.5)],
                    maxBars=5,error=g["tolerance"],seed=19*trial)
        stats["sampled"] += sum(1 for _ in architect.graphs(goal["maxBars"]))
        try:
            winners,_,angles,target = architect.search(goal)
        except ValueError:
            continue
        for item in winners:
            if len(item["bars"])<3 or item["anchors"]<2:
                continue
            points = architect.points(goal,item)
            if any(len(points)==len(other) and max(abs(points-other))<4 for other in seen):
                continue
            seen.append(points)
            stats["feasible"] += 1
            yield item["score"], (goal,item,angles,target), dict(anchors=item["anchors"])


def linkage(option):
    goal,item,angles,target = option[1]
    # Grow a footprint from fixed joints and two flush mounting points.
    # Bolt locations are chosen for separation and clearance from the pivots.
    fixed = architect.points(goal,item)[:item["anchors"]]
    side = goal["envelope"][0]
    mounts = []
    for pivot in [fixed[0],max(fixed,key=lambda x:abs(x-fixed[0]))]:
        choices = [pivot+12*np.exp(1j*t) for t in np.arange(0,math.tau,.2)]
        choices = [z for z in choices if min(z.real,z.imag,side-z.real,side-z.imag)>7
                   and min(abs(fixed-z))>10 and all(abs(old-z)>12 for old in mounts)]
        require(choices,"No clear mounting footprint.")
        mounts.append(max(choices,key=lambda z:abs(z-np.mean(fixed))+
                          sum(abs(z-old) for old in mounts)))
    hull = MultiPoint([architect.xy(x) for x in [*fixed,*mounts]]).convex_hull.buffer(6.7,quad_segs=6)
    base = cq.Workplane("XY").polyline(list(hull.exterior.coords)[:-1]).close().extrude(4.)
    for z in mounts:
        base=base.cut(cq.Workplane("XY").center(*architect.xy(z)).circle(2.15).extrude(5.))
    parts,info,bindings = architect.fabricate(goal,item,base)
    info["sequence"].insert(0,"Fasten Base with two flush or recessed fasteners. Keep the entire sweep clear.")
    # The STEP and STLs are uncoloured, so use the named part references.
    info["sequence"][-1]=info["sequence"][-1].replace("orange input bar","Bar01").replace("amber output collar","last collar")
    measured = architect.verify(goal,item,parts,bindings,angles,target)
    frames = measured["controls"][0]["frames"]
    data = dict(mounts=[architect.xy(z) for z in mounts],bars=item["bars"], anchors=item["anchors"], angles=angles.tolist(), frames=frames,
                target=[architect.xy(p) for p in target], maxError=item["peak"], initialError=item["initialPeak"],
                maxLoopError=measured["maxLoopError"], mobility=1, pairSamples=measured["pairSamples"],
                insertions=measured["insertionPairSamples"], joints=info["joints"], order=list(parts),
                method="One degree of freedom. Sampled kinematics and mesh clearance, no load model.")
    return parts,data,info["sequence"]


def manufacture(option,goal,bed,index):
    domain = goal["domain"]
    maker = dict(motion=linkage, elastic=flex_body, grip=flex_body, capacity=shell_body)[domain]
    parts,proof,notes = maker(option)
    combined = cq.Compound.makeCompound(list(parts.values()))
    dest = Path(f"{index}.step")
    combined.exportStep(str(dest))
    check = cq.importers.importStep(str(dest)).val()
    solids = check.Solids()
    require(len(solids)==len(parts) and check.isValid(), "STEP body count or validity changed.")
    require(math.isclose(check.Volume(),combined.Volume(),rel_tol=.00001), "STEP volume changed.")
    bounds = check.BoundingBox()
    dims = dict(width=bounds.xlen,depth=bounds.ylen,height=bounds.zlen)
    if domain=="capacity":
        require(abs(check.Volume()-proof["expectedVolume"])<.05 and
                abs(bounds.zlen-proof["height"])<.001, "Reimported wall volume or height changed.")
        # Integrate the actual empty volume by subtracting the reopened solid from
        # a bounding cylinder, then identify the void containing the axis.
        r = 1+max(abs(bounds.xmax),abs(bounds.xmin))
        tool = cq.Solid.makeCylinder(r,bounds.zlen,(0,0,0))
        voids = [s for s in tool.cut(check).Solids() if s.isInside((0,0,bounds.zlen-.5))]
        require(len(voids)==1, "The mouth did not separate the inside from the exterior.")
        proof["measuredML"] = voids[0].Volume()/1000
        require(abs(proof["measuredML"]-goal["volumeML"])<.01,"Capacity missed after STEP exchange.")
    # Match the re-imported solids by centers and volume, independent of STEP order.
    meshes,triangles = {},[]
    for name,part in parts.items():
        def distance(body):
            return (part.Center()-body.Center()).Length+abs(body.Volume()-part.Volume())
        solid = min(solids,key=distance)
        require(distance(solid)<.1,"Part registration failed.")
        solids.remove(solid)
        tri = mesh_of(solid)
        triangles.append(tri)
        meshes[name] = printable(name,tri,False)
    layout = plates(meshes,bed)
    slices = []
    paths = [Path("STL")/(name+".stl") for name in parts]
    for num in range(len(layout)):
        plate = Path("Plates")/f"Plate-{num+1:02d}.3mf"
        trial = slice_plate(str(plate),dict(kind="part",bed=bed,
                            process=dict(nozzle=.4,layer=.2,overhang=45,foot=0)))
        require(trial["filamentMM"]>0 and trial["supportMM3"]<.01,
                "Slicer found empty or supported geometry.")
        paths.append(plate)
        slices.append(trial)
    totals = dict(filamentMM=sum(s["filamentMM"] for s in slices),
                  supportMM3=sum(s["supportMM3"] for s in slices),plates=slices)
    report = dict(stepHash=hashlib.sha256(dest.read_bytes()).hexdigest(), dimensions=dims,
                  volume=check.Volume(),parts=list(parts),proof=proof,slicing=totals,
                  objective=goal,score=float(option[0]),instructions=notes)
    with zipfile.ZipFile(f"{index}.zip","w",zipfile.ZIP_DEFLATED) as z:
        z.write(dest,"Product.step")
        for path in paths:
            z.write(path)
        z.writestr("Checks.json",json.dumps(report,indent=2,allow_nan=False))
        z.writestr("Instructions.txt","\n".join(f"{i+1}. {line}" for i,line in enumerate(notes))+"\n")
    if domain=="motion":
        # Preserve every checked pose in the archive and keep chat previews compact.
        count=len(proof["frames"])
        keep=np.linspace(0,count-1,min(25,count),dtype=int)
        proof["samples"]=count
        for key in ("angles","frames","target"):
            proof[key]=[proof[key][i] for i in keep]
    return report,np.concatenate(triangles)


def main(q):
    g = parse(q["brief"])
    bed = q.get("bed",[220,220,250])
    require(len(bed)==3 and all(type(n) in (float,int) and 40<=n<=1000 for n in bed),"Invalid printer bed.")
    stats = dict(sampled=0,feasible=0,rejected=[],built=0)
    domain = g["domain"]
    if domain=="motion":
        options = mechanisms(g,bed,stats)
    else:
        options = choose((flexures if domain in ("elastic","grip") else shells)(g,bed,stats))
    Path("STL").mkdir()
    Path("Plates").mkdir()
    accepted = []
    for option in options:
        if stats["built"]>=10:
            break
        stats["built"] += 1
        try:
            report,tri = manufacture(option,g,bed,len(accepted))
            accepted.append((report,tri))
            if len(accepted)==3:
                break
        except (ValueError,RuntimeError) as err:
            stats["rejected"].append(str(err)[:160])
    require(accepted,"No checked solution within the search budget. "+
            (stats["rejected"][-1] if stats["rejected"] else "Check target, material and printer size."))
    results = [r for r,_ in accepted]
    cost = min(r["slicing"]["filamentMM"] for r in results)
    for r in results:
        r["rankCost"] = round(r["score"]+.12*r["slicing"]["filamentMM"]/cost,6)
    best = min(range(len(results)),key=lambda i:results[i]["rankCost"])
    sheet = Image.new("RGB",(460*len(results),608),"white")
    pen = ImageDraw.Draw(sheet)
    for i,(r,tri) in enumerate(accepted):
        p = r["proof"]
        if domain=="motion":
            label = f"{len(p['bars'])} links   /   {p['maxError']:.2f} mm peak error"
        elif domain=="capacity":
            label = f"{p['measuredML']:.1f} mL   /   {p['height']:.1f} mm high"
        else:
            label = f"{p['deflection']:.2f} mm   /   {100*p['peakStrain']:.2f}% strain"
        title = f"{i+1:02d}   "+("SELECTED" if i==best else "ALTERNATIVE")
        pen.text((460*i+16,16),title,fill="#007461" if i==best else "#45605c",
                 font=ImageFont.load_default(size=20))
        sheet.paste(render(tri,452,295,24,28),(460*i,55))
        sheet.paste(render(tri,452,202,0,90),(460*i,353))
        pen.text((460*i+14,569),label,fill="#08463f",font=ImageFont.load_default(size=18))
    sheet.save("Review.png")
    return dict(passed=True,brief=q["brief"],bed=bed,objective=g,search=stats,candidates=results,
                preferred=best,review=results[best]["proof"].get("method","Capacity verified to rim. Test leaks separately."))


if __name__=="__main__":
    try:
        result = main(json.load(sys.stdin))
    except (ValueError,RuntimeError) as e:
        result = dict(passed=False,reason=str(e)[:320])
    print(json.dumps(result,allow_nan=False))
