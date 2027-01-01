"""Parametric opposed screw fixture. No imported models or precomputed results."""

import math
import numpy as np
import live
import cadquery as cq
from mechanics import require, features, limits, overlap, box_hit

AXIS = (1, 0, 0)
ORIGIN = (0, 0, 22.5)
ORDER = ["thread", "slide", "stops", "index", "pads", "wheel"]
STEPS = [
    "Thread each upright jaw from its own end. The right end has a hex drive.",
    "Slide both jaw feet into the open tracks with the spindle between them.",
    "Drop the two gates over the journals from above.",
    "At 24 mm opening, check the two 19 mm spacers behind the jaws. Remove both.",
    "Slide both replaceable pads down into their dovetails.",
    "Fit the wheel from the right. Turn counterclockwise from the right to close.",
]


def box(x, y, z, c):
    return cq.Workplane("XY").box(x, y, z).translate(c)


def helix(r, lead, length, depth=1.8):
    if depth < 1.8:
        # The eccentric circle gives a smooth single-start wave thread.
        # Its centre orbits the screw axis with radius depth/2. Keep the
        # steepest radial rise below the configured tangent on both halves.
        return (
            cq.Workplane("XY")
            .moveTo(depth / 2, 0)
            .circle(r - depth / 2)
            .twistExtrude(length, 360 * length / lead)
        )

    def point(a, r):
        return r * math.cos(math.radians(a)), r * math.sin(math.radians(a))

    root = r - depth
    mid = r - depth / 2
    profile = cq.Workplane("XY").moveTo(*point(-30, r))
    for a, h, b, k in [(0, r, 30, r), (90, mid, 150, root), (180, root, 210, root), (270, mid, 330, r)]:
        profile = profile.threePointArc(point(a, h), point(b, k))
    return profile.close().twistExtrude(length, 360 * length / lead)


def horizontal(s):
    return s.rotate((0, 0, 0), (0, 1, 0), 90).translate(ORIGIN)


def spindle(lead, depth):
    t = helix(10, lead, 60, depth)
    shaft = cq.Workplane("XY").circle(6.5).extrude(10).translate((0, 0, 60))
    stem = (
        cq.Workplane("XY").polygon(6, 12.8).extrude(15).edges(">Z").chamfer(0.65).translate((0, 0, 70))
    )
    return horizontal(t.union(t.mirror("XY")).union(shaft).union(shaft.mirror("XY")).union(stem))


def carriage(lead, clearance, web=0, depth=1.8):
    body = box(24, 53.2, 50.65, (29, 0, 31.675)).edges("|X").fillet(1.6)
    feet = box(24, 69.3, 8.3, (29, 0, 10.5)).edges("|X").fillet(1.2)
    slot = (
        cq.Workplane("XY")
        .polyline([(-1, -4), (4.5, -6.75), (4.5, 6.75), (-1, 4)])
        .close()
        .extrude(24)
        .translate((17, 0, 35.65))
    )
    # The tool begins 12 mm from the origin. Restore the screw phase there
    # even when this distance is not a whole number of turns.
    tool = horizontal(
        helix(10 + clearance, lead, 36, depth)
        .rotate((0, 0, 0), (0, 0, 1), 360 * ((12 / lead) % 1))
        .translate((0, 0, 12))
    )
    jaw = body.union(feet).cut(slot).cut(tool)
    if web:
        # Front webs stay inside the pad silhouette, away from the lead screw,
        # rails, gauge blocks and keys. Preserve the bottom bearing surface.
        require(0 < web <= 4.5, "Pad relief must remain clear")
        for y in (-25, 11.6):
            rib = (
                cq.Workplane("XZ", origin=(0, y, 0))
                .polyline([(18, 8), (17 - web, 8), (17 - web, 29), (17, 35), (18, 35)])
                .close()
                .extrude(-13.4)
            )
            jaw = jaw.union(rib)
    return jaw


def pad():
    plate = box(5, 53.2, 21, (14.5, 0, 46.5)).edges("|X").fillet(0.9)
    key = (
        cq.Workplane("XY")
        .polyline([(0, -4), (4.05, -6.025), (4.05, 6.025), (0, 4)])
        .close()
        .extrude(20.8)
        .translate((17, 0, 35.65))
    )
    return plate.union(key)


def bed(trim):
    floor = box(148, 84, 6, (0, 0, 3)).edges("|Z").fillet(3)
    rail = (
        cq.Workplane("YZ")
        .polyline([(35, 6), (42, 6), (42, 20), (27, 20), (27, 15), (35, 15)])
        .close()
        .extrude(74, both=True)
    )
    notch = box(8.7, 74.2, 18, (64.3, 0, 15))
    base = floor.union(rail).union(rail.mirror("XZ")).cut(notch).cut(notch.mirror("YZ"))
    if trim:
        base = base.cut(box(12, 48, 10, (80 - trim, 0, 3)))
    return base.val().Solids()[0]


