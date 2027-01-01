"""One real plugin view and a separate real Xel chat process. Only Desktop is simulated."""
import base64
import time
from playwright.sync_api import expect
from cad_check import BRACKET
from workflow import OUT, Server


def start(server):
    tools = server.request("tools/list", {})["tools"]
    assert [t["name"] for t in tools if "openai/outputTemplate" in t["_meta"]] == ["open_studio"]
    return server.call("open_studio", mode="live", brief="Print-in-place roadster")


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(30000)
    page.set_viewport_size({"width": 1240, "height": 930})
    loc = lambda key: ui.locator("#" + key)
    data = initial["structuredContent"]
    ws, job = data["workspace"], data["run"]
    expect(loc("liveTitle")).to_have_text(data["brief"], timeout=20000)
    expect(loc("plates")).to_be_hidden()
    expect(loc("liveCanvas")).to_be_hidden()
    peer = Server()

    def quiet(name, **args):
        reply = peer.call(name, **args)
        assert not {"openai/outputTemplate", "ui", "openai/ui"}.intersection(reply.get("_meta", {}))
        return reply["structuredContent"]

    def new(brief):
        result = quiet("live_build", action="start", workspace=ws, brief=brief)
        assert result["workspace"] == ws and not result.get("busy"), result
        expect(loc("liveTitle")).to_have_text(brief, timeout=10000)
        return result["run"]

    def status(job):
        return quiet("live_build", action="status", run=job)

    def done(job):
        for _ in range(600):
            result = status(job)
            if result["ready"]:
                return result
            page.wait_for_timeout(250)
        raise AssertionError("Live build did not complete")

    def snapshot(key):
        page.wait_for_timeout(250)
        loc("liveBuild").screenshot(path=OUT / ("Live-" + key + ".png"))

    try:
        # Playwright dispatches the iframe's heartbeat on this same thread.
        # Let the real view keep polling during a long first installation.
        until=time.monotonic()+600
        while True:
            engines=quiet("cad_setup",poll=True)
            assert not engines.get("failure"),engines
            if engines["ready"]:
                break
            assert time.monotonic()<until,engines
            page.wait_for_timeout(500)
        response=quiet("live_build",action="start",workspace=ws)
        assert response.get("busy") and response["run"]==job,response
        other = quiet("workspace_event", action="connect")["workspace"]
        assert "run" not in quiet("workspace_event", action="receive", workspace=other)
        loc("livePause").click()
        expect(loc("livePause")).to_have_text("Resume")
        assert not quiet("assembly", action="correct", kind="car", run=job)["ready"]
        peer.call("assembly", action="correct", kind="car", run=job, bad=True)
        expect(loc("liveBadge")).to_have_text("Paused", timeout=15000)
        assert status(job)["state"] == "paused"
        loc("livePause").click()
        expect(loc("liveCanvas")).to_be_visible(timeout=120000)
        assert not status(job)["ready"], "First draft arrived only after the operation finished"
        expect(loc("liveLog").locator("button")).to_have_count(3, timeout=90000)
        loc("liveCanvas").press("ArrowLeft")
        loc("liveIn").click()
        expect(loc("livePart")).to_contain_text("FrontAxle")
        snapshot("roadster")
        result = done(job)
        assert result.get("saved") and result["passed"] and result["state"] == "complete", str(result)[:400]
        expect(loc("studioHost")).to_be_visible(timeout=90000)
        expect(loc("liveBuild")).to_be_hidden()
        page.wait_for_timeout(700)
        loc("studioHost").screenshot(path=OUT / "Live-result.png")
        loc("studioLog").click()
        log = loc("liveLog").locator("button")
        log.first.click()
        expect(loc("livePart")).to_contain_text("Chassis")
        snapshot("chassis")
        frames = quiet("workspace_event", action="receive", workspace=ws)["events"]
        keys = [x["frame"] for x in frames if "frame" in x]
        assert len(set(keys)) == 3 and [x["done"] for x in frames if "frame" in x] == [1,2,3]
        req = dict(action="frame", workspace=ws, run=job, frame=keys[0])
        peer.call("workspace_event", bad=True, **dict(req, workspace=other))
        peer.call("workspace_event", bad=True, **dict(req, frame="../model"))
        peer.call("workspace_event", bad=True, **dict(req, offset=-1))
        chunk = peer.call("workspace_event", **req)
        assert len(base64.b64decode(chunk["_meta"]["mesh"])) == min(131072, chunk["structuredContent"]["size"])
        assert "mesh" not in str(chunk["content"])
        loc("liveFollow").click()
        expect(loc("livePart")).to_contain_text("FrontAxle")
        page.set_viewport_size({"width": 380, "height": 940})
        assert loc("liveBuild").evaluate("e => e.scrollWidth <= e.clientWidth+1")
        snapshot("narrow")
        page.set_viewport_size({"width": 1240, "height": 930})
        loc("liveReturn").click()
        expect(loc("studioHost")).to_be_visible()
        print("PASS live car, checkpoint pause/resume, pre-completion geometry, three isolated mesh milestones and saved Studio")
        job = new("Cancelled update")
        loc("livePause").click()
        expect(loc("livePause")).to_have_text("Resume")
        quiet("design_model", action="create", title="Must never save", kind="box", run=job)
        expect(loc("liveBadge")).to_have_text("Paused")
        loc("liveCancel").click()
        expect(loc("liveBadge")).to_have_text("Cancelled")
        assert done(job)["state"] == "cancelled"
        assert len(quiet("design_model", action="list")["designs"]) == 1
        loc("liveReturn").click()
        expect(loc("studioHost")).to_be_visible()
        job = new("Invalid request")
        quiet("cad_part", action="correct", run=job)
        assert done(job)["state"] == "failed"
        expect(loc("liveBadge")).to_have_text("Needs attention", timeout=15000)
        assert len(quiet("design_model", action="list")["designs"]) == 1
        job = new("Right angle mount")
        quiet("cad_part", action="correct", run=job, **BRACKET)
        bracket = done(job)
        assert bracket.get("saved") and bracket["passed"], str(bracket)[:500]
        expect(loc("designName")).to_have_value(BRACKET["title"], timeout=20000)
        expect(loc("liveBuild")).to_be_hidden()
        loc("buildHistory").click()
        expect(loc("liveLog")).to_contain_text("Correcting dimensions")
        assert loc("liveLog").locator("button").count() >= 4
        snapshot("correction")
        loc("liveReturn").click()
        loc("designName").fill("Unsaved work")
        job = new("Another design")
        quiet("design_model", action="create", kind="box", title="Saved spacer", run=job)
        assert done(job)["state"] == "complete"
        expect(loc("liveNote")).to_contain_text("local edits", timeout=12000)
        loc("liveReturn").click()
        expect(loc("designName")).to_have_value("Unsaved work")
        quiet("workspace_event",action="close",workspace=other)
        assert quiet("live_build",action="start",workspace=other)["expired"]
        assert len(page.context.pages) == 1 and len(page.frames) == 2
        print("PASS cancellation, retry, corrected CAD, dirty draft and expired token, one persistent iframe")
    finally:
        peer.close()
