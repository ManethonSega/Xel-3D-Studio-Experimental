"""Private, local CAD worker. Programs are data, never executed as Python or raw JS."""
import ast
import base64
import struct
import json
import math
import operator
import re
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import live

import cadquery as cq

PC = sys.argv[1]
STEP = Path("part.step")
CQ_METHODS = set("""
box cylinder sphere wedge moveTo move line lineTo hLine hLineTo vLine vLineTo
threePointArc radiusArc sagittaArc tangentArcPoint polyline spline close rect
circle ellipse polygon slot2D center pushPoints rarray polarArray workplane
faces edges vertices end extrude twistExtrude loft sweep revolve hole cboreHole
cskHole cutBlind cutThruAll cut union intersect fillet chamfer shell translate
rotate mirror mirrorX mirrorY clean combine split
""".split())
PC_FUNCTIONS = set("box cylinder sphere cone torus union difference intersection polygon extrude".split())
PC_METHODS = set("at rotate mirror cut intersect fuse fillet chamfer tag shell".split())
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def number(n):
    require(type(n) in (float, int) and abs(n) <= 1e9, "Expected a finite number within ±1e9")
    return n


def name(s):
    require(re.fullmatch("[a-zA-Z][a-zA-Z0-9_]{0,39}", s), "Invalid name")
    return s


class JSShape(str):
    """Only expressions constructed from approved ParCAD calls may appear unquoted."""


def js(x):
    if isinstance(x, JSShape):
        return str(x)
    return json.dumps(x, allow_nan=False)


def run_pc(*args):
    p = subprocess.run([PC, *args], capture_output=True, timeout=30)
    require(p.returncode == 0, "ParCAD: " + (p.stderr or p.stdout)[-1200:].decode(errors="replace"))
    return p.stdout


def snapshot(frames, label, work):
    # A bounded, display-only replay. The final frame is always the stored STEP in Xel.
    if len(frames) >= 12 or not isinstance(work, cq.Workplane) or not work.solids().size():
        return
    points = bytearray()
    for solid in work.solids().vals():
        verts, faces = solid.tessellate(.1, .25)
        if len(points) + 36*len(faces) > 1024*1024:
            return
        for face in faces:
            for index in face:
                points.extend(struct.pack("<fff", *verts[index].toTuple()))
    if points and sum(len(r["mesh"]) for r in frames)+len(points)*4/3 < 4000000:
        frames.append(dict(label=label,mesh=base64.b64encode(points).decode("ascii")))


def apply_sketch(obj, s):
    require(s["plane"] in ("XY","XZ","YZ") and s["part"]=="P1" and s["op"] in ("cut","add"), "Select one CAD part and a sketch plane")
    points = [tuple(number(x) for x in p) for p in s["points"]]
    require(2 <= len(points) <= 128 and all(len(p)==2 for p in points), "Invalid sketch points")
    wp = cq.Workplane(s["plane"]).workplane(offset=number(s["offset"]))
    a,b = points[:2]
    if s["kind"]=="polygon":
        require(len(points)>=3, "Draw at least three points")
        wp = wp.polyline(points).close()
    else:
        require(len(points)==2, "Draw exactly two points")
        if s["kind"]=="circle":
            wp = wp.center(*a).circle(math.dist(a,b))
        else:
            require(s["kind"]=="rect", "Invalid sketch profile")
            wp = wp.center((a[0]+b[0])/2,(a[1]+b[1])/2).rect(abs(a[0]-b[0]),abs(a[1]-b[1]))
    tool = wp.extrude(number(s["depth"]))
    updated = obj.cut(tool) if s["op"]=="cut" else obj.union(tool)
    require(updated.solids().size()==1 and updated.solids().val().isValid(), "Sketch must leave one valid solid")
    require(abs(updated.solids().val().Volume()-obj.solids().val().Volume())>1e-6, "Sketch did not change the solid")
    return updated


