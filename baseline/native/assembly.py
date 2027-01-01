"""Private Xel assembly worker. Only fixed modules and verified project solids are read."""

import sys
import os
import json
from pathlib import Path
import math
import re
import hashlib
import zipfile
import subprocess

sys.path.insert(0, str(Path(__file__).parent))
import live
import cadquery as cq
import numpy as np
from mechanics import require, custom
from manufacture import mesh_of, printable, plates
import vise, car, dfam, connectors


def validate(q):
    require(
        q["kind"]
        in ("vise", "custom", "car", "transmission", "iris", "invent", "form"),
        "Unknown mechanism",
    )

    def valid(v, a, b):
        return type(v) in (float, int) and math.isfinite(v) and a <= v <= b

    require(
        len(q["bed"]) == 3 and all(valid(v, 10, 5000) for v in q["bed"]),
        "Specify XYZ bed dimensions",
    )
    require(valid(q["tolerance"], 0, 1), "Specify a per-surface tolerance of 0 to 1 mm")
    if q["kind"] == "form":
        require(set(q) <= {"kind", "bed", "tolerance"}, "Check design inputs")
        return
    if q["kind"] == "invent":
        require(
            set(q) <= {"kind", "goal", "tolerance", "bed"} and "goal" in q,
            "Supply the motion goal without a predefined layout",
        )
        return
    if q["kind"] in ("transmission", "iris"):
        keys = {"kind", "process", "tolerance", "bed", "connections"}
        keys.update(
            {"aperture", "blades"}
            if q["kind"] == "iris"
            else {
                "terminal",
                "ratio",
                "diameter",
                "backlash",
                "direct",
                "backstop",
                "pull",
                "radius",
                "modulus",
                "allowable",
                "efficiency",
            }
        )
        require(set(q) <= keys, "Choose inputs for this mechanism only")
        return
    if q["kind"] == "vise":
        require(not q.get("components"), "Use custom to assemble saved CAD parts")
        require(
            valid(q["lead"], 5, 7)
            and valid(q["maximum"], 24, 60)
            and (q["maximum"] * 2) % 1 == 0,
            "Use lead 5 to 7 and half-mm travel limits",
        )
        require(
            valid(q["relief"], 0, 5)
            and valid(q["indexError"], -7, 7)
            and valid(q["clearance"], 0, 0.7),
            "Invalid vise dimensions",
        )
        require(
            sorted(q["sequence"]) == sorted(vise.ORDER),
            "Specify each insertion stage once",
        )
    elif q["kind"] == "car":
        require(not q.get("components"), "Car uses one captive print group")
    else:
        items = q["components"]
        names = [c["name"] for c in items]
        require(
            2 <= len(names) <= 12 and len(set(k.lower() for k in names)) == len(names),
            "Use 2 to 12 unique component names",
        )
        for c in items:
            require(
                re.fullmatch("[A-Za-z][A-Za-z0-9_-]{0,30}", c["name"])
                and not re.fullmatch(
                    "CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", c["name"], re.I
                ),
                "Invalid part name",
            )
            for key, n in [("offset", 3), ("rotation", 4)]:
                if key in c:
                    require(
                        len(c[key]) == n
                        and all(valid(x, -10000, 10000) for x in c[key]),
                        "Invalid placement",
                    )
            require(
                c.get("insert", "+X") in ("+X", "-X", "+Y", "-Y", "+Z", "-Z"),
                "Invalid insertion axis",
            )


