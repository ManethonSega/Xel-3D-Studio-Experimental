"""Goal-driven synthesis of spatial motion graphs. Lengths in mm and input in degrees."""

from itertools import product, permutations, combinations
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.optimize import least_squares
from architect import number, require

MODULE = 1.8
PIN_Z = 24.0
DROP = 20.25
Z = np.array([0.0, 0.0, 1.0])


def graphs(count, limit):
    """Grow a rooted gear tree, then assign each labelled output to any shaft.
    Remove unused branches and relabellings that preserve input and output ports."""
    seen = set()
    for n in range(2, limit + 1):
        for tree in product(*(range(k) for k in range(1, n))):
            for ports in product(range(n), repeat=count):
                if len(set(tree + ports)) != n:
                    continue
                keys = []
                for order in permutations(range(1, n)):
                    perm = (0,) + order
                    keys.append(
                        (
                            tuple(sorted((perm[i], perm[j]) for j, i in enumerate(tree, 1))),
                            tuple(perm[p] for p in ports),
                        )
                    )
                k = min(keys)
                if k not in seen:
                    seen.add(k)
                    yield tree, ports


def validate(q):
    require(
        isinstance(q, dict)
        and {"input", "envelope", "paths", "error"}
        <= q.keys()
        <= {"input", "envelope", "paths", "error", "maxGears", "seed"},
        "Specify only the input, envelope and output goals with search limits",
    )

    def vector(v, n):
        return isinstance(v, list) and len(v) == n and all(number(x) for x in v)

    require(vector(q["input"], 2) and vector(q["envelope"], 3), "Invalid input pivot or envelope")
    w, d, h = q["envelope"]
    require(
        80 <= w <= 400
        and 80 <= d <= 400
        and 37 <= h <= 200
        and all(18 <= x <= m - 18 for x, m in zip(q["input"], [w, d])),
        "Allow room for the input gear",
    )
    require(
        number(q["error"])
        and 0.01 <= q["error"] <= 5
        and type(q.get("seed", 0)) == int
        and 0 <= q.get("seed", 0) < 2**31
        and type(q.get("maxGears", 3)) == int
        and 2 <= q.get("maxGears", 3) <= 4,
        "Invalid error or search limits",
    )
    paths = q["paths"]
    require(isinstance(paths, list) and 1 <= len(paths) <= 2, "Use one or two output paths")
    rails = []
    span = None
    for path in paths:
        require(
            isinstance(path, list) and 3 <= len(path) <= 25 and all(vector(p, 4) for p in path),
            "Supply 3 to 25 angle, X, Y, Z samples per path",
        )
        t, x, y, z = np.array(path, float).T
        require(
            0 in t
            and -150 <= t[0] <= 0 <= t[-1] <= 150
            and 10 <= t[-1] - t[0] <= 180
            and np.all(t == np.rint(t))
            and np.min(np.diff(t)) >= 1,
            "Use increasing integer degrees including zero over 10 to 180 degrees",
        )
        if rails:
            require((t[0], t[-1]) == span, "All outputs must cover the same input interval")
        span = (t[0], t[-1])
        require(
            min(x) >= 12
            and min(y) >= 12
            and max(x) <= w - 12
            and max(y) <= d - 12
            and min(z) >= 32
            and max(z) <= h - 7,
            "Keep slide centers inside the envelope, at least 32 mm high",
        )
        points = np.array(path, float)[:, 1:]
        home = points[t == 0][0]
        delta = points - home
        v = delta[np.argmax(np.linalg.norm(delta, axis=1))]
        v = v / max(np.linalg.norm(v), 1e-8)
        if (points[-1] - points[0]) @ v < 0:
            v = -v
        travel = delta @ v
        require(
            np.ptp(travel) >= 4
            and abs(v[2]) <= 0.32
            and np.max(np.linalg.norm(delta - np.outer(travel, v), axis=1)) < 0.001,
            "Each output must follow a straight rail with at least 4 mm travel and slope within 18.6 degrees",
        )
        rails.append((home, v, PchipInterpolator(t, travel), t))
    return rails


