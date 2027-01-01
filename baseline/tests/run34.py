"""External acceptance via the packaged MCP server, no generator imports."""
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import zipfile

import lib3mf
import numpy as np
from playwright.sync_api import sync_playwright
from assembly_check import Server, asset, invoke, setup
from workflow import OUT

ROOT = Path(__file__).parent
CASES = json.loads((ROOT / "run34_cases.json").read_text(encoding="utf-8"))
DEST = OUT / "Run34"

# Independent gauges transcribed from the human requirements. These are never
# sent to the server. Each tuple gives mode, count, size, engagement and pitch.
GAUGES = [
    [("pass",3,4,8,32),("locate",2,6,7,48)],
    [("hold",1,34,10,0),("hold",2,9,18,0)],
    [("drain",3,15,14,0),("pass",2,5,7,0)],
    [("pass",4,(9,3),6,19),("pass",1,7,10,0)],
    [("locate",2,8,10,52),("locate",1,(12,6),5,0)],
    [("hold",3,(24,5),8,0),("hold",1,(32,3),5,0)],
    [("pass",1,d,5,0) for d in (10,14,18,22)],
    [("drain",2,(22,16),9,0),("hold",1,13,16,0)],
    [("locate",3,10,14,29),("pass",2,3,6,0)],
    [("locate",2,7,6,42),("hold",1,(38,6),9,0),("pass",1,8,12,0)],
]


def surface(tri):
    # Vertical rays through STL triangles. No CAD queries or reported heights.
    p, q, r = tri.transpose(1,0,2)
    a, b = q-p, r-p
    det = a[:,0]*b[:,1]-a[:,1]*b[:,0]
    valid = abs(det)>1e-10
    p, a, b, det = (t[valid] for t in (p,a,b,det))

    def height(x,y):
        dx,dy = x-p[:,0], y-p[:,1]
        s = (dx*b[:,1]-dy*b[:,0])/det
        t = (dy*a[:,0]-dx*a[:,1])/det
        keep = (s>=-1e-6)&(t>=-1e-6)&(s+t<=1.000001)
        return (p[:,2]+s*a[:,2]+t*b[:,2])[keep].max(initial=-1)
    return height


def measure(stl, contacts, requirements):
    n = int.from_bytes(stl[80:84],"little")
    assert len(stl)==84+50*n
    tri = np.frombuffer(stl,offset=84,dtype=[("normal","<3f4"),("points","<9f4"),("tag","<u2")])
    tri = tri["points"].reshape(-1,3,3).astype(float)
    assert np.isfinite(tri).all()
    lo,hi = tri.min((0,1)),tri.max((0,1))
    assert abs(lo[2])<.001 and (hi-lo <= [210,210,250]).all()
    top = surface(tri)
    assert len(contacts)==sum(g[1] for g in requirements)
    seen = set()
    for mode,count,size,h,pitch in requirements:
        sites = sorted((c["x"],c["y"]) for c in contacts if c["need"]["mode"]==mode and
                       (c["need"]["width"] if c["need"]["round"] else
                       (c["need"]["width"],c["need"]["depth"]))==size)
        assert len(sites)==count
        if pitch:
            assert np.allclose(np.diff(sites,axis=0),[pitch,0],atol=.001)
        for x,y in sites:
            assert (x,y) not in seen
            seen.add((x,y))
            # The output stores CAD positions. Center the STL rays on those
            # positions with the documented export translation already applied.
            w,d = size if isinstance(size,tuple) else (size,size)
            peak = h if mode=="pass" else 3.2+h
            center = {"pass":-1,"hold":3.2,"locate":peak,"drain":-1}[mode]
            assert abs(top(x,y)-center)<.01,(mode,x,y,top(x,y),center)
            for u,v,r in [(1,0,w/2),(-1,0,w/2),(0,1,d/2),(0,-1,d/2)]:
                def check(at,expect):
                    z = top(x+u*at,y+v*at)
                    assert abs(z-expect)<.01,(mode,x,y,at,z,expect)
                if mode=="locate":
                    check(r-.43,peak)
                    check(r-.27,3.2)
                else:
                    check(r+.27,-1 if mode=="pass" else 3.2)
                    check(r+.43,peak)
                    check(r+2.6,peak)
    return np.ptp(tri,axis=(0,1)), np.einsum('ij,ij->',tri[:,0],np.cross(tri[:,1],tri[:,2]))/6