def gate():
    plate = box(8, 73.4, 28, (64.3, 0, 20)).edges("|X").fillet(0.7)
    arc = cq.Workplane("YZ").center(0, 22.5).circle(6.95).extrude(12).translate((58, 0, 0))
    return plate.cut(arc.union(box(12, 13.9, 22.5, (64, 0, 11.25))))


def handle():
    blank = cq.Workplane("XY").circle(21).extrude(14).edges("%Circle").fillet(2)
    grooves = cq.Workplane("XY").polarArray(24, 0, 360, 10).circle(5.5).extrude(18)
    socket = cq.Workplane("XY").polygon(6, 13.55).extrude(18)
    return horizontal(blank.cut(grooves).edges("|Z").fillet(0.85).cut(socket).translate((0, 0, 70.5)))


def design(q, fix):
    lead = q["lead"]
    trace = []
    params = dict(q)

    def adjust(field, value, reason, measurement):
        if not fix:
            raise ValueError(reason + f" ({measurement:.4f}). Use correct")
        trace.append(
            dict(
                field=field,
                before=params[field],
                after=value,
                reason=reason,
                measurement=round(measurement, 6),
            )
        )
        params[field] = value

    # Stops trap the journals and obstruct end-loading. Pads and wheel may be
    # fitted in either order once the centered slide has been checked.
    order = params["sequence"]
    if any(
        order.index(a) >= order.index(b)
        for a, b in (
            ("thread", "slide"),
            ("slide", "stops"),
            ("stops", "index"),
            ("index", "pads"),
            ("index", "wheel"),
        )
    ):
        adjust("sequence", ORDER, "Blocked insertion order", 0)
    if params["maximum"] > 56:
        raise ValueError("Travel exceeds the certified thread range of 56 mm")
    tol = 2 * q["tolerance"]
    require(tol < 0.3, "Tolerance stack consumes guide or thrust clearance")
    wheel = handle().val().Solids()[0]
    base = bed(q["relief"])
    env = cq.Solid.makeCylinder(21, 14, (70.5, 0, 22.5), AXIS)
    intrusion = overlap(base, env)
    if intrusion > 1e-4 or 74 - q["relief"] > 69.5:
        vol = overlap(base, wheel)
        trim = round(float(limits(base)[1, 0] - limits(wheel)[0, 0] + 1), 4)
        adjust("relief", trim, "Handwheel keep-out, measured wheel overlap in mm³", vol)
        base = bed(trim)
    require(overlap(base, env) < 1e-4, "Wheel swept envelope still blocked")
    if q["clearance"] < tol + 0.10:
        adjust("clearance", max(0.48, tol + 0.15), "Insufficient thread allowance", q["clearance"] - tol)
    # Limit radial rise on both mating helices. Recheck pitch and
    # engagement from the exported tessellations, including reverse phase.
    depth = 1.8
    if "process" in q:
        d = q["process"]
        depth = (
            min(1.65, lead * 0.220 * math.tan(math.radians(d["overhang"])))
            if d.get("adapt", True)
            else d.get("threadDepth", 1.8)
        )
        require(
            depth > params["clearance"] + 0.58, "Angle too restrictive for positive thread engagement"
        )
        params["flankDepth"] = round(depth, 6)
    live.shape("Bed", base, done=1, total=9)
    screw = spindle(lead, depth).val().Solids()[0]
    live.shape("Screw", screw, add=True, done=2, total=9)
    solids = {"Bed": base, "Screw": screw, "Wheel": wheel}
    for key, src in [
        ("Jaw", carriage(lead, params["clearance"], params.get("reinforcement", 0), depth)),
        ("Pad", pad()),
        ("Stop", gate()),
    ]:
        solids["Right" + key] = src.val().Solids()[0]
        solids["Left" + key] = src.mirror("YZ").val().Solids()[0]
    spacer = box(19, 10, 14, (0, 0, 7)).edges("|Z").fillet(1).val()
    if q["indexError"]:
        for k in ["RightJaw", "RightPad"]:
            solids[k] = solids[k].translate((q["indexError"], 0, 0))
        mid = (limits(solids["LeftPad"])[1, 0] + limits(solids["RightPad"])[0, 0]) / 2
        adjust("indexError", 0, "Jaw midpoint offset in mm", float(mid))
        for k in ["RightJaw", "RightPad"]:
            solids[k] = solids[k].translate((-2 * float(mid), 0, 0))
    return solids, spacer, params, trace