def axes(v):
    side = np.cross(Z, v)
    side /= np.linalg.norm(side)
    return np.array([v, side, np.cross(v, side)]).T


def pins(c, r, phase, ratio, t):
    theta = phase + ratio * np.radians(t)
    return c + np.stack(
        [r * np.cos(theta), r * np.sin(theta), np.zeros_like(theta) + PIN_Z], axis=-1
    )


def close(A, origin, u, zero):
    """Intersect the rail with a sphere about the moving ball. Keep the home branch."""
    delta = A - origin
    along = delta @ u
    L2 = np.sum(delta[zero] ** 2)
    disc = L2 - np.sum(delta**2, axis=-1) + along**2
    pos = along - np.sign(along[zero]) * np.sqrt(np.maximum(0, disc))
    return pos, disc, math.sqrt(L2)


def model(input_xy, tree, counts, az):
    centers = [np.r_[input_xy, 0.0]]
    rates = [1.0]
    for k, j in enumerate(tree, 1):
        distance = (counts[k] + counts[j]) * MODULE / 2
        centers.append(
            centers[j] + distance * np.array([math.cos(az[k - 1]), math.sin(az[k - 1]), 0])
        )
        rates.append(-rates[j] * counts[j] / counts[k])
    return np.array(centers), np.array(rates)


def track(home, u, travel):
    a, b = min(travel) - 11, max(travel) + 11
    return (home - DROP * Z + u * (a + b) / 2, b - a)


