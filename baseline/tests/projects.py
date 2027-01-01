"""Run 1 acceptance. Use two independent sessions and a build interrupted at commit."""
from pathlib import Path
import base64
import hashlib
import json
import os
import subprocess
import tempfile
from workflow import Server, ROOT, OUT


def build(s, d, previous=None, load="right", material="PETG"):
    spec = dict(layout="pair",diameter=d,load=load,material=material)
    if previous:
        spec["previous"]=previous["id"]
    job=s.call("show_plate",**spec)["structuredContent"]
    for progress in (25,50,75,100):
        job=s.call("plate_job",job_id=job["id"],action="advance")["structuredContent"]
        assert job["percent"]==progress
    assert job["readback"]["size"]==[80,50,6]
    assert job["readback"]["centersX"]==[-20,20]
    assert job["readback"]["loadRegion"]["centerMM"]==[20 if load=="right" else -20,0,0]
    return job


def save(s,job):
    return s.call("save_revision",title="Clamp Δ",job_id=job["id"])["structuredContent"]


def get(s, project, **params):
    return s.call("open_revision",project=project,**params)["structuredContent"]


def interrupted(project):
    # Test-only overlay exits after all bytes are synced and before the
    # single directory rename. Never compile this hook into the product.
    src=(ROOT/"native/projects.go").read_text()
    marker="if e = r.Rename(stage, final);"
    assert src.count(marker)==1
    with tempfile.TemporaryDirectory(prefix="Xel crash ") as tmp:
        w=Path(tmp)
        stage=w/"projects.go"
        stage.write_text(src.replace(marker,"os.Exit(82)\n\t"+marker),encoding="utf-8")
        overlay=w/"overlay.json"
        overlay.write_text(json.dumps({"Replace":{str(ROOT/"native/projects.go"):str(stage)}}))
        exe=w/("interrupt.exe" if os.name=="nt" else "interrupt")
        subprocess.run(["go","build","-overlay="+str(overlay),"-o",str(exe),"native/main.go","native/web.go","native/exports.go","native/live.go",
                        "native/preview.go","native/exchange.go","native/projects.go","native/design.go","native/print.go","native/split.go","native/plates.go","native/engines.go","native/cad.go","native/assembly.go","native/structure.go","native/improve.go"],cwd=ROOT,
                       env={**os.environ,"CGO_ENABLED":"0"},check=True)
        for f in ("workspace.html","plate.step.in"):
            (w/f).write_bytes((ROOT/"xel-3d-studio"/f).read_bytes())
        proc=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        def request(name,**args):
            msg={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":name,"arguments":args}}
            proc.stdin.write(json.dumps(msg)+"\n")
            proc.stdin.flush()
            return proc.stdout.readline()
        j=json.loads(request("open_revision",project=project))["result"]["structuredContent"]
        assert request("save_revision",job_id=j["id"],title="Interrupted")==""
        assert proc.wait(timeout=10)==82


def run(home):
    s=Server()
    try:
        for missing in ({},{"load":"8mm"},{"load":"center"}):
            r=s.call("show_plate",bad=True,layout="pair",diameter=8,**missing)
            assert "Two holes match" in r["content"][0]["text"]
        s.call("show_plate",bad=True,layout="pair",diameter=35,load="left")
        s.call("open_revision",bad=True,project="../outside")
        for d in (2,32,9.375,8):
            job=build(s,d)
            for piece in ("part","left","right"):
                blob=s.call("plate_file",job_id=job["id"],piece=piece)["_meta"]["blob"]
                (OUT/f"pair-{d}-{piece}.step").write_bytes(base64.b64decode(blob))
        saved=save(s,job)
        project=saved["project"]
        assert saved["revision"]==1
        manifest=saved["manifest"]
        assert manifest["result"]["loadSurface"].endswith("/bore-right/wall")
        assert [x["id"] for x in manifest["sections"]]==manifest["joints"][0]["sections"]
        for sec,bed in zip(manifest["sections"],manifest["plates"]):
            assert sec["id"]==bed["placements"][0]["section"]
            assert sec["assembly"]!=bed["placements"][0]["print"]
            assert sec["material"]=="PETG"
        print("PASS ambiguous holes refused, right load region and both print transforms verified")
    finally:
        s.close()
    interrupted(project)
    folder=home/"Xel 3D Studio"/"Projects"/project
    assert len(list(folder.glob(".pending-*")))==1
    assert not (folder/"r00000002").exists()
    s=Server()
    t=Server()
    try:
        first=get(s,project)
        assert first["manifest"]==manifest and first["source"]==1
        assert first["sha256"]==hashlib.sha256((OUT/"pair-8-part.step").read_bytes()).hexdigest()
        assert s.call("project_list")["structuredContent"]["items"][0]["title"]=="Clamp Δ"
        print("PASS interrupted update ignored after process restart")
        old=build(t,10,get(t,project))
        changed=build(s,12,first,"left","PLA")
        second=save(s,changed)
        assert second["revision"]==2
        assert [x["id"] for x in second["manifest"]["sections"]]==[x["id"] for x in manifest["sections"]]
        assert second["manifest"]["result"]["loadSurface"].endswith("/bore-left/wall")
        assert second["manifest"]["sha256"]!=manifest["sha256"]
        result=t.call("save_revision",bad=True,title="Old draft",job_id=old["id"])
        assert "newer revision" in result["content"][0]["text"]
        assert get(t,project)["source"]==2
        restored=save(s,get(s,project,revision=1))
        assert restored["revision"]==3 and restored["source"]==1
        assert restored["manifest"]["sha256"]==manifest["sha256"]
        assert restored["manifest"]["result"]["revision"]==3
        assert get(s,project,revision=2)["material"]=="PLA"
        print("PASS stale result refused, original restored as revision 3 without losing revision 2")
        # A partial derivative poisons the entire snapshot. Never mix revisions.
        (folder/"r00000003"/"left.step").write_bytes(b"truncated")
        s.call("open_revision",bad=True,project=project,revision=3)
        latest=get(s,project)
        assert latest["source"]==2 and latest["recovered"]
        assert latest["readback"]["loadRegion"]["holeId"]=="left"
        assert save(s,latest)["revision"]==4
        rows=s.call("project_list",project=project)["structuredContent"]
        assert rows["skipped"]==1 and [r["revision"] for r in rows["items"]]==[4,2,1]
        print("PASS damaged section isolated, recovered revision 2 and continued as 4")
    finally:
        s.close()
        t.close()


if __name__=="__main__":
    with tempfile.TemporaryDirectory(prefix="Xel user ") as home:
        os.environ["LOCALAPPDATA"]=home
        run(Path(home))
