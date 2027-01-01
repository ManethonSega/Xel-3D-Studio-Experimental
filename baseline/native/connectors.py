"""Connector synthesis on explicit mounting faces. Local Z is the insertion axis.
No product names, family dispatch or example geometry. Units mm, N, N mm, MPa.
"""

import math
from itertools import combinations
import numpy as np
import cadquery as cq
from mechanics import require, limits, overlap, box_hit, move

# Illustrative screening inputs only. Replace with printed coupon values.
PRESETS = {
    "PLA": (2600, 16, 0.008),
    "PETG": (1700, 14, 0.020),
    "ABS": (1800, 14, 0.018),
    "PA": (1200, 13, 0.025),
    "ASA": (1800, 13, 0.016),
}
MODES = ("auto", "snap", "solid", "ask")
AXES = {
    sign + k: tuple(int(sign + "1") if i == j else 0 for j in range(3))
    for i, k in enumerate("XYZ")
    for sign in "+-"
}


def number(x, low, high, label):
    require(
        type(x) in (float, int) and math.isfinite(x) and low <= x <= high,
        f"Specify {label} from {low:g} to {high:g}",
    )
    return x


def profile(q):
    require(isinstance(q["connections"], dict), "Specify connector options as an object")
    p = dict(q["connections"])
    require(
        isinstance(p, dict)
        and set(p)
        <= set(
            "sites material nozzle layer preference coupon modulus limit strain pull shear torque".split()
        ),
        "Unknown connector option",
    )
    for key in ("nozzle", "layer"):
        if key in (q.get("process") or {}):
            p.setdefault(key, q["process"][key])
    mat = p.setdefault("material", "PETG")
    require(mat in PRESETS, "Choose PLA, ABS, ASA, PETG or PA for connectors")
    require(
        p.setdefault("preference", "auto") in MODES and type(p.setdefault("coupon", False)) == bool,
        "Invalid connector preference",
    )
    E, S, e = PRESETS[mat]
    for k, v, l, h in (
        ("modulus", E, 50, 10000),
        ("limit", S, 1, 100),
        ("strain", e, 0.001, 0.06),
        ("nozzle", 0.4, 0.2, 0.8),
        ("layer", 0.2, 0.06, 0.5),
        ("pull", 2, 0, 5000),
        ("shear", 3, 0, 5000),
        ("torque", 0, 0, 50000),
    ):
        number(p.setdefault(k, v), l, h, k)
    require(p["layer"] <= 0.8 * p["nozzle"], "Reduce the connector layer height")
    p["gap"] = round(max(0.25, 2 * q["tolerance"] + 0.05, 0.55 * p["nozzle"]), 4)
    require(p["gap"] <= 0.55, "Reduce the dimensional error or calibrate first")
    return p


def loads(p, s):
    return [
        number(s.get(k, p[k]), 0, hi, k)
        for k, hi in zip(("pull", "shear", "torque"), (5000, 5000, 50000))
    ]


def mode(s, T):
    a = number(s.get("travel", 0), -360, 360, "travel in degrees")
    require(
        not (a and T), "Specify rotation relative to the shaft OR torque transfer across this joint"
    )
    return ("revolute" if abs(a) == 360 else "hinge" if a else "drive" if T else "fixed"), a