def verify(s, study, idx, suffix=""):
    assert study.get("passed"),study.get("reason")
    assert study["brief"]==CASES[idx][2]
    opts = study["candidates"]
    assert len(opts)==(1 if suffix else 3)
    img = asset(s,study["concept"])
    assert img.startswith(b"\x89PNG")
    key = f"{idx+1:02d}{suffix}"
    (DEST/(key+".png")).write_bytes(img)
    (DEST/(key+".json")).write_text(json.dumps(study,indent=2),encoding="utf-8")
    measured = []
    for c in opts:
        data = b"".join(asset(s,h) for h in c["archive"])
        assert hashlib.sha256(data).hexdigest()==c["archiveHash"]
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert not z.testzip()
            step = z.read("Product.step")
            assert step.startswith(b"ISO-10303-21") and step==asset(s,c["stepHash"])
            assert json.loads(z.read("Checks.json"))["stepHash"]==c["stepHash"]
            plate = z.read("Plates/Plate-01.3mf")
            stats = c["slicing"]
            assert hashlib.sha256(plate).hexdigest()==stats["sha256"]
            assert stats["layers"]>1 and stats["filamentMM"]>0 and stats["supportMM3"]==0
            model = lib3mf.get_wrapper().CreateModel()
            reader = model.QueryReader("3mf")
            reader.SetStrictModeActive(True)
            reader.ReadFromBuffer(plate)
            meshes = model.GetMeshObjects()
            assert not reader.GetWarningCount() and meshes.MoveNext()
            assert meshes.GetCurrentMeshObject().IsManifoldAndOriented() and not meshes.MoveNext()
            dx,dy = c["printOffset"]
            sites = [dict(t,x=t["x"]+dx,y=t["y"]+dy) for t in c["contacts"]]
            dims, volume = measure(z.read("STL/Product.stl"),sites,GAUGES[idx])
            assert np.allclose(dims,[c["dimensions"][k] for k in ("width","depth","height")],atol=.08)
            assert np.isclose(volume,c["volume"],rtol=.01) and volume>0
            measured.append(tuple(map(float,np.round([*sorted(dims[:2]),volume],1))))
    assert len(set(measured))==len(opts)
    return measured


def validate(s, idx, study):
    measured = verify(s,study,idx)
    print("PASS",idx+1,CASES[idx][0],"three verified exports",measured,flush=True)


def browser(exe, study):
    win = os.name=="nt"
    proc = subprocess.Popen([exe,"web","--no-open"],cwd=Path(exe).parent,
                            stdout=subprocess.PIPE,text=True)
    try:
        link = proc.stdout.readline().strip()
        assert link.startswith("http://127.0.0.1:")
        with sync_playwright() as pw:
            app = (pw.chromium.launch(channel="msedge") if win else
                   pw.chromium.launch(executable_path=os.getenv("XEL_TEST_CHROMIUM")))
            page = app.new_page(viewport={"width":1440,"height":1080})
            errors = []
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(link)
            ui = page.frame_locator("iframe")
            ui.locator("#plateMode").wait_for()
            if not ui.locator("#ideaStart").is_visible():
                ui.locator("#homeMode").click()
            ui.locator("#ideaStart").click()
            ui.locator("#ideaKey").fill(study["proposal"])
            ui.locator("#ideaLoad").click()
            ui.locator("#ideaPick").wait_for(timeout=60000)
            ui.locator("#ideaPick").select_option("1")
            ui.locator("#ideaTitle").fill("Reopened study")
            assert ui.locator("#ideaBrief").input_value()==study["brief"]
            ui.locator("#ideaPhoto").evaluate("(img) => img.decode()")
            page.screenshot(path=DEST/"Explore.png")
            ui.locator("#ideaZip").click()
            ui.locator("#saveHost").wait_for(timeout=60000)
            with page.expect_download() as dl:
                ui.locator("#saveHost").click()
            data = dl.value.path().read_bytes()
            assert hashlib.sha256(data).hexdigest()==study["candidates"][1]["archiveHash"]
            ui.locator("#saveClose").click()
            ui.locator("#ideaSave").click()
            ui.locator("#ideaDialog").wait_for(state="hidden",timeout=60000)
            ui.locator("#modelTag").wait_for()
            assert not errors,errors
            print("PASS browser recall, concept selection, exact package download and STEP adoption")
            app.close()
    finally:
        if win and proc.poll() is None:
            subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=True)
        else:
            proc.terminate()
        proc.wait(timeout=20)


