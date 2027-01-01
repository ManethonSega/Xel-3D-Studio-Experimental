"""Generate one-input planar distance graphs and fit their joint coordinates to a path."""

import math
from itertools import combinations, permutations, product
import numpy as np
from scipy.optimize import least_squares
from scipy.interpolate import PchipInterpolator


def require(test, reason):
    if not test:
        raise ValueError(reason)


def graphs(max_bars):
    """Grow each new node from a pair of earlier nodes. Remove unconnected,
    redundant and isomorphic graphs, preserving the roles of the ports."""
    seen = set()
    for depth in range((max_bars - 1) // 2 + 1):
        for g in range(1, min(3, depth + 1) + 1):
            n = g + 1 + depth
            options = [
                [pair for pair in combinations(range(k), 2) if pair[1] >= g]
                for k in range(g + 1, n)
            ]
            for parents in product(*options):
                used = {n - 1}
                for k in reversed(range(g + 1, n)):
                    if k in used:
                        used.update(parents[k - g - 1])
                if not set(range(1, n)) <= used:
                    continue
                edges = [(0, g)] + [(j, k) for k, p in enumerate(parents, g + 1) for j in p]
                # Labelling of intermediate pivots has no physical significance.
                keys = []
                for anchors in permutations(range(1, g)):
                    for inner in permutations(range(g + 1, n - 1)):
                        mapping = [0, *anchors, g, *inner, n - 1]
                        keys.append(
                            tuple(sorted(tuple(sorted((mapping[a], mapping[b]))) for a, b in edges))
                        )
                key = g, min(keys)
                if key in seen:
                    continue
                seen.add(key)
                yield g, parents, edges


def number(x):
    return type(x) in (float, int) and math.isfinite(x)


def validate(goal):
    require(
        isinstance(goal, dict)
        and set(goal) <= {"path", "envelope", "input", "maxBars", "error", "gap", "seed"},
        "Supply a path goal without topology or motion frames",
    )
    path = goal.get("path")
    require(
        isinstance(path, list)
        and 3 <= len(path) <= 25
        and all(isinstance(s, list) and len(s) == 3 and all(number(x) for x in s) for s in path),
        "Use 3 to 25 angle, X, Y targets",
    )
    for k, n in (("envelope", 3), ("input", 2)):
        v = goal.get(k)
        require(isinstance(v, list) and len(v) == n and all(number(x) for x in v), "Invalid " + k)
    w, d, h = goal["envelope"]
    require(50 <= w <= 400 and 50 <= d <= 400 and 12 <= h <= 500, "Invalid working envelope")
    a, x, y = np.array(path).T
    require(
        0 in a
        and -120 <= a[0] <= 0 <= a[-1] <= 120
        and 5 <= a[-1] - a[0] <= 180
        and np.min(np.diff(a)) >= 0.5
        and np.all(a * 2 == np.round(2 * a)),
        "Use increasing half-degree inputs through zero, span 5 to 180 degrees",
    )
    require(
        all(
            8 <= X <= w - 8 and 8 <= Y <= d - 8 for X, Y in [goal["input"]] + [s[1:] for s in path]
        ),
        "Keep targets and input at least 8 mm inside the envelope",
    )
    require(max(np.ptp(x), np.ptp(y)) >= 3, "Specify a moving output")
    gap = goal.get("gap", 0.3)
    require(
        number(goal.get("error"))
        and 0.01 <= goal["error"] <= 5
        and number(gap)
        and 0.2 <= gap <= 0.55,
        "Invalid path tolerance or joint gap",
    )
    require(
        type(goal.get("maxBars", 7)) == int
        and 1 <= goal.get("maxBars", 7) <= 7
        and type(goal.get("seed", 0)) == int
        and 0 <= goal.get("seed", 0) < 2**31,
        "Invalid search limits",
    )


def trace(home, g, parents, angles):
    # Intersect distances on the home branch. A negative margin is infeasible.
    p = [np.full(len(angles), z, complex) for z in home[:g]]
    p.append(home[0] + (home[g] - home[0]) * np.exp(1j * np.radians(angles)))
    safety = []
    for k, (i, j) in enumerate(parents, g + 1):
        left = abs(home[k] - home[i])
        right = abs(home[k] - home[j])
        vec = p[j] - p[i]
        width = np.maximum(abs(vec), 1e-8)
        sign = 1 if ((home[j] - home[i]).conjugate() * (home[k] - home[i])).imag >= 0 else -1
        proj = (left**2 - right**2 + width**2) / (2 * width)
        height = np.sqrt(np.maximum(0, left**2 - proj**2))
        p.append(p[i] + (proj + 1j * height * sign) * (vec / width))
        safety.extend(
            [
                left + right - width,
                width - abs(left - right),
                height * width / max(left * right, 1e-8) * 6,
            ]
        )
    return np.array(p), np.array(safety or [np.full(len(angles), 10.0)])


def clearance(p, edges, indices):
    # Keep every post clear of nonincident bars, even when their Z levels differ.
    a, b, c = indices
    seg = p[b] - p[a]
    rel = p[c] - p[a]
    frac = np.clip((seg.conjugate() * rel).real / np.maximum(abs(seg) ** 2, 1e-10), 0, 1)
    rods = abs(rel - seg * frac)
    return np.vstack((rods, abs(p[edges[:, 0]] - p[edges[:, 1]])))


def indices(n, edges):
    return (
        np.array([(a, b, c) for a, b in edges for c in range(n) if c not in (a, b)], dtype=int)
        .reshape(-1, 3)
        .T
    )


def search(goal, emit=lambda *a, **k: None):
    validate(goal)
    w, d, h = goal["envelope"]
    origin = complex(*goal["input"])
    path = np.array(goal["path"], float)
    curve = PchipInterpolator(path[:, 0], path[:, 1:], axis=0)

    def target(a):
        xy = curve(a)
        return xy[:, 0] + 1j * xy[:, 1]

    at0 = target([0])[0]
    samples = np.unique(np.r_[path[:, 0], np.linspace(path[0, 0], path[-1, 0], 13)])
    dense = np.arange(path[0, 0], path[-1, 0] + 0.125, 0.25)
    y = target(samples)
    rng = np.random.default_rng(goal.get("seed", 0))
    alternatives = []
    winners = []
    for idx, (g, parents, bars) in enumerate(graphs(goal.get("maxBars", 7))):
        record = dict(id=idx + 1, anchors=g, bars=bars, parents=parents)
        alternatives.append(record)
        if len(bars) * 4.5 + 8 > h:
            record["reason"] = "Height limit"
            continue
        emit("Searching connections · graph " + str(idx + 1))
        n = g + len(parents) + 1
        edges = np.array(bars)
        triples = indices(n, edges)
        lower = np.tile([8, 8], n - 2)
        upper = np.tile([w - 8, d - 8], n - 2)

        def home(x):
            return np.r_[origin, x[::2] + 1j * x[1::2], at0]

        def metrics(x, a):
            p, margin = trace(home(x), g, parents, a)
            clear = clearance(p, edges, triples)
            border = np.stack([p.real, w - p.real, p.imag, d - p.imag])
            return p, float(margin.min()), float(clear.min()), float(border.min())

        def loss(x):
            p, m, c, b = metrics(x, samples)
            delta = p[-1] - y
            return np.r_[
                delta.real,
                delta.imag,
                12 * min(0, m - 1.6),
                16 * min(0, c - 12),
                12 * min(0, b - 8),
            ]

        def score(x):
            residual = loss(x)
            return residual @ residual

        seeds = [rng.uniform(lower, upper) for _ in range(52)] if n > 2 else [np.empty(0)]
        seeds = sorted(seeds, key=score)[:6]
        best = None
        for x0 in seeds:
            initial = loss(x0)
            x = (
                least_squares(loss, x0, bounds=(lower, upper), max_nfev=60, ftol=1e-7, xtol=1e-7).x
                if n > 2
                else x0
            )
            x = np.round(x, 3)
            p, margin, clear, border = metrics(x, dense)
            if margin < 0.95 or clear < 11.55 or border < 7.8:
                continue
            error = abs(p[-1] - target(dense))
            peak = float(error.max())
            if best is None or peak < best["peak"]:
                best = dict(
                    peak=peak,
                    rms=float(np.sqrt(np.mean(error**2))),
                    initial=x0.tolist(),
                    parameters=x.tolist(),
                    initialPeak=float(
                        abs(initial[: len(y)] + 1j * initial[len(y) : 2 * len(y)]).max()
                    ),
                    margin=margin,
                    clearance=clear,
                )
        if best is None:
            record["reason"] = "Clearance, envelope or singularity"
            continue
        record.update(best)
        if record["peak"] > goal["error"]:
            record["reason"] = "Path error"
            continue
        record["score"] = record["peak"] / goal["error"] + 0.055 * len(bars)
        winners.append(record)
    require(
        winners,
        "No feasible graph in bounded search. Best sampled error "
        + str(
            min((round(r["peak"], 4) for r in alternatives if "peak" in r), default="unavailable")
        )
        + " mm",
    )
    winners.sort(key=lambda r: r["score"])
    return winners, alternatives, dense, target(dense)


def xy(z):
    return [float(z.real), float(z.imag)]


def points(goal, candidate):
    return np.array(
        [
            complex(*goal["input"]),
            *map(lambda a: complex(*a), np.array(candidate["parameters"]).reshape(-1, 2)),
            next(complex(x, y) for t, x, y in goal["path"] if t == 0),
        ]
    )


def fabricate(goal, candidate, base=None):
    """Compile arbitrary edge incidence into a bottom-up stack of flat bars.
    The first member at a joint owns its post, later bars receive running bores."""
    import cadquery as cq
    from mechanics import features, overlap, box_hit, limits

    home = points(goal, candidate)
    bars = candidate["bars"]
    g = candidate["anchors"]
    gap = goal.get("gap", 0.3)
    w, d, h = goal["envelope"]
    names = ["Base"] + [f"Bar{i + 1:02}" for i in range(len(bars))]
    layers = [list(range(g)), *bars]
    incident = [[j for j, layer in enumerate(layers) if k in layer] for k in range(len(home))]

    def disk(p, r, z, dz):
        return cq.Workplane("XY").center(*xy(p)).circle(r).extrude(dz).translate((0, 0, z))

    def ring(p, ri, ro, z, dz):
        return (
            cq.Workplane("XY").center(*xy(p)).circle(ro).circle(ri).extrude(dz).translate((0, 0, z))
        )

    def top(j):
        return j * 4.5 + 4

    if base is None:
        base = (
            cq.Workplane("XY")
            .box(w, d, 4, centered=(False, False, False))
            .edges("|Z")
            .fillet(7)
            .edges(">Z")
            .chamfer(0.65)
        )
        for x, y in product([7, w - 7], [7, d - 7]):
            if min(abs(complex(x, y) - home[:g])) > 9:
                base = base.cut(disk(complex(x, y), 2.2, -1, 6))
    parts = {}
    colors = {}
    attachments = {}
    sequence = [
        "Place Base flat with the posts facing up. Dry-fit every joint before bonding the collars."
    ]
    palette = ["#ee762f", "#197772", "#5289ba", "#7563a5", "#269f97", "#40709c", "#c79542"]
    joints = []
    for j, layer in enumerate(layers):
        name = names[j]
        z = top(j)
        if not j:
            body = base
            colors[name] = "#344657"
        else:
            a, b = home[list(layer)]
            center = (a + b) / 2
            body = (
                cq.Workplane("XY")
                .center(*xy(center))
                .slot2D(float(abs(b - a)) + 11, 11, float(np.angle(b - a, deg=True)))
                .extrude(4)
                .edges(">Z")
                .chamfer(0.4)
                .translate((0, 0, z - 4))
            )
            attachments[name] = j - 1
            colors[name] = palette[(j - 1) % len(palette)]
            sequence.append(
                f"Lower {name} ({abs(b - a):.2f} mm between centers) at joints {layer[0] + 1} and {layer[1] + 1}. Keep any post or raised boss facing up."
            )
        for k in layer:
            stack = incident[k]
            rank = stack.index(j)
            p = home[k]
            if rank + 1 < len(stack):
                height = top(stack[rank + 1]) - 4 - z - 0.5
                if height > 0.01:
                    body = body.union(disk(p, 4.7, z - 0.2, height + 0.2))
            if rank == 0:
                body = body.union(disk(p, 2.5, z - 0.15, top(stack[-1]) - z + 3.45))
            else:
                body = body.cut(disk(p, 2.5 + gap, z - 5, h + 2))
                joints.append(
                    dict(
                        kind="revolute",
                        parts=[names[stack[0]], name],
                        pivot=xy(p) + [z - 2],
                        gap=gap,
                    )
                )
        solids = body.solids().vals()
        require(len(solids) == 1 and solids[0].isValid(), "Disconnected link or support")
        parts[name] = solids[0]
    for k, stack in enumerate(incident):
        name = f"Collar{k + 1:02}"
        parts[name] = (
            ring(home[k], 2.65, 4.65, top(stack[-1]) + 0.5, 2.8).edges(">Z").chamfer(0.28).val()
        )
        colors[name] = "#ffab31" if k == len(home) - 1 else "#f2e7cb"
        if stack[0]:
            attachments[name] = stack[0] - 1
    sequence += [
        "Seat each numbered collar on its matching post, flush with the tip. Use a removable 0.5 mm shim above the top bar. Bond only the collar to the post with a compatible adhesive. Keep adhesive out of the bearing and remove the shim after curing.",
        f"Move the orange input bar around joint 1 by hand. Trace the center of the amber output collar at joint {len(home)}. There are no mechanical travel stops. Stay within the tested interval of {goal['path'][0][0]} to {goal['path'][-1][0]} degrees relative to the saved pose.",
    ]
    boxes = {k: limits(s) for k, s in parts.items()}
    pairs = []
    for a, b in combinations(parts, 2):
        volume = overlap(parts[a], parts[b]) if box_hit(boxes[a], boxes[b]) else 0
        require(volume < 1e-5, "Home interference between " + a + " and " + b)
        pairs.append(dict(pair=[a, b], overlap=float(volume)))
    require(max(bb[1, 2] for bb in boxes.values()) <= h + 1e-5, "Build exceeds specified height")
    mates = [v for v in features(parts) if v["kind"] == "coaxial"]
    for joint in joints:
        require(
            any(
                set(m["parts"]) == set(joint["parts"])
                and abs(m["gap"] - gap) < 1e-4
                and m["engagement"] >= 3.99
                and np.linalg.norm(np.subtract(m["pivot"][:2], joint["pivot"][:2])) < 0.001
                for m in mates
            ),
            "Measured journal mismatch",
        )
    return (
        parts,
        dict(
            joints=joints,
            colors=colors,
            pairs=pairs,
            sequence=sequence,
            mates=mates,
            driver={},
            motions={},
            corrections=[],
        ),
        attachments,
    )


def verify(goal, candidate, parts, attachments, angles, target):
    from motion import Sweep, shift, turn
    from manufacture import mesh_of
    import live

    home = points(goal, candidate)
    g = candidate["anchors"]
    edges = candidate["bars"]
    p, margin = trace(home, g, candidate["parents"], angles)
    require(
        np.isfinite(p).all()
        and margin.min() > 0.94
        and np.max(abs(p[:, angles == 0].ravel() - home)) < 1e-6,
        "Unstable assembly branch",
    )
    errors = abs(p[-1] - target)
    require(errors.max() <= goal["error"], "Output misses requested tolerance")
    a, b = np.array(edges).T
    residual = float(np.max(abs(abs(p[b] - p[a]) - abs(home[b] - home[a])[:, None])))
    require(residual < 1e-6, "Inconsistent bar lengths")
    # Rank of all independent squared-distance constraints, with ground removed.
    jac = np.zeros((len(angles), len(edges), len(home)), complex)
    jac[:, np.arange(len(edges)), a] = (p[a] - p[b]).T
    jac[:, np.arange(len(edges)), b] = (p[b] - p[a]).T
    J = np.concatenate([jac[:, :, g:].real, jac[:, :, g:].imag], axis=2)
    require(
        J.shape[2] - J.shape[1] == 1 and np.all(np.linalg.matrix_rank(J) == len(edges)),
        "Redundant constraints or ambiguous mobility",
    )
    sweep = Sweep({k: mesh_of(v) for k, v in parts.items()})
    live.emit("Checking assembly order and measured travel")
    for j, k in enumerate(parts):
        if j:
            require(
                sweep.insert(k, list(parts)[:j], 2, -1, 8 + 4.5 * len(edges)),
                "Insertion blocked for " + k,
            )
    insert = sweep.count
    for col, t in enumerate(angles):
        pose = {}
        for k, i in attachments.items():
            first, last = edges[i]
            origin = home[first]
            rot = float(np.angle((p[last, col] - p[first, col]) / (home[last] - origin), deg=True))
            pose[k] = shift(xy(p[first, col] - origin) + [0]) @ turn(
                np.array(xy(origin) + [0]), rot
            )
        hit = sweep.hits(pose)
        require(not hit, f"Motion collision at {t} degrees between {hit}")
    frames = [[[round(v, 7) for v in xy(z)] for z in col] for col in p.T]
    return dict(
        samples=len(angles),
        pairSamples=sweep.count - insert,
        insertionPairSamples=insert,
        maxLoopError=residual,
        controls=[
            dict(
                type="network",
                label="Input rotation",
                usable=[float(angles[0]), float(angles[-1])],
                step=0.25,
                frames=frames,
            )
        ],
        network=dict(
            home=[xy(z) for z in home],
            bindings=attachments,
            chosen=candidate,
            goal=goal,
            target=[xy(z) for z in target],
            mobility=1,
        ),
    )


def design(goal, live):
    winners, alternatives, angles, target = search(goal, live.emit)
    last = ""
    for item in winners[:5]:
        live.emit("Building candidate " + str(item["id"]))
        try:
            parts, report, attachments = fabricate(goal, item)
            evaluation = verify(goal, item, parts, attachments, angles, target)
            break
        except (ValueError, RuntimeError) as exc:
            last = str(exc)[:155]
            item["reason"] = last
    else:
        raise ValueError("No verified assembly. " + last)
    net = evaluation["network"]
    net["alternatives"] = [
        {k: v for k, v in a.items() if k not in ("parameters", "initial")} for a in alternatives
    ]
    report["evaluation"] = evaluation
    return parts, report