def evaluate(p, s, d, length, style, span):
    # Effective circular section is inscribed inside the print flats. A snap
    # carries transverse loading through two thin arms, not a full shaft.
    F, V, T = loads(p, s)
    r = d / 2
    n = p["nozzle"]
    g = p["gap"]
    S = p["limit"]
    h = max(0.65, 1.6 * n)
    b = r
    t = max(1.2, 3 * n)
    allow = S / 1.5
    rim = math.sqrt(r * r - (b / 2) ** 2)
    reach = r + g + h
    stroke = reach - math.sqrt((r + 0.025) ** 2 - (b / 2) ** 2)
    area = math.pi * (d * 0.73) ** 2 / 4
    tau = 4 * V / (3 * area)
    bend = 32 * V * span / (math.pi * (d * 0.73) ** 3)
    torsion = 16 * T / (math.pi * (d * 0.73) ** 3)
    cap = min(
        S * area / 3,
        S * 2.0 * min(d * 0.37, 5) / 3,
        S * 2 * 2 * min(d * 0.37, 5) ** 2 / (6 * (r + 1)),
    )
    strain = force = 0
    if style == "snap":
        strain = 1.5 * t * stroke / length**2
        force = 2 * p["modulus"] * b * t**3 * stroke / (4 * length**3)
        cap = min(
            2 * b * t * allow,
            2 * b * h * allow,
            2 * b * 1.8**2 * allow / (6 * (reach - rim + t / 2)),
        )
        tau = max(tau, 1.5 * V / (2 * t * b))
        bend = max(bend, 6 * V * span / (2 * b * t * t))
    eq = math.hypot(bend + F / area, math.sqrt(3) * (tau + torsion))
    reasons = []
    if style == "snap":
        if b / p["layer"] < 8:
            reasons.append("Too few layers across the flexure")
        if strain > min(p["strain"], S / p["modulus"]) or rim - t - stroke < 0.4:
            reasons.append("Insufficient flex length or closing space")
        if length < 4 * t or t < 2 * n:
            reasons.append("Arm too short or thin")
    if F > cap:
        reasons.append("Pull exceeds shoulder or keeper estimate")
    if eq > allow:
        reasons.append("Combined bending, shear and torque exceed allowance")
    return dict(
        style=style,
        diameter=d,
        armLength=round(length, 3) if style == "snap" else 0,
        armWidth=b if style == "snap" else 0,
        armThickness=round(t, 4) if style == "snap" else 0,
        deflection=round(stroke, 4) if style == "snap" else 0,
        strainPct=round(strain * 100, 4),
        squeezeN=round(force, 4),
        pullLimitN=round(cap, 3),
        shearMPa=round(tau, 4),
        torsionMPa=round(torsion, 4),
        equivalentMPa=round(eq, 4),
        rejected=reasons,
    )


def choose(p, s, total, span):
    F, V, T = loads(p, s)
    kind, travel = mode(s, T)
    pref = s.get("preference", p["preference"])
    require(pref in MODES, "Invalid retention choice")
    size = number(s.get("diameter", 8), 6, 20, "minimum pin diameter")
    mx = number(s.get("maxDiameter", size + 2), size, 24, "maximum pin diameter")
    trials = []
    for style in ["snap", "solid"] if pref in ("auto", "ask") else [pref]:
        d = size
        while d <= mx:
            L = min(total - 3, max(5, total - span + 0.5))
            result = evaluate(p, s, d, L, style, span)
            trials.append(result)
            if not result["rejected"]:
                break
            d += 1
    viable = [v for v in trials if not v["rejected"]]
    require(
        viable,
        "No viable connector. Increase stock or change material. " + str(trials[-1]["rejected"]),
    )
    if pref == "ask" and len(viable) > 1:
        raise Choice(s, viable)
    best = viable[0]
    return dict(
        best,
        kind=kind,
        travel=travel,
        loads=[F, V, T],
        attempts=trials,
        reason=(
            "Elastic arms meet the screening limits"
            if best["style"] == "snap"
            else "Solid shank and a removable cross key"
        )
        + (" after rejecting " + trials[0]["rejected"][0].lower() if trials[0]["rejected"] else "")
        + (
            ". Hex sleeve transfers torque"
            if kind in ("fixed", "drive")
            else ". Round journal permits motion"
        ),
    )


class Choice(Exception):
    def __init__(self, s, options):
        self.data = dict(
            passed=False,
            choiceRequired=True,
            site=[s["base"], s["member"]],
            question="Prefer a tool-free split snap or a solid pin with a removable cross key?",
            options=options,
            reason="Choose snap or solid and resubmit. No revision saved.",
        )


def cyl(r, z, h):
    return cq.Solid.makeCylinder(float(r), float(h), (0, 0, float(z)))


def block(x, y, z, a, b, c):
    return cq.Solid.makeBox(float(a), float(b), float(c), (float(x), float(y), float(z)))


def hexagon(r, z, h):
    return cq.Workplane("XY").polygon(6, 2 * r).extrude(h).translate((0, 0, z)).val()


def one(a, msg):
    require(len(a.Solids()) == 1 and a.isValid() and a.Volume() > 0, msg)
    return a.Solids()[0]


def local_frame(origin, axis):
    # Local +X is the flex direction, local Y is the layer normal.
    up = np.array(axis)
    x = np.array([1, 0, 0]) if not axis[0] else np.array([0, 1, 0])
    plane = cq.Plane(tuple(origin), tuple(x), tuple(axis))
    return lambda a: a.moved(plane.location), np.cross(up, x)