def run():
    DEST.mkdir(exist_ok=True)
    reviews = json.loads((ROOT / "run34_reviews.json").read_text(encoding="utf-8"))
    assert len(CASES)==len(reviews)==len(GAUGES)==10
    s = Server()
    try:
        setup(s)
        # Reject the entire request if a clause is unsupported or physically impossible.
        for brief in ("hold 2 parts 21 mm 9 mm deep; also animate",
                      "pass 2 rods 19 mm 6 mm through on 10 mm centers",
                      "locate 2 pins 4 mm 80 mm high"):
            trial = invoke(s,action="explore",brief=brief)["structuredContent"]
            assert trial["passed"] is False and "proposal" not in trial
        s.call("assembly",bad=True,action="explore",brief=CASES[0][2],kind="vise")
        print("PASS unsupported, invalid pitch, slender pin and injected design rejection")
        studies = []
        for i,(name,task,text) in enumerate(CASES):
            print("Testing",name,flush=True)
            result = invoke(s,action="explore",brief=text)
            a = result["structuredContent"]
            validate(s,i,a)
            assert result["content"][-1]["type"]=="image"
            studies.append(a)
            pick,change,critique = reviews[i]
            args = dict(proposal=a["proposal"],image=a["concept"],pick=pick)
            old = a["candidates"][pick]
            revision = invoke(s,action="refine",**args,change=change,critique=critique)["structuredContent"]
            verify(s,revision,i,"R")
            new = revision["candidates"][0]
            assert revision["revisionOf"]["proposal"]==a["proposal"] and revision["concept"]!=a["concept"]
            assert new["contacts"]==old["contacts"]
            if change=="softer":
                assert new["compactness"]>old["compactness"]
            elif change=="lighter":
                assert new["volume"]<old["volume"]
            else:
                assert new["volume"]>old["volume"]
            assert invoke(s,action="recall",proposal=a["proposal"])["structuredContent"]==a
            print("PASS revision",i+1,change,"locked interfaces, independent export checks and original recall")
        s.call("assembly",bad=True,action="adopt",proposal=a["proposal"],image=studies[0]["concept"],pick=0)
        s.call("assembly",bad=True,action="adopt",proposal=a["proposal"],image=a["concept"],pick=3)
        s.call("assembly",bad=True,action="recall",proposal=a["concept"])
        assert not s.call("design_model",action="list")["structuredContent"]["designs"]
        browser(s.cmd,studies[1])
        saved = invoke(s,action="adopt",proposal=revision["proposal"],image=revision["concept"],
                       pick=0,title="Checked product")["structuredContent"]
        assert saved["asset"]==new["stepHash"]
    finally:
        s.close()
    s = Server()
    try:
        assert invoke(s,action="recall",proposal=revision["proposal"])["structuredContent"]==revision
        reopened = s.call("design_model",action="open",project=saved["project"])["structuredContent"]
        assert reopened["asset"]==new["stepHash"] and reopened["revision"]==1
        print("PASS 10 briefs, 30 initial and 10 revised designs, browser and restart")
    finally:
        s.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="Xel study ") as local:
        os.environ["LOCALAPPDATA"]=local
        run()