def profile(tri, sign):
    t = tri[:, :, [1, 2, 0]].astype(float)
    t[:, :, 1] -= 22.5
    t[:, :, 2] *= sign
    t = t[np.max(np.linalg.norm(t[:, :, :2], axis=2), axis=1) < 12]
    lo = t[:, :, 2].min(1)
    hi = t[:, :, 2].max(1)

    def section(z):
        k = t[(lo <= z) & (hi > z)]
        m = np.roll(k, -1, axis=1)
        a = (k[:, :, 2] <= z) & (m[:, :, 2] > z)
        v = k[a]
        w = m[a] - v
        u = v[:, :2] + w[:, :2] * ((z - v[:, 2]) / w[:, 2])[:, None]
        ang = np.arctan2(u[:, 1], u[:, 0])
        radius = np.linalg.norm(u, axis=1)
        order = ang.argsort()
        ang = ang[order]
        require(
            len(ang) > 20 and np.diff(np.r_[ang, ang[0] + 2 * math.pi]).max() < 0.25,
            "Incomplete thread section",
        )
        return np.interp(np.arange(720) * math.pi / 360, ang, radius[order], period=2 * math.pi)

    return section


def thread_test(mesh, params):
    rows = np.arange(0, params["maximum"] + 0.01, 0.5)
    results = []
    leads = []
    for side, sign in [("Right", 1), ("Left", -1)]:
        shaft = profile(mesh["Screw"], sign)
        jaw = profile(mesh[side + "Jaw"], sign)
        xx = np.arange(5, 57, 0.25) + 0.097
        S = np.array([shaft(k) for k in xx])
        J = np.array([jaw(k) for k in xx[48:144]])

        def measure(t):
            phase = np.unwrap(np.angle(t @ np.exp(1j * np.arange(720) * math.pi / 360)))
            return float(sign * 2 * math.pi / np.polyfit(xx[: len(t)], phase, 1)[0])

        pitch = measure(S)
        require(
            abs(pitch - params["lead"] * sign) < 0.002 and abs(measure(J) - pitch) < 0.002,
            "Mismatched handedness or lead",
        )
        leads.append(pitch)
        gaps = []
        for i, d in enumerate(rows):
            spin = round((24 - d) * 360 / params["lead"])
            a = np.roll(S[i : i + 96], spin, axis=1)
            gap = float((J - a).min())
            wrong = float((J - np.roll(a, 360, axis=1)).min())
            require(
                gap > 2 * params["tolerance"] and wrong < -0.5,
                f"Thread clearance or engagement failed at {d} mm",
            )
            gaps.append(round(gap, 5))
        results.append(gaps)
    require(abs(sum(leads)) < 0.003, "Opposed leads do not cancel")
    return dict(
        leads=leads,
        poses=len(rows),
        radialMin=min(map(min, results)),
        samples=len(rows) * 96 * 720 * 2,
        sweep=[[float(k), a, b] for k, a, b in zip(rows, *results)],
    )


