"""Generate one-piece, top-access products from mating requirements, in mm.

The search sees only interfaces. No product names, CAD libraries, saved layouts,
model-generated scripts or coordinates enter the search.
"""
from pathlib import Path
import hashlib
import itertools
import json
import math
import random
import re
import sys
import zipfile

sys.path.insert(0, str(Path(__file__).parent))
import cadquery as cq
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from shapely.geometry import Point, LineString, box, Polygon
from shapely.ops import unary_union
from mechanics import require
from manufacture import mesh_of, printable, plates
from dfam import slice_plate

NUMBER = r"([0-9]{1,3}(?:\.[0-9]{1,2})?)"
RULE = re.compile(
    r"(hold|pass|drain|locate) ([1-9]|1[0-2]) ([a-z][a-z -]{0,40}?) "
    + NUMBER + r"(?: *[x×] *" + NUMBER + r")? mm (?:by |at )?"
    + NUMBER + r" mm (deep|through|high)(?: on " + NUMBER + r" mm centers)?"
)
GAP = .35   # per mating face
WALL = 2.4
FLOOR = 3.2


def parse(brief):
    groups = []
    for line in re.split(r"[;\n]", brief.lower().strip()):
        m = RULE.fullmatch(" ".join(line.strip().rstrip(".").split()))
        require(m, "Use a functional clause such as hold 2 tools 16 mm 12 mm deep. "
                "Separate requirements with semicolons. No unsupported clause was skipped.")
        mode, count, label, width, depth, height, sense, pitch = m.groups()
        require(sense == {"hold":"deep", "drain":"deep", "pass":"through", "locate":"high"}[mode],
                "Use deep for hold or drain, through for pass and high for locate.")
        count = int(count)
        w, d, h, p = map(float, [width, depth or width, height, pitch or 0])
        require(3 <= min(w,d) and max(w,d) <= 140 and 4 <= h <= 90, "Interface out of range.")
        require(mode != "drain" or min(w,d) >= 9, "Drain needs at least 9 mm.")
        require(mode != "locate" or h <= 5*(min(w,d)-2*GAP), "Locating pin is too slender.")
        require(not pitch or (count > 1 and w+2*GAP+2*WALL+.5 <= p <= 170), "Infeasible center distance.")
        groups.append(dict(mode=mode, label=label, count=count, width=w, depth=d, height=h,
                           round=not depth, pitch=p))
    require(2 <= sum(g["count"] for g in groups) <= 12, "Specify 2 to 12 interfaces.")
    return groups


def footprint(g, x=0, y=0, margin=0):
    a, b = g["width"]/2+margin, g["depth"]/2+margin
    if g["round"]:
        return Point(x,y).buffer(a, quad_segs=12)
    return box(x-a, y-b, x+a, y+b)


