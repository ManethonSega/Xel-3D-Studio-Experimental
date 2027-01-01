"""Evaluate exterior candidates and the real assembly against the same fixed art brief."""

import copy, hashlib, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps
from scipy.ndimage import binary_fill_holes
import artwork, fidelity, live
from mechanics import require


def digest(file):
    return hashlib.sha256(Path(file).read_bytes()).hexdigest()


def normalize(image):
    rect = image.getbbox()
    require(rect, "No silhouette")
    crop = image.crop(rect)
    out = Image.new("L", (180, 180))
    resized = ImageOps.contain(crop, (178, 178), Image.Resampling.BOX)
    out.paste(resized, ((180 - resized.width) // 2, (180 - resized.height) // 2))
    return np.asarray(out) > 127


def compare(spec, mesh, palette, save=False, mounted=None):
    views = spec["views"]
    require(
        isinstance(views, list) and 1 <= len(views) <= 4,
        "Supply one to four fixed reference views",
    )
    require(
        1 <= len(spec["cues"]) <= 12
        and all(isinstance(s, str) and 3 <= len(s) <= 150 for s in spec["cues"]),
        "Describe defining features",
    )
    page = Image.new("RGB", (960, 80 + 238 * len(views)), "#f1f6f5")
    draw = ImageDraw.Draw(page)

    def label(x, y, t, col="#153b40", size=17):
        draw.text((x, y), t, fill=col, font=ImageFont.load_default(size=size))

    for j, title in enumerate(["Reference", "CAD", "Difference", "Feature checks"]):
        label(22 + 229 * j, 19, title)
    colors = {n: palette.get(n, "#268378") for n in mesh}
    design = "design" in spec
    atlas = Image.new("RGB", (540, 180 * len(views))) if design and save else None
    records = []
    for i, view in enumerate(views):
        path = Path(f"target{i}.png")
        require(digest(path) == view["asset"], "Reference file changed")
        _, im = artwork.reference(path)
        mask = Image.fromarray(fidelity.foreground(im).astype(np.uint8) * 255)
        eye = view["eye"]
        angle = view.get("roll", 0)
        require(
            len(eye) == 3
            and np.isfinite(eye).all()
            and np.linalg.norm(eye) > 0
            and abs(angle) <= 360,
            "Invalid view",
        )
        if design:
            import artfit

            camera = artfit.calibrate(view, im.size)
            model, sil, labels = artwork.pose(
                mesh, colors, eye, 200, owners=True, camera=camera
            )
            if angle:
                labels = labels.rotate(angle, expand=True)
        else:
            model, sil = artwork.pose(mesh, colors, eye, 336)
        if angle:
            sil = sil.rotate(angle, expand=True)
            model = model.rotate(
                angle,
                expand=True,
                resample=Image.Resampling.BICUBIC,
                fillcolor="#f3f6f5",
            )
        a, b = normalize(mask), normalize(sil)
        iou = float((a & b).sum() / (a | b).sum())
        threshold = view["minimum"]
        require(0.25 <= threshold <= 1, "Set the required overlap before fitting")
        diff = np.full((180, 180, 3), 255, np.uint8)
        diff[a] = [211, 94, 38]
        diff[b] = [71, 100, 174]
        diff[a & b] = [26, 112, 104]
        y = 56 + 238 * i
        anchors = view.get("landmarks", [])
        require(len(anchors) <= 8, "At most eight landmarks per view")
        measured = []
        for anchor in anchors:
            axis = anchor["axis"]
            at = anchor["at"]
            limit = anchor["tolerance"]
            require(
                axis in ("horizontal", "vertical")
                and 0 < at < 1
                and 0 <= limit <= 0.25
                and 1 <= len(anchor["name"]) <= 28,
                "Use a named scan line with fractional tolerance",
            )
            index = round(179 * at)

            def edges(m):
                line = m[index, :] if axis == "horizontal" else m[:, index]
                return np.flatnonzero(np.diff(np.r_[False, line, False])) / 180

            target, actual = edges(a), edges(b)
            require(
                0 < len(target) <= 24 and len(actual) <= 24,
                "Choose a populated, simpler reference line",
            )
            error = (
                float(max(abs(target - actual))) if len(target) == len(actual) else 1
            )
            ok = error <= limit
            measured.append(
                dict(
                    name=anchor["name"],
                    axis=axis,
                    at=at,
                    tolerance=limit,
                    expected=target.round(4).tolist(),
                    actual=actual.round(4).tolist(),
                    error=round(error, 5),
                    passed=ok,
                )
            )
            scan = diff[index, :] if axis == "horizontal" else diff[:, index]
            scan[::3] = [16, 49, 60] if ok else [201, 45, 13]
        for j, img in enumerate([im, model, Image.fromarray(diff)]):
            tile = ImageOps.contain(img.convert("RGBA"), (213, 208))
            page.paste(
                tile,
                (14 + j * 229 + (213 - tile.width) // 2, y + (208 - tile.height) // 2),
                tile,
            )
        label(709, y + 4, f"View {i+1}     {iou:.1%} / {threshold:.0%}", size=18)
        regions = view.get("regions", [])
        require(len(regions) <= 4, "At most four regions per view")
        tests = []
        for k, r in enumerate(regions):
            left, top, right, bottom = r["box"]
            require(
                0 <= left < right <= 1
                and 0 <= top < bottom <= 1
                and 1 <= len(r["name"]) <= 19,
                "Use normalized feature rectangles",
            )
            x0, y0, x1, y1 = np.rint(np.array(r["box"]) * 180).astype(int)
            require(
                min(x1 - x0, y1 - y0) >= 5 and 0 <= r["limit"] < 1,
                "Check region area and error limit",
            )
            error = float((a ^ b)[y0:y1, x0:x1].mean())
            ok = error <= r["limit"]
            tests.append(dict(name=r["name"], error=round(error, 5), passed=ok))
            label(
                709,
                y + 43 + k * 35,
                f"{k+1}  {r['name']}  {error:.0%}",
                "#185d50" if ok else "#ac390d",
                15,
            )
            draw.rectangle(
                (488 + x0, y + 14 + y0, 488 + x1, y + 14 + y1),
                outline="#122d43",
                width=1,
            )
            label(488 + x0, y + 14 + y0, str(k + 1), size=12)
        label(
            709,
            y + 187,
            (
                f"Landmarks {sum(m['passed'] for m in measured)}/{len(measured)}"
                if measured
                else "Regions show mismatch"
            ),
            size=14,
        )
        records.append(
            dict(
                overlap=round(iou, 5),
                minimum=threshold,
                passed=iou >= threshold and all(t["passed"] for t in tests + measured),
                landmarks=measured,
                regions=tests,
                openings=round(float(np.mean(binary_fill_holes(a) ^ a)), 5),
                extent=list(map(int, mask.getbbox())),
            )
        )
        if design:
            v = records[-1]
            v.update(
                artfit.measure(
                    view,
                    camera,
                    im,
                    mask,
                    model,
                    sil,
                    labels,
                    [mounted.get(k, k) if mounted else k for k in mesh],
                    a,
                    b,
                    atlas,
                    i,
                )
            )
            v["passed"] = v["passed"] and all(c["passed"] for c in v["components"])
    if atlas is not None:
        atlas.save("Overlay.png")
    if save:
        page.save("Visual.png")
    return records


def rank(records):
    return round(
        float(
            np.mean(
                [
                    v["overlap"]
                    - 0.25
                    * max([r["error"] for r in v["regions"] + v["landmarks"]] + [0])
                    for v in records
                ]
            )
        ),
        6,
    )


def explore(plan, make):
    spec = plan["direction"]
    if "design" in spec:
        import artfit

        return artfit.search(plan, make)
    alternatives = spec.pop("alternatives", [])
    require(len(alternatives) <= 5, "Use at most five revisions")
    # Explicit replacement controls keep each candidate editable. Tuning adds
    # a bounded station displacement to the current best construction.
    tune = spec.pop("tune", None)
    require(type(spec.get("loadRequired", False)) == bool, "Use a Boolean load flag")
    if tune:
        if "step" in tune:
            n = tune.get("rounds", 5 - len(alternatives))
            require(
                type(n) == int
                and 1 <= n <= 5 - len(alternatives)
                and 0 < tune["step"] <= 100,
                "Invalid search budget",
            )
            tune["steps"] = [(-1) ** j * tune["step"] / 2 ** (j // 2) for j in range(n)]
        require(
            1 <= len(tune["steps"]) <= 5 - len(alternatives), "Maximum five revisions"
        )
    chosen = spec.pop("select", None)
    rounds = [None] + alternatives + ([None] * len(tune["steps"]) if tune else [])
    cards = []
    best = None
    sheet = Image.new("RGB", (960, 326 * ((len(rounds) + 2) // 3)), "#edf4f3")
    draw = ImageDraw.Draw(sheet)
    valid = {}
    tried = set()
    for i, alt in enumerate(rounds):
        x, y = i % 3 * 320, i // 3 * 326
        candidate = copy.deepcopy(plan["forms"])
        title = "Initial form"
        live.emit(f"Comparing construction {i+1} of {len(rounds)}")
        try:
            if alt:
                title = alt["name"]
                patches = alt["replace"]
                require(
                    set(patches) <= set(f["name"] for f in candidate) and patches,
                    "Unknown exterior control",
                )
                for f in candidate:
                    if f["name"] in patches:
                        f["shape"] = patches[f["name"]]
            elif i:
                require(tune and best is not None, "No valid starting surface")
                candidate = copy.deepcopy(best[1])
                delta = tune["steps"][i - 1 - len(alternatives)]
                require(
                    abs(delta) <= 100
                    and ("parameter" in tune or 0 <= tune["column"] < 6),
                    "Invalid tuning range",
                )
                tool = next(f for f in candidate if f["name"] == tune["name"])
                if "parameter" in tune:
                    require(
                        tool["shape"]["type"] == "equation", "Tune a named equation"
                    )
                    tool["shape"]["parameters"][tune["parameter"]]["value"] += delta
                else:
                    tool["shape"]["sections"][tune["row"]][tune["column"]] += delta
                title = f"Refinement {i}"
            require(
                isinstance(title, str) and 1 <= len(title) <= 35, "Use a short name"
            )
            t = make(dict(plan, forms=candidate), plan["reference"])
            views = compare(spec, t.mesh, t.colors)
            quality = rank(views)
            sig = hashlib.sha256(
                b"".join(a.tobytes() for a in t.target.values())
            ).digest()
            require(sig not in tried, "No new silhouette")
            tried.add(sig)
            preview = t.view(t.mesh, t.colors)
            sheet.paste(ImageOps.contain(preview, (294, 260)), (x + 30, y + 5))
            status = f"Outline rank {quality:.3f}"
            cards.append(
                dict(
                    name=title,
                    rank=quality,
                    views=views,
                    dimensions={
                        f["name"]: {
                            k: d["value"] for k, d in f["shape"]["parameters"].items()
                        }
                        for f in candidate
                        if f["shape"].get("type") == "equation"
                    },
                )
            )
            valid[i] = (quality, candidate, i)
            if best is None or (all(v["passed"] for v in views), quality) > (
                all(v["passed"] for v in cards[best[2]]["views"]),
                best[0],
            ):
                best = (quality, candidate, i)
        except Exception as exc:
            status = "Rejected"
            cards.append(dict(name=str(title)[:35], error=str(exc)[:155]))
        draw.text(
            (x + 15, y + 268),
            f"{i+1}   {str(title)[:30]}",
            font=ImageFont.load_default(size=17),
            fill="#153b40",
        )
        draw.text(
            (x + 15, y + 293),
            status,
            font=ImageFont.load_default(size=15),
            fill="#406561",
        )
    require(best is not None, "No valid exterior. " + str(cards[0])[:220])
    if chosen is not None:
        require(
            type(chosen) == int
            and 1 <= chosen <= len(cards)
            and "rank" in cards[chosen - 1],
            "Choose a valid candidate",
        )
        best = valid[chosen - 1]
    plan["forms"] = best[1]
    x, y = best[2] % 3 * 320, best[2] // 3 * 326
    draw.rounded_rectangle(
        (x + 2, y + 2, x + 317, y + 323), radius=12, outline="#147666", width=4
    )
    sheet.save("Choices.png")
    plan["selection"] = dict(
        index=best[2] + 1,
        manual=chosen is not None,
        choices=digest("Choices.png"),
        cards=cards,
    )
    require(len(json.dumps(plan)) <= 65000, "Reduce study complexity")


def assess(plan, mesh, colors):
    spec = plan["direction"]
    import intent
    b=spec.get("design",{}).get("brief",{})
    extra={}
    if b and b["mode"]!="Replicate":
        extra["evaluation"]=intent.report(plan,mesh)
    if b.get("mode")=="Invent":
        import shutil
        shutil.copyfile("Fit.png","Visual.png")
        return dict(**extra,views=[],visual=digest("Visual.png"),cues=spec["cues"],selection=plan["selection"],loadRequired=spec.get("loadRequired",False),state="Review" if extra["evaluation"]["targetsMet"] else "Rebuild")
    views = compare(spec, mesh, colors, True)
    if "design" in spec:
        import artfit

        extra.update(overlay=digest("Overlay.png"), quality=artfit.quality(views))
    return dict(
        **extra,
        views=views,
        loadRequired=spec.get("loadRequired", False),
        visual=digest("Visual.png"),
        cues=spec["cues"],
        selection=plan["selection"],
        state="Review" if (extra["evaluation"]["targetsMet"] if "evaluation" in extra else all(v["passed"] for v in views)) else "Rebuild",
    )
