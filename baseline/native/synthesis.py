"""Fit a shared CAD dimension to a motion objective. No product-specific geometry."""

import json
import math
from pathlib import Path

import numpy as np
from motion import linkage, require, validate


def finite(x):
    return type(x) in (int, float) and math.isfinite(x)


def objective(q, ctrl, info):
    spec = q["synthesis"]
    if "targets" in spec:
        rows = spec["targets"]
        require(
            "concurrent" not in spec
            and 3 <= len(rows) <= 64
            and all(len(row) == 2 and all(finite(x) for x in row) for row in rows),
            "Provide one valid objective",
        )
        x, y = np.asarray(rows).T
        require(
            x[0] <= ctrl["range"][0]
            and x[-1] >= ctrl["range"][1]
            and np.all(np.diff(x) > 0)
            and abs(np.interp(0, x, y)) < 1e-7,
            "Targets must span travel in ascending order through home",
        )
        return lambda a: float(np.interp(a, x, y)), {}
    names = spec.get("concurrent", [])
    require(len(names) == len(set(names)) == 4, "Specify two moving and two fixed axes")
    sites = q.get("connections", {}).get("sites", [])
    g, i, _, o = ctrl["parts"]

    def site(k, base):
        found = [t for t in sites if t["member"] == k and t["base"] == base and t["travel"]]
        require(len(found) == 1, "Need a unique rotating site for " + k)
        t = found[0]
        return np.array(t["origin"], float), np.eye(3)["XYZ".index(t["axis"][1])]

    axes = [site(k, b) for k, b in zip(names, [i, o, g, g])]
    n = np.array(info["axis"])
    p, _, d = np.array(info["pivots"])
    span = np.linalg.norm(d - p)
    u = (d - p) / span
    normal = np.cross(n, u)
    offsets = [float((origin - p) @ normal) for origin, _ in axes]
    require(
        all(abs(u @ v) > 1 - 1e-8 for _, v in axes)
        and max(map(abs, offsets[:2])) < 1e-4
        and abs(offsets[2] - offsets[3]) < 1e-4
        and abs(offsets[2]) > 1e-3,
        "Axes must align through the pivots and share one fixed reference line",
    )
    distance = offsets[2]
    require(
        -89 < ctrl["range"][0] and ctrl["range"][1] < 89,
        "Concurrent axes require less than a quarter turn",
    )

    def target(a):
        # Rotate the first line until it meets the fixed line. In the (u, normal)
        # basis, its intersection coordinate is distance*cot(a). From d the
        # second line must point at that same point. Avoid division at home.
        t = math.radians(a)
        x = math.cos(t) - span / distance * math.sin(t)
        require(x > 1e-8, "Concurrence crosses a right angle")
        return math.degrees(math.atan2(math.sin(t), x))

    return target, dict(axisSpacing=float(span), referenceDistance=abs(distance), axes=names)


def measure(q, r, limits=None):
    ctrl = q["kinematics"]["controls"][q["synthesis"]["control"]]
    info = {}
    solve = linkage(r, ctrl["parts"], info)
    target, meta = objective(q, ctrl, info)
    lo, hi = limits or ctrl.get("required", ctrl["range"])
    samples = []
    for a in np.arange(lo, hi + 0.25, 0.5):
        out = solve(float(a))[1][1]
        ideal = target(a)
        samples.append([float(a), out, ideal, out - ideal])
    err = np.array(samples)[:, 3]
    return dict(
        meta, curve=samples, peak=float(abs(err).max()), rms=float(np.sqrt(np.mean(err**2)))
    )


def search(score, lo, hi, resolution):
    """Coarse global pass, then refine near the best feasible sample on a decimal grid."""
    count = round((hi - lo) / resolution)
    require(
        2 <= count <= 10000 and abs(lo + count * resolution - hi) < 1e-7,
        "Bounds must span 2 to 10000 increments",
    )
    sampled = {}

    def probe(k):
        k = max(0, min(count, int(k)))
        if k not in sampled:
            x = round(lo + k * resolution, 10)
            sampled[k] = (score(x), x)

    for k in np.linspace(0, count, 9):
        probe(round(k))
    step = math.ceil(count / 8)
    while step > 1:
        mid = min(sampled, key=sampled.get)
        step = math.ceil(step / 2)
        probe(mid - step)
        probe(mid + step)
    best, x = min(sampled.values())
    require(math.isfinite(best), "No feasible dimensional candidate")
    return x