def printable_feature(fn,args):
    # Horizontal holes follow +Y. Local Z points away from the build plate.
    if fn=="printHole":
        require(len(args)==3 and args[0] in ("round","teardrop","diamond"),"Choose round, teardrop or diamond, radius and length")
        kind,r,length=args
        require(0<number(r)<=1000 and 0<number(length)<=5000,"Invalid bore")
        w=cq.Workplane("XZ")
        if kind=="round":
            return w.circle(r).extrude(-length)
        a=r/math.sqrt(2)
        if kind=="teardrop":
            outline=w.moveTo(-a,a).threePointArc((0,-r),(a,a)).lineTo(0,2*a)
        else:
            outline=w.polyline([(-2*a,0),(0,-2*a),(2*a,0),(0,2*a)])
        return outline.close().extrude(-length)
    if fn=="printGusset":
        require(len(args)==4,"Use run, rise, width, angle from vertical")
        run,rise,width,angle=map(number,args)
        require(0<min(run,rise,width) and max(run,rise,width)<=5000 and 15<=angle<=70,"Invalid gusset dimensions")
        require(math.degrees(math.atan2(run,rise))<=angle+1e-6,"Increase rise or shorten rib projection")
        return cq.Workplane("XZ").polyline([(0,0),(0,rise),(run,rise)]).close().extrude(-width)
    require(fn=="printArch" and len(args)==5,"Use width, wall height, depth, bridge limit and overhang angle")
    width,wall,depth,limit,angle=map(number,args)
    require(0<min(width,wall,depth,limit) and max(width,wall,depth)<=5000 and 15<=angle<=70,"Invalid arch")
    # Open a rectangle with printable sloping shoulders and a bounded flat lintel.
    setback=max(0,(width-limit)/2)
    pts=[(0,0),(width,0),(width,wall)]
    if setback:
        h=wall+setback/math.tan(math.radians(angle))
        pts.extend([(width-setback,h),(setback,h)])
    return cq.Workplane("XZ").polyline(pts+[(0,wall)]).close().extrude(-depth)


def build(engine, program, params, sketches, frames=None, return_solid=False):
    pc = engine == "parcad"
    require(pc or engine == "cadquery", "Choose parcad or cadquery")
    env = {name(k): number(v) for k, v in params.items()}
    lines = []
    tree = ast.parse(program)
    require(len(list(ast.walk(tree))) <= 1600, "Simplify the program")

    def value(x):
        if isinstance(x, ast.Name):
            require(x.id in env, "Unknown name " + x.id)
            return env[x.id]
        if isinstance(x, ast.Constant):
            if type(x.value) in (str, bool):
                require(len(str(x.value)) <= 100, "String too long")
                return x.value
            return number(x.value)
        if isinstance(x, (ast.List, ast.Tuple)):
            return tuple(value(v) for v in x.elts)
        if isinstance(x, ast.UnaryOp) and isinstance(x.op, ast.USub):
            return -number(value(x.operand))
        if isinstance(x, ast.BinOp) and type(x.op) in OPS:
            return number(OPS[type(x.op)](number(value(x.left)), number(value(x.right))))
        require(isinstance(x, ast.Call), "Use CAD calls and numeric expressions only")
        f = x.func
        args = [value(a) for a in x.args]
        kw = {name(k.arg): value(k.value) for k in x.keywords if k.arg}
        require(len(kw) == len(x.keywords), "Use explicit keyword arguments")
        if pc:
            require(not kw, "ParCAD takes positional arguments here")
            if isinstance(f, ast.Name) and f.id in PC_FUNCTIONS:
                fn = f.id
            else:
                require(isinstance(f, ast.Attribute) and f.attr in PC_METHODS, "Unsupported ParCAD operation")
                src = value(f.value)
                require(isinstance(src, JSShape), "Select a ParCAD shape")
                fn = str(src) + "." + f.attr
            return JSShape(fn + "(" + ",".join(js(a) for a in args) + ")")
        if isinstance(f,ast.Name) and f.id in ("printHole","printGusset","printArch"):
            require(not kw,"Use positional dimensions")
            return printable_feature(f.id,args)
        if isinstance(f, ast.Attribute) and isinstance(f.value, ast.Name) and f.value.id == "cq" and f.attr == "Workplane":
            return cq.Workplane(*args, **kw)
        require(isinstance(f, ast.Attribute) and f.attr in CQ_METHODS, "Unsupported CadQuery operation")
        src = value(f.value)
        require(isinstance(src, cq.Workplane), "Select a CadQuery workplane")
        if f.attr in ("rarray", "polarArray", "polygon"):
            counts = {"rarray": ("xCount", "yCount"), "polarArray": ("count",), "polygon": ("nSides",)}[f.attr]
            pos = {"rarray": 2, "polarArray": 3, "polygon": 0}[f.attr]
            for i, key in enumerate(counts, pos):
                count = number(args[i] if len(args) > i else kw[key])
                require(1 <= count <= 64, "Use counts from 1 to 64")
                if len(args) > i:
                    args[i] = int(count)
                else:
                    kw[key] = int(count)
        return getattr(src, f.attr)(*args, **kw)

    for step_index, stmt in enumerate(tree.body):
        require(isinstance(stmt, ast.Assign) and len(stmt.targets) == 1 and isinstance(stmt.targets[0], ast.Name),
                "Use one assignment per line and assign the final shape to part")
        key = name(stmt.targets[0].id)
        require(key not in env, "Duplicate name " + key)
        item = value(stmt.value)
        if pc and isinstance(item, JSShape):
            var = "body_" + key
            lines.append("const " + var + " = " + str(item) + ";")
            item = JSShape(var)
        env[key] = item
        if live.root and not pc and isinstance(item, cq.Workplane) and item.solids().size():
            live.shape("Feature · " + key, item.val())
        if live.root and pc and isinstance(item, JSShape) and key != "part" and step_index < 4:
            # Preview only named intermediate solids. A non-solid construction
            # step must not invalidate an otherwise valid design.
            try:
                Path("stage.js").write_text("\n".join(lines + ["return " + str(item) + ";"]), encoding="ascii")
                run_pc("stage.js", "--step", "stage.step", "--out", "views", "--size", "128", "--timeout", "5")
                draft = cq.importers.importStep("stage.step").solids().val()
            except Exception:
                draft = None
            if draft is not None:
                live.shape("Feature · " + key, draft)
        if frames is not None and key != "part" and len(frames)<12:
            if pc and isinstance(item, JSShape):
                Path("stage.js").write_text("\n".join(lines + ["return " + str(item) + ";"]), encoding="ascii")
                run_pc("stage.js","--step","stage.step","--out","views","--size","128","--timeout","10")
                snapshot(frames,key,cq.importers.importStep("stage.step"))
            elif not pc:
                snapshot(frames,key,item)
    obj = env.get("part")
    STEP.unlink(missing_ok=True)
    if pc:
        require(isinstance(obj, JSShape), "Assign a ParCAD shape to part")
        Path("part.js").write_text("\n".join(lines + ["return " + str(obj) + ";"]), encoding="ascii")
        run_pc("part.js", "--step", str(STEP), "--out", "views", "--size", "128", "--timeout", "20")
    else:
        require(isinstance(obj, cq.Workplane) and obj.solids().size() == 1, "Expected one solid named part")
        if return_solid:
            return obj.solids().val()
        cq.exporters.export(obj, str(STEP))
    if sketches:
        obj = cq.importers.importStep(str(STEP))
        for i,s in enumerate(sketches):
            if frames is not None:
                snapshot(frames, "Base solid" if not i else "Sketch "+str(i), obj)
            obj = apply_sketch(obj,s)
        cq.exporters.export(obj, str(STEP))