def step_file(parts, colors, curved=False):
    assy = cq.Assembly(name="Xel")
    for k, s in parts.items():
        color = (
            (0.95, 0.43, 0.09)
            if k.endswith("Pad") or k == "Wheel"
            else (0.12, 0.34, 0.39)
        )
        if k in colors:
            rgb = bytes.fromhex(colors[k][1:])
            color = tuple((t / 255.0) ** 2.2 for t in rgb)
        assy.add(s, name=k, color=cq.Color(*color))
    assy.export("Assembly.step")
    require(
        Path("Assembly.step").stat().st_size <= 8388608,
        "Assembly exceeds the 8 MiB project source limit",
    )
    reopened = cq.importers.importStep("Assembly.step").solids().vals()
    require(
        len(reopened) == len(parts) and all(t.isValid() for t in reopened),
        "Invalid STEP assembly",
    )
    # Retry only a failed reader process. A geometric disagreement or a
    # malformed result always fails immediately. Never substitute the other reader.
    # --timeout alone leaves the STEP reader's separate OCCT clock at 20s.
    # Give the child the intended budget without changing other CAD calls.
    probe_seconds = 180
    probe_env = dict(os.environ, PARCAD_OCCT_TIMEOUT=str(probe_seconds))
    for attempt in (1, 2):
        try:
            probe = subprocess.run(
                [sys.argv[1], "--probe-step", "Assembly.step", "--timeout", str(probe_seconds)],
                env=probe_env,
                capture_output=True,
                timeout=probe_seconds + 20,
            )
            if probe.returncode == 0:
                break
            failure = (
                "exit "
                + str(probe.returncode)
                + " "
                + probe.stderr.decode(errors="replace").strip()[:240]
            )
        except subprocess.TimeoutExpired:
            failure = "timeout"
    else:
        raise ValueError(
            "ParCAD could not inspect the assembly after two attempts. " + failure
        )
    parsed = json.loads(probe.stdout)["solids"]
    volumes = sorted(s.Volume() for s in parts.values())
    # Trimmed B-spline faces can change the default quadrature after STEP
    # exchange. Compare the independent readers on the same STEP and use
    # adaptive integration for the before/after source check.
    if curved:
        require(
            np.allclose(
                sorted(s.Volume(1.0e-7) for s in parts.values()),
                sorted(s.Volume(1.0e-7) for s in reopened),
                rtol=1.0e-5,
            ),
            "Curved solid volume changed in STEP",
        )
        volumes = sorted(s.Volume() for s in reopened)
    for check in [
        sorted(s.Volume() for s in reopened),
        sorted(x["volume_mm3"] for x in parsed),
    ]:
        require(
            len(check) == len(volumes) and np.allclose(volumes, check, rtol=1.0e-5),
            "STEP readers disagree",
        )
    return attempt


def run(q, auto):
    if "art" in q:
        from artwork import explore

        return explore(q, auto, generate)
    require(
        not any(k in q for k in ("pick", "reference")) and q["kind"] != "form",
        "Supply a design brief",
    )
    return generate(q, auto)