def vector_search(score, bounds, start):
    """Bounded joint pattern search with a space-filling initial population."""
    from scipy.stats import qmc

    low, high, step = np.array(bounds, float).T
    counts = np.rint((high - low) / step).astype(int)
    require(
        np.all((counts >= 2) & (counts <= 10000))
        and np.allclose(low + counts * step, high, atol=1e-7, rtol=0),
        "Bounds must span 2 to 10000 increments",
    )

    def value(x):
        return tuple(float(v) for v in np.round(low + np.clip(np.rint(x), 0, counts) * step, 10))

    trials = {start: score(start)}

    def probe(x):
        v = value(x)
        if v not in trials and len(trials) < 54:
            trials[v] = score(v)

    probe(counts / 2)
    for x in qmc.Halton(len(start), scramble=False).random(12):
        probe(x * counts)
    jump = np.maximum(1, counts // 4)
    for _ in range(10):
        best = min(trials, key=trials.get)
        mid = (np.array(best) - low) / step
        for direction in [np.ones(len(start)), *np.eye(len(start))]:
            for sign in (-1, 1):
                probe(mid + direction * sign * jump)
        if len(trials) >= 54 or (max(jump) == 1 and min(trials, key=trials.get) == best):
            break
        jump = np.maximum(1, jump // 2)
    return min(trials, key=trials.get)


def optimize(q):
    import cad
    import live
    from mechanics import features

    spec = q["synthesis"]
    multi = "variables" in spec
    fields = spec["variables"] if multi else [spec]
    require(
        not multi
        or (2 <= len(fields) <= 4 and not {"parameter", "bounds", "precision"}.intersection(spec)),
        "Use two to four variables or one scalar dimension",
    )
    keys = [v["parameter"] for v in fields]
    require(len(set(keys)) == len(keys), "Parameter names must differ")
    bounds = []
    ci = spec["control"]
    validate(q["kinematics"], {v["name"] for v in q["components"]})
    controls = q["kinematics"]["controls"]
    require(
        type(ci) == int and 0 <= ci < len(controls) and controls[ci]["type"] == "fourbar",
        "Select a measured loop",
    )
    ctrl = controls[ci]
    tol = spec["tolerance"]
    require(finite(tol) and 0 < tol < 90, "Invalid tolerance")
    for v in fields:
        lo, hi = v["bounds"]
        step = v["precision"]
        require(
            all(finite(x) for x in [lo, hi, step])
            and -10000 <= lo < hi <= 10000
            and step >= 0.0001,
            "Invalid design limits",
        )
        bounds.append((lo, hi, step))
    sources = {}
    fixed = {}
    initial = {key: set() for key in keys}

    def position(shape, c):
        if "rotation" in c:
            x, y, z, v = c["rotation"]
            shape = shape.rotate((0, 0, 0), (x, y, z), v)
        return shape.translate(tuple(c.get("offset", [0, 0, 0])))

    for j, c in enumerate(q["components"]):
        name = c["name"]
        if name not in ctrl["parts"]:
            continue
        recipe = json.loads(Path(f"source{j}.json").read_text(encoding="utf8"))
        path = Path(f"input{j}.step")
        if set(keys).intersection(recipe.get("parameters") or {}):
            require(recipe["engine"] == "cadquery", "Tunable sources must use CadQuery")
            sources[name] = (c, recipe, path)
            for key in keys:
                if key in recipe["parameters"]:
                    initial[key].add(recipe["parameters"][key])
        else:
            fixed[name] = position(cad.cq.importers.importStep(str(path)).solids().val(), c)
    require(
        all(len(s) == 1 for s in initial.values()),
        "Define one shared starting value for each adjustable dimension",
    )
    baseline = tuple(initial[key].pop() for key in keys)
    require(
        all(a <= x <= b for x, (a, b, _) in zip(baseline, bounds)),
        "Baseline dimension outside search bounds",
    )
    start = baseline if multi else baseline[0]
    cache = {}

    def build(x, commit=False):
        solids = fixed.copy()
        for name, (component, src, path) in sources.items():
            params = dict(src["parameters"])
            params.update({k: v for k, v in zip(keys, x if multi else [x]) if k in params})
            identity = (name, tuple(sorted(params.items())))
            if not commit and identity in cache:
                solids[name] = cache[identity]
                continue
            cad.build(src["engine"], src["program"], params, src.get("sketches"))
            if commit:
                shape, surfaces, report = cad.measure()
                for check in src["checks"]:
                    require(
                        cad.check(shape, surfaces, report, check)["passed"],
                        "Adjusted part violates " + name + " gauge",
                    )
                path.write_bytes(cad.STEP.read_bytes())
            else:
                objs = cad.cq.importers.importStep(str(cad.STEP)).solids().vals()
                require(len(objs) == 1 and objs[0].isValid(), "Adjustment produced invalid stock")
                shape = objs[0]
            solids[name] = position(shape, component)
            if not commit and len(cache) < 96:
                cache[identity] = solids[name]
        return measure(q, dict(mates=features(solids)))

    live.emit("Measuring the original motion curve")
    original = build(start)
    trials = {start: original["peak"]}

    def score(x):
        if x not in trials:
            live.emit("Fitting motion · candidate " + str(len(trials) + 1))
            try:
                trials[x] = build(x)["peak"]
            except (ValueError, ArithmeticError, RuntimeError):
                trials[x] = None
        return trials[x] if trials[x] is not None else math.inf

    chosen = vector_search(score, bounds, start) if multi else search(score, lo, hi, step)
    if original["peak"] <= score(chosen):
        chosen = start
    require(
        score(chosen) <= tol,
        f"Best angular error {score(chosen):.4f}° exceeds {tol}°. Revise geometry or bounds",
    )
    live.emit("Rebuilding and checking the selected dimensions")
    measured = build(chosen, True)
    require(abs(measured["peak"] - score(chosen)) < 1e-6, "Regenerated motion changed")
    return dict(
        control=ci,
        parameter=", ".join(keys),
        variables=keys,
        initial=start,
        selected=chosen,
        members=list(sources),
        baseline=original["peak"],
        fitPeak=measured["peak"],
        tolerance=tol,
        candidates=[[x, y] for x, y in trials.items()],
    )


def certify(q, report, design):
    control = report["evaluation"]["controls"][design["control"]]
    result = measure(q, report, control["usable"])
    require(result["peak"] <= design["tolerance"], "Final working range exceeds angular tolerance")
    require(
        all(
            abs(a[1] - b[1]) < 1e-7 for a, b in zip(result["curve"], control["frames"], strict=True)
        ),
        "Motion and design disagree",
    )
    return dict(design, **result)
