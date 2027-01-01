"""Simulate MCP Apps host messages in a sandboxed iframe, never the Desktop client."""
import intent_check
import fidelity_check, recognition_check
import direction_check
import outside_check
import atelier_check
import reference_check
import creative_check
import art_check
import cam_check
import spatial_check
import invention_check
import synthesis_check, coupled_check, connector_check, workspace_check, live_check, export_check
import base64
import json
import sys
import design, cad_check, open3d_check, assembly_check, branding
import structural_check, print_check, dfam_check, drive_check
import split_check, jobs, interface, packing_cases
import math
import tempfile
import os
from pathlib import Path
from playwright.sync_api import sync_playwright
from workflow import OUT, ROOT, Server

storage=tempfile.TemporaryDirectory(prefix="Xel panel test ")
os.environ["LOCALAPPDATA"]=storage.name
server=Server()
scenarios={"--intent":intent_check,"--recognition":recognition_check,"--fidelity":fidelity_check,"--direction":direction_check,"--outside":outside_check,"--atelier":atelier_check,"--reference":reference_check,"--creative":creative_check,"--art":art_check,"--cam":cam_check,"--spatial":spatial_check,"--invent":invention_check,"--synthesis":synthesis_check,"--coupled":coupled_check,"--joints":connector_check,"--exports":export_check,"--live":live_check,"--workspace":workspace_check,"--drives":drive_check,"--dfam":dfam_check,"--structure":structural_check,"--branding":branding,"--assembly":assembly_check,"--studio":open3d_check,"--cad":cad_check, "--cases":packing_cases, "--interface":interface, "--jobs":jobs,
           "--sections":split_check, "--printer":print_check, "--design":design}
scenario=next((v for k,v in scenarios.items() if k in sys.argv),None)
design_test=scenario is not None
try:
    initial=scenario.start(server) if design_test else server.call("show_plate")
except Exception:
    server.close()
    raise
uri=next(t["_meta"]["ui"]["resourceUri"] for t in server.request("tools/list",{})["tools"] if t["name"]=="open_studio")
view=server.request("resources/read",{"uri":uri})["contents"][0]["text"]
saved = OUT / (scenario.__name__ + ".download" if design_test else "saved.step")


workspaces=[]
def host(request):
    method, p = request["method"], request["params"]
    if method == "ui/initialize":
        return {"hostCapabilities":{"serverTools":{}, "downloadFile":{}, "updateModelContext":{}}}
    if method == "ui/download-file":
        if scenario is export_check and export_check.deny:
            return {"isError":True,"content":[{"type":"text","text":"Download declined by the host"}]}
        jobs.filename=p["contents"][0]["resource"]["uri"]
        saved.write_bytes(base64.b64decode(p["contents"][0]["resource"]["blob"]))
        return {}
    if method == "ui/update-model-context":
        if scenario is workspace_check:workspace_check.contexts.append(p)
        if scenario in (jobs,split_check):
            text=p["content"][0]["text"]
            data=json.loads(text[text.index("{"):])
            workspaces.append(data)
        return {}
    assert method == "tools/call", method
    reply = server.request(method,p)
    if scenario is export_check and p["name"]=="export_file" and p["arguments"]["action"]=="folder":
        export_check.folder_results.append(reply)
    return reply