def search(q, emit=lambda *_: None):
    rails = validate(q)
    rng = np.random.default_rng(q.get("seed", 0))
    w, d, h = q["envelope"]
    angles = np.unique(
        np.r_[np.linspace(rails[0][3][0], rails[0][3][-1], 15), *[r[3] for r in rails]]
    )
    dense = np.arange(angles[0], angles[-1] + 0.25, 0.5)
    summaries = []
    candidates = []
    for ix, (tree, ports) in enumerate(graphs(len(rails), q.get("maxGears", 3)), 1):
        emit("Searching gear and linkage graph " + str(ix))
        n = len(tree) + 1
        entry = dict(id=ix, tree=tree, ports=ports, trials=0, reason="No feasible layout")
        summaries.append(entry)

        def assess(x, counts, t, details=False):
            centers, rates = model(q["input"], tree, counts, x)
            radius = counts * MODULE / 2
            penalty = []

            def guard(v):
                penalty.append(min(float(v), 0.0))

            guard(
                np.min(np.minimum(centers[:, :2], [w, d] - centers[:, :2]) - radius[:, None] - 2.5)
            )
            for j, k in combinations(range(n), 2):
                if tree[k - 1] != j:
                    guard(np.linalg.norm(centers[j] - centers[k]) - radius[j] - radius[k] - 5)
            residual = []
            rows = []
            for j, (k, (o, u, curve, _)) in enumerate(zip(ports, rails)):
                r, phase = x[n - 1 + 2 * j : n + 1 + 2 * j]
                A = pins(centers[k], r, phase, rates[k], t)
                pos, disc, L = close(A, o, u, np.searchsorted(t, 0))
                B = o + np.outer(pos, u)
                guard(np.min(disc) / max(L, 1) - 0.18 * L - 2)
                guard(L - 36)
                guard(0.35 * L - np.max(abs(B[:, 2] - PIN_Z)))
                guard(h - 7.6 - max(B[:, 2]))
                guard(min(B[:, 2]) - 31)
                guard(r - 12)
                guard(radius[k] - 4.6 - r)
                # Footprint of the slotted track and both end lands.
                mid, length = track(o, u, pos)
                ext = np.abs(u[:2]) * length / 2 + abs(axes(u)[:2, 1]) * 10
                guard(min(np.minimum(mid[:2], [w, d] - mid[:2]) - ext) - 0.8)
                guard(mid[2] - abs(u[2]) * length / 2 - 9.48)
                flat = u[:2] / np.linalg.norm(u[:2])
                diff = centers[:, :2] - mid[:2]
                gaps = diff - np.outer(np.clip(diff @ flat, -length / 2, length / 2), flat)
                guard(np.min(np.linalg.norm(gaps, axis=1) - radius - 13))
                for other in rows:
                    guard(np.min(np.linalg.norm(A - other[0], axis=1)) - 16)
                rows.append((A, B, L))
                residual.extend(pos - curve(t))
            if details:
                return centers, rates, rows, float(max(abs(np.array(residual)))), min(penalty)
            return np.r_[residual, 24 * np.array(penalty)]

        # Sample discrete teeth and angular placement together. Refine several
        # surviving geometries, including their crank radii and mounting phases.
        seeds = []
        for trial in range(240):
            sizes = rng.integers(20, 33, n)
            x = rng.uniform(-np.pi, np.pi, n - 1).tolist()
            C, R = model(q["input"], tree, sizes, x)
            for k, (o, u, curve, _) in zip(ports, rails):
                # Estimate the phase giving the requested direction of travel at home.
                ray = o - C[k]
                sign = np.sign(curve(0, 1) * R[k] * (u @ ray))
                phase = math.atan2(ray[1], ray[0]) - sign * np.pi / 2 + rng.normal(0, 0.65)
                x.extend((rng.uniform(12, sizes[k] * MODULE / 2 - 4.6), phase))
            v = assess(x, sizes, angles)
            seeds.append((v @ v, x, sizes))
        for _, x, sizes in sorted(seeds, key=lambda s: s[0])[:5]:
            lo = [-np.inf] * (n - 1) + [12, -np.inf] * len(ports)
            hi = [np.inf] * (n - 1)
            for k in ports:
                hi.extend((sizes[k] * MODULE / 2 - 4.6, np.inf))
            res = least_squares(
                assess, x, args=(sizes, angles), bounds=(lo, hi), max_nfev=42, ftol=1e-6
            )
            values = res.x
            centers, rates, rows, peak, guard = assess(values, sizes, dense, True)
            entry["trials"] += 1
            if guard < -0.03:
                continue
            if peak < entry.get("peak", math.inf):
                entry.update(peak=peak, reason="Path error" if peak > q["error"] else "Feasible")
            if peak > q["error"]:
                continue
            data = []
            for i, (A, B, L) in enumerate(rows):
                o, u, _, _ = rails[i]
                r, a = values[n - 1 + i * 2 : n + 1 + i * 2]
                data.append(
                    dict(
                        shaft=ports[i],
                        radius=float(r),
                        phase=float(a),
                        length=L,
                        origin=o.tolist(),
                        axis=u.tolist(),
                    )
                )
            candidates.append(
                dict(
                    id=ix,
                    teeth=sizes.tolist(),
                    tree=tree,
                    ports=ports,
                    centers=centers.tolist(),
                    rates=rates.tolist(),
                    azimuth=values[: n - 1].tolist(),
                    links=data,
                    peak=peak,
                    score=peak / q["error"] + 0.105 * (n - 2),
                )
            )
    require(
        candidates,
        "No feasible graph within the specified motion and space limits. Best sampled error in mm: "
        + str(min((round(a["peak"], 4) for a in summaries if "peak" in a), default="unavailable")),
    )
    return sorted(candidates, key=lambda x: x["score"]), summaries, rails, dense


def solve(c, rails, t):
    """Regenerate every pose from the selected dimensions and the transmission graph."""
    zero = np.searchsorted(t, 0)
    centers = np.array(c["centers"])
    rows = []
    residual = 0.0
    for link, (origin, u, curve, _) in zip(c["links"], rails, strict=True):
        k = link["shaft"]
        A = pins(centers[k], link["radius"], link["phase"], c["rates"][k], t)
        pos, disc, L = close(A, origin, u, zero)
        require(min(disc) > 0 and abs(link["length"] - L) < 1e-7, "Link changes assembly branch")
        B = origin + np.outer(pos, u)
        residual = max(residual, float(np.max(abs(np.linalg.norm(B - A, axis=1) - L))))
        require(min(abs((B - A) @ u)) > 0.18 * L, "Poor transmission angle")
        rows.append((A, B, pos, curve(t)))
    require(residual < 1e-6, "Broken spatial constraint")
    return rows, residual