def measure():
    require(0 < STEP.stat().st_size <= 8388608, "Use a STEP file up to 8 MiB")
    probe = json.loads(run_pc("--probe-step", str(STEP)))["solids"]
    loaded = cq.importers.importStep(str(STEP))
    require(len(probe) == loaded.solids().size() == 1, "Both readers must find exactly one solid")
    solid = loaded.solids().val()
    v = solid.Volume()
    p = probe[0]
    require(solid.isValid() and v > 0 and math.isclose(v, p["volume_mm3"], rel_tol=1e-5, abs_tol=1e-5),
            "STEP invalid or readers disagree about volume")
    b = solid.BoundingBox()
    low, high = [b.xmin, b.ymin, b.zmin], [b.xmax, b.ymax, b.zmax]
    dims = dict(zip(("width", "depth", "height"), (round(y-x, 6) for x, y in zip(low, high))))
    require(all(.01 <= x <= 10000 for x in dims.values()), "Envelope outside 0.01 to 10000 mm")
    surfaces = [f["surface"] for f in p["faces"] if f.get("surface", {}).get("kind") == "cylinder"]
    report = dict(dimensions=dims, volume=round(v, 6), area=round(solid.Area(), 6),
                  parcadVolume=p["volume_mm3"], faceTypes=p["face_types"], solids=1, valid=True,
                  bounds=[low, high], cylinders=surfaces[:32])
    return solid, surfaces, report


