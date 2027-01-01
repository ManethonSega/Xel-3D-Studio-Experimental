"""Exercise both HTTP entry points in the unpacked distribution and a real browser."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from playwright.sync_api import sync_playwright
from workflow import OUT

WIN = os.name == "nt"
ROOT = OUT/"dist"/"Xel"
EXE = ROOT/("xel.exe" if WIN else "xel")
ENV = dict(os.environ)

def post(url, method, params=None, *, status=200, notify=False, **headers):
    msg = dict(jsonrpc="2.0", method=method, params=params or {})
    if not notify:
        msg["id"]=7
    req = Request(url, json.dumps(msg).encode(), {"Content-Type":"application/json",
                  "Accept":"application/json, text/event-stream", **headers})
    try:
        with urlopen(req, timeout=100) as response:
            assert response.status == status
            if status == 200:
                data = json.load(response)
                assert data["id"] == 7 and "error" not in data, str(data)[:160]
                return data["result"]
    except HTTPError as e:
        assert e.code == status, e.code

def mcp(url):
    base,secret,_ = url.rsplit("/",2)
    post(base+"/mcp", "tools/list", status=401)
    post(url,"tools/list",Origin="https://invalid.example",status=403)
    post(url,"tools/list",Host="invalid.example",status=403)
    assert post(base+"/mcp","ping",Authorization="Bearer "+secret)["resultType"]=="complete"
    result=post(url,"initialize",{"protocolVersion":"2025-11-25","capabilities":{},
                                  "clientInfo":{"name":"run32","version":"1"}})
    assert result["protocolVersion"]=="2025-11-25"
    post(url,"notifications/initialized",status=202,notify=True)
    tools=post(url,"tools/list")["tools"]
    assert len(tools)==19
    uri=next(i for i in tools if i["name"]=="open_studio")["_meta"]["ui"]["resourceUri"]
    view=post(url,"resources/read",{"uri":uri})["contents"][0]
    assert "window.xelStandalone=false" in view["text"] and "ui/initialize" in view["text"]
    def call(name, **args):
        return post(url,"tools/call",{"name":name,"arguments":args})
    assert call("export_file",action="folder")["isError"]
    job=call("show_plate",diameter=9.375)["structuredContent"]["id"]
    for progress in (25,50,75,100):
        assert call("plate_job",action="advance",job_id=job)["structuredContent"]["percent"]==progress
    assert call("plate_file",job_id=job)["_meta"]["blob"]
    print("PASS private MCP discovery, 19 tools, widget, STEP and access controls")
    if os.getenv("XEL_VERIFY_ENGINES"):
        deadline=time.monotonic()+1200
        while time.monotonic()<deadline:
            result=call("cad_setup",poll=True)["structuredContent"]
            assert not result.get("failure"), result
            if result["ready"]:
                break
            time.sleep(2)
        assert result["ready"] and list(result["checks"].values())==["Ready"]*6, result
        print("PASS six engine groups",result["checks"])
        from cad_check import GUIDE, BRACKET
        for model in (GUIDE, BRACKET):
            r=call("cad_part",action="correct",**model)
            assert r.get("structuredContent",{}).get("saved"),str(r)[:250]
            print("PASS",model["engine"],model["title"])

def web(url):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge") if WIN else pw.chromium.launch(executable_path=os.getenv("XEL_TEST_CHROMIUM"))
        page=browser.new_page(viewport={"width":1280,"height":920})
        page.set_default_timeout(45000)
        errors=[]
        page.on("pageerror",lambda e: errors.append(str(e)))
        page.goto(url)
        ui=page.frame_locator("iframe")
        try:
            ui.locator("#plateMode").wait_for()
            assert "#" not in page.url
            page.reload()
            if os.getenv("XEL_VERIFY_ENGINES"):
                # The correction tests left real STEP revisions in this profile.
                ui.locator("#cadSummary").wait_for()
                assert "checks passed" in ui.locator("#cadSummary").inner_text()
                assert "1 body" in ui.locator("#modelTag").inner_text()
                page.screenshot(path=OUT/("Browser-Windows-CAD.png" if WIN else "Browser-Linux-CAD.png"))
                print("PASS reopened saved STEP after reload under browser CSP")
            else:
                ui.get_by_text("No saved designs yet",exact=False).wait_for()
            ui.locator("#plateMode").click()
            ui.get_by_text("STEP ready",exact=False).first.wait_for()
            ui.locator("#dia").fill("12")
            ui.locator("#build").click()
            ui.get_by_text("STEP ready · 1 solid · Ø 12 mm",exact=True).wait_for()
            ui.locator("#save").click()
            ui.locator("#saveHost").wait_for()
            assert not ui.locator("#saveLocal").is_visible()
            with page.expect_download() as dl:
                ui.locator("#saveHost").click()
            path=dl.value.path()
            assert path.read_bytes().startswith(b"ISO-10303-21;")
            ui.locator("#saveClose").click()
            ui.locator("#file").set_input_files({"name":"plate.step","mimeType":"model/step","buffer":path.read_bytes()})
            ui.get_by_text("File matches this build.",exact=False).wait_for()
            page.screenshot(path=OUT/("Browser-Windows.png" if WIN else "Browser-Linux.png"))
            assert not errors,errors
            print("PASS reload, calibration, browser download and STEP readback")
        except Exception:
            print(errors, [f.locator("body").inner_text()[:750] for f in page.frames])
            raise
        finally:
            browser.close()

with tempfile.TemporaryDirectory(prefix="Xel browser ") as d:
    ENV["LOCALAPPDATA"]=d
    for mode,check in [("mcp-http",mcp),("web",web)]:
        p=subprocess.Popen([EXE,mode,"--no-open"],cwd=ROOT,env=ENV,stdout=subprocess.PIPE,text=True)
        try:
            link=p.stdout.readline().strip()
            assert link.startswith("http://127.0.0.1:")
            check(link)
        finally:
            # An engine probe can still hold the Windows profile when the tab closes.
            if WIN and p.poll() is None:
                subprocess.run(["taskkill","/PID",str(p.pid),"/T","/F"],check=True)
            else:
                p.terminate()
            p.wait(timeout=20)