def mesh(c):
    from gears import Spur, rot, translate, ALPHA

    gears = []
    checks = []
    for i, z in enumerate(c["teeth"]):
        phase = 0.0
        if i:
            j = c["tree"][i - 1]
            a = c["azimuth"][i - 1]
            driver = gears[j]
            phase = a + math.pi - (math.pi - driver.z * (a - driver.phase)) / z
        gears.append(Spur(z, MODULE, 0.36, phase=math.remainder(phase, 2 * math.pi / z)))
        if not i:
            continue
        driven = gears[-1]
        delta = np.subtract(c["centers"][i], c["centers"][j])
        distance = np.linalg.norm(delta)
        require(abs(distance - driver.r - driven.r) < 1e-7, "Pitch distance mismatch")
        ratio = (
            sum(math.sqrt(w.hi**2 - w.base**2) for w in [driver, driven])
            - distance * math.sin(ALPHA)
        ) / (math.pi * MODULE * math.cos(ALPHA))
        require(ratio > 1.15, "Insufficient tooth overlap")
        P, Q = driver.polygon(), driven.polygon()
        for angle in np.linspace(0, math.tau / driver.z, 41):
            other = translate(rot(Q, -angle * driver.z / z), *delta[:2])
            require(not other.intersects(rot(P, angle)), "Clashing teeth")
            for sign in [-1, 1]:
                require(
                    other.intersects(rot(P, angle + sign * 0.45 / driver.r)),
                    "Missing tooth engagement",
                )
        checks.append(dict(driver=j, driven=i, contactRatio=float(ratio), pitchSamples=41))
    return gears, checks


def frame(u):
    v = u / np.linalg.norm(u)
    return axes(v)


