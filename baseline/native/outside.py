"""An exterior is an input to the assembly. It has no product or mechanism dispatch."""

import copy
import hashlib
import itertools
import json
import os
from pathlib import Path
import shutil
import zipfile

import cadquery as cq
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import sculpt
import artwork
import direction
import live
from manufacture import mesh_of
from mechanics import require, overlap, limits, box_hit

# One isolated worker per request.
active = None
views = {"Front": (0, 2), "Side": (1, 2), "Top": (0, 1)}
N = 288


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def box(raw):
    a = np.asarray(raw, float).reshape(2, 3)
    require(
        np.max(abs(a)) <= 5000 and (a[1] - a[0] >= 0.1).all(),
        "Expected a positive XYZ box",
    )
    return a


def dimensions(solids):
    bounds = np.array([limits(t) for t in solids])
    return np.array([bounds[:, 0].min(0), bounds[:, 1].max(0)])


def project(mesh, bounds):
    # A single physical frame for target and actual. Never rescale the result to fit.
    masks = {}
    for view, axes in views.items():
        scale = (N - 16) / max((bounds[1] - bounds[0])[list(axes)])
        mask = Image.new("1", (N, N))
        pen = ImageDraw.Draw(mask)
        for t in mesh.values():
            xy = (t - bounds.mean(0))[:, :, axes] * [scale, -scale] + N / 2
            for tri in xy.reshape(-1, 6).round().astype(int).tolist():
                pen.polygon(tri, fill=1)
        masks[view] = np.asarray(mask, dtype=bool)
    return masks


def chart(target, actual=None):
    out = Image.new("RGB", (960, 384), "#f3f7f6")
    p = ImageDraw.Draw(out)
    font = ImageFont.load_default(size=17)
    p.text(
        (22, 15),
        (
            "Exterior study"
            if actual is None
            else "Checked assembly   /   exterior comparison"
        ),
        font=font,
        fill="#18363c",
    )
    if actual:
        for i, (label, color) in enumerate(
            [("Shared", "#176c66"), ("Missing", "#c95819"), ("Extra", "#4965ad")]
        ):
            x = 610 + i * 110
            p.rectangle((x, 19, x + 11, 30), fill=color)
            p.text((x + 17, 14), label, fill="#19373f", font=font)
    scores = {}
    for i, (name, mask) in enumerate(target.items()):
        arr = np.full((N, N, 3), 255, np.uint8)
        arr[mask] = [23, 108, 102]
        caption = name
        if actual:
            other = actual[name]
            arr[mask & ~other] = [201, 88, 25]
            arr[other & ~mask] = [73, 101, 173]
            ratio = int((other & mask).sum()) / int((other | mask).sum())
            scores[name] = ratio
            caption += f"    {ratio:.1%}"
        out.paste(Image.fromarray(arr), (16 + i * 320, 50))
        p.text((20 + i * 320, 347), caption, font=font, fill="#18363c")
    out.save("Fit.png" if actual else "Study.png")
    return scores