def bore(solid, surfaces, report, c):
    axis = "xyz".index(c["axis"])
    center = c["center"]
    require(len(center) == 2, "Supply the other two coordinates in XYZ order")
    low, high = report["bounds"]
    pos = list(map(number, center))
    pos.insert(axis, low[axis] - 1)
    direction = [int(i == axis) for i in range(3)]
    radii = sorted({s["radius"] for s in surfaces if abs(s["axis"][axis]) > .99999999
                    and all(abs(s["origin"][i]-pos[i]) < .00001 for i in range(3) if i != axis)})
    if not radii:
        return None, "No coaxial cylindrical surface"
    r = radii[0]
    length = high[axis] - low[axis] + 2
    gauge = cq.Solid.makeCylinder(r, length, tuple(pos), tuple(direction))
    blocked = solid.intersect(gauge).Volume()
    if blocked > 1e-6:
        return 2*r, "Obstructed through path, overlap %.6g mm³" % blocked
    # Require a full supporting ring, excluding edge scallops and open slots.
    wall = number(c.get("wall", .01))
    require(wall >= .001, "Specify positive radial wall")
    band = c.get("span", [low[axis], high[axis]])
    require(len(band) == 2 and number(band[0]) < number(band[1]), "Invalid ring span")
    pos[axis] = band[0]
    ring = cq.Solid.makeCylinder(r+wall, band[1]-band[0], tuple(pos), tuple(direction)).cut(gauge)
    if ring.cut(solid).Volume() > 1e-6:
        return 2*r, "Incomplete wall around bore over specified span"
    return 2*r, ""


def check(solid, surfaces, report, c):
    metric = c["metric"]
    problem = ""
    if metric == "bore":
        actual, problem = bore(solid, surfaces, report, c)
    elif metric in ("empty", "stock"):
        size, corner = c["size"], c["corner"]
        require(len(size) == len(corner) == 3 and all(number(x) > 0 for x in size), "Invalid gauge box")
        gauge = cq.Solid.makeBox(*size, tuple(map(number, corner)))
        actual = (solid.intersect(gauge) if metric == "empty" else gauge.cut(solid)).Volume()
    else:
        actual = report["volume"] if metric == "volume" else report["dimensions"][metric]
    target = number(c["target"])
    tol = number(c.get("tolerance", .01))
    require(0 <= tol <= 10000 and (metric not in ("stock","empty") or target == 0), "Invalid tolerance or gauge target")
    ok = not problem and abs(target-actual) <= tol + 1e-8
    return dict(metric=metric, target=target, actual=actual, tolerance=tol, passed=ok, reason=problem)


def main(q):
    params, checks = q["parameters"], q["checks"]
    sketches=q.get("sketches") or []
    if q["action"]=="timeline":
        frames=[]
        build(q["engine"],q["program"],params,sketches,frames)
        return dict(frames=frames)
    history, previous = [], {}
    for trial in range(5):
        live.emit("Building CAD features" if trial == 0 else "Correcting dimensions · trial " + str(trial + 1))
        if q["action"] != "inspect":
            build(q["engine"], q["program"], params, sketches)
        live.emit("Inspecting STEP with both readers")
        solid, surfaces, report = measure()
        live.shape("Checking dimensions and fit", solid)
        results = [check(solid, surfaces, report, c) for c in checks]
        history.append(dict(parameters=params.copy(), results=results))
        failed = [i for i, r in enumerate(results) if not r["passed"]]
        live.emit("Checks passed" if not failed else "Checks passing", done=len(results)-len(failed), total=len(results))
        if not failed or q["action"] != "correct" or trial == 4:
            break
        # Only tune named parameters. Read the actual STEP again after each change.
        changed = False
        for i in failed:
            c, result = checks[i], results[i]
            key, y = c.get("adjust"), result["actual"]
            if not key or y is None or result["reason"]:
                continue
            x = params[key]
            lo, hi = number(c["min"]), number(c["max"])
            require(lo <= x <= hi, "Parameter outside adjustment bounds")
            slope = number(c.get("gain", 1))
            if i in previous:
                px, py = previous[i]
                if x != px:
                    slope = (y-py)/(x-px)
            if abs(slope) < 1e-8:
                continue
            previous[i] = (x, y)
            new = max(lo, min(hi, x+(c["target"]-y)/slope))
            if new != x:
                params[key] = new
                changed = True
                break
        if not changed:
            break
    return dict(passed=not failed, history=history, report=report, parameters=params)


if __name__ == "__main__":
    try:
        output = main(json.loads(sys.stdin.buffer.read()))
        print(json.dumps(output, allow_nan=False))
    except Exception as exc:
        print(json.dumps({"error": type(exc).__name__ + ": " + str(exc)[:1200]}))
