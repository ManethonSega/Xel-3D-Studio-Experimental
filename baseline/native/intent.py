"""Language-directed form experiments. Inputs are project data, never Python."""

import copy
import math
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from mechanics import require
import live, direction


def words(s):
    return isinstance(s, str) and 0 < len(s.strip()) <= 360


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def compile_brief(plan):
    import artfit

    spec = plan["direction"]
    d = spec["design"]
    b = d["brief"]
    mode = b["mode"]
    require(mode in ("Invent", "Reinterpret", "Replicate"), "Choose a design mode")
    require(
        "selection" not in plan and "resolved" not in b, "Supply an uncompiled design"
    )
    require(
        words(b["request"])
        and 1 <= len(spec["cues"]) <= 12
        and all(map(words, spec["cues"])),
        "Describe intent and identity",
    )
    for field in ("keep", "explore", "assumptions", "avoid"):
        a = b.get(field, [])
        require(
            isinstance(a, list) and len(a) <= 16 and all(map(words, a)),
            "Use short feature lists",
        )
    require(
        not set(b.get("keep", [])) & set(b.get("explore", [])),
        "Resolve the conflicting feature lock",
    )
    require(mode == "Invent" or len(spec["views"]) >= 2, "Choose two reference views")
    require(
        mode != "Invent" or not spec["views"], "Invent uses the written brief alone"
    )
    require(
        1 <= len(d["variables"]) <= 12
        and b.get("freedom", "medium") in ("low", "medium", "high"),
        "Check controls or freedom",
    )
    origin = artfit.assign(plan)
    names = [v["name"] for v in d["variables"]]
    require(
        len(names) == len(set(names)) and all(map(words, names)),
        "Use unique control names",
    )
    goals = b.get("goals", [])
    pins = b.get("pins", {})
    require(
        isinstance(pins, dict) and set(pins) <= set(names) and len(goals) <= 12,
        "Unknown lock or too many goals",
    )
    resolved = {}
    for i, v in enumerate(d["variables"]):
        name = v["name"]
        u = v.get("unit", "mm")
        require(
            u in ("mm", "deg", "ratio", "rad")
            and number(origin[i])
            and all(map(number, v["range"])),
            "Use finite values with known units",
        )
        if name in pins:
            require(
                number(pins[name]) and pins[name] == origin[i],
                "Restore pinned dimension before searching",
            )
        for form, path in v["targets"]:
            require(
                path[0]
                in (
                    "dimensions",
                    "sections",
                    "size",
                    "origin",
                    "tilt",
                    "parameters",
                    "depth",
                    "walls",
                    "cage",
                    "relief",
                    "profile",
                ),
                "Unsupported dimension target",
            )
        resolved[name] = dict(
            source=v["source"],
            unit=u,
            initial=origin[i],
            target=origin[i],
            pinned=name in pins,
            parts=sorted(set(t[0] for t in v["targets"])),
        )
    seen = set()
    for g in goals:
        name = g["control"]
        require(
            name in resolved
            and words(g["phrase"])
            and name not in seen
            and name not in pins,
            "Resolve duplicate goal or locked feature",
        )
        seen.add(name)
        entry = resolved[name]
        lo, hi = d["variables"][names.index(name)]["range"]
        sign = g.get("direction")
        require(
            sign in ("increase", "decrease", "target")
            and g.get("unit", entry["unit"]) == entry["unit"],
            "Use a direction and matching unit",
        )
        target = g.get("value", hi if sign == "increase" else lo)
        require(
            (sign != "target" or "value" in g)
            and number(target)
            and lo <= target <= hi,
            "Set a target inside bounds",
        )
        require(
            sign == "target"
            or (target - entry["initial"]) * (1 if sign == "increase" else -1) >= 0,
            "Target contradicts requested direction",
        )
        tol = g.get("tolerance", 0.12 * (hi - lo))
        require(number(tol) and 0 <= tol <= hi - lo, "Check target tolerance")
        entry.update(target=target, phrase=g["phrase"], tolerance=tol, direction=sign)
    b["resolved"] = resolved
    return np.array(origin, float)