class Study:
    def __init__(self, plan, ref, cache=None):
        self.plan = plan
        self.bounds = box(plan["bounds"])
        self.gaps = [box(g) for g in plan.get("empty", [])]
        self.threshold = plan["minimum"]
        require(
            0.25 <= self.threshold <= 1
            and len(self.gaps) <= 12
            and 1 <= len(plan["forms"]) <= 18
            and 5 <= len(plan["intent"]) <= 360,
            "Use 1 to 18 forms, up to 12 spaces and a minimum from 0.25 to 1",
        )
        require(ref == plan.get("reference"), "Exterior reference changed")
        self.features=[]
        self.before={}
        self.checks=[]
        task=plan.get("sculpt")
        compiled=sculpt.dimensions(task) if task else []
        self.tools = {}
        self.used = set()
        self.mesh = {}
        solids = []
        self.colors = {}
        live.emit("Constructing exterior before internal parts")
        for item in plan["forms"]:
            name = artwork.ident(item["name"])
            require(name not in self.mesh, "Duplicate exterior form")
            op = item["shape"]
            require(
                set(op).isdisjoint({"part", "op", "shift", "repeat", "useOutside"}),
                "One independent tool per form",
            )
            ops=[e for e in compiled if e["name"]==name]
            tag = json.dumps([op,ops], sort_keys=True)
            if cache is not None and tag in cache:
                solid, triangles = cache[tag]
            else:
                if ops:
                    solid,prior=sculpt.edit(item,ops,task.get("locks",[]),cache is None)
                    if prior is not None:self.before[name]=mesh_of(prior.copy())
                else:
                    solid = artwork.form(op, op.get("dimensions", {}))
                triangles = mesh_of(solid.copy())
                if (
                    cache is not None
                    and sum(x[1].nbytes for x in cache.values()) < 80000000
                ):
                    cache[tag] = (solid, triangles)
            require(solid.isValid() and solid.Volume() > 0, "Invalid exterior tool")
            if "part" in item:
                require(
                    item["op"] in ("new", "add"), "Use a solid before cutting a seat"
                )
                if cache is None:
                    mapped=sculpt.mapped(item,solid)
                    mapped["edited"]=bool(ops)
                    if ops:mapped["deltaMM3"]=round(solid.Volume()-prior.Volume(),4)
                    self.features.append(mapped)
                self.tools[name] = (artwork.ident(item["part"]), item["op"], solid)
            solids.append(solid)
            self.mesh[name] = triangles
            self.colors[name] = item.get("color", "#287e78")
            artwork.rgb(self.colors[name])
            if cache is None:
                live.emit(name, self.mesh[name], add=len(self.mesh) > 1)
        self.inside(dimensions(solids))
        if cache is not None:
            return
        self.target = project(self.mesh, self.bounds)
        chart(self.target)
        require(all(m.any() for m in self.target.values()), "Empty exterior")

    def inside(self, b):
        margin = np.minimum(b[0] - self.bounds[0], self.bounds[1] - b[1])
        require(
            margin.min() >= -0.001,
            f"Outside {'XYZ'[margin.argmin()]} limit by {-margin.min():.3f} mm",
        )
        return [round(float(x), 4) for x in margin]

    def use(self, op):
        name = op["useOutside"]
        require(
            set(op) == {"useOutside", "part", "op"}
            and name in self.tools
            and name not in self.used,
            "Invalid or repeated exterior mount",
        )
        part, mode, solid = self.tools[name]
        require((op["part"], op["op"]) == (part, mode), "Exterior mount changed")
        self.used.add(name)
        return solid.copy()

    def view(self, mesh, colors):
        corners = np.array(list(itertools.product(*self.bounds.T))).reshape(1, 8, 3)
        eye = self.plan.get("eye", [1.2, -1.7, 1])
        angle = self.plan.get("roll", 0)
        require(
            len(eye) == 3
            and np.isfinite(eye).all()
            and np.linalg.norm(eye) > 0
            and abs(angle) <= 360,
            "Check study camera and roll",
        )
        image = artwork.pose(
            mesh,
            {name: colors.get(name, "#328177") for name in mesh},
            eye,
            512,
            frame=corners,
        )[0]

        if angle:
            image = image.rotate(
                angle,
                resample=Image.Resampling.BICUBIC,
                expand=True,
                fillcolor="#f3f6f5",
            ).resize((512, 512))
        return image

    def check(self, parts, mesh, colors):
        live.emit("Comparing the saved pose with the locked exterior")
        require(self.used == set(self.tools), "Missing exterior mounts")
        if "reconstruct" in self.plan.get("direction",{}).get("design",{}):
            self.fitted_mesh=mesh
        if self.plan.get("sculpt"):
            self.checks=sculpt.probes(self.plan["sculpt"],parts)
        margin = self.inside(dimensions(parts.values()))
        for i, area in enumerate(self.gaps):
            region = cq.Solid.makeBox(*(area[1] - area[0]), pnt=tuple(area[0]))
            for name, part in parts.items():
                if box_hit(limits(part), area):
                    require(
                        overlap(part, region) < 0.0001,
                        f"Reserved space {i+1} blocked by {name}",
                    )
        # Measure how much of each bound outer tool survives fitting and cuts.
        retained = {}
        for name, (part, _, tool) in self.tools.items():
            fraction = overlap(tool, parts[part]) / tool.Volume()
            retained[name] = round(fraction, 4)
            gate = next(
                t.get("retain", 0.25) for t in self.plan["forms"] if t["name"] == name
            )
            require(
                0.01 <= gate <= 1 and fraction + 1e-5 >= gate,
                f"Too much removed from {name}: {fraction:.1%} retained",
            )
        scores = chart(self.target, project(mesh, self.bounds))
        require(
            min(scores.values()) >= self.threshold,
            "Outline outside brief: "
            + ", ".join(f"{k} {v:.1%}" for k, v in scores.items()),
        )
        # Compare massing with the fitted CAD in the same camera and XYZ frame.
        sheet = Image.new("RGB", (960, 816), "#f3f7f6")
        pen = ImageDraw.Draw(sheet)
        font = ImageFont.load_default(size=20)
        for x, label, image in [
            (16, "Exterior study", self.view(self.mesh, self.colors)),
            (496, "Fitted parts", self.view(mesh, colors)),
        ]:
            pen.text((x + 4, 15), label, font=font, fill="#18363c")
            sheet.paste(
                image.resize((384, 384), Image.Resampling.LANCZOS), (x + 32, 48)
            )
        with Image.open("Fit.png") as graph:
            sheet.paste(graph, (0, 432))
        sheet.save("Fit.png")
        return dict(
            direction=(
                direction.assess(self.plan, mesh, colors)
                if "direction" in self.plan
                else None
            ),
            margins=margin,
            spaces=len(self.gaps),
            retained=retained,
            views={k: round(v, 5) for k, v in scores.items()},
            minimum=self.threshold,
            image=sha("Fit.png"),
        )