def build(q, c, rows, zero, gears):
    import cadquery as cq

    parts = {}
    colors = {}
    bindings = {}
    printing = {}
    assembly = []
    joints = []
    sequence = [
        "Work in mm from the lower left of the base. Dry-fit all parts. Keep adhesive out of every sliding, rotating and spherical bearing."
    ]

    def add(name, obj, color, key=None, bed=None):
        bodies = obj.solids().vals() if isinstance(obj, cq.Workplane) else obj.Solids()
        require(
            len(bodies) == 1 and bodies[0].isValid() and bodies[0].Volume() > 0, "Invalid " + name
        )
        parts[name] = bodies[0]
        colors[name] = color
        if key is not None:
            bindings[name] = key
        if bed is not None:
            printing[name] = bed

    def at(p):
        return cq.Workplane("XY", origin=tuple(p))

    def stud(s, p, depth):
        stem = at(p - depth * Z).circle(1.75).extrude(depth)
        return s.union(stem).union(at(p).sphere(4.5))

    def loc(o, U):
        return cq.Plane(origin=tuple(o), xDir=tuple(U[:, 0]), normal=tuple(U[:, 2])).location

    w, d, h = q["envelope"]
    centers = np.array(c["centers"])
    if "cam" in c:
        from camdrive import mount

        mount(q, c, rows, zero, gears, add, at, stud, loc, assembly, joints, sequence)
    else:
        base = (
            at([0, 0, 0])
            .box(w, d, 4, centered=(False, False, False))
            .edges("|Z")
            .fillet(5)
            .edges(">Z")
            .chamfer(0.65)
        )
        for p in centers:
            base = base.union(at(p + Z * 3.9).circle(4.5).extrude(0.5)).union(
                at(p + Z * 4.2).circle(2.5).extrude(9)
            )
        for x, y in product([7, w - 7], [7, d - 7]):
            if min(np.linalg.norm(centers[:, :2] - [x, y], axis=1)) > 9:
                base = base.cut(at([x, y, -1]).circle(2.1).extrude(6))
        add("Base", base, "#334956")
        for j, (g, p) in enumerate(zip(gears, centers)):
            body = cq.Solid.extrudeLinear(
                g.wire(), [cq.Wire.makeCircle(2.8, (0, 0, 0), (0, 0, 1))], (0, 0, 5.5)
            )
            s = cq.Workplane("XY").newObject([body.translate(tuple(p + 4.5 * Z))])
            for k, output in enumerate(c["links"]):
                if output["shaft"] == j:
                    s = stud(s, rows[k][0][zero], 14.1)
            if j == 0 and j not in c["ports"]:
                # Recessed finger holes drive the input without adding a tall handle.
                for a in np.arange(3) * math.tau / 3:
                    center = p + 0.59 * g.r * np.array([math.cos(a), math.sin(a), 0])
                    s = s.cut(at(center + 4 * Z).circle(3.35).extrude(7))
            name = f"Gear{j + 1}"
            add(name, s, ["#ef8232", "#159186", "#5484b7", "#9877be"][j], ["wheel", j])
            assembly.append(([name], Z, 25.0))
            joints.append(dict(kind="revolute", parts=["Base", name], pivot=p.tolist(), gap=0.3))
            sequence.append(
                f"Lower {name} ({g.z} teeth) on the post at X {p[0]:.2f}, Y {p[1]:.2f}. Align the tooth center nearest +X at {math.degrees(g.phase):.3f} degrees counterclockwise from +X."
            )
            cap = f"Cap{j + 1}"
            add(
                cap,
                at(p + 10.4 * Z).circle(4.45).circle(2.65).extrude(2.8).edges(">Z").chamfer(0.28),
                "#e9dcc0",
            )
            assembly.append(([cap], Z, 12.0))
        sequence.append(
            "Align all gear studs to the starting coordinates below. Bond each cap flush with its post tip, leaving 0.4 mm above the gear."
        )
    for j, (A, B, pos, target) in enumerate(rows):
        suffix = str(j + 1)
        u = np.array(c["links"][j]["axis"])
        U = axes(u)
        o = B[zero]
        mid, length = track(o, u, pos)
        lane = f"Guide{suffix}"
        shoe = f"Slide{suffix}"

        def local(p):
            return cq.Workplane(cq.Plane(origin=tuple(p), xDir=tuple(u), normal=tuple(U[:, 2])))

        # Tilt the slot, then trim the sole to a horizontal bonding face.
        if "cam" in c:
            guide = local(mid - 1.325 * U[:, 2]).box(length, 20, 13.35)
            feet = [
                cq.Vector(*(mid - 7.9 * U[:, 2] + i * (length / 2 - 0.2) * u + j * 9.8 * U[:, 1]))
                for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]
            ]
            guide = guide.union(
                cq.Solid.extrudeLinear(cq.Wire.makePolygon(feet, close=True), [], (0, 0, -h))
            )
        else:
            guide = local(mid - 24.65 * U[:, 2]).box(length, 20, 60)
        guide = guide.cut(at([0, 0, -145.84]).box(1000, 1000, 300))
        guide = guide.cut(local(mid).box(length + 6, 10.64, 6.64))
        guide = guide.cut(local(mid + 6 * U[:, 2]).box(length + 6, 5.6, 8))
        add(lane, guide, "#648296")
        carriage = stud(local(o - DROP * Z).box(15, 10, 6), o, DROP)
        add(shoe, carriage, "#f4af43", ["slide", j], U)
        assembly.append(([lane, shoe], Z, h))
        joints.append(dict(kind="prismatic", parts=[lane, shoe], axis=u.tolist(), gap=0.32))
        sequence.append(
            f"Feed {shoe} through the open end of {lane}, stud up. Bond the flat sole to Base with a 0.16 mm adhesive layer. Align the slot center at X {mid[0]:.2f}, Y {mid[1]:.2f}, Z {mid[2]:.2f} and positive travel at {math.degrees(math.atan2(u[1], u[0])):.2f} degrees from +X. At home the slide ball is at {np.round(o, 2).tolist()}."
        )
    for j, (A, B, _, _) in enumerate(rows):
        x, y = A[zero], B[zero]
        U = frame(y - x)
        length = np.linalg.norm(y - x)
        # Split along both ball centers for lateral assembly. Flared stem openings
        # give the rod room to change inclination without releasing either ball.
        # Raised web clears high ends of rails when the link descends across them.
        profile = [
            (-7, -6.5),
            (7, -6.5),
            (17, 4.5),
            (length - 17, 4.5),
            (length - 7, -6.5),
            (length + 7, -6.5),
            (length + 7, 6.5),
            (length - 6, 6.5),
            (length - 17, 11),
            (17, 11),
            (6, 6.5),
            (-7, 6.5),
        ]
        rod = (
            cq.Workplane("XZ", origin=(0, 7, 0))
            .polyline(profile)
            .close()
            .extrude(14)
            .edges("|Y")
            .fillet(0.8)
        )
        for end in [0, length]:
            rod = rod.cut(at([end, 0, 0]).sphere(4.82))
            rod = rod.cut(cq.Solid.makeCone(5.65, 2.4, 7, (end, 0, -7), (0, 0, 1)))
        names = []
        for side, tag in [(-1, "A"), (1, "B")]:
            name = f"Link{j + 1}{tag}"
            piece = rod.intersect(at([length / 2, side * 5.055, 0]).box(length + 20, 10, 26))
            placement = loc(x, U)
            # Print with the broad outer side against the plate and sockets open.
            print_axes = np.stack([U[:, 0], side * U[:, 2], -side * U[:, 1]], axis=1)
            add(
                name,
                piece.val().moved(placement),
                ["#e6c594", "#c3a6e2"][j],
                ["rod", j],
                print_axes,
            )
            assembly.append(([name], side * U[:, 1], 5.5 if "cam" in c else 17.0))
            names.append(name)
        src = ("Rocker" if "cam" in c else "Gear") + str(c["ports"][j] + 1)
        for owner, p in [(src, x), (f"Slide{j + 1}", y)]:
            joints.append(dict(kind="spherical", parts=[owner, *names], pivot=p.tolist(), gap=0.32))
        sequence.append(
            f"Set the {src} ball to {np.round(x, 2).tolist()}. Close {' and '.join(names)} from the sides around both balls. Bond only the flat seam (0.11 mm adhesive gap). Let cure and check free motion."
        )
    sequence.append(
        f"Turn {'Dial' if 'cam' in c else 'Gear1'} by hand within {q['paths'][0][0][0]} to {q['paths'][0][-1][0]} degrees relative to home. No physical stops. Inspect backlash and socket retention before use."
    )
    report = dict(
        joints=joints, sequence=sequence, colors=colors, driver={}, motions={}, corrections=[]
    )
    return parts, report, bindings, printing, assembly