def controls(plan, values):
    d = plan["direction"]["design"]
    checks = []
    for v, val in zip(d["variables"], values, strict=True):
        r = d["brief"]["resolved"][v["name"]]
        err = abs(val - r["target"])
        checks.append(
            dict(
                r,
                control=v["name"],
                actual=val,
                met=(
                    err <= r.get("tolerance", 0) + 1e-7
                    if "phrase" in r or r["pinned"]
                    else None
                ),
            )
        )
        require(not r["pinned"] or err < 1e-8, "Pinned control changed")
    return checks


def score(plan, values, views):
    import artfit

    d = plan["direction"]["design"]
    checks = controls(plan, values)
    errors = [
        abs(c["actual"] - c["target"]) / (v["range"][1] - v["range"][0])
        for c, v in zip(checks, d["variables"])
        if "phrase" in c
    ]
    fit = artfit.rank(views) if views else 0
    if plan.get("sculpt") and views:
        return round(fit,7)  # user goals are separate eligibility tests
    return round(0.9 * (1 - float(np.mean(errors))) + 0.1 * fit if errors else fit, 7)


def variants(plan):
    """Propose section constructions or use alternatives supplied by the designer."""
    d = plan["direction"]["design"]
    b = d["brief"]
    names = {f["name"]: f for f in plan["forms"] if "part" in f}
    candidates = [("Original", {})]
    if b.get("freedom") == "low":
        return candidates
    for alt in b.get("alternatives", []):
        require(
            words(alt["reason"])
            and alt["replace"]
            and set(alt["replace"]) <= set(names),
            "Explain alternate mounted geometry",
        )
        candidates.append((alt["reason"], alt["replace"]))
    require(len(candidates) <= 8, "At most seven additional constructions")
    if len(candidates) > 1:
        return candidates
    for key in b.get("reshape", []):
        require(key in names, "Select a mounted surface")
        s = names[key]["shape"]
        kind = s.get("type")
        if kind in ("spine", "petal") and not s.get("walls"):
            for side in (0, 8, 14):
                shape = dict(
                    s,
                    type="spine",
                    section="polygon" if side else "ellipse",
                    panels=bool(side),
                    sides=side or 8,
                    ruled=False,
                )
                candidates.append(
                    (
                        (
                            "Triangulated sections " + str(side)
                            if side
                            else "Smooth elliptical loft"
                        ),
                        {key: shape},
                    )
                )
        elif kind in ("skin", "silhouette") and not s.get("profile"):
            for ribs in (0, 5, 10):
                shape = dict(
                    s, ribs=ribs, depth=0.085 if ribs else 0, subdivide=1 if ribs else 0
                )
                candidates.append(
                    (
                        "Ribbed section " + str(ribs) if ribs else "Smooth sections",
                        {key: shape},
                    )
                )
    return candidates[:8]


def forms(plan, card):
    import artfit

    fs = copy.deepcopy(plan.get("sourceForms",plan["forms"]))
    for f in fs:
        if f["name"] in card.get("replace", {}):
            f["shape"] = card["replace"][f["name"]]
    return artfit.assign(dict(plan, forms=fs), card["values"])


