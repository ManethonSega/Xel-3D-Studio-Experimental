"""Checked user parameters, comparison only, failure thresholds and guarded revisions."""

import json, tempfile, os
from structural_check import Server, study, setup, asset, OUT, reopen


def run(s):
    setup(s)
    p = s.call(
        "cad_part",
        action="build",
        engine="cadquery",
        title="Gusset bracket",
        parameters={"rib": 3},
        program="""foot = cq.Workplane("XY").box(60,20,6)
back = cq.Workplane("XY").box(6,20,24).translate((-27,0,9))
gusset = cq.Workplane("XY").box(43,rib,12).translate((-4,0,8))
part = foot.union(back).union(gusset)""",
        checks=[
            dict(metric="width", target=60),
            dict(metric="height", target=24),
            dict(metric="depth", target=20),
        ],
    )["structuredContent"]
    a = study(s, "solid", p, newtons=20, fixed="-X", loaded="+X", direction="-Z", allowable=4)[0]
    assert a["fine"]["peak"] > 4

    def try_it(action="apply", bad=False, **kw):
        q = dict(
            project=p["project"], base=1, study=a["id"], parameter="rib", values=[7, 11], maxAddedPercent=60
        )
        q.update(kw)
        v = s.call("improve", action=action, bad=bad, **q)
        if bad:
            return
        while v["structuredContent"].get("ready") == False:
            v = s.call("improve", action="status", job=v["structuredContent"]["job"])
        return v["structuredContent"]

    try_it(parameter="hole", bad=True)
    try_it(maxAddedPercent=-1, bad=True)
    try_it(study="f" * 64, bad=True)
    blocked = try_it(values=[11], maxAddedPercent=1)
    assert not blocked["saved"] and "volume limit" in blocked["improvement"]["candidates"][0]["reason"]
    dry = try_it("search", priority="material")
    assert not dry["saved"] and dry["improvement"]["winner"]["value"] == 7
    assert s.call("design_model", action="open", project=p["project"])["structuredContent"]["revision"] == 1
    best = try_it(priority="stress")
    assert best["revision"] == 2 and best["improvement"]["winner"]["value"] == 11
    assert best["structural"]["fine"]["peak"] < 4 and best["dimensions"] == p["dimensions"]
    try_it(bad=True)
    for k, data in [("original", p), ("reinforced", best)]:
        (OUT / ("bracket-" + k + ".step")).write_bytes(asset(s, data["asset"]))
    (OUT / "bracket.json").write_text(
        json.dumps(
            dict(
                baseline=a,
                after=best["structural"],
                comparison=best["improvement"],
                dry=dry,
                blocked=blocked,
            ),
            indent=2,
        )
    )
    print(
        "PASS bracket, enforced stress limit, infeasible volume cap, comparison, priorities and stale study",
        flush=True,
    )
    marked = s.call("design_model", action="edit", project=p["project"], base=2, protected=["face-1-0"])[
        "structuredContent"
    ]
    try_it(base=3, bad=True)
    assert marked["revision"] == 3
    return best["structural"]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        os.environ["LOCALAPPDATA"] = d
        s = Server()
        try:
            a = run(s)
        finally:
            s.close()
        s = Server()
        try:
            reopen(s, a)
        finally:
            s.close()
