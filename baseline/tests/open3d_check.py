"""Run 7, exercise the packaged Open3DBuilds Studio and replay in a sandboxed host."""
import base64
import hashlib
import math
import json
from playwright.sync_api import expect
from cad_check import start as guide, BRACKET


def start(server):
    m = guide(server)["structuredContent"]
    server.call("open_studio", bad=True, project=m["project"], mode="missing")
    return server.call("open_studio", project=m["project"], mode="studio")


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(25000)
    project = initial["structuredContent"]["project"]
    def fetch():
        return server.call("design_model", project=project, action="open")["structuredContent"]
    def loc(q):
        return ui.locator("#studioHost "+q)
    def act(key):
        loc('[data-act="'+key+'"]').click()
    def version(n):
        expect(loc("#version")).to_have_text("R"+str(n),timeout=60000)
    def point(node, u, v):
        b = node.bounding_box()
        node.click(position={"x":u*b["width"],"y":v*b["height"]})
    def snap(name):
        page.wait_for_timeout(450)
        ui.locator("#studioHost").screenshot(path=saved.parent/(name+".png"))
    def notify(m):
        page.evaluate("""params=>document.querySelector("iframe").contentWindow.postMessage(
            {jsonrpc:"2.0",method:"ui/notifications/tool-result",params},'*')""",m)
    version(1)
    page.set_viewport_size({"width":1200,"height":920})
    expect(loc("#param-d")).to_have_value("8.4")
    snap("studio7")
    act("help")
    expect(loc("#dialog")).to_contain_text("Editing a part")
    act("close")
    act("tool:edges")
    act("tool:dims")
    expect(loc("#overlay")).to_contain_text("60 mm")
    act("tool:section")
    loc("#cutAxis").select_option("0")
    loc("#slice").fill("34")
    act("flip")
    act("sliceClose")
    act("tool:measure")
    world = loc("#world")
    point(world,.42,.50)
    point(world,.57,.53)
    expect(loc("#panel .big")).to_contain_text("mm")
    assert float(loc("#panel .big").inner_text().split()[0])>0
    act("clear")
    act("tool:pin")
    point(world,.42,.50)
    expect(loc("#memo")).to_be_visible()
    loc("#memo").fill("Round this area <example>")
    loc("#pinRadius").fill("3.5")
    act("addNote")
    version(2)
    stored=fetch()
    note=stored["pins"][0]
    assert note["text"]=="Round this area <example>" and note["radiusMm"]==3.5
    assert len(note["point"])==3 and math.isclose(math.dist(note["normal"],[0]*3),1,abs_tol=.00001)
    assert stored["asset"]==initial["structuredContent"]["asset"]
    expect(loc("#overlay circle")).to_have_count(1)
    snap("note7")
    saved.unlink(missing_ok=True)
    act("changes")
    for _ in range(100):
        if saved.exists(): break
        page.wait_for_timeout(100)
    expect(loc("#panel")).to_contain_text(note["text"])
    assert json.loads(saved.read_bytes())["comments"]==stored["pins"]
    print("PASS 3D measurement, section, dimension overlay and revision-linked point/normal/radius",flush=True)
    act("tool:pointer")
    loc("#param-d").fill("7")
    act("apply")
    expect(loc("#toast")).to_contain_text("Check failed",timeout=60000)
    assert fetch()["revision"]==2
    loc("#back").click()
    expect(loc("#dialog")).to_be_visible()
    act("close")
    act("revert")
    act("tool:sketch")
    pad=loc("#sketchCanvas")
    point(pad,.72,.5)
    point(pad,.75,.5)
    act("addSketch")
    act("apply")
    version(3)
    current=fetch()
    assert len(current["cad"]["sketches"])==1
    assert current["cad"]["report"]["volume"]<stored["cad"]["report"]["volume"]
    assert current["asset"]!=stored["asset"] and not current.get("pins")
    assert server.call("design_model",action="open",project=project,revision=2)["structuredContent"]["pins"]==[note]
    loc("#param-width").fill("64")
    act("apply")
    version(4)
    current=fetch()
    assert current["dimensions"]["width"]==64 and len(current["cad"]["sketches"])==1
    act("tab:try")
    act("drop")
    expect(loc("#maxSpeed")).not_to_have_text("0 m/s",timeout=12000)
    assert 0 < float(loc("#maxSpeed").inner_text().split()[0]) < 3
    act("rest")
    expect(loc("#maxSpeed")).to_have_text("0 m/s")
    act("push")
    expect(loc("#maxTravel")).not_to_have_text("0 mm",timeout=12000)
    assert float(loc("#maxTravel").inner_text().split()[0]) > 0
    act("rest")
    expect(loc("#maxTravel")).to_have_text("0 mm")
    print("PASS rejected edit, protected draft, sketch cut, rebuild, inherited sketches and illustrative motion",flush=True)
    loc("#language").click()
    expect(loc('[data-act="frame:5"]')).to_be_visible(timeout=60000)
    act("frame:0")
    act("speed")
    act("frame:5")
    snap("replay7")
    act("studio")
    version(4)
    loc("#download").click()
    ui.locator("#exportStep").click()
    expect(ui.locator("#note")).to_contain_text("STEP download accepted")
    assert hashlib.sha256(saved.read_bytes()).hexdigest()==current["asset"]
    print("PASS ParCAD recipe replay, timeline navigation and byte-identical checked STEP",flush=True)
    bracket=server.call("cad_part",action="correct",**BRACKET)["structuredContent"]
    b=bracket["project"]
    frames=server.call("design_asset",timeline=b,revision=1)["_meta"]["frames"]
    assert [f["label"] for f in frames]==["foot","footDrilled","back","pin"]
    for f in frames:
        assert len(base64.b64decode(f["mesh"]))%36==0
    server.call("design_asset",timeline=b,revision=29,bad=True)
    # A rectangle adding a connected rib, then a triangular through-cut, in original CAD coordinates.
    sketch=dict(part="P1",kind="rect",plane="XY",points=[[-15,-4],[-8,4]],offset=1,depth=7,op="add")
    triangle=dict(part="P1",kind="polygon",plane="XY",points=[[13,-3],[17,0],[13,3]],offset=-4,depth=9,op="cut")
    patched=server.call("cad_part",action="build",project=b,base=1,sketches=[sketch,triangle])["structuredContent"]
    assert patched["saved"] and len(patched["cad"]["sketches"])==2
    assert abs(patched["cad"]["report"]["volume"]-bracket["cad"]["report"]["volume"]-248)<.001
    server.call("cad_part",action="build",bad=True,project=b,base=2,sketches=[dict(sketch,offset=300)])
    server.call("cad_part",action="build",bad=True,project=b,base=2,sketches=[dict(triangle,points=[[0,0]])])
    print("PASS CadQuery replay and 248 cubic mm net change. Disconnected and incomplete sketches rejected",flush=True)
    camera=server.call("design_model",action="create",kind="camera",title="Camera mount")["structuredContent"]
    notify(server.call("open_studio",project=camera["project"]))
    version(1)
    act("select:P1")
    act("isolate")
    act("all")
    act("tool:explode")
    loc("#explode").fill("60")
    expect(loc("#explodeValue")).to_have_text("60%")
    snap("assembly7")
    page.set_viewport_size({"width":375,"height":750})
    snap("compact7")
    assert loc(".page").evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    loc("#param-width").fill("65")
    act("apply")
    version(2)
    act("tab:make")
    expect(ui.locator("#prepareTools")).to_be_visible()
    panel=server.call("design_model",action="create",kind="panel",split={"mode":"grid","grid":[3,2,1]})
    notify(panel)
    ui.locator("#prepareTab").click()
    ui.locator("#splitLab").evaluate("e=>e.open=true")
    ui.locator("#inspectBuilds").click()
    expect(loc('[data-act^="select:P"]')).to_have_count(6)
    act("tool:explode")
    loc("#back").click()
    expect(ui.locator("#openBuilds")).to_be_visible()
    print("PASS template edit, narrow mode, exploded assembly, six saved sections and return to Xel",flush=True)