def generate(q, auto, ctx=None):
    if q["kind"] == "part":
        return dfam.single(q)
    live.emit("Validating assembly constraints")
    validate(
        {
            k: v
            for k, v in q.items()
            if k not in ("art", "pick", "reference", "appraisal")
        }
    )
    decorate = None
    if ctx:
        import artwork

        art, style = ctx["art"], ctx["style"]

        def decorate(parts):
            artwork.paint(parts, art, style, q["kind"])

    design = None
    if "synthesis" in q:
        require(
            q["kind"] == "custom" and "kinematics" in q,
            "Synthesis needs a custom motion graph",
        )
        from synthesis import optimize

        design = optimize(q)
    process = q.get("process")
    profile = connectors.profile(q) if "connections" in q else None
    if profile and process:
        process.update(nozzle=profile["nozzle"], layer=profile["layer"])
    normals, samples = {}, {}
    options = {}
    if process:
        dfam.settings(q)
        require(
            not process["segment"],
            "Keep verified mechanisms together. Only split a standalone checked CAD solid.",
        )
    is_vise = q["kind"] == "vise"
    drive = q["kind"] in ("transmission", "iris")
    invented = q["kind"] == "invent"
    spatial_fit = invented and isinstance(q.get("goal"), dict) and "paths" in q["goal"]
    rotations = {}
    cam_fit = invented and isinstance(q.get("goal"), dict) and "axis" in q["goal"]
    if q["kind"] == "form":
        parts = {}
        report = dict(
            colors={},
            motions={},
            driver={},
            sequence=[],
            joints=[],
            mates=[],
            pairs=[],
            corrections=[],
        )
        artwork.validate_parts(parts, report, art, style, "form")
    elif cam_fit:
        import camdrive

        parts, report, rotations = camdrive.design(q["goal"], live)
    elif spatial_fit:
        import spatial

        parts, report, rotations = spatial.design(q["goal"], live)
    elif invented:
        import architect

        parts, report = architect.design(q["goal"], live)
    elif drive:
        import iris, transmission

        parts, report = (iris if q["kind"] == "iris" else transmission).design(q, auto)
        if ctx:
            art["_radius"] = report["iris"]["diameter"] / 2
            old = set(parts)
            artwork.validate_parts(parts, report, art, style, "iris")
            for k in sorted(set(parts) - old):
                report["orient"][k] = "+Z"
                report["insertion"].append(k)
                report["removal"].insert(0, k)
    elif q["kind"] == "car":
        parts, report = car.design(q, auto)
    elif is_vise:
        parts, spacer, q, trace = vise.design(q, auto)
    else:
        parts, report = custom(
            q["components"],
            q["sequence"],
            q["tolerance"],
            auto,
            "kinematics" in q,
            decorate,
        )
    if profile:
        live.emit("Sizing connectors and checking insertion")
        if is_vise:
            report = vise.verify(
                parts, spacer, q, trace, {k: mesh_of(v) for k, v in parts.items()}
            )
            report["_ports"] = [vise.drive_end(parts)]
        if q["kind"] == "custom":
            normals, samples = connectors.links(parts, report, profile)
        elif q["kind"] == "car":
            require(
                profile["preference"] == "auto"
                and not profile.get("sites")
                and not profile["coupon"]
                and not profile["torque"],
                "Use checked components for separate wheels",
            )
            report["connections"] = [
                dict(
                    parts=j["parts"],
                    kind="revolute",
                    style="captive",
                    clearance=j["clearance"],
                    retention="Print in place",
                    reason="Preserve the requested zero-assembly motion and captive stops.",
                )
                for j in report["joints"]
            ]
        else:
            connectors.ports(parts, report, profile, report.pop("_ports"))
            for entry in report["connections"]:
                if entry.get("key"):
                    normals[entry["key"]] = report["orient"][entry["key"]]
        connectors.finish(report, profile)
    config = q.get("kinematics", {})
    if "kinematics" in q:
        from motion import validate as validate_controls

        require(q["kind"] == "custom", "Coupled motion requires a custom assembly")
        validate_controls(config, {v["name"] for v in q["components"]})
        normals.update(config.get("up", {}))
        report.setdefault("colors", {}).update(config.get("colors", {}))
    if ctx:
        artwork.dress(parts, report, art, style)
        for k, up in art.get("orient", {}).items():
            require(
                k in parts
                and k not in normals
                and up in ("+Z", "-Z")
                and (not drive or k not in old),
                "Invalid print axis override",
            )
            normals[k] = up
    for k in ("STEP", "STL", "Plates"):
        Path(k).mkdir()
    tri = {}
    output = {}
    frames = {}
    names = []
    for name, obj in parts.items():
        require(obj.isValid() and obj.Volume() > 0, "Invalid component " + name)
        tri[name] = mesh_of(obj)
        if (
            process
            and is_vise
            and q["flankDepth"] < 1.8
            and (name == "Screw" or name.endswith("Jaw"))
        ):
            tri[name] = dfam.threaded_skin(name, tri[name], q)
        t = tri[name]
        if q["kind"] != "car" and not (is_vise and len(tri) <= 2):
            live.emit(name, t, add=len(tri) > 1, done=len(tri), total=len(parts))
        lo = t.min((0, 1))
        hi = t.max((0, 1))
        volume = obj.Volume(1.0e-7) if ctx else obj.Volume()
        names.append(dict(name=name, center=((hi + lo) / 2).tolist(), volume=volume))
        cq.exporters.export(obj, "STEP/" + name + ".step")
        if q["kind"] == "car":
            continue
        if process:
            allowed = (
                [normals[name]] if name in normals else ["+Z", "-Z"] if drive else None
            )
            if is_vise:
                if name in ("RightJaw", "LeftJaw", "Screw"):
                    # Preserve jaw guide soles and orient threads axially.
                    allowed = ["-X" if name == "RightJaw" else "+X"]
                elif name == "Wheel":
                    allowed = ["-X", "+X"]
            best, options[name] = dfam.fit_candidates(t, q, allowed)
            if drive:
                # Keep the flat spur faces, leaf surfaces and spring plane horizontal.
                # Minimise exposed area, then favour the broadest bed contact.
                options[name].sort(
                    key=lambda o: (
                        o["overhangMM2"],
                        -o["contactMM2"],
                        o["up"] != report["orient"][name],
                    )
                )
                best = options[name][0]
                report["orient"][name] = best["up"]
            output[name] = printable(name, dfam.orient(t, best), False)
        else:
            if name in rotations:
                t = t @ rotations[name]
            if name in normals:
                t = dfam.orient(t, dict(up=normals[name], swap=False))
            output[name] = printable(name, t, is_vise)
        if ctx and "breakaway" in art:
            R = np.eye(3)[None]
            if process:
                R = dfam.orient(R, best)
            else:
                if name in rotations:
                    R = R @ rotations[name]
                if name in normals:
                    R = dfam.orient(R, dict(up=normals[name], swap=False))
            arr = tri[name] @ R[0]
            lo, hi = arr.min((0, 1)), arr.max((0, 1))
            mid = (lo + hi) / 2
            mid[2] = lo[2]
            frames[name] = (R[0], mid)
        require(
            abs(output[name][2] / volume - 1) < 0.01, "Unexpected mesh volume " + name
        )
    if ctx and q["kind"] == "form":
        from creative import check

        check(tri, art, report)
        if "revolutes" in art:
            import artfit
            report["sweepCheck"]=artfit.motion(tri,art["revolutes"])
    if config:
        from motion import evaluate

        live.emit("Checking coupled motion and swept volumes")
        report["evaluation"] = evaluate(tri, dict(report, spec=q), config)
        if design:
            from synthesis import certify

            report["evaluation"]["design"] = certify(q, report, design)
    if is_vise:
        live.emit("Checking synchronized jaw travel")
        if not profile:
            report = vise.verify(parts, spacer, q, trace, tri)
        for k in ["GaugeA", "GaugeB"]:
            output[k] = printable(k, mesh_of(spacer), True)
    import outside
    if outside.active:
        report["outside"] = outside.active.check(parts, tri, report.get("colors", {}))
    for k, sample in samples.items():
        require(k not in parts, "Coupon name in use")
        output[k] = printable(k, mesh_of(sample), False)
        cq.exporters.export(sample, "STEP/" + k + ".step")
    if samples:
        report["coupons"] = list(samples)
    live.emit("Arranging print plates")
    layout = (
        car.plate(tri, q["bed"])
        if q["kind"] == "car"
        else plates(output, q["bed"], nested=bool(config) or invented)
    )
    live.emit("Reopening assembly STEP for inspection")
    report["probeAttempts"] = step_file(
        parts,
        report["colors"] if invented or ctx else config.get("colors", {}),
        curved=bool(ctx),
    )
    bounds = np.array([[t.min((0, 1)), t.max((0, 1))] for t in tri.values()])
    dims = bounds[:, 1].max(0) - bounds[:, 0].min(0)
    report.update(
        spec=q,
        components=names,
        plates=layout,
        dimensions=dict(zip(["width", "depth", "height"], map(float, dims.round(4)))),
        stepHash=hashlib.sha256(Path("Assembly.step").read_bytes()).hexdigest(),
        passed=True,
    )
    if os.environ.get("XEL_BLENDER"):
        import atelier
        atelier.capture(tri, report.get("colors", {}), ctx["index"] if ctx else 0, art if ctx else {})
    if drive:
        live.emit("Slicing print plates")
        actual = dfam.sliced(q, sorted(Path("Plates").glob("*.3mf")))
        report["fabrication"] = dict(
            engine="PrusaSlicer 2.8.1",
            processHash=dfam.sha("Xel.ini"),
            orientations=options,
            **actual,
        )
        report["fabrication"]["warnings"] = dfam.outcome(q, actual, actual)["warnings"]
    elif process:
        live.emit("Comparing print orientations and supports")
        report["dfam"] = dfam.mechanism(q, report, tri, options)
    note = "Geometric checks only. Verify fit, play and load on a physical prototype."
    if drive:
        note = "Nominal motion and slice checks. Verify fit after printing. No suspended loads or optical calibration."
        if "train" in report:
            note += " Seat on a level bench. Use light horizontal pulls only. Use cord as payload. Printed flexure, friction and strength need physical trials."
    if profile:
        note += " " + report["connectorLimits"]
    if "coupling" in report:
        note += " Sampled motion with ideal coupling. Check clearances and return force physically. Any torque figures use supplied sections and limits, without fatigue or contact verification."
    if config:
        note += " Motion and complex insertion checks use sampled mesh surfaces. Check between samples and verify stop strength."
    if cam_fit:
        note += " Use only the marked input range. Nominal path error assumes a centered pin. The contact estimate isolates groove play and excludes gear backlash, joint clearance and print error. Test with low hand force."
    if spatial_fit:
        note += " Sampled spatial motion with ideal gear ratios and free ball joint roll. Bond the split shells, guide feet and caps as described. Test printed socket retention, friction, backlash and strength."
    elif invented:
        note += " Planar rigid links. Motion and insertion are sampled. Collar bonding, printed play, physical loads and friction require trials."
    if ctx:
        live.emit("Rendering checked geometry")
        if "breakaway" in art:
            from fins import plan

            report["breakaway"] = plan(art["breakaway"], layout, output, parts, frames)
            from fins import verify

            artwork.materials(layout, report["colors"], report["materials"])
            verify(report["breakaway"], q["bed"])
            note += " " + " ".join(report["breakaway"]["warnings"])
            note += " Breakaway plates are optional alternatives with sacrificial fins. Keep the objects together. Inspect support coverage and necks in the slicer before printing."
        else:
            artwork.materials(layout, report["colors"], report["materials"])
        ctx["metrics"], ctx["masks"] = artwork.views(
            tri, report["colors"], art, ctx["index"], ctx["reference"]
        )
        note += " Verify material assignments and fit in the slicer. Base materials are labels, not printer settings."
    report["limits"] = note
    Path("Report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf-8"
    )
    manual = "Xel 3D Studio | Assembly guide\n\n" + "\n".join(
        f"{i + 1}. {v}" for i, v in enumerate(report["sequence"])
    )
    if is_vise:
        manual += "\n\nPrint both gauge blocks. Set the 19 mm direction along the screw. At 24 mm opening both should fit with 0.3 mm total play per block. Check both ends. Never tighten against the blocks.\nUse the base upright. The removable gates and pads are gravity seated. The spindle prints vertically. Check adhesion and supports at the journal shoulder, under rail lips and near grooves. Keep support out of threads. Print at 100%.\n"
    if process:
        manual += "\nReview Xel.ini and Report.json. Slice as oriented, no automatic arrangement. The report measures generated support paths under this specific profile. Check removal access. Use the same first-layer compensation only once.\n"
    Path("Assembly.txt").write_text(
        manual
        + "\n"
        + note
        + "\nOpen Xel.3mf as one OrcaSlicer project. Check the bed and material before slicing.\n",
        encoding="utf-8",
    )
    with zipfile.ZipFile("Print.zip", "w", zipfile.ZIP_DEFLATED, compresslevel=5) as z:
        if process:
            z.write("Xel.ini")
        for folder in ("STEP", "STL", "Plates", "Breakaway"):
            for f in sorted(Path(folder).glob("*")):
                z.write(f)
        for f in ("Assembly.step", "Assembly.txt", "Report.json"):
            z.write(f)
    with zipfile.ZipFile("Print.zip") as z:
        require(z.testzip() is None, "Damaged manufacturing archive")
    report.pop("sweep", None)
    return report


if __name__ == "__main__":
    try:
        job = json.load(sys.stdin)
        render = job["spec"].pop("studioRender", False)
        spec = job["spec"]
        if "outside" in spec:
            import outside
            result = outside.study(spec)
        elif "envelope" in spec:
            import outside
            result = outside.fit(spec,job["correct"],run)
        else:
            result = run(spec,job["correct"])
        if render and result.get("passed") and "stepHash" in result:
            import atelier
            result = atelier.finish(result)
        if result.get("passed") and "stepHash" in result and Path("Print.zip").exists():
            import print_project
            print_project.finish(result,spec["bed"])
    except connectors.Choice as c:
        result = c.data
    except Exception as e:
        result = {"passed": False, "reason": str(e)[:320]}
    print(json.dumps(result, allow_nan=False))
