"""Black-box invention trials. Only the text reaches the packaged MCP server."""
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
from playwright.sync_api import expect, sync_playwright
from assembly_check import Server, asset, invoke, setup
from workflow import OUT
from run34 import surface

DEST = OUT / "Run35"
CASES = [
    ("Move a shuttle 23 mm right in 38 degrees within 2 mm", "motion", [23,0],38,2),
    ("Move an indicator 16 mm up in 30 degrees within 2 mm", "motion", [0,16],30,2),
    ("Shift a gate 30 mm left in 42 degrees within 2 mm", "motion", [-30,0],42,2),
    ("Flex a key 1.8 mm under 1.4 N using 2150 MPa", "elastic",1.8,1.4,2150),
    ("Bend a feeler 4.5 mm under 3.2 N", "elastic",4.5,3.2,1800),
    ("Grip a book 32 mm thick with 4 N per side", "grip",32,4,1800),
    ("Clamp a tile 12 mm with 1.5 N per side using 1400 MPa", "grip",12,1.5,1400),
    ("Contain 85 mL with a 32 mm mouth under 95 mm", "capacity",85,32,95),
    ("Store 440 mL with a 72 mm opening below 130 mm", "capacity",440,72,130),
    ("Hold 960 mL with a 94 mm mouth under 180 mm", "capacity",960,94,180),
]


def displacement(p, load, modulus):
    # Independent unit-load method. Integrate axial and bending compliance
    # to the center of the pad. Branches act in parallel at this point.
    stiffness = np.zeros((3,3))
    area = p["depth"]*p["gauge"]
    inertia = area*p["gauge"]**2/12
    for path in p["paths"]:
        compliance = np.zeros((3,3))
        for a,b in zip(path,path[1:]):
            dx,dy = np.subtract(b,a)
            length = np.hypot(dx,dy)
            axis = np.array([dx,dy,0])/length
            compliance += np.outer(axis,axis)*length/(modulus*area)
            # Two Gauss points integrate the quadratic moment product exactly.
            for t in (0.5-0.5/np.sqrt(3),0.5+0.5/np.sqrt(3)):
                x,y = np.array(a)+t*np.array([dx,dy])
                m = np.array([y,p["span"]+5-x,1])
                compliance += np.outer(m,m)*length/(2*modulus*inertia)
        stiffness += np.linalg.inv(compliance)
    return np.linalg.solve(stiffness,[0,load,0])[1]


def gauge(p, meshes, spec):
    domain,a,b,c = spec
    if domain=="motion":
        frames = np.asarray(p["frames"])
        goal = np.asarray(p["target"])
        assert len(frames)==4*b+1 and np.allclose(goal[-1]-goal[0],a)
        assert np.isclose(np.ptp(p["angles"]),b)
        error = np.linalg.norm(frames[:,-1]-goal,axis=1).max()
        assert error<=c and np.isclose(error,p["maxError"],atol=1e-5)
        assert np.allclose(frames[:,:p["anchors"]],frames[0,:p["anchors"]])
        for i,j in p["bars"]:
            assert np.ptp(np.linalg.norm(frames[:,i]-frames[:,j],axis=1))<.001
        assert p["pairSamples"]>0 and p["insertions"]>0 and len(meshes)==len(p["order"])
        return float(error)
    assert len(meshes)==1
    tri = meshes[0]
    top = surface(tri)
    height = tri[:,:,2].max()
    if domain=="capacity":
        # Derive inner radii from the STL rings, independent of solver profile.
        x,y,z = tri.reshape(-1,3).T
        # A polygon with an odd number of facets has a bounding box whose
        # center differs from the rotation axis. Fit the outer base circle
        # from STL vertices, independently of any reported CAD positions.
        u,v = x[z==0],y[z==0]
        matrix = np.column_stack((2*u,2*v,np.ones_like(u)))
        cx,cy,_ = np.linalg.lstsq(matrix,u*u+v*v,rcond=None)[0]
        assert np.ptp(np.hypot(u-cx,v-cy))<.001
        # Inner and outer walls can be tessellated at different elevations.
        # Select only inward-facing wall triangles using vertex winding.
        normals = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
        radial = tri.mean(axis=1)[:,:2]-[cx,cy]
        inner = np.einsum("ij,ij->i",radial,normals[:,:2])<0
        x,y,z = tri[inner].reshape(-1,3).T
        levels = np.unique(z)
        assert np.isclose(levels[0],3) and np.isclose(levels[-1],height)
        radius = np.hypot(x-cx,y-cy)
        assert all(np.ptp(radius[z==v])<.001 for v in levels)
        radii = [radius[z==v].mean() for v in levels]
        assert abs(2*radii[-1]-b)<.01 and height<c
        assert abs(top(cx,cy)-3)<.01
        volume = sum(np.pi*h*(r*r+r*s+s*s)/3000 for h,r,s in
                     zip(np.diff(levels),radii,radii[1:]))
        assert abs(volume-a)<.01 and abs(p["measuredML"]-a)<.01
        return float(volume)
    d = displacement(p,b,c)
    assert np.isclose(d,p["deflection"],rtol=1e-5)
    assert p["peakStrain"]<=.012 and p["iterations"]>1
    assert np.isclose(height,p["depth"]) and np.isclose(np.ptp(tri[:,:,0]),p["span"]+22)
    if domain=="grip":
        x = p["span"]/2+6
        edge = p["freeGap"]/2
        for sign in (-1,1):
            assert top(x,sign*(edge-.05))<0 and top(x,sign*(edge+.05))==height
        assert np.isclose(2*(edge+d),a,atol=.1)
        assert np.isclose((a/2-edge)*b/d,b,rtol=.016)
    else:
        assert np.isclose(d,a,rtol=.015)
    return float(d)