def keeper(r, z, reach, g):
    # Straight transverse key. Its broad outer end is the removal grip.
    w = min(r * 0.74, 5.0)
    slot = block(-2 * r, -w / 2 - g, z - g, 4 * r, w + 2 * g, 2 + 2 * g)
    bar = block(-reach, -w / 2, z, 2 * reach, w, 2)
    grip = block(-reach - 2, -w / 2 - 1, z, 2.2, w + 2, 2)
    return slot, bar.fuse(grip).clean()


def pin(v, p, total, outer):
    r = v["diameter"] / 2
    g = p["gap"]
    end = total + g
    head = cyl(outer, -2.5, 2.5)
    # Flat along the full print length. The prongs flex in the bed plane.
    flat = block(-50, -r / 2, -5, 100, 100, total + 25)
    if v["style"] == "solid":
        stem = cyl(r, 0, end + 5)
        slot, key = keeper(r, end + g, outer + 1, g)
        return one(head.fuse(stem).intersect(flat).cut(slot), "Invalid cross key"), key
    L, t = v["armLength"], v["armThickness"]
    z = end - L
    rim = math.sqrt(r * r - (r / 2) ** 2) - 0.08
    tip = r + g + max(0.65, 1.6 * p["nozzle"])
    stem = head.fuse(cyl(r, 0, z)).intersect(flat)
    for sign in (-1, 1):
        f = min(0.55, t * 0.4)
        w = rim - t
        arm = (
            cq.Workplane("XZ")
            .moveTo(w - f - 0.12, z - 0.25)
            .lineTo(rim, z - 0.25)
            .lineTo(rim, end)
            .lineTo(tip, end)
            .lineTo(tip, end + 1.8)
            .lineTo(rim - 0.25, end + 4.4)
            .lineTo(w, end + 4.4)
            .lineTo(w, z + f)
            .threePointArc((w - f + f * 0.70710678, z + f - f * 0.70710678), (w - f, z))
            .close()
            .extrude(r / 2, both=True)
            .val()
        )
        stem = stem.fuse(arm if sign > 0 else arm.mirror("YZ"))
    stem = stem.clean()
    return one(stem, "Split snap failed"), None


def no_hit(a, b):
    return not box_hit(limits(a), limits(b)) or overlap(a, b) < 1e-5


def clear(a, parts, skip, why):
    for k, b in parts.items():
        if k not in skip:
            require(no_hit(a, b), why + " / " + k)


def orient_name(vec):
    return ("+" if sum(vec) > 0 else "-") + "XYZ"[int(np.argmax(np.abs(vec)))]


def coupon(v, p, a, b, space, rigid):
    # Same bores, hex, grip, pin and key as the production seat. Separate plate solids.
    R = v["diameter"] / 2
    g = p["gap"]
    outer = R + max(2.5, 5 * p["nozzle"]) + 0.7
    H = outer + g * 1.16 + 3
    components = dict(
        Inlet=cyl(H, 0, a).cut(
            cyl(R + g, -1, a + 2)
            if v["bearing"] == "direct"
            else hexagon(outer + g * 1.16, -1, a + 2)
        ),
        Outlet=cyl(H, 0, b).cut(
            hexagon(outer + g * 1.16, -1, b - 1).fuse(cyl(R + g, -1, b + 2))
            if rigid
            else cyl(R + g, -1, b + 2)
        ),
    )
    return components