def verify(q, c, rows, t, parts, report, bindings, assembly):
    from motion import Sweep, turn, shift
    from mechanics import features, overlap, box_hit, limits
    from manufacture import mesh_of
    import live

    live.emit("Measuring journals and checking solid intersections")
    pairs = []
    boxes = {k: limits(s) for k, s in parts.items()}
    for k, (lo, hi) in boxes.items():
        require(min(lo) > -0.005 and max(hi - q["envelope"]) < 0.005, "Outside envelope: " + k)
    for a, b in combinations(parts, 2):
        v = overlap(parts[a], parts[b]) if box_hit(boxes[a], boxes[b]) else 0
        require(v < 1e-5, "Assembly overlap " + a + " / " + b)
        pairs.append(dict(pair=[a, b], overlap=float(v)))
    report["pairs"] = pairs
    report["mates"] = [m for m in features(parts, oblique="cam" in c) if m["kind"] == "coaxial"]
    if "cam" in c:
        for shaft, bearing in [
            ("Base", "Crown"),
            ("Base", "Cam"),
            ("Tower", "Pinion"),
            *[("Base", f"Rocker{i + 1}") for i in range(len(c["cam"]["groups"]))],
        ]:
            require(
                any(
                    set(m["parts"]) == {shaft, bearing}
                    and 0.29 < m["gap"] < 0.33
                    and m["engagement"] > 4.9
                    for m in report["mates"]
                ),
                "Check journal " + bearing,
            )
    else:
        for j, p in enumerate(c["centers"]):
            require(
                any(
                    set(m["parts"]) == {"Base", f"Gear{j + 1}"}
                    and abs(m["gap"] - 0.3) < 1e-5
                    and m["engagement"] > 5.49
                    and np.linalg.norm(np.subtract(m["pivot"][:2], p[:2])) < 0.001
                    for m in report["mates"]
                ),
                "Check shaft engagement",
            )
    sweep = Sweep({k: mesh_of(v) for k, v in parts.items()})
    fixed = ["Base"]
    live.emit("Checking access and assembly order")

    def insert(names, direction, extent, obstacles, offset=0):
        for d in np.arange(0.05, extent + 0.4, 0.4):
            hit = sweep.hits(
                {k: shift(direction * d + offset) for k in names}, only=product(names, obstacles)
            )
            require(not hit, f"Blocked insertion at {hit}")

    if "cam" in c:
        from camdrive import insertion

        insertion(c, insert, fixed)
    for names, direction, extent in assembly:
        if len(names) == 2:
            j = int(names[0][-1]) - 1
            pos = rows[j][2]
            insert([names[1]], np.array(c["links"][j]["axis"]), max(pos) + 24, [names[0]])
        if abs(direction[2]) < 0.001:
            # Approach each link half from above before closing the seam.
            insert(names, Z, q["envelope"][2], fixed, direction * extent)
        insert(names, direction, extent, fixed)
        fixed.extend(names)
    inserted = sweep.count
    zero = np.searchsorted(t, 0)
    frames = []
    live.emit("Checking spatial travel and tooth clearances")
    verts = {
        k: np.array([v.toTuple() for v in s.Vertices()]) for k, s in parts.items() if k in bindings
    }
    for l, a in enumerate(t):
        transforms = {}
        for k, (kind, j) in bindings.items():
            if kind == "input":
                m = turn(np.array(q["input"]), a, q["axis"])
            elif kind == "rocker":
                g = c["cam"]["groups"][j]
                m = turn(np.array(g["pivot"]), g["angles"][l])
            elif kind == "wheel":
                m = turn(np.array(c["centers"][j]), a * c["rates"][j])
            else:
                A, B, _, _ = rows[j]
                if kind == "slide":
                    m = shift(B[l] - B[zero])
                else:
                    m = np.eye(4)
                    m[:3, :3] = frame(B[l] - A[l]) @ frame(B[zero] - A[zero]).T
                    m[:3, 3] = A[l] - m[:3, :3] @ A[zero]
            transforms[k] = m
            if len(verts[k]):
                v = verts[k] @ m[:3, :3].T + m[:3, 3]
                require(
                    v.min() > -0.001 and np.max(v - q["envelope"]) < 0.001,
                    "Moving part outside envelope",
                )
        hit = sweep.hits(transforms)
        require(not hit, f"Collision {hit} at {a} degrees")
        frames.append(
            [
                [
                    *np.round(A[l], 7),
                    *np.round(B[l], 7),
                    round(float(pos[l]), 7),
                    round(float(target[l]), 7),
                ]
                for A, B, pos, target in rows
            ]
        )
    return dict(
        insertionPairSamples=inserted,
        pairSamples=sweep.count - inserted,
        samples=len(t),
        controls=[
            dict(
                type="spatial",
                label="Input rotation",
                usable=[float(t[0]), float(t[-1])],
                step=0.5,
                frames=frames,
            )
        ],
    )


def design(q, live):
    winners, alternatives, rails, t = search(q, live.emit)
    rejected = []
    for c in winners[:6]:
        try:
            live.emit("Building spatial graph " + str(c["id"]))
            rows, err = solve(c, rails, t)
            require(
                max(float(np.max(abs(p - target))) for _, _, p, target in rows) <= q["error"],
                "Output tolerance exceeded",
            )
            gears, checks = mesh(c)
            parts, report, bindings, printing, assembly = build(
                q, c, rows, np.searchsorted(t, 0), gears
            )
            ev = verify(q, c, rows, t, parts, report, bindings, assembly)
            ev["maxLoopError"] = err
            ev["spatial"] = dict(
                chosen=c,
                alternatives=alternatives,
                rejected=rejected,
                bindings=bindings,
                meshes=checks,
                module=MODULE,
                goal=q,
            )
            report["evaluation"] = ev
            return parts, report, printing
        except (ValueError, RuntimeError) as exc:
            rejected.append(dict(id=c["id"], reason=str(exc)[:155]))
    raise ValueError("No verified spatial layout. " + str(rejected[:2]))