def study(spec):
    plan = json.loads(spec["outside"])
    plan["reference"] = spec.get("reference")
    if "sculpt" in plan:
        sculpt.validate(plan)
    if "direction" in plan:
        direction.explore(plan, Study)
    target = Study(plan, spec.get("reference"))
    image = target.view(target.mesh, target.colors)
    image.save("Concept.png")
    plan.update(study=sha("Study.png"), concept=sha("Concept.png"))
    Path("Envelope.json").write_text(json.dumps(plan, allow_nan=False))
    return dict(
        passed=True,
        saved=False,
        envelope=sha("Envelope.json"),
        study=plan["study"],
        concept=plan["concept"],
        selection=plan.get("selection"),
        features=target.features,
        intent=plan["intent"],
        bounds=plan["bounds"],
        reason="Review the exterior and its openings before fitting any internal parts.",
    )


def fit(spec, auto, build):
    global active
    key = spec.pop("envelope")
    decision = spec.pop("decision")
    require(
        10 <= len(decision.strip()) <= 360 and sha("Envelope.json") == key,
        "Review and identify the chosen study",
    )
    plan = json.loads(Path("Envelope.json").read_text())
    active = Study(plan, spec.get("reference"))
    require(
        sha("Study.png") == plan["study"], "Study changed. Create a fresh exterior."
    )
    art = json.loads(spec.get("art", "{}"))
    if art:
        require(
            len(art["concepts"]) == 1 and not ({"creative", "rebuilds"} & art.keys()),
            "Use one selected construction per exterior fit",
        )
    options = plan.get("options", [])
    require(
        isinstance(options, list) and len(options) <= 3, "At most three alternatives"
    )
    original = Path.cwd()
    log = []
    if "design" in plan.get("direction", {}):
        import artfit

        def use(study):
            global active
            active = study

        r, work, option, log = artfit.fit_all(
            plan, spec, auto, build, Study, use, [{}] + (options if auto else [])
        )
    else:
        for i, option in enumerate(
            [{}] + (options if auto and "appraisal" not in spec else [])
        ):
            q = copy.deepcopy(spec)
            require(
                isinstance(option, dict) and len(option) <= 4,
                "At most four fit variables",
            )
            for k, v in option.items():
                require(
                    type(v) in (float, int)
                    and abs(v) <= 5000
                    and type(q.get(k)) in (float, int)
                    and k not in ("tolerance", "pick"),
                    "Use existing numeric dimensions",
                )
                q[k] = v
            work = original / f"layout{i}"
            work.mkdir()
            for pattern in (
                "target*.png",
                "input*.step",
                "source*.json",
                "reference.png",
                "fidelity.json",
                "previous.zip",
            ):
                for f in original.glob(pattern):
                    shutil.copyfile(f, work / f.name)
            os.chdir(work)
            active.used.clear()
            try:
                live.emit(f"Fitting layout {i+1} within the exterior")
                r = build(q, auto)
                require(
                    r.get("passed") and "outside" in r, "Incomplete mechanical result"
                )
            except ValueError as exc:
                log.append(dict(changes=option, reason=str(exc)[:280]))
                continue
            finally:
                os.chdir(original)
            break
        else:
            return dict(
                passed=False,
                saved=False,
                reason="No fit. " + log[-1]["reason"],
                rejected=log,
            )
    for pattern in (
        "Assembly.step",
        "scene*",
        "concept*.png",
        "Fit.png",
        "Visual.png",
        "Overlay.png",
        "Fitted.json",
    ):
        for f in work.glob(pattern):
            shutil.copyfile(f, original / f.name)
    r["outside"].update(
        envelope=key,
        intent=plan["intent"],
        decision=decision,
        rejected=log,
        changes=option,
        step=r["stepHash"],
        study=plan["study"],
    )
    if r["outside"].get("direction"):
        r["accepted"] = False
    if plan.get("sculpt"):
        r["outside"]["direction"]["geometry"]=sculpt.evidence(plan,active,r["stepHash"])
    r["spec"].update(envelope=key, decision=decision)
    with zipfile.ZipFile(work / "Print.zip") as src, zipfile.ZipFile(
        "Print.zip", "w", zipfile.ZIP_DEFLATED
    ) as out:
        data = json.loads(src.read("Report.json"))
        data.update(outside=r["outside"], spec=r["spec"])
        if r["outside"].get("direction"):
            data["accepted"] = False
            out.write("Visual.png")
            if plan.get("sculpt"):out.write("Geometry.png")
            if "overlay" in r["outside"]["direction"]:
                out.write("Overlay.png")
            if "fitted" in r["outside"]["direction"]:
                out.write("Fitted.json")
            out.write("Choices.png")
            for path in sorted(original.glob("target*.png")):
                out.write(path, "References/" + path.name)
        for name in src.namelist():
            if name != "Report.json":
                out.writestr(name, src.read(name))
        out.writestr("Report.json", json.dumps(data, indent=2))
        for name in ("Envelope.json", "Study.png", "Fit.png"):
            out.write(name)
    return r
