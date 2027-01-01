"""Real, packaged MCP calls. Windows uses a clean per-test engine installation."""
import hashlib
import os
from pathlib import Path
import tempfile
from workflow import Server, OUT

GUIDE = dict(title="Flanged shaft guide", engine="parcad",
    program="""base = box(width,32,5)
boss = cylinder(9,12).at(0,0,6)
tool = cylinder(2.2,12)
body = union(base,boss).cut(cylinder(d/2,36))
part = body.cut(tool.at(-20,-9,0), tool.at(-20,9,0), tool.at(20,-9,0), tool.at(20,9,0))""",
    parameters={"width":60,"d":8},
    checks=[dict(metric="bore",axis="z",center=[0,0],target=8.4,adjust="d",min=7,max=9,wall=2),
            dict(metric="height",target=14.5),
            *[dict(metric="bore",axis="z",center=[x,y],target=4.4,span=[-2.5,2.5],wall=2)
              for x in (-20,20) for y in (-9,9)]])
BRACKET = dict(title="Right angle mount", engine="cadquery",
    program="""foot = cq.Workplane("XY").box(w,30,t).edges("|Z").fillet(2)
footDrilled = foot.faces(">Z").workplane().pushPoints([(10,-8),(10,8)]).cboreHole(4.5,8,2)
back = cq.Workplane("XY").box(t,30,30).translate((-w/2+t/2,0,15))
pin = cq.Workplane("YZ").circle(r).extrude(w,both=True).translate((0,0,18))
part = footDrilled.union(back).cut(pin)""",
    parameters={"w":48,"t":5,"r":3},
    checks=[dict(metric="bore",axis="x",center=[0,18],target=6.6,span=[-24,-19],wall=2,
                 adjust="r",min=2,max=5,gain=2),
            dict(metric="width",target=48),dict(metric="depth",target=30),
            dict(metric="bore",axis="z",center=[10,8],target=4.5,span=[-2.5,.5],wall=1),
            dict(metric="stock",corner=[-2,-2,-1],size=[4,4,2],target=0),
            dict(metric="empty",corner=[-5,-2,7],size=[5,4,2],target=0)])


def start(s):
    for _ in range(40):
        setup=s.call("cad_setup")["structuredContent"]
        print("CAD setup",setup,flush=True)
        if setup["ready"]:
            break
    assert setup["ready"]
    initial=s.call("cad_part",action="correct",**GUIDE)
    g=initial["structuredContent"]
    assert g["saved"] and g["cad"]["parameters"]["d"]==8.4 and g["revision"]==1,g
    h=g["cad"]["history"]
    assert len(h)==2 and h[0]["results"][0]["actual"]==8 and all(c["passed"] for c in h[1]["results"])
    print("ParCAD guide, 5 through bores, two STEP reads per trial, correction OK",flush=True)
    return initial


def exercise(page,ui,initial,server,saved):
    ui.locator("#cadSummary").get_by_text("ParCAD",exact=False).wait_for()
    assert ui.locator("#mm-width").evaluate("e => e.readOnly")
    ui.locator("#cad-d").fill("7")
    ui.locator("#cadBuild").click()
    ui.locator("#note").get_by_text("Check failed",exact=False).wait_for(timeout=60000)
    assert ui.locator("#rev").inner_text()=="R1"
    ui.locator("#cad-d").fill("8.4")
    ui.locator("#cad-width").fill("64")
    ui.locator("#cadBuild").click()
    ui.get_by_text("R2",exact=True).first.wait_for(timeout=60000)
    assert float(ui.locator("#mm-width").input_value())==64
    ui.locator("#exportTab").click()
    ui.locator("#exportStep").click()
    ui.get_by_text("STEP download accepted",exact=False).wait_for()
    g=initial["structuredContent"]
    model=server.call("design_model",action="open",project=g["project"])["structuredContent"]
    assert hashlib.sha256(saved.read_bytes()).hexdigest()==model["asset"]!=g["asset"]
    print("CAD viewer, rejected draft, measured rebuild and exact STEP bytes OK")


def test():
    s=Server()
    try:
        g=start(s)["structuredContent"]
        a=dict(project=g["project"],base=1)
        def run(action,**q):
            return s.call("cad_part",action=action,**q)["structuredContent"]
        p=run("preview",**BRACKET)
        assert not p["saved"] and not p["passed"] and p["history"][0]["results"][0]["actual"]==6,p
        b=run("correct",**BRACKET)
        assert b["saved"] and b["cad"]["parameters"]["r"]==3.3,b
        print("CadQuery bracket, fillets, counterbores, horizontal pin, stock and clearance OK",flush=True)
        assert not run("build",**a,parameters={"d":7})["saved"]
        capped=run("correct",**a,checks=[dict(GUIDE["checks"][0],target=10)])
        assert not capped["saved"] and capped["parameters"]["d"]==9
        s.call("design_model",action="edit",dimensions={"width":62},bad=True,**a)
        new=run("build",**a,parameters={"width":64})
        assert new["revision"]==2 and new["asset"]!=g["asset"] and new["dimensions"]["width"]==64
        s.call("cad_part",action="build",bad=True,**a)
        s.call("design_model",action="restore",project=g["project"],revision=1,base=2)
        print("Bounded failure, protected geometry, stale base and restore OK",flush=True)
        s.close()
        if os.name=="nt":
            folder=Path(os.environ["LOCALAPPDATA"])
            assert folder.name.startswith("Xel CAD ") and folder.parent==Path(tempfile.gettempdir())
            probe,=folder.glob("**/Engines/*/py/Lib/site-packages/cadquery/__init__.py")
            content=probe.read_bytes()
            probe.unlink()
            specialists = [next(folder.glob("**/Recognition/*/quiddity/__init__.py")), next(folder.glob("**/Surfaces/*/*/surfacecraft-cli.exe"))]
            for f in specialists: f.unlink()
        s=Server()
        for _ in range(45):
            check=s.call("cad_setup")["structuredContent"]
            if check["ready"]:break
        assert check["ready"] and list(check["checks"].values())==["Ready"]*6
        if os.name=="nt":
            assert probe.read_bytes()==content and all(f.is_file() for f in specialists)
            print("PASS automatic dependency repair after missing CAD module",flush=True)
        r=run("inspect",project=g["project"],base=3)
        assert r["passed"] and not r["saved"] and r["report"]["volume"]==g["cad"]["report"]["volume"]
        x=dict(engine="cadquery",checks=[dict(metric="bore",axis="z",center=[0,0],target=6)])
        for body,reason in [('hole(6,3)','Obstructed'),('hole(6)','Incomplete')]:
            offset=0 if body=="hole(6,3)" else 8
            x["checks"][0]["center"]=[offset,0]
            v=run("build",program=f'part = cq.Workplane("XY").box(20,20,8).faces(">Z").workplane().center({offset},0).{body}',**x)
            assert not v["saved"] and reason in v["history"][0]["results"][0]["reason"],v
        for program in ['part = open("secret")','import os','part = cq.Workplane().__class__()',
                        'part = cq.Workplane().pushPoints([(0,0),(10,0)]).box(2,2,2)']:
            s.call("cad_part",action="build",program=program,bad=True,**x)
        s.call("cad_part",action="build",bad=True,**dict(GUIDE,program='part = importPart("test.step")'))
        assert len(s.call("design_model",action="list")["structuredContent"]["designs"])==2
        print("Restart, reinspection, blind hole, breakout, invalid solids and unsupported code OK")
    finally:
        s.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="Xel CAD ") as directory:
        os.environ["LOCALAPPDATA"]=directory
        test()