def travel_stop(parts, m, base, v, place, outer, a, space, g, p):
    # A follower on the member travels in a closed-ended sector of the base.
    angle = math.radians(v["travel"])
    require(
        10 <= abs(v["travel"]) <= 320,
        "Use a stop range of 10 to 320 degrees or request full rotation",
    )
    pin_r = max(1.0, 2 * p["nozzle"])
    radius = outer + pin_r + 1.12
    w = pin_r + g

    def point(r, t):
        return r * math.cos(t), r * math.sin(t)

    shape = (
        cq.Workplane("XY")
        .moveTo(radius - w, 0)
        .threePointArc(point(radius - w, angle / 2), point(radius - w, angle))
        .lineTo(*point(radius + w, angle))
        .threePointArc(point(radius + w, angle / 2), point(radius + w, 0))
        .close()
        .extrude(2.4 + g)
        .translate((0, 0, a + space - 0.1))
        .val()
    )
    for t in (0, angle):
        shape = shape.fuse(cyl(w, a + space - 0.1, 2.4 + g).translate((*point(radius, t), 0)))
    stock = place(cyl(radius + w + 0.9, a + space + 0.01, 3.8))
    # The central mounting bore was already made. Inspect the remaining ring.
    ring = stock.cut(place(cyl(radius - w - 0.15, a + space, 4)))
    require(ring.cut(parts[base]).Volume() < 1.0e-5, "Provide more stock around the travel stop")
    parts[base] = one(parts[base].cut(place(shape.clean())), "Stop slot divides base")
    peg = cyl(pin_r, a - 0.5, space + 2.55).translate((radius, 0, 0))
    parts[m] = one(parts[m].fuse(place(peg)), "Stop peg is disconnected")
    for t in (-math.copysign(0.1, angle), angle + math.copysign(0.1, angle)):
        beyond = place(peg.rotate((0, 0, 0), (0, 0, 1), math.degrees(t)))
        require(not no_hit(beyond, parts[base]), "Travel stop missed")
    v.update(stopTests=2, stopPlayDeg=round(math.degrees(math.asin(g / radius)), 2))


