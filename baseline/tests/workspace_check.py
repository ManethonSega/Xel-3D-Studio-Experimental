"""One real Xel server for the UI, one for chat. The outer Edge host is simulated."""
import json
from playwright.sync_api import expect
from workflow import OUT,Server

contexts = []

def start(s):
    tools = s.request("tools/list",{})["tools"]
    displays = [t["name"] for t in tools if t["_meta"].get("ui",{}).get("resourceUri") or
                t["_meta"].get("openai/outputTemplate") or t["_meta"].get("openai/ui")]
    assert displays == ["open_studio"], displays
    assert len(tools)==19
    for tool in tools:
        if tool["name"] in ("assembly","cad_part","design_model","structural","improve"):
            assert tool["_meta"]["openai/widgetAccessible"] is True
    print("PASS one display tool across",len(tools),"tool registrations")
    assert not any(t["name"]=="open_studio" and t["inputSchema"]["required"] for t in tools)
    return s.call("open_studio")

def exercise(page,ui,initial,server,saved):
    page.set_default_timeout(30000)
    page.set_viewport_size({"width":1160,"height":870})
    def loc(key):return ui.locator("#"+key)
    def snap(key):
        page.wait_for_timeout(350)
        loc("root").screenshot(path=OUT/("Workspace-"+key+".png"))
    expect(loc("welcome")).to_contain_text("No saved designs")
    expect(loc("plates")).to_be_hidden()
    for _ in range(50):
        if contexts:break
        page.wait_for_timeout(100)
    token=json.loads(contexts[0]["content"][0]["text"])["workspace"]
    loc("startNew").click()
    loc("typePick").select_option("camera")
    loc("createModel").click()
    expect(loc("rev")).to_have_text("R1")
    expect(ui.locator("#designer[data-working]")).to_have_count(0)
    peer=Server()
    try:
        # Simulate the model doing many calculations. No response may request a new UI.
        def quiet(name,**kwargs):
            result=peer.call(name,**kwargs)
            assert not ({"openai/outputTemplate","ui"} & set(result.get("_meta",{})))
            return result["structuredContent"]
        for title,kind in [("Spacer block","box"),("Mounting panel","panel")]:
            m=quiet("design_model",action="create",kind=kind,title=title)
        for _ in range(20):
            quiet("design_model",action="open",project=m["project"])
        other=quiet("workspace_event",action="connect")["workspace"]
        assert quiet("present_design",workspace=token,project=m["project"],mode="design")["queued"]
        assert "request" not in quiet("workspace_event",action="receive",workspace=other)
        expect(loc("designName")).to_have_value("Mounting panel",timeout=20000)
        assert len(page.context.pages)==1 and len(page.frames)==2
        expect(loc("plates")).to_be_hidden()
        titles=["Fan bracket","Axle spacer","Cable pass-through","Drill guide","Chassis panel","Bearing block","Hinge leaf","Cross brace","Travel stop"]
        for title in titles:
            quiet("design_model",action="create",kind="box",title=title)
        loc("homeMode").click()
        expect(loc("projectCount")).to_have_text("All projects (12)")
        expect(ui.locator("#recentCards button")).to_have_count(8)
        loc("nextProjects").click()
        expect(ui.locator("#recentCards button")).to_have_count(4)
        expect(loc("projectPage")).to_have_text("Page 2 of 2")
        loc("prevProjects").click()
        loc("findProject").fill("no such title")
        expect(loc("welcome")).to_contain_text("No matching")
        loc("findProject").fill("SPACER")
        expect(ui.locator("#recentCards button")).to_have_count(2)
        loc("findProject").fill("")
        loc("sortProjects").select_option("name")
        expect(ui.locator("#recentCards button").first).to_contain_text("Axle spacer")
        loc("sortProjects").select_option("old")
        expect(ui.locator("#recentCards button").first).to_contain_text("Camera")
        page.wait_for_timeout(1200)
        page.locator("iframe").evaluate("el=>el.style.height='1160px'")
        expect(loc("engineSummary")).to_have_text("All local engines ready",timeout=600000)
        loc("engineSummary").click()
        expect(ui.locator("#engineList b")).to_have_text(["Ready"]*6)
        page.screenshot(path=OUT/"Workspace-engines.png")
        loc("engineRetry").click()
        expect(loc("engineRetry")).to_be_enabled(timeout=180000)
        expect(loc("engineError")).to_be_hidden()
        page.keyboard.press("Escape")
        snap("gallery")
        ui.locator("#recentCards button").first.click()
        expect(loc("designName")).to_have_value("Camera holder")
        expect(ui.locator("#designer[data-working]")).to_have_count(0)
        loc("homeMode").click()
        expect(loc("projectCount")).to_have_text("All projects (12)")
        loc("findProject").fill("spacer block")
        page.wait_for_timeout(600)
        snap("projects")
        page.set_viewport_size({"width":355,"height":780})
        assert loc("landing").evaluate("e => e.scrollWidth <= e.clientWidth+1")
        page.set_viewport_size({"width":1160,"height":870})
        ui.locator("#recentCards button").filter(has_text="Spacer block").click()
        expect(loc("designName")).to_have_value("Spacer block")
        expect(ui.locator("#designer[data-working]")).to_have_count(0)
        loc("designName").fill("Unsaved work")
        assert quiet("present_design",workspace=token,project=m["project"],mode="design")["queued"]
        page.wait_for_timeout(6500)
        expect(loc("designName")).to_have_value("Unsaved work")
        quiet("workspace_event",action="close",workspace=other)
        assert not quiet("present_design",workspace=other,project=m["project"])["queued"]
    finally: peer.close()
    # Reload the real panel and invoke a new launch after a process restart.
    second=Server()
    try:
        assert second.call("design_model",action="list")["structuredContent"]["designs"][0]["title"]=="Spacer block"
        result=second.call("open_studio")
        page.evaluate("""r=>{const f=document.querySelector('iframe');
          window.onmessage=async e=>{const m=e.data;
            const respond=body=>f.contentWindow.postMessage({jsonrpc:'2.0',...body},'*');
            if(m.method==='ui/notifications/initialized')
              respond({method:'ui/notifications/tool-result',params:r});
            if(m.id)respond({id:m.id,result:await window.host(m)});
          }; f.srcdoc=f.srcdoc;}""",result)
        expect(loc("designName")).to_have_value("Spacer block",timeout=15000)
        expect(loc("plates")).to_be_hidden()
        loc("homeMode").click()
        loc("lastPrinter").click()
        expect(loc("pr-x")).to_be_visible()
        loc("plateMode").click()
        expect(loc("plates")).to_be_visible()
        expect(loc("message")).to_contain_text("STEP ready",timeout=15000)
        loc("designMode").click()
        expect(loc("designName")).to_have_value("Spacer block")
        print("PASS one display tool, two processes, 22 background calls, one iframe, scoped delivery, preserved draft, restart, recents and explicit calibration")
    finally: second.close()