def packing(groups, rng, anisotropy, clearance):
    # Fixed-pitch runs move as rigid clusters. Otherwise each contact is free.
    blocks = []
    for g in groups:
        size = g["count"] if g["pitch"] else 1
        for _ in range(g["count"]//size):
            blocks.append([(g, (i-(size-1)/2)*g["pitch"]) for i in range(size)])
    rng.shuffle(blocks)
    sites, repairs = [], 0
    for block in blocks:
        g = block[0][0]
        if not sites:
            sites.extend((g,dx,0.) for _,dx in block)
            continue
        best = None
        for _ in range(18):
            _, x, y = rng.choice(sites)
            t = rng.uniform(0,2*math.pi)
            u, v = math.cos(t), math.sin(t)
            # Project every collision onto the trial ray. Exit beyond the last
            # exclusion disk so the correction cannot invalidate another fit.
            distance = 0.
            for _, dx in block:
                for other, a, b in sites:
                    radius = lambda f: (f["width"] if f["round"] else math.hypot(f["width"],f["depth"]))/2
                    gap = radius(g)+radius(other)+clearance
                    ox, oy = a-x-dx, b-y
                    disc = gap**2-(ox*v-oy*u)**2
                    if disc > 0:
                        distance = max(distance, ox*u+oy*v+math.sqrt(disc))
            nx, ny = x+u*distance, y+v*distance
            cost = math.hypot(nx*anisotropy, ny/anisotropy)+.25*distance
            if best is None or cost < best[0]:
                best = cost, nx, ny
        sites.extend((g,best[1]+dx,best[2]) for _,dx in block)
        repairs += 1
    return sites, repairs


def envelope(sites, web, blend, extra):
    # Grow a connected graph from contact islands. Allow alternate paths
    # according to available material. Close narrow bays with rolling offsets.
    pads = [footprint(g,x,y,GAP+WALL+.75) for g,x,y in sites]
    edges = sorted((math.dist(a[1:],b[1:]), i,j) for (i,a),(j,b) in
                   itertools.combinations(enumerate(sites),2))
    parts = list(pads)
    roots = list(range(len(sites)))
    for length,i,j in edges:
        if roots[i] == roots[j] and length > extra:
            continue
        old, new = roots[i], roots[j]
        roots = [new if r == old else r for r in roots]
        parts.append(LineString([sites[i][1:],sites[j][1:]]).buffer(web,quad_segs=5))
    form = unary_union(parts)
    form = form.buffer(blend,quad_segs=6).buffer(-blend,quad_segs=6)
    if not isinstance(form, Polygon):
        return None
    # Do not keep accidental slits between braces.
    form = Polygon(form.exterior).simplify(.22)
    if not form.is_valid or form.is_empty:
        return None
    return form


def search(groups, bed, parent, change):
    rng = random.Random(3401)
    pool = []
    for i in range(90 if not parent else 28):
        spacing = rng.uniform(6,16)
        sites, corrections = packing(groups, rng, 10**rng.uniform(-.6,.6), spacing)
        web, blend, extra = rng.uniform(3,14), rng.uniform(1,28), rng.uniform(0,65)
        if parent:
            sites = [(s["need"],s["x"],s["y"]) for s in parent["contacts"]]
            corrections = 0
            web, blend, extra = parent["parameters"]
            scale = rng.uniform(1.25,2.1)
            if change == "lighter":
                web, blend, extra = max(3,web/scale), blend/scale, 0
            elif change == "softer":
                blend, web = blend*scale+4, web+1
            else:
                web, extra = web*scale+1, 180
        outline = envelope(sites,web,blend,extra)
        if outline is None:
            continue
        x,y,X,Y = outline.bounds
        w,d = X-x,Y-y
        if w > bed[0]-10 or d > bed[1]-10:
            continue
        if not all(outline.contains(footprint(g,a,b,GAP+WALL+.15)) for g,a,b in sites):
            continue
        compactness = 4*math.pi*outline.area/outline.length**2
        area = outline.area
        if parent:
            diff = (area-parent["baseArea"])/parent["baseArea"]
            if (change == "lighter" and diff > -.005 or change == "stronger" and diff < .005
                    or change == "softer" and compactness <= parent["compactness"]+.001):
                continue
        pool.append(dict(area=area, compact=compactness, sites=sites, outline=outline,
                         bounds=(w,d), parameters=(web,blend,extra), repairs=corrections,
                         score=area**.5 + .12*(w+d) - 10*compactness))
    require(pool, "No feasible change within the measured constraints. Retain the previous design or revise the brief.")
    if parent:
        return [min(pool,key=lambda p: dict(lighter=p["area"], softer=-p["compact"], stronger=-p["area"])[change])]
    chosen = [min(pool,key=lambda p:p["score"])]
    def signature(p):
        w,d = p["bounds"]
        return np.array([abs(math.log(w/d)), math.log(p["area"]), 2*p["compact"], p["area"]/(w*d)])
    while len(chosen)<3:
        def distance(p):
            return min(np.linalg.norm(signature(p)-signature(q)) for q in chosen)
        new = max(pool, key=lambda p:distance(p)/(1+p["score"]/chosen[0]["score"]))
        require(distance(new)>.12, "Insufficiently distinct feasible designs. Relax space or pitch.")
        chosen.append(new)
    return chosen


def profile(g, x, y, z, delta, h):
    p = cq.Workplane("XY",origin=(x,y,z))
    p = p.circle(g["width"]/2+delta) if g["round"] else p.rect(g["width"]+2*delta,g["depth"]+2*delta)
    return p.extrude(h).val()


def construct(plan):
    face = plan["outline"]
    base = cq.Workplane("XY").polyline(list(face.exterior.coords)[:-1]).close().extrude(FLOOR).val()
    additions, cuts, contacts = [], [], []
    for g,x,y in plan["sites"]:
        h, mode = g["height"], g["mode"]
        if mode == "locate":
            additions.append(profile(g,x,y,FLOOR,-GAP,h))
        else:
            top = h if mode=="pass" else FLOOR+h
            additions.append(profile(g,x,y,FLOOR,GAP+WALL,top-FLOOR))
            z = -1 if mode=="pass" else FLOOR
            cuts.append(profile(g,x,y,z,GAP,top-z+1))
            if mode=="drain":
                cuts.append(cq.Solid.makeCylinder(min(g["width"],g["depth"])*.18,FLOOR+1,(x,y,-.5)))
        contacts.append(dict(need=g,x=x,y=y))
    solid = base.fuse(*additions)
    if cuts:
        solid = solid.cut(*cuts)
    solid = solid.clean()
    require(solid.isValid() and len(solid.Solids())==1, "Disconnected contact or invalid geometry.")
    solid.exportStep("Product.step")
    body = cq.importers.importStep("Product.step").val()
    require(body.isValid() and len(body.Solids())==1 and abs(body.Volume()-solid.Volume())<.01,
            "STEP exchange changed the solid.")
    body = body.Solids()[0]
    # Check swept mating volumes against the re-import, including nearby walls.
    bounds = body.BoundingBox()
    for c in contacts:
        g,x,y = c["need"], c["x"], c["y"]
        mode, h = g["mode"], g["height"]
        if mode == "locate":
            pin = profile(g,x,y,FLOOR+.01,-GAP-.01,h-.02)
            require(pin.cut(body).Volume()<1.e-5 and not body.isInside((x,y,FLOOR+h+.02)), "Short or long pin.")
            gauge = profile(g,x,y,FLOOR+.01,.01,bounds.zlen).cut(profile(g,x,y,FLOOR,-GAP+.01,bounds.zlen+1))
        else:
            z = -.01 if mode=="pass" else FLOOR+.01
            gauge = profile(g,x,y,z,GAP-.01,bounds.zlen+1)
            end = h if mode=="pass" else FLOOR+h
            edge = (x+g["width"]/2+GAP+WALL/2,y)
            require(body.isInside((*edge,end-.02)) and not body.isInside((*edge,end+.02)), "Wrong rim height.")
            if mode!="pass":
                require(body.isInside((x+g["width"]*.32,y,FLOOR-.02)), "Missing seating floor.")
                require(body.isInside((x,y,FLOOR/2)) == (mode=="hold"), "Drain or floor mismatch.")
        require(body.intersect(gauge).Volume()<1.e-5, "Blocked insertion.")
    center = body.Center()
    margin = face.convex_hull.boundary.distance(Point(center.x,center.y))
    require(face.convex_hull.contains(Point(center.x,center.y)) and margin>=2, "Unstable unloaded base.")
    return body, contacts, margin


def render(triangles, width, height, azimuth, elevation):
    # Orthographic depth buffer on the very triangles sent to the slicer.
    a,b = map(math.radians,(azimuth,elevation))
    u = np.array([math.cos(a),math.sin(a),0])
    v = np.array([-math.sin(a)*math.sin(b), math.cos(a)*math.sin(b),math.cos(b)])
    n = np.cross(u,v)
    coords = triangles @ np.stack([u,-v,n]).T
    lo, hi = coords.min((0,1)), coords.max((0,1))
    coords = (coords-(lo+hi)/2)*min((width-35)/(hi[0]-lo[0]),(height-30)/(hi[1]-lo[1]))
    coords += [width/2,height/2,0]
    depth = np.full((height,width),-np.inf)
    pixels = np.full((height,width,3),[242,246,244],dtype=np.uint8)
    for (p,q,r),t in zip(coords,triangles):
        normal = np.cross(t[1]-t[0],t[2]-t[0])
        if normal@n<=1e-8:
            continue
        normal /= np.linalg.norm(normal)
        x0,y0 = np.floor(np.minimum(np.minimum(p,q),r)[:2]).astype(int)
        x1,y1 = np.ceil(np.maximum(np.maximum(p,q),r)[:2]).astype(int)
        Y,X = np.ogrid[y0:y1+1,x0:x1+1]
        l,m = q-p,r-p
        det = l[0]*m[1]-l[1]*m[0]
        s = ((X-p[0])*m[1]-(Y-p[1])*m[0])/det
        t = ((Y-p[1])*l[0]-(X-p[0])*l[1])/det
        z = depth[y0:y1+1,x0:x1+1]
        h = p[2]+s*l[2]+t*m[2]
        mask = (h>z)&(s>=-1e-7)&(t>=-1e-7)&(s+t<=1.0000001)
        z[mask] = h[mask]
        intensity = .56+.40*(normal@(-.47*u+.55*v+.66*n))
        color = np.array([28,157,145]) if normal[2]<.9 else np.array([109,218,191])
        pixels[y0:y1+1,x0:x1+1][mask] = np.clip(color*intensity+12,0,255)
    # Use the actual depth boundaries to reveal blind floors in the plan.
    occupied = np.isfinite(depth)
    heightmap = np.where(occupied,depth,-10000)
    edges = np.zeros_like(occupied)
    for axis in (0,1):
        edges |= np.abs(heightmap-np.roll(heightmap,1,axis))>2
    pixels[edges & occupied] = [8,83,78]
    return Image.fromarray(pixels)


def build(plan, index, bed):
    body, contacts, margin = construct(plan)
    tri = mesh_of(body)
    mesh = printable("Product",tri,False)
    plates({"Product":mesh},bed)
    sliced = slice_plate("Plates/Plate-01.3mf", dict(kind="part",bed=bed,
        process=dict(nozzle=.4,layer=.2,overhang=45,foot=0)))
    require(sliced["supportMM3"]<.01 and sliced["filamentMM"]>0, "Slicer found unsupported geometry.")
    bounds = body.BoundingBox()
    report = dict(contacts=contacts, dimensions=dict(width=bounds.xlen,depth=bounds.ylen,height=bounds.zlen),
        stepHash=hashlib.sha256(Path("Product.step").read_bytes()).hexdigest(),
        baseArea=plan["area"],compactness=plan["compact"],parameters=plan["parameters"],
        volume=body.Volume(),unloadedMargin=margin,clearance=GAP,wall=WALL,floor=FLOOR,
        separationCorrections=plan["repairs"],slicing=sliced,
        printOffset=[-(bounds.xmax+bounds.xmin)/2,-(bounds.ymax+bounds.ymin)/2])
    Path(f"{index}.step").write_bytes(Path("Product.step").read_bytes())
    with zipfile.ZipFile(f"{index}.zip","w",zipfile.ZIP_DEFLATED) as z:
        for path in ["Product.step","STL/Product.stl","Plates/Plate-01.3mf"]:
            z.write(path)
        z.writestr("Checks.json",json.dumps(report))
    return report,tri


def main(q):
    groups = parse(q["brief"])
    bed = q.get("bed",[220,220,250])
    require(len(bed)==3 and all(type(v) in (float,int) and 40<=v<=1000 for v in bed), "Invalid bed.")
    plans = search(groups,bed,q.get("prior"),q.get("change"))
    Path("STL").mkdir()
    Path("Plates").mkdir()
    sheet = Image.new("RGB",(460*len(plans),620),"white")
    pen = ImageDraw.Draw(sheet)
    results = []
    for i,plan in enumerate(plans):
        result,tri = build(plan,i,bed)
        results.append(result)
        sheet.paste(render(tri,452,310,26,32),(460*i,55))
        sheet.paste(render(tri,452,204,0,90),(460*i,368))
        pen.text((460*i+16,16),f"CONCEPT {i+1}     /     {result['volume']/1000:.1f} mL",
                 fill="#08463f",font=ImageFont.load_default(size=20))
        label = " x ".join(f"{n:.1f}" for n in result["dimensions"].values())
        pen.text((460*i+16,580),label+" mm",fill="#08463f",font=ImageFont.load_default(size=17))
    sheet.save("Review.png")
    return dict(passed=True,candidates=results,bed=bed,brief=q["brief"],
                preferred=min(range(len(results)),key=lambda i:results[i]["volume"]),
                review="Inspect both views before adopting. Unloaded geometry only. Test fit and load physically.")


if __name__=="__main__":
    try:
        answer = main(json.load(sys.stdin))
    except ValueError as e:
        answer = dict(passed=False,reason=str(e)[:320])
    print(json.dumps(answer,allow_nan=False))