def links(parts, report, p):
    sites = p.get("sites")
    require(isinstance(sites, list) and 1 <= len(sites) <= 8, "Supply 1 to 8 mounting sites")
    rows = []
    extras = {}
    normals = {}
    travel_set = []
    original = set(parts)
    affected = set()
    for i, s in enumerate(sites, 1):
        require(
            isinstance(s, dict)
            and set(s)
            <= set(
                "base member origin axis grip travel torque shear pull preference bearing diameter maxDiameter".split()
            ),
            "Unknown mounting site field",
        )
        base, m = s["base"], s["member"]
        require("travel" in s, "Provide relative travel, 0 to lock or 360 for a free bearing")
        require(
            m not in {site["base"] for site in sites}
            and m in original
            and base in original
            and m != base
            and (
                m not in affected
                or (not s["travel"] and all(z["travel"] == 0 for z in sites if z["member"] == m))
            )
            and base not in affected,
            "Use distinct members on fixed bases",
        )
        affected.add(m)
        axis = AXES[s["axis"]]
        o = s["origin"]
        require(
            len(o) == 3 and all(number(x, -5000, 5000, "origin") == x for x in o),
            "Supply XYZ entry face",
        )
        place, normal = local_frame(o, axis)
        a, space, b = s["grip"]
        number(a, 4, 70, "member depth")
        number(space, 2 * p["gap"], 3, "axial separation")
        number(b, 4, 70, "base depth")
        total = a + space + b
        v = choose(p, s, total, a)
        r = v["diameter"] / 2
        g = p["gap"]
        outer = r + max(2.5, 5 * p["nozzle"]) + 0.7
        fixed = v["kind"] in ("fixed", "drive")
        bearing = s.get("bearing", "auto")
        require(bearing in ("auto", "sleeve", "direct"), "Unknown bearing choice")
        require(not fixed or bearing != "direct", "A locked interface requires a keyed sleeve")
        wall = max(1.2, 3 * p["nozzle"])
        if bearing == "auto" and not fixed:
            envelope = place(cyl(outer + g * 1.16 + wall, 0.01, a - 0.02))
            bearing = "sleeve" if envelope.cut(parts[m]).Volume() < 1e-4 else "direct"
        direct = bearing == "direct"
        if direct:
            outer = r + max(1.25, 2 * p["nozzle"])
        v["bearing"] = "direct" if direct else "sleeve"
        v["reason"] += (
            ". Direct bore saves wall thickness" if direct else ". Replaceable keyed sleeve"
        )
        name, hub, key = [f"{label}{i}" for label in ("Pin", "Bushing", "Keeper")]
        require(
            not set((name, hub, key)) & parts.keys(), "Rename components reserved for the connector"
        )
        # Require full local stock and support around the complete receiving holes.
        for k, z, h, R in (
            (m, 0, a, r + g if direct else outer + g * 1.16),
            (base, a + space, b, outer + g * 1.16 if fixed else r + g),
        ):
            test = place(cyl(R + max(1.2, 3 * p["nozzle"]), z + 0.01, h - 0.02))
            require(
                test.cut(parts[k]).Volume() < 1.0e-4,
                "Missing stock, existing void or inadequate wall in " + k,
            )
            tool = (
                hexagon(R, z - 0.1, h + 0.2)
                if (k == m and not direct) or fixed
                else cyl(R, z - 0.1, h + 0.2)
            )
            if fixed and k == base:
                tool = hexagon(R, z - 0.1, h - 1.9).fuse(cyl(r + g, z - 0.1, h + 0.2))
            parts[k] = one(parts[k].cut(place(tool)), "Seat divides " + k)
        if fixed:
            # Close the assembly gap with a load-bearing seating land. Keep the
            # through hex continuous, leaving the rear round lip for retention.
            land = cyl(outer + g * 1.16 + 1.1, a - 0.2, space + 0.2).cut(
                hexagon(outer + g * 1.16, a - 0.5, space + 1)
            )
            parts[m] = one(parts[m].fuse(place(land)).clean(), "Cannot seat the locked faces")
        if v["kind"] == "hinge":
            travel_stop(parts, m, base, v, place, outer, a, space, g, p)
        # Axial insertion of sleeve and compressed pin with actual approach clearances.
        reach = max(np.linalg.norm(np.ptp(limits(t), axis=0)) for t in parts.values()) + total + 5
        clear(place(cyl(outer + 0.7, -reach, reach)), parts, (), "Blocked head approach")
        clear(place(cyl(r + 0.025, 0, total)), parts, (), "Pin path blocked")
        # Sleeve insertion is a translation through an identically phased
        # through-hex. Inspect that swept prism, including the space between faces.
        if direct:
            hub = m
        else:
            clear(
                place(hexagon(outer, 0, (total - 2 if fixed else a) - g)),
                parts,
                (),
                "Sleeve insertion obstructed",
            )
            barrel = hexagon(outer, g, (total - 2 if fixed else a) - 2 * g).cut(
                cyl(r + g, -1, total + 2)
            )
            parts[hub] = place(one(barrel, "Invalid bearing"))
            normals[hub] = s["axis"]
        # Float rotating members between the head and the recovered snap shoulders.
        extra = g if v["travel"] and v["style"] == "snap" else 0
        stud, latch = pin(v, p, total + extra, outer + 0.7)
        if extra:
            stud = stud.translate((0, 0, -extra))
            v["headGap"] = extra
        parts[name] = place(stud)
        normals[name] = orient_name(normal)
        if v["kind"] == "revolute":
            normals[m] = s["axis"]
        if latch:
            parts[key] = place(latch)
            swept = block(
                -reach, -min(r * 0.74, 5) / 2, total + 2 * g, reach + outer + 2, min(r * 0.74, 5), 2
            )
            clear(place(swept), parts, {key}, "Blocked cross key path")
            normals[key] = s["axis"]
        # Positive axial lock in the loaded direction. A fixed interface must
        # also block relative twist at both ends of its bridging sleeve.
        require(not no_hit(place(stud.translate((0, 0, 0.7))), parts[m]), "Head misses its seat")
        back = (latch if latch else stud).translate((0, 0, -(2 * g + 0.6)))
        require(not no_hit(place(back), parts[base]), "No retaining shoulder")
        if fixed:
            twisted = place(barrel.rotate((0, 0, 0), (0, 0, 1), 30))
            require(all(not no_hit(twisted, parts[k]) for k in (base, m)), "Hex lock missing")
        else:
            report["motions"][m] = report["motions"][hub] = move(axis, o, v["travel"])
            travel_set.append(abs(v["travel"]))
        v.update(
            parts=[base, m],
            pin=name,
            hub=hub,
            clearance=g,
            axis=s["axis"],
            printUp=normals[name],
            retention="Transverse key" if latch else "Split snap",
            axialTest=True,
        )
        if latch:
            v["key"] = key
        if p["coupon"] and not any(
            x["diameter"] == v["diameter"]
            and x["style"] == v["style"]
            and x["bearing"] == v["bearing"]
            and x["grip"] == s["grip"]
            and x["kind"] == v["kind"]
            for x in rows
        ):
            samples = coupon(v, p, a, b, space, fixed)
            samples["Pin"] = stud.rotate((0, 0, 0), (1, 0, 0), 90)
            if not direct:
                samples["Sleeve"] = barrel
            if latch:
                samples["Key"] = latch
            for label, obj in samples.items():
                extras[f"Test{i}{label}"] = obj
            v["sample"] = True
        v["grip"] = s["grip"]
        rows.append(v)
        report["joints"].append(dict(parts=[base, m], kind=v["kind"]))
        report.setdefault("colors", {}).update(
            {name: "#39758b", hub: "#ef813c", m: "#255559", base: "#198578", key: "#e29b45"}
        )
        report["sequence"].extend(
            [
                ("" if direct else f"Seat {hub} in {m} with the hex aligned. ")
                + f"Line up {base} and {m} with {space:g} mm separation.",
                f"Push {name} along {s['axis']} through {hub} and {base}. "
                + (
                    f"Slide {key} through the end slot. Check it cannot drift in service."
                    if latch
                    else "Check both tips reopen fully and pull back gently."
                ),
            ]
        )
    report["pairs"] = []
    for n, k in combinations(parts, 2):
        require(no_hit(parts[n], parts[k]), "Interference at rest: " + n + " / " + k)
        report["pairs"].append(dict(pair=[n, k], method="bounds and solid overlap"))
    for v in rows:
        index = int(v["pin"][3:]) - 1
        s = sites[index]
        group = {v["parts"][1], v["hub"]}
        axis = np.array(AXES[s["axis"]])
        o = np.array(s["origin"])
        v["poses"] = 1
        if v["travel"]:
            steps = max(8, math.ceil(abs(v["travel"]) / 15))
            # A concentric round bore encloses the shank in every pose. The
            # pin head is outside the member slab. Prove these before omitting
            # that invariant pair from the sampled obstacle checks.
            m = v["parts"][1]
            proj = (limits(parts[m]) - o) @ axis
            avoid = group.copy()
            if min(proj) >= -1e-5 and max(proj) <= s["grip"][0] + 1e-5:
                avoid.add(v["pin"])
            cached = {n: limits(a) for n, a in parts.items() if n not in avoid}
            for t in np.linspace(0, v["travel"], steps + 1)[1:]:
                for k in group:
                    obj = parts[k].rotate(tuple(o), tuple(o + axis), float(t))
                    box = limits(obj)
                    for n, bounds in cached.items():
                        if box_hit(box, bounds):
                            require(
                                overlap(obj, parts[n]) < 1e-5,
                                f"Sweep obstructed at {t:.1f} degrees by {n}",
                            )
            v["poses"] += steps
    if travel_set:
        driven = [v for v in rows if v["travel"]]
        if len(driven) > 1:
            steps = max(v["poses"] for v in driven)
            for u in np.linspace(0, 1, steps)[1:]:
                previous = {}
                for v in driven:
                    site = sites[int(v["pin"][3:]) - 1]
                    origin = np.array(site["origin"])
                    vec = np.array(AXES[site["axis"]])
                    group = {}
                    for k in dict.fromkeys((v["parts"][1], v["hub"])):
                        obj = parts[k].rotate(
                            tuple(origin), tuple(origin + vec), float(u * v["travel"])
                        )
                        bounds = limits(obj)
                        for n, (other, bb) in previous.items():
                            if box_hit(bounds, bb):
                                require(
                                    overlap(obj, other) < 1e-5,
                                    "Simultaneous motion conflict " + n + " / " + k,
                                )
                        group[k] = (obj, bounds)
                    previous.update(group)
            report["simultaneousPoses"] = steps
        span = max(travel_set)
        report["driver"] = dict(
            label="Joint travel",
            span=span,
            unit="°",
            initial=0,
            seconds=6,
            loop=min(travel_set) == 360,
        )
    report["connections"] = rows
    return normals, extras