def verify(server, c, spec):
    data = b"".join(asset(server,h) for h in c["archive"])
    assert hashlib.sha256(data).hexdigest()==c["archiveHash"]
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert not z.testzip() and z.read("Instructions.txt")
        step = z.read("Product.step")
        assert step.startswith(b"ISO-10303-21") and step==asset(server,c["stepHash"])
        record = json.loads(z.read("Checks.json"))
        assert record["stepHash"]==c["stepHash"] and record["objective"]["domain"]==spec[0]
        if spec[0] in ("elastic","grip"):
            assert record["objective"]["load"]==spec[2] and record["objective"]["modulus"]==spec[3]
        count = 0
        for i,stats in enumerate(c["slicing"]["plates"],1):
            plate = z.read(f"Plates/Plate-{i:02d}.3mf")
            assert hashlib.sha256(plate).hexdigest()==stats["sha256"]
            assert stats["layers"]>1 and stats["filamentMM"]>0 and stats["supportMM3"]<.01
            model = lib3mf.get_wrapper().CreateModel()
            reader = model.QueryReader("3mf")
            reader.SetStrictModeActive(True)
            reader.ReadFromBuffer(plate)
            itr = model.GetMeshObjects()
            assert not reader.GetWarningCount()
            while itr.MoveNext():
                assert itr.GetCurrentMeshObject().IsManifoldAndOriented()
                count += 1
        assert count==len(c["parts"])>0
        meshes,volume = [],0
        for part in c["parts"]:
            stl = z.read(f"STL/{part}.stl")
            assert len(stl)==84+50*int.from_bytes(stl[80:84],"little")
            tri = np.frombuffer(stl,offset=84,dtype=[("n","<3f4"),("p","<9f4"),("t","<u2")])
            tri = tri["p"].reshape(-1,3,3).astype(float)
            assert np.isfinite(tri).all() and abs(tri[:,:,2].min())<.001
            assert np.all(np.ptp(tri,axis=(0,1))<=[210,210,250])
            volume += np.einsum("ij,ij->",tri[:,0],np.cross(tri[:,1],tri[:,2]))/6
            meshes.append(tri)
        assert np.isclose(volume,c["volume"],rtol=.01) and volume>0
        return gauge(record["proof"],meshes,spec)


def reopen(s,r):
    assert invoke(s,action="recall",proposal=r["proposal"])["structuredContent"]==r
    saved = s.call("design_model",action="open",project=r["project"])["structuredContent"]
    assert saved["asset"]==r["candidates"][r["preferred"]]["stepHash"]
    assert saved["revision"]==r["revision"]==1


