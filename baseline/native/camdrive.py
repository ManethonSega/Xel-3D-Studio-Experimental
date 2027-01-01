"""Generate rocker incidence graphs, invert spatial constraints and cut cam tracks."""

import math
from itertools import product, permutations, combinations
import numpy as np
from shapely.geometry import LineString, Point
from spatial import Z, track, close, axes, number, require
import spatial

RADIUS = 38.0
SLOT = 2.63
PIN = 2.3
MODULE = 1.8


def graphs(n):
    """Enumerate onto assignments up to follower relabelling. Ports remain labelled."""
    for size in range(1, n + 1):
        for assignment in product(range(size), repeat=n):
            if sorted(set(assignment)) != list(range(size)):
                continue
            if sorted(range(size), key=assignment.index) != list(range(size)):
                continue
            yield [tuple(i for i, v in enumerate(assignment) if v == j) for j in range(size)]


def validate(q):
    require(
        isinstance(q, dict)
        and {"axis", "input", "paths", "error", "envelope"}
        <= q.keys()
        <= {"axis", "input", "paths", "error", "envelope", "seed"},
        "Specify motion and shaft geometry without a mechanism or frames",
    )
    for key in ["axis", "input"]:
        require(
            isinstance(q[key], list) and len(q[key]) == 3 and all(number(v) for v in q[key]),
            "Use 3D shaft coordinates",
        )
    rails = spatial.validate(
        {**{k: v for k, v in q.items() if k != "axis"}, "input": q["input"][:2]}
    )
    w, d, h = q["envelope"]
    center = np.array(q["input"], float)
    v = np.array(q["axis"], float)
    require(
        v[2] == 0 and abs(np.linalg.norm(v) - 1) < 1.0e-6,
        "Input axis must be a horizontal unit vector",
    )
    require(
        center[2] >= 31
        and center[2] + 53 < h
        and np.min(np.minimum(center[:2], [w, d] - center[:2])) > 40,
        "Leave space around the shaft intersection",
    )
    for dist, r in [(53, 12), (67, 12)]:
        xy = (center + dist * v)[:2]
        require(min(np.minimum(xy, [w, d] - xy)) > r - 1.0e-4, "Input handle needs more room")
    return rails


def turn2(vec, angle):
    v = np.asarray(vec)
    x, y = v[..., 0], v[..., 1]
    return np.stack(
        (x * np.cos(angle) - y * np.sin(angle), x * np.sin(angle) + y * np.cos(angle)), axis=-1
    )


def inverse(B, P, arm, zero):
    """Recover a continuous rocker angle from a requested ball trajectory."""
    delta = B - P
    L2 = np.sum((delta[zero] - arm) ** 2)
    flat = delta[:, :2]
    cc = (np.sum(delta**2, axis=1) + arm @ arm - L2) / (
        2 * np.linalg.norm(flat, axis=1) * np.linalg.norm(arm)
    )
    if max(abs(cc)) > 0.95:
        return None
    phi = np.unwrap(np.arctan2(flat[:, 1], flat[:, 0])) - math.atan2(arm[1], arm[0])
    theta = phi - np.sign(math.sin(phi[zero])) * np.arccos(cc)
    return theta - theta[zero]


def groove(center, arm, v, t, ratio):
    """Cam coordinates of the follower, transmission angle and local curvature."""
    uv = turn2(arm, v)
    K = turn2(center + uv, ratio * np.radians(t))
    tangent = np.gradient(K, axis=0, edge_order=2)
    speed = np.linalg.norm(tangent, axis=1)
    if min(speed) < 0.03:
        return None
    accel = np.gradient(tangent, axis=0)
    curvature = abs(tangent[:, 0] * accel[:, 1] - tangent[:, 1] * accel[:, 0]) / speed**3
    normal = turn2(uv, ratio * np.radians(t))
    # Angle of the groove normal to the tangent of the rocker arc.
    cosine = abs((tangent * normal).sum(axis=1)) / (speed * np.linalg.norm(arm))
    pressure = math.degrees(math.acos(min(1.0, float(min(cosine)))))
    r = np.linalg.norm(K, axis=1)
    if pressure > 36 or max(curvature) > 0.208 or min(r) < 11 or max(r) > RADIUS - SLOT - 2:
        return None
    ls = LineString(K)
    if not ls.is_simple or len(ls.buffer(SLOT).interiors):
        return None
    return K, pressure, float(1 / max(1e-10, max(curvature)))