def verify(parts, spacer, params, trace, mesh):
    import itertools

    result = thread_test(mesh, params)
    boxes = {k: np.stack([t.min((0, 1)), t.max((0, 1))]) for k, t in mesh.items()}
    mates = features(parts)
    journals = [p for p in mates if p["kind"] == "coaxial" and p["shaft"] == "Screw"]
    require(
        len(journals) == 2 and all(p["gap"] > 2 * params["tolerance"] for p in journals),
        "Need two aligned journal seats with running clearance",
    )
    span = params["maximum"]
    lead = params["lead"]
    floor = parts["Bed"]
    screw = parts["Screw"]
    pairs = []
    for a, b in itertools.combinations(parts, 2):
        hit = box_hit(boxes[a], boxes[b])
        if "Screw" in (a, b) and (a.endswith("Jaw") or b.endswith("Jaw")):
            pairs.append(dict(pair=[a, b], method="radial sweep", gap=result["radialMin"]))
            continue
        vol = overlap(parts[a], parts[b]) if hit else 0
        require(vol < 0.0001, f"{a} overlaps {b} by {vol:.4g} mm³")
        pairs.append(dict(pair=[a, b], method="solid" if hit else "separated", overlap=round(vol, 6)))
    # Fit the loaded mechanism through both open ends, using conservative swept
    # carriage sections. Include the wheel only after both gates are seated.
    for width, z, h in [(69.3, 6.35, 8.3), (53.2, 14.65, 42.35)]:
        path = box(200, width, h, (0, 0, z + h / 2)).val()
        require(overlap(floor, path) < 0.0001, "Blocked slider path")
    require(
        overlap(floor, cq.Solid.makeCylinder(10.05, 200, (-100, 0, 22.5), AXIS)) < 0.0001,
        "Spindle insertion blocked",
    )
    require(overlap(parts["Wheel"].rotate(ORIGIN, (1, 0, 22.5), 30), screw) > 1, "Wheel fails to key")
    # The wheel inserts axially over a straight hex. Its retracted end
    # must clear the drive, and a displaced phase must engage the flats.
    for extension in (4, 10, 16):
        require(
            overlap(parts["Wheel"].translate((extension, 0, 0)), screw) < 0.0001, "Hex entry blocked"
        )
    margins = []
    joints = [dict(kind="revolute", parts=j["parts"], clearance=j["gap"]) for j in journals]
    joints.append(dict(kind="keyed", parts=["Wheel", "Screw"]))

    def motion(f):
        return dict(axis=AXIS, pivot=ORIGIN, frames=[[0, *f(-12)], [1, *f(span / 2 - 12)]])

    rot = motion(lambda x: [-360 * x / lead, 0, 0, 0])
    motions = {"Wheel": rot, "Screw": rot}
    for i, (side, sign) in enumerate([("Right", 1), ("Left", -1)]):
        jaw, stop, pad = [side + k for k in ("Jaw", "Stop", "Pad")]
        # Detect opposed rail planes from actual mating faces.
        planes = [f for f in mates if f["kind"] == "plane" and set(f["parts"]) == {"Bed", jaw}]
        normals = np.array([p["axis"] for p in planes])
        require(
            len(planes) >= 3 and np.linalg.matrix_rank(normals, tol=1.0e-5) == 2, "Guide faces missing"
        )
        axis = np.linalg.svd(normals)[2][-1]
        require(
            abs(axis[0]) > 0.999 and min(p["gap"] for p in planes) > 2 * params["tolerance"],
            "Rail binding under tolerance",
        )
        joints.extend(
            [
                dict(kind="prismatic", parts=["Bed", jaw], axis=axis.tolist()),
                dict(kind="helical", parts=["Screw", jaw], lead=result["leads"][i]),
                dict(kind="dovetail", parts=[jaw, pad]),
            ]
        )
        motions[jaw] = motions[pad] = motion(lambda x: [0, x * sign, 0, 0])
        margin = float(np.min(abs(boxes[stop][:, 0])) - np.max(abs(boxes[jaw][:, 0])) - span / 2 + 12)
        require(margin > 2 * params["tolerance"], "End stop collision")
        margins.append(margin)
        gauge = spacer.translate((sign * 50.65, 19, 6))
        require(
            all(overlap(parts[k], gauge) < 1e-5 for k in [jaw, stop, "Bed"]), "Index gauges do not fit"
        )
        require(
            overlap(parts[jaw].translate((sign * lead, 0, 0)), gauge) > 1,
            "Index check cannot reject a skipped turn",
        )
        # A downward-opening gate only approaches the cylindrical journal from above.
        for dz in [5, 15, 28]:
            gate = parts[stop].translate((0, 0, dz))
            require(overlap(gate, floor) < 0.0001 and overlap(gate, screw) < 0.0001, "Gate path blocked")
            require(
                overlap(parts[pad].translate((0, 0, dz)), parts[jaw]) < 0.0001, "Pad insertion blocked"
            )
        require(
            overlap(parts[jaw].translate((sign * (span / 2 - 12), 0, 0)), floor) < 0.0001, "Slider clash"
        )
    mid = 0.0
    for gap, _, _ in result["sweep"]:
        turns = (24 - gap) / (2 * lead)
        l = float(boxes["LeftPad"][1, 0] - turns * result["leads"][1])
        r = float(boxes["RightPad"][0, 0] - turns * result["leads"][0])
        mid = max(mid, abs((r + l) / 2))
        require(abs(r - l - gap) < 0.01 and mid < 0.01, "Loss of synchronization")
    result.update(
        mates=mates,
        joints=joints,
        pairs=pairs,
        sequence=[STEPS[ORDER.index(k)] for k in params["sequence"]],
        motions=motions,
        corrections=trace,
        midpointError=mid,
        endMargin=min(margins),
        driver=dict(label="Jaw opening", unit="mm", span=span, initial=24 / span, seconds=8, loop=False),
    )
    return result


def drive_end(parts):
    return dict(
        parts=["Screw", "Wheel"],
        driver="Screw",
        origin=[float(limits(parts["Screw"])[1, 0]), 0, ORIGIN[2]],
        axis="+X",
        radius=4.8,
        length=14,
        mouth=7,
    )