def browser(exe, studies):
    win = os.name=="nt"
    proc = subprocess.Popen([exe,"web","--no-open"],cwd=Path(exe).parent,
                            stdout=subprocess.PIPE,text=True)
    try:
        link = proc.stdout.readline().strip()
        assert link.startswith("http://127.0.0.1:")
        with sync_playwright() as pw:
            app = (pw.chromium.launch(channel="msedge") if win else
                   pw.chromium.launch(executable_path=os.getenv("XEL_TEST_CHROMIUM")))
            page = app.new_page(viewport={"width":1280,"height":1100})
            errors = []
            page.on("pageerror",lambda e: errors.append(str(e)))
            page.goto(link)
            ui = page.frame_locator("iframe")
            ui.locator("#plateMode").wait_for()
            if not ui.locator("#ideaStart").is_visible():
                ui.locator("#homeMode").click()
            ui.locator("#ideaStart").click()
            def item(key):
                return ui.locator("#idea"+key)
            item("Method").select_option("invent")
            item("Brief").fill("Deflect a lever 2.4 mm under 1 N")
            item("Run").click()
            item("Proof").wait_for(timeout=480000)
            assert "saved" in item("Status").inner_text() and item("Key").input_value()
            for index in (7,5,3,0):
                r = studies[index]
                item("Key").fill(r["proposal"])
                item("Load").click()
                item("Load").wait_for()
                expect(item("Brief")).to_have_value(r["brief"],timeout=60000)
                expect(item("Save")).to_be_enabled()
                item("Photo").evaluate("(img) => img.decode()")
                item("Pick").select_option(str(r["preferred"]))
                end = item("Measure").inner_text()
                item("Phase").press("Home")
                assert item("Measure").inner_text()!=end
                item("Phase").press("End")
                assert item("Measure").inner_text()==end
                item("Proof").evaluate("(p)=>p.scrollIntoView({block:'end'})")
                page.screenshot(path=DEST/("Editor-"+r["objective"]["domain"]+".png"))
            item("Zip").click()
            ui.locator("#saveHost").wait_for(timeout=60000)
            with page.expect_download() as dl:
                ui.locator("#saveHost").click()
            data = dl.value.path().read_bytes()
            assert hashlib.sha256(data).hexdigest()==r["candidates"][r["preferred"]]["archiveHash"]
            ui.locator("#saveClose").click()
            item("Save").click()
            item("Dialog").wait_for(state="hidden",timeout=60000)
            ui.locator("#modelTag").wait_for()
            assert not errors,errors
            print("PASS browser invention, recall, four diagrams, bundle download and opening saved STEP")
            app.close()
    finally:
        if win and proc.poll() is None:
            subprocess.run(["taskkill","/PID",str(proc.pid),"/T","/F"],check=True)
        else:
            proc.terminate()
        proc.wait(timeout=20)


def run():
    DEST.mkdir(exist_ok=True)
    s = Server()
    studies = []
    try:
        setup(s)
        for brief in ("Grip a panel 14 mm with 2 N per side and survive a million cycles",
                      "Move 12 mm right in 24 degrees within 0 mm",
                      "Hold 2200 mL with a 160 mm mouth under 25 mm"):
            r = invoke(s,action="invent",brief=brief)["structuredContent"]
            assert r["passed"] is False and "proposal" not in r and "project" not in r
        s.call("assembly",bad=True,action="invent",brief=CASES[0][0],kind="vise")
        assert not s.call("design_model",action="list")["structuredContent"]["designs"]
        print("PASS incomplete, inconsistent, unbuildable and injected geometry rejections")
        for i,(brief,*spec) in enumerate(CASES,1):
            print("Testing",i,brief,flush=True)
            result = invoke(s,action="invent",brief=brief)
            r = result["structuredContent"]
            assert r["passed"],r.get("reason")
            assert r["brief"]==brief and r["objective"]["domain"]==spec[0]
            assert result["content"][-1]["type"]=="image"
            assert 1<=len(r["candidates"])<=3
            assert len({c["stepHash"] for c in r["candidates"]})==len(r["candidates"])
            assert r["preferred"]==int(np.argmin([c["rankCost"] for c in r["candidates"]]))
            (DEST/f"{i:02d}.png").write_bytes(asset(s,r["concept"]))
            (DEST/f"{i:02d}.json").write_text(json.dumps(r,indent=2),encoding="utf-8")
            measured = [verify(s,c,spec) for c in r["candidates"]]
            reopen(s,r)
            studies.append(r)
            print("PASS",i,spec[0],len(measured),"verified exports",measured,flush=True)
        assert len({r["project"] for r in studies})==10
    finally:
        s.close()
    s = Server()
    try:
        for r in studies:
            reopen(s,r)
        browser(s.cmd,studies)
        print("PASS all 10 targets, retained studies and projects after restart")
    finally:
        s.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="Xel goals ") as local:
        os.environ["LOCALAPPDATA"]=local
        run()