def profile(q, rails, t, indices, teeth, alpha, sign, rad, reach, spacing):
    C = np.array(q["input"], float)
    w, d, h = q["envelope"]
    v = np.array(q["axis"])
    zero = np.searchsorted(t, 0)
    ballz = C[2] + MODULE * teeth[0] / 2 + 34
    u = np.array([math.cos(alpha), math.sin(alpha)])
    direction = sign * np.array([-u[1], u[0]])
    pivot = rad * u - reach * direction
    P = np.r_[C[:2] + pivot, ballz]
    if min(np.minimum(P[:2], [w, d] - P[:2])) < 8 or np.linalg.norm(pivot) < RADIUS + 8:
        return
    if np.linalg.norm(pivot - v[:2] * np.clip(pivot @ v[:2], 0, 70)) < 14:
        return
    arms = []
    targets = []
    for j, i in enumerate(indices):
        o, b, curve, _ = rails[i]
        arm = np.r_[(reach + (j - (len(indices) - 1) / 2) * spacing) * direction, 0]
        if np.linalg.norm(arm) < 16:
            return
        B = o + np.outer(curve(t), b)
        a = inverse(B, P, arm, zero)
        if a is None:
            return
        arms.append(arm)
        targets.append(a)
    ang = np.mean(targets, axis=0)
    if max(abs(ang)) > 0.57:
        return
    slot = groove(pivot, reach * direction, ang, t, teeth[0] / teeth[1])
    if slot is None:
        return
    K, pressure, curvature = slot
    rows = {}
    peak = 0.0
    cost = 0.0
    links = {}
    for i, arm in zip(indices, arms):
        o, b, curve, _ = rails[i]
        A = np.c_[turn2(arm, ang), np.zeros(len(t))] + P
        pos, disc, L = close(A, o, b, zero)
        B = o + np.outer(pos, b)
        if min(disc) < (0.38 * L) ** 2 or L < 39 or max(abs(B[:, 2] - ballz)) > 0.32 * L:
            return
        if max(B[:, 2]) + 12 > h or ballz + 12 > h:
            return
        mid, length = track(o, b, pos)
        ext = np.abs(b[:2]) * length / 2 + abs(axes(b)[:2, 1]) * 10
        if min(np.minimum(mid[:2], [w, d] - mid[:2]) - ext) < 1.0:
            return
        rail = LineString([(mid + b * sg * length / 2)[:2] for sg in (-1, 1)])
        if rail.distance(Point(C[:2])) < RADIUS + 12 or rail.distance(Point(P[:2])) < 19:
            return
        peak = max(peak, float(max(abs(pos - curve(t)))))
        cost += L / 2000 + float(max(abs(B[:, 2] - ballz)) / L) * 0.06
        rows[i] = (A, B, pos, curve(t))
        links[i] = dict(axis=b.tolist(), length=L, arm=arm.tolist(), origin=o.tolist())
    # Reserve room for the lateral approach of the second split socket.
    for left, right in combinations(sorted(rows), 2):

        def spine(key):
            A, B = rows[key][:2]
            return LineString([A[zero, :2], B[zero, :2]])

        if spine(left).distance(spine(right)) < 20.5:
            return
    data = dict(
        pivot=P.tolist(),
        follower=(reach * direction).tolist(),
        outputs=list(indices),
        pressure=pressure,
        curvatureRadius=curvature,
    )
    score = peak / q["error"] + pressure / 160 + cost + np.linalg.norm(pivot) / 1000
    return dict(data=data, links=links, rows=rows, peak=peak, score=float(score), slot=K, swing=ang)


def compatible(a, b):
    if LineString(a["slot"]).distance(LineString(b["slot"])) < 2 * SLOT + 2.4:
        return False
    if np.linalg.norm(np.subtract(a["data"]["pivot"], b["data"]["pivot"])) < 17:
        return False

    def arm(p, j):
        pts = [p["data"]["pivot"][:2], *[row[0][j, :2] for row in p["rows"].values()]]
        return LineString(pts)

    for j in np.linspace(0, len(a["swing"]) - 1, 13).astype(int):
        if arm(a, j).distance(arm(b, j)) < 14:
            return False
    return True