def ports(parts, report, p, records):
    """Existing shafts advertise end faces or captured bearing surfaces.
    Use the original load path. A transverse key lies outside the working length."""
    require(not p.get("sites"), "Use explicit sites with checked custom components only")
    require(
        p["preference"] != "snap", "Existing load path needs a solid shaft. Choose auto or solid."
    )
    require(not p["coupon"], "Use coupon with a generated mounting site")
    rows = []
    for rec in records:
        shaft, seat = rec["parts"]
        axis = AXES[rec["axis"]]
        o = tuple(rec["origin"])
        place, _ = local_frame(o, axis)
        r = rec["radius"]
        F, V, T = loads(p, rec)
        g = p["gap"]
        if "capture" in rec:
            require(not T, "A sliding bearing cannot be a torque lock")
            mating = parts[seat]
            # Test a cylinder occupying the declared running clearance and an
            # axial escape past the retaining surface against the actual CAD.
            gap = rec["gap"]
            require(
                gap >= g and no_hit(place(cyl(r + gap - 0.01, 0.02, rec["length"] - 0.04)), mating),
                "Pivot clearance consumed",
            )
            capture = parts[rec["capture"]]
            require(
                not no_hit(mating.translate(tuple(np.array(axis) * (gap + 0.1))), capture),
                "No axial capture",
            )
            require(no_hit(mating, capture), "Retainer interferes")
            bearing = V / (2 * r * rec["length"])
            pullLimit = p["limit"] * math.pi * ((r + 1.55) ** 2 - (r + gap) ** 2) / 3
            require(F <= pullLimit and bearing < p["limit"] / 1.5, "Increase bearing or shoulder")
            rows.append(
                dict(
                    parts=[shaft, seat],
                    kind="pivot",
                    style="captured",
                    retention="Captured journal",
                    diameter=round(2 * r, 3),
                    clearance=gap,
                    loads=[F, V, T],
                    bearingMPa=round(bearing, 4),
                    pullLimitN=round(pullLimit, 3),
                    axialTest=True,
                    reason="A continuous round post carries the leaf. The cover blocks lift without loading a spring.",
                )
            )
            continue
        T = max(T, rec.get("requiredTorque", 0))
        data = evaluate(p, dict(pull=F, shear=V, torque=T), 2 * r, 0, "solid", rec["length"] / 2)
        require(
            not data["rejected"],
            "Load exceeds intact shaft estimate. Increase the shaft or reduce load",
        )
        # A drive is geometrically keyed only if an off-phase insertion hits material.
        driver = parts[rec["driver"]]
        require(
            not no_hit(parts[seat].rotate(o, tuple(np.array(o) + axis), 30), driver),
            "Drive slips at 30 degrees",
        )
        name = "Retainer" + str(len(rows) + 1)
        reach = rec["mouth"] + 2
        slot, bar = keeper(r, 2 * g + 0.3, reach, g)
        extension = place(cyl(r, -0.2, 5.6))
        clear(extension, parts, {shaft}, "Shaft extension blocked")
        parts[shaft] = one(
            parts[shaft].fuse(extension).cut(place(slot)).clean(), "Cannot extend shaft"
        )
        clear(place(bar), parts, (), "Keeper insertion blocked")
        require(not no_hit(place(bar.translate((0, 0, -1.7))), parts[seat]), "Keeper misses drive")
        w = min(r * 0.74, 5)
        clear(
            place(block(-reach - 14, -w / 2, 2 * g + 0.3, 2 * reach + 14, w, 2)),
            parts,
            (),
            "Keeper approach blocked",
        )
        # Full circular sweep about the common axis. The keep-out includes the pull tab.
        clear(place(cyl(reach + 3, 2 * g + 0.3, 2)), parts, {shaft}, "Keeper rotation blocked")
        report["pairs"].extend(
            dict(pair=[k, name], method="key slot and insertion" if k == shaft else "key sweep")
            for k in parts
        )
        parts[name] = place(bar)
        report.setdefault("colors", {})[name] = "#df7935"
        report.setdefault("orient", {})[name] = rec["axis"]
        if shaft in report["motions"]:
            report["motions"][name] = report["motions"][shaft]
        if "insertion" in report:
            report["insertion"].append(name)
            report["removal"] = report["insertion"][::-1]
        report["sequence"].append(
            "Slide "
            + name
            + " through the shaft after seating "
            + seat
            + ". Check key retention before use. Remove the key first for service."
        )
        report["joints"].append(dict(parts=[shaft, name], kind="removable cross key"))
        rows.append(
            dict(
                data,
                parts=[rec["driver"], seat],
                pin=shaft,
                key=name,
                kind="drive",
                loads=[F, V, T],
                axialTest=True,
                clearance=g,
                retention="Hex drive + cross key",
                reason="Keep the solid torque path. A separate transverse key blocks axial escape outside the loaded span.",
            )
        )
    report["connections"] = rows


def finish(report, p):
    report["connectorProfile"] = {k: v for k, v in p.items() if k != "sites"}
    report["connectorLimits"] = (
        "Nominal CAD and simplified static estimates only. Test printed fit, fatigue, creep, key migration and withdrawal. No rated loads."
    )
    if p["coupon"]:
        report["sequence"].insert(
            0,
            "Print the Test pieces first. Stack inlet and outlet with the specified gap, insert the sleeve if included, then the pin, then check play, retention and release.",
        )