def check():
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge") if os.name=="nt" else pw.chromium.launch(executable_path=os.getenv("XEL_TEST_CHROMIUM"))
        page = browser.new_page(viewport={"width":740,"height":700})
        # Legacy file-content tests explicitly choose the ChatGPT transport.
        # The export scenario drives both options itself, including native Windows.
        if scenario is not export_check:
            page.add_init_script("""if(window!==top)document.addEventListener('DOMContentLoaded',()=>{
              const box=document.getElementById('saveDialog');
              if(!box)return;
              new MutationObserver(()=>{
                if(!box.open)return;
                if(box.dataset.state==='ready')document.getElementById('saveHost').click();
                if(box.dataset.state==='host')document.getElementById('saveClose').click();
              }).observe(box,{attributes:true,attributeFilter:['data-state']});
            })""")
        errors = []
        page.on("pageerror", lambda e:errors.append(str(e)))
        page.on("console", lambda m: print("UI error:",m.text) if m.type=="error" else None)
        page.expose_function("host",host)
        # Give Edge a real origin for sandboxed srcdoc isolation, served entirely in memory.
        url = "https://xel-host.invalid/"
        page.route("**/*", lambda route: route.fulfill(
            status=200, content_type="text/html",
            body='<iframe sandbox="allow-scripts" style="border:0;width:100%;height:915px"></iframe>'
        ) if route.request.url == url else route.abort())
        page.goto(url)
        if scenario is export_check:
            # Hold the second chunk until the test captures the previous real acknowledgement.
            page.evaluate("""() => {
              const send = window.host;
              window.host = async m => {
                const p=m.params;
                if(p?.name==='export_file' && p.arguments.action==='chunk' &&
                   p.arguments.offset>0 && !window.resumeChunk)
                  await new Promise(resolve => {window.resumeChunk=resolve});
                return send(m);
              };
            }""")
        page.evaluate("""([html,initial])=>{
          const frame=document.querySelector('iframe');
          window.onmessage=async e=>{
            const m=e.data;
            const respond=body=>frame.contentWindow.postMessage({jsonrpc:'2.0',...body},'*');
            if(m.method==='ui/notifications/initialized')
              respond({method:'ui/notifications/tool-result',params:initial});
            if(m.id)respond({id:m.id,result:await window.host(m)});
          };
          frame.srcdoc=html;
        }""", [view, initial])
        ui=page.frame_locator("iframe")
        if design_test:
            try:
                scenario.exercise(page,ui,initial,server,saved)
                assert not errors,errors
                if scenario in (jobs,split_check):
                    key="plateCount" if scenario is jobs else "interference"
                    updates=[d for d in workspaces if key in d]
                    assert updates and all(d.get("workspace") for d in updates),f"Lost workspace on {key}"
                    assert {d["workspace"] for d in updates} <= {d.get("workspace") for d in workspaces if key not in d}
                    print("PASS panel identity retained through",key,len(updates))
            except Exception:
                if scenario is export_check:
                    page.screenshot(path=OUT/"Export-failure.png")
                    print(ui.locator("#saveDialog").inner_text())
                print(errors,ui.locator("body").inner_text()[:1000])
                raise
            finally:
                browser.close()
            return
        ui.locator("#pause").click()
        ui.get_by_role("button",name="Resume",exact=True).wait_for(timeout=5000)
        ui.locator("#pause").click()
        ui.get_by_text("STEP ready", exact=False).wait_for(timeout=9000)
        ui.locator("#dia").fill("12")
        ui.locator("#build").click()
        try:
            ui.get_by_text("STEP ready · 1 solid · Ø 12 mm", exact=True).wait_for(timeout=9000)
        except Exception:
            print(ui.locator("body").inner_text(), errors)
            raise
        img = ui.locator("#model").screenshot()
        box = ui.locator("#model").bounding_box()
        x,y = box["x"]+box["width"]/2, box["y"]+box["height"]/2
        canvas = ui.locator("#model")
        # From Isometric, drag up towards edge-on and down towards Top.
        # Both input methods keep the horizontal direction from 0.2.1.
        for key,dx,dy in (("Up",0,-10),("Down",0,10),("Left",-10,0),("Right",10,0)):
            ui.locator("#iso").click()
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x+dx, y+dy, steps=2)
            page.mouse.up()
            azimuth,elevation = canvas.evaluate("() => [az,el]")
            assert math.isclose(azimuth, -.53+dx*.012, abs_tol=.001), key
            assert math.isclose(elevation, .82+dy*.012, abs_tol=.001), key
            assert canvas.screenshot() != img, key
            ui.locator("#iso").click()
            canvas.press("Arrow"+key)
            a,e = canvas.evaluate("() => [az,el]")
            assert math.isclose(a,azimuth,abs_tol=.001) and math.isclose(e,elevation,abs_tol=.001), key
        print("PASS vertical reversal and unchanged horizontal controls for drag and arrow keys")
        ui.locator("#topView").click()
        assert ui.locator("#model").screenshot() != img
        ui.locator("#iso").click()
        ui.locator("#save").click()
        ui.get_by_text("Download accepted",exact=False).wait_for(timeout=4000)
        assert saved.read_bytes().startswith(b"ISO-10303-21;")
        ui.locator("#file").set_input_files(saved)
        ui.get_by_text("Reopened · 1 solid",exact=False).wait_for(timeout=4000)
        ui.locator("#layout").select_option("pair")
        ui.locator("#build").click()
        ui.get_by_text("Choose the left or right hole",exact=False).wait_for(timeout=4000)
        ui.locator("#load").select_option("right")
        ui.locator("#material").select_option("PETG")
        ui.locator("#build").click()
        ui.get_by_text("STEP ready · 1 solid · Ø 12 mm · Two holes",exact=False).wait_for(timeout=12000)
        ui.locator("#name").fill("Clamp fixture")
        ui.locator("#commit").click()
        ui.get_by_text("Saved revision 1",exact=False).wait_for(timeout=5000)
        ui.locator("#dia").fill("10")
        assert ui.locator("#commit").is_disabled()
        ui.locator("#build").click()
        ui.get_by_text("STEP ready · 1 solid · Ø 10 mm",exact=False).wait_for(timeout=12000)
        ui.locator("#commit").click()
        ui.get_by_text("Saved revision 2",exact=False).wait_for(timeout=5000)
        ui.locator("#libraryBtn").click()
        ui.locator("#revisions").select_option("1")
        ui.locator("#open").click()
        ui.locator("#commit",has_text="Restore as new").wait_for(timeout=5000)
        assert ui.locator("#dia").input_value()=="12" and ui.locator("#load").input_value()=="right"
        assert ui.locator("#material").input_value()=="PETG"
        ui.locator("#commit").click()
        ui.get_by_text("Saved revision 3",exact=False).wait_for(timeout=5000)
        ui.locator("#piece").select_option("left")
        ui.locator("#save").click()
        ui.get_by_text("Section download accepted",exact=False).wait_for(timeout=5000)
        assert saved.read_bytes().startswith(b"ISO-10303-21;")
        print("PASS panel selection, revisions 1/2, restore as 3, section export")
        ui.locator("#piece").select_option("part")
        ui.locator("#libraryBtn").click()
        ui.locator("#revisions").select_option("3")
        ui.locator("#model").evaluate("() => window.scrollTo(0,0)")
        ui.locator("#root").screenshot(path=str(OUT/"view.png"))
        page.set_viewport_size({"width":375,"height":800})
        assert ui.locator("body").evaluate("el=>el.scrollWidth <= el.clientWidth")
        ui.locator('#designMode').click()
        ui.locator('#newDesign').wait_for()
        assert server.call('design_model',action='list')['structuredContent']['designs']==[]
        assert not errors, errors
        print("PASS simulated host",os.name)
        browser.close()


try:
    check()
finally:
    server.close()
    # Windows can briefly retain a mapped DLL after the child has exited.
    # Retry only temporary-directory access errors, and fail if still locked.
    import time
    for attempt in range(31):
        try:
            storage.cleanup()
            break
        except PermissionError:
            if os.name!="nt" or attempt==30:
                raise
            time.sleep(.5)