def search(q, emit=lambda *_: None):
    rails = validate(q)
    rng = np.random.default_rng(q.get("seed", 0))
    t = np.arange(rails[0][3][0], rails[0][3][-1] + 0.25, 0.5)
    C = np.array(q["input"])
    winners = []
    log = []
    cache = {}

    def explore(group, teeth):
        key = group, teeth
        if key in cache:
            return cache[key]
        target = np.mean([rails[i][0] for i in group], axis=0) - C
        theta = math.atan2(target[1], target[0])
        pool = []
        for trial in range(48):
            angle = theta + rng.uniform(-1.22, 1.22)
            sign = 1 if trial % 2 else -1
            r = rng.uniform(17, 29)
            reach = rng.uniform(42, 54)
            spacing = rng.uniform(23, 33)
            one = profile(q, rails, t, group, teeth, angle, sign, r, reach, spacing)
            if one is not None:
                pool.append(one)
        cache[key] = sorted(pool, key=lambda a: a["score"])
        return cache[key]

    for g, blocks in enumerate(graphs(len(rails)), 1):
        emit("Searching follower connections " + str(g))
        record = dict(id=g, groups=blocks, layouts=0, within=0)
        log.append(record)
        for teeth in product(range(18, 25, 2), repeat=2):
            # Reject tooth proportions with impractically thin small-end roots.
            if not 0.77 <= teeth[0] / teeth[1] <= 1.28:
                continue
            pools = []
            for block in blocks:
                pool = []
                for order in permutations(block):
                    pool += explore(order, teeth)
                pools.append(sorted(pool, key=lambda a: a["score"])[:10])
            for combo in product(*pools):
                record["layouts"] += 1
                peak = max(x["peak"] for x in combo)
                if peak > q["error"] or not all(
                    compatible(a, b) for a, b in combinations(combo, 2)
                ):
                    continue
                record["within"] += 1
                score = sum(x["score"] for x in combo) / len(combo) + 0.42 * (len(combo) - 1)
                winners.append(dict(id=g, teeth=teeth, combo=combo, score=score, peak=peak))
        record["reason"] = "Feasible" if record["within"] else "Path, track or clearance limit"
    require(
        winners, "No compatible cam layout. Check available travel, pressure angle and envelope"
    )
    return sorted(winners, key=lambda x: x["score"]), log, t