def search(plan, make, origin):
    import artfit, outside

    spec = plan["direction"]
    d = spec["design"]
    b = d["brief"]
    require(not d.get("reconstruct"), "Keep replication reconstruction in its own mode")
    choices = variants(plan)
    ranges = np.asarray([v["range"] for v in d["variables"]])
    lo, hi = ranges.T
    target = np.array([v["target"] for v in b["resolved"].values()])
    mask = np.array([not v["pinned"] for v in b["resolved"].values()])
    freedom = {"low": 0.15, "medium": 0.55, "high": 1}[b.get("freedom", "medium")]
    radius = (hi - lo) * freedom * mask
    low = np.maximum(lo, origin - radius)
    high = np.minimum(hi, origin + radius)
    target = target.clip(low, high)
    rng = np.random.default_rng(30)
    cache = {}
    cards = []
    images = {}
    masks = {}
    editable = {name for v in d["variables"] for name, _ in v["targets"]}
    for _, change in choices:
        editable.update(change)

    def trial(x, method, stage):
        label, change = choices[method]
        idx = len(cards) + 1
        values = x.clip(low, high).tolist()
        c = dict(
            index=idx, values=values, stage=stage, construction=label, methodId=method
        )
        cards.append(c)
        try:
            live.emit("Exploring form %d of up to 14" % idx)
            fs = forms(plan, dict(c, replace=change))
            model = make(dict(plan, forms=fs), plan.get("reference"), cache)
            checks = controls(plan, values)
            mounted = {f["name"]: f.get("part", f["name"]) for f in fs}
            views = (
                direction.compare(spec, model.mesh, model.colors, mounted=mounted)
                if spec["views"]
                else []
            )
            # Keep camera, scale and colour constant. Compare each editable body separately.
            masks[idx] = np.concatenate(
                [
                    m.ravel()
                    for k in sorted(editable)
                    for m in outside.project({k: model.mesh[k]}, model.bounds).values()
                ]
            )
            images[idx] = model.view(
                model.mesh, dict.fromkeys(model.mesh, "#389287")
            ).resize((210, 210))
            c.update(
                rank=score(plan, values, views),
                overlap=[v["overlap"] for v in views],
                passed=all(q["met"] is not False for q in checks),
                errorCount=sum(q["met"] is False for q in checks),
            )
        except Exception as e:
            c["error"] = str(e)[:165]

    def leaders():
        result = []
        for c in sorted(
            (c for c in cards if "rank" in c),
            key=lambda c: (c["passed"], -c["errorCount"], c["rank"]),
            reverse=True,
        ):
            m = masks[c["index"]]
            if not plan.get("sculpt") and any(r["methodId"] == c["methodId"] for r in result):
                continue
            if any(
                np.sum(m ^ masks[r["index"]]) < 0.015 * np.sum(m | masks[r["index"]])
                for r in result
            ):
                continue
            result.append(c)
            if len(result) == 3:
                break
        return result

    for i in range(8):
        x = (
            origin
            if i == 0
            else (
                target
                if i == 1
                else target + rng.uniform(-0.45, 0.45, len(lo)) * radius
            )
        )
        trial(x, max(0, i - 1) % len(choices), "brief" if i == 0 else "explore")
    for lead in ([] if plan.get("sculpt") else leaders()):
        for fraction in (0.65, 1.0):
            x = np.array(lead["values"])
            trial(
                x + (target - x) * fraction,
                lead["methodId"],
                "refine " + str(lead["index"]),
            )
    shortlist = leaders()
    require(
        shortlist,
        "No buildable concept. " + str(cards[0].get("error", "Review bounds")),
    )
    if "pick" in b:
        pinned = next((c for c in shortlist if c["index"] == b["pick"]), None)
        require(pinned is not None, "Choose a current finalist")
        shortlist = [pinned]
    for c in shortlist:
        c["replace"] = choices[c["methodId"]][1]
    sheet = Image.new("RGB", (1100, 245 * ((len(cards) + 4) // 5)), "#eef4f3")
    pen = ImageDraw.Draw(sheet)
    for i, c in enumerate(cards):
        x = i % 5 * 220
        y = i // 5 * 245
        if i + 1 in images:
            sheet.paste(images[i + 1], (x + 5, y + 5))
        if c in shortlist:
            pen.rectangle((x + 1, y + 1, x + 218, y + 243), outline="#07766e", width=4)
        pen.text(
            (x + 10, y + 217),
            str(i + 1) + "  " + (c["construction"][:20] if "rank" in c else "Rejected"),
            font=ImageFont.load_default(size=15),
            fill="#193d48",
        )
    sheet.save("Choices.png")
    plan["selection"] = dict(
        index=shortlist[0]["index"],
        manual="pick" in b,
        cards=cards,
        shortlist=shortlist,
        choices=direction.digest("Choices.png"),
        shortfall=3 - len(shortlist),
    )
    plan["sourceForms"]=plan["forms"]
    plan["forms"] = forms(plan, shortlist[0])


def report(plan, mesh):
    import artfit

    spec = plan["direction"]
    b = spec["design"]["brief"]
    values = artfit.assign(plan)
    checks = controls(plan, values)
    # Independent measurements on the actual fitted mesh, after mounting and cuts.
    sizes = {}
    for name, m in mesh.items():
        p = m.reshape(-1, 3)
        sizes[name] = np.ptp(p, axis=0).round(5).tolist()
    for bound in b.get("gauges", []):
        actual = sizes[bound["part"]]["XYZ".index(bound["axis"])]
        require(
            bound["min"] <= actual <= bound["max"],
            "Fitted dimension outside lock: " + bound["part"],
        )
    return dict(
        brief=b,
        controls=checks,
        dimensionsMM=sizes,
        targetsMet=all(c["met"] is not False for c in checks),
        review="pending",
    )