def cut_track(disk, K, z):
    import cadquery as cq
    from scipy.interpolate import CubicSpline

    j = np.unique(np.r_[np.arange(0, len(K), 5), len(K) - 1])
    curve = CubicSpline(j, K[j])
    ts = np.linspace(0, len(K) - 1, max(25, len(K) // 2))
    xy = curve(ts)
    tan = curve(ts, 1)
    tan /= np.linalg.norm(tan, axis=1)[:, None]
    xy = np.vstack([xy[0] - tan[0] * 1.65, xy, xy[-1] + tan[-1] * 1.65])
    normal = turn2(np.vstack([tan[0], tan, tan[-1]]), math.pi / 2)
    walls = []
    samples = []

    def pt(p):
        return cq.Vector(*p, z - 5)

    for sign in (-1, 1):
        edge = cq.Edge.makeSpline([pt(p) for p in xy + sign * SLOT * normal])
        walls.append(edge)
        samples.append(np.array([v.toTuple()[:2] for v in edge.sample(800)[0]]))
    ends = [
        cq.Edge.makeThreePointArc(
            pt(xy[i] - SLOT * normal[i]),
            pt(xy[i] + sg * SLOT * tan[i]),
            pt(xy[i] + SLOT * normal[i]),
        )
        for i, sg in [(0, -1), (-1, 1)]
    ]
    wire = cq.Wire.assembleEdges(walls + ends)
    require(wire.isValid() and wire.IsClosed(), "Open groove")
    return disk.cut(cq.Solid.extrudeLinear(wire, [], (0, 0, 6))), samples


def follow(samples, pivot, follower, phase, swing):
    """Solve pin motion against the two CAD spline walls. Follow the local branch."""
    import shapely

    lines = [LineString(w) for w in samples]

    def d(a):
        p = shapely.points(turn2(pivot + turn2(follower, a), phase))
        return [shapely.distance(p, line) for line in lines]

    def solve(which):
        def fn(a):
            b, c = d(a)
            return [b - c, b - PIN, c - PIN][which]

        delta = 0.85 / np.linalg.norm(follower)
        lo, hi = swing - delta, swing + delta
        left = fn(lo)
        require(np.all(left * fn(hi) < 0), "Follower loses its track")
        for _ in range(18):
            mid = (lo + hi) / 2
            mask = left * fn(mid) > 0
            lo, hi = np.where(mask, mid, lo), np.where(mask, hi, mid)
        return (lo + hi) / 2

    a, b, c = map(solve, range(3))
    gaps = np.array(d(a)) - PIN
    require(gaps.min() > 0.23 and gaps.max() < 0.42, "Invalid follower clearance")
    return a, b, c, float(gaps.min())


def realize(q, w, t):
    import cadquery as cq

    C = np.array(q["input"], float)
    zero = np.searchsorted(t, 0)
    n, m = w["teeth"]
    top = n * MODULE / 2 + 14
    disk = (
        cq.Workplane("XY", origin=(0, 0, top - 8))
        .circle(RADIUS)
        .circle(3.32)
        .extrude(8)
        .edges(">Z")
        .chamfer(0.45)
    )
    groups = []
    rows = [None] * len(q["paths"])
    links = rows.copy()
    peak = play = contact = residual = 0.0
    limits = []
    cuts = []
    for k, item in enumerate(w["combo"]):
        disk, walls = cut_track(disk, item["slot"], top)
        region = LineString(np.vstack([walls[0], walls[1][::-1], walls[0][0]]))
        require(
            region.is_simple and all(region.distance(r) > 1.6 for r in cuts),
            "Intersecting groove walls",
        )
        cuts.append(region)
        data = item["data"].copy()
        P = np.array(data["pivot"])
        a, b, d, gap = follow(
            walls, (P - C)[:2], data["follower"], np.radians(t) * n / m, item["swing"]
        )
        data.update(angles=np.degrees(a - a[zero]).tolist(), gap=gap)
        groups.append(data)
        limits.append(np.degrees(np.array([b, d]) - a[zero]))
        for i, link in item["links"].items():
            o, u, arm = [np.array(link[key]) for key in ["origin", "axis", "arm"]]

            def ball(angle):
                return P + np.c_[turn2(arm, angle), np.zeros(len(t))]

            A = ball(a)
            pos, disc, L = close(A, o, u, zero)
            require(min(disc) > (0.37 * L) ** 2, "Rod toggle")
            B = o + np.outer(pos, u)
            target = item["rows"][i][3]
            rows[i] = A, B, pos, target
            residual = max(residual, float(max(abs(np.linalg.norm(B - A, axis=1) - L))))
            peak = max(peak, float(max(abs(pos - target))))
            for angle in [b, d]:
                delta = ball(angle) - o
                along = delta @ u
                disc = L * L - (delta**2).sum(axis=1) + along**2
                require(min(disc) > 0, "Toggle at pin contact")
                flank = along - np.sign((A[zero] - o) @ u) * np.sqrt(disc)
                play = max(play, float(max(abs(flank - pos))))
                contact = max(contact, float(max(abs(flank - target))))
            links[i] = dict(link, shaft=k, length=L, arm=(A[zero] - P).tolist())
    require(peak <= q["error"] and residual < 1e-6, "Cam output tolerance exceeded")
    c = dict(
        id=w["id"],
        teeth=[n, m],
        rates=[1, -n / m],
        centers=[q["input"]] * 2,
        ports=[l["shaft"] for l in links],
        links=links,
        peak=peak,
        score=w["score"],
        cam=dict(
            groups=groups,
            axis=q["axis"],
            play=play,
            contactError=contact,
            radius=RADIUS,
            pinRadius=PIN,
        ),
    )
    return c, rows, disk, residual, limits


def mount(q, c, rows, zero, gears, add, at, stud, loc, assembly, joints, sequence):
    import cadquery as cq

    pair, U, disk = gears
    w, d, h = q["envelope"]
    v = np.array(q["axis"], float)
    C = np.array(q["input"], float)
    rp, rd = np.array(c["teeth"]) * MODULE / 2
    top = rp + 14
    base = (
        at([0, 0, 0])
        .box(w, d, 4, centered=(False,) * 3)
        .edges("|Z")
        .fillet(5)
        .edges(">Z")
        .chamfer(0.65)
    )

    def post(base, xy, height, r, neck, end):
        return base.union(at([*xy, 3.8]).circle(r).extrude(height - 3.8)).union(
            at([*xy, height - 0.2]).circle(neck).extrude(end - height + 0.2)
        )

    base = post(base, C[:2], C[2] + 0.7 * rp - 0.22, 6.5, 3, C[2] + top + 3.5)

    def body(i):
        return at(C).newObject([pair[i].translate(tuple(C))])

    crown = (
        body(1)
        .union(at(C + (rp - 0.25) * Z).circle(9).extrude(6.11))
        .cut(at(C).circle(3.32).extrude(top))
    )
    add("Crown", crown, "#399693", ["wheel", 1])
    add("Cam", disk.translate(tuple(C)), "#11827c", ["wheel", 1])
    add("Retainer", at(C + (top + 0.38) * Z).circle(5.4).circle(3.15).extrude(3.12), "#e2cb9a")

    def axial(x):
        return cq.Workplane(cq.Plane(origin=tuple(C + v * x), xDir=(0, 0, 1), normal=tuple(v)))

    shaft = (
        body(0)
        .union(axial(rd - 0.15).circle(5.4).extrude(47.75 - rd))
        .union(axial(47).circle(3.3).extrude(21.5))
    )
    add("Pinion", shaft, "#e98a3b", ["input", 0], U)
    tower = (
        axial(48)
        .center((14.16 - C[2]) / 2, 0)
        .rect(C[2] + 5.84, 18)
        .extrude(12)
        .cut(axial(47).circle(3.62).extrude(14))
    )
    add("Tower", tower, "#53728a", bed=U)
    dial = axial(60.4).circle(11.5).circle(3.45).extrude(8.1)
    for angle in np.arange(6) * math.pi / 3:
        dial = dial.cut(
            axial(60).center(7.5 * math.cos(angle), 7.5 * math.sin(angle)).circle(2.05).extrude(9)
        )
    add("Dial", dial, "#e87927", ["input", 0], U)
    joints.extend(
        [
            dict(kind="revolute", parts=["Tower", "Pinion"], axis=q["axis"], gap=0.32),
            dict(kind="revolute", parts=["Base", "Crown"], gap=0.32),
            dict(kind="bevel", parts=["Pinion", "Crown"], teeth=c["teeth"]),
            dict(kind="fixed", parts=["Cam", "Crown"]),
            dict(kind="fixed", parts=["Pinion", "Dial"]),
            dict(kind="fixed", parts=["Base", "Tower"]),
        ]
    )
    sequence.extend(
        [
            f"Lower Crown, then Cam onto the central post at {C.tolist()}. Align to the home STEP before bonding their mating annuli (0.14 mm bond line). Glue Retainer flush with the post end, leaving 0.38 mm free.",
            f"Slide Tower onto Pinion from the thin end. Glue Dial flush to shaft end. Feed the unit along the shaft into mesh at home. Bond Tower to Base at XY {np.round((C + 54 * v)[:2], 2).tolist()} with a 0.16 mm bond line.",
        ]
    )
    for k, g in enumerate(c["cam"]["groups"]):
        P = np.array(g["pivot"])
        z = C[2] + top
        base = post(base, P[:2], z + 1, 6.5, 2.5, z + 9)
        f = np.array(g["follower"])
        reach = max(
            np.linalg.norm(f), *[np.linalg.norm(c["links"][i]["arm"]) for i in g["outputs"]]
        )
        u = f / np.linalg.norm(f)
        angle = math.degrees(math.atan2(u[1], u[0]))
        s = at([*(P[:2] + reach * u / 2), z + 1.4]).slot2D(reach + 10.6, 10.6, angle).extrude(5)
        s = s.cut(at([*P[:2], z]).circle(2.8).extrude(8)).union(
            at([*(P[:2] + f), z - 4]).circle(PIN).extrude(6)
        )
        for i in g["outputs"]:
            s = stud(s, rows[i][0][zero], 14.1)
        name = "Rocker" + str(k + 1)
        add(name, s, ["#f2a441", "#c87559"][k], ["rocker", k])
        add(
            "Cap" + str(k + 1),
            at([*P[:2], z + 6.8]).circle(4.45).circle(2.65).extrude(2.2),
            "#e2cb9a",
        )
        joints.extend(
            [
                dict(kind="revolute", parts=["Base", name], gap=0.30),
                dict(kind="groove", parts=["Cam", name], gap=g["gap"]),
            ]
        )
        sequence.append(
            f"Lower {name} onto the pivot at XY {np.round(P[:2], 2).tolist()} with pin inside track at XY {np.round(P[:2] + f, 2).tolist()}. Bond Cap{k + 1} to post tip only, leaving 0.4 mm free."
        )
    add("Base", base, "#334956")


def insertion(c, insert, fixed):
    v = np.array(c["cam"]["axis"])

    def place(names, direction=Z, extent=40):
        insert(names, direction, extent, fixed)
        fixed.extend(names)

    for name in ["Crown", "Cam", "Retainer"]:
        place([name])
    insert(["Tower"], v, 24, ["Pinion"])
    insert(["Dial"], v, 11, ["Tower", "Pinion"])
    place(["Tower", "Dial", "Pinion"], v, 46)
    for i in range(len(c["cam"]["groups"])):
        for tag in ["Rocker", "Cap"]:
            place([tag + str(i + 1)])


def retune(q, w, t):
    """Move pins along their levers to reduce travel error from groove clearance.
    Linearize the wall-normal response for ranking only. Cut and re-solve
    the two actual spline walls before accepting the new pin locations.
    """
    C = np.asarray(q["input"])
    ratio = w["teeth"][0] / w["teeth"][1]
    combo = []
    for item in w["combo"]:
        data = item["data"]
        base = np.asarray(data["follower"])
        pivot = np.asarray(data["pivot"]) - C
        theta = item["swing"]
        candidates = []
        for scale in np.linspace(0.80, 1.36, 15):
            pin = base * scale
            track_data = groove(pivot[:2], pin, theta, t, ratio)
            if track_data is None:
                continue
            K, pressure, curvature = track_data
            tangent = np.gradient(K, axis=0)
            tangent /= np.linalg.norm(tangent, axis=1)[:, None]
            response = abs((tangent * turn2(pin, theta + ratio * np.radians(t))).sum(axis=1))
            delta = (SLOT - PIN) / response
            error = 0.0
            for i, link in item["links"].items():
                o, u, arm = [np.asarray(link[key]) for key in ["origin", "axis", "arm"]]
                for sign in (-1, 1):
                    D = pivot + C + np.c_[turn2(arm, theta + sign * delta), np.zeros(len(t))] - o
                    along = D @ u
                    disc = link["length"] ** 2 - (D * D).sum(axis=1) + along**2
                    if min(disc) <= 0:
                        error = math.inf
                        break
                    travel = along - np.sign(along[np.searchsorted(t, 0)]) * np.sqrt(disc)
                    error = max(error, float(max(abs(travel - item["rows"][i][3]))))
            candidates.append(
                (
                    error,
                    dict(
                        item,
                        slot=K,
                        data=dict(
                            data,
                            follower=pin.tolist(),
                            pressure=pressure,
                            curvatureRadius=curvature,
                        ),
                    ),
                )
            )
        require(candidates, "No alternate follower position")
        combo.append(min(candidates, key=lambda pair: pair[0])[1])
    require(all(compatible(a, b) for a, b in combinations(combo, 2)), "Retuned tracks conflict")
    return dict(w, combo=combo)


def verify_contacts(q, c, rows, t, parts, limits):
    """Test every combination of wall contacts, including opposed loads on independent followers."""
    from motion import Sweep, turn, shift
    from manufacture import mesh_of

    sweep = Sweep({k: mesh_of(shape) for k, shape in parts.items()})
    # Pin-to-groove contact is intentional and solved against CAD walls.
    # All other moving interfaces with these members must remain clear.
    pairs = [
        (a, b)
        for a, b in combinations(parts, 2)
        if any(k.startswith(("Slide", "Link", "Rocker")) for k in (a, b))
        and not ("Cam" in (a, b) and any(k.startswith("Rocker") for k in (a, b)))
    ]
    for angles in product(*limits):
        poses = {}
        for i, (angle, g) in enumerate(zip(angles, c["cam"]["groups"])):
            pivot = np.array(g["pivot"])
            poses[f"Rocker{i + 1}"] = [turn(pivot, x) for x in angle]
        for j, link in enumerate(c["links"]):
            o, u, arm = [np.asarray(link[key]) for key in ["origin", "axis", "arm"]]
            group = link["shaft"]
            pivot = np.array(c["cam"]["groups"][group]["pivot"])
            A = pivot + np.c_[turn2(arm, np.radians(angles[group])), np.zeros(len(t))]
            along = (A - o) @ u
            disc = link["length"] ** 2 - np.sum((A - o) ** 2, axis=1) + along**2
            require(min(disc) > 0, "Toggle during contact")
            pos = along - np.sign(arm @ u + (pivot - o) @ u) * np.sqrt(disc)
            require(max(abs(pos - rows[j][3])) <= q["error"], "Slide exceeds tolerance at contact")
            B = o + np.outer(pos, u)
            poses[f"Slide{j + 1}"] = [shift(y - o) for y in B]
            transforms = []
            basis = spatial.frame(o - pivot - arm)
            for x, y in zip(A, B):
                mat = np.eye(4)
                mat[:3, :3] = spatial.frame(y - x) @ basis.T
                mat[:3, 3] = x - mat[:3, :3] @ (pivot + arm)
                transforms.append(mat)
            for tag in "AB":
                poses[f"Link{j + 1}{tag}"] = transforms
        for ix, deg in enumerate(t):
            pose = {k: v[ix] for k, v in poses.items()}
            pose["Cam"] = pose["Crown"] = turn(np.array(q["input"]), deg * c["rates"][1])
            pose["Pinion"] = pose["Dial"] = turn(np.array(q["input"]), deg, q["axis"])
            hit = sweep.hits(pose, only=pairs)
            require(not hit, f"Interference at groove contact {hit} at {deg} degrees")
    return sweep.count


def design(q, live):
    import bevel

    candidates, logs, t = search(q, live.emit)
    rejected = []
    for w in candidates[:10]:
        try:
            live.emit("Cutting and probing cam tracks")
            c, rows, disk, residual, limits = realize(q, w, t)
            before = c["cam"]["contactError"]
            if before > q["error"]:
                live.emit("Refitting pin positions for clearance")
                c, rows, disk, residual, limits = realize(q, retune(q, w, t), t)
                c["cam"]["beforeContactError"] = before
            require(
                c["cam"]["contactError"] <= q["error"],
                f"Groove contact error {c['cam']['contactError']:.4f} mm exceeds goal",
            )
            live.emit("Checking bevel mesh on both flanks")
            pair, U = bevel.wheels(c["teeth"], q["axis"])
            count = bevel.check(pair, c["teeth"], q["axis"])
            parts, report, bindings, printing, assembly = spatial.build(
                q, c, rows, np.searchsorted(t, 0), (pair, U, disk)
            )
            ev = spatial.verify(q, c, rows, t, parts, report, bindings, assembly)
            live.emit("Checking opposed groove loads")
            ev["contactPairSamples"] = verify_contacts(q, c, rows, t, parts, limits)
            ev["maxLoopError"] = residual
            ev["spatial"] = dict(
                chosen=c,
                alternatives=logs,
                rejected=rejected,
                bindings=bindings,
                meshes=[dict(driver=0, driven=1, pitchSamples=25, checks=count)],
                module=MODULE,
                goal=q,
            )
            report["evaluation"] = ev
            return parts, report, printing
        except (ValueError, RuntimeError) as exc:
            rejected.append(dict(id=w["id"], reason=str(exc)[:155]))
            live.emit("Rejected: " + str(exc)[:140])
    raise ValueError("No verified cam layout. " + str(rejected[:2]))
