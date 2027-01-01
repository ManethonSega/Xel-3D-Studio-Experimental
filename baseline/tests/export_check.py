"""Real Xel export with native Save As on Windows and the optional chat transport."""
import ctypes
import hashlib
import os
import tempfile
import time
import zipfile
from pathlib import Path
from playwright.sync_api import expect
from assembly_check import invoke, setup
from workflow import OUT

deny = False


def start(s):
    setup(s)
    result = invoke(s, action="correct", kind="car", title="Trail 108 - export test")
    model = result["structuredContent"]
    assert model["saved"] and model["passed"]
    return s.call("open_studio", mode="design", project=model["project"])


def picker(page, pid, path=None):
    """Drive only the system dialog belonging to the test Xel child, without keyboard focus."""
    from ctypes import wintypes as w
    api = ctypes.windll.user32
    callback = ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    api.GetWindowThreadProcessId.argtypes = [w.HWND, ctypes.POINTER(w.DWORD)]
    api.GetWindowTextW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    api.GetClassNameW.argtypes = [w.HWND, w.LPWSTR, ctypes.c_int]
    api.EnumChildWindows.argtypes = [w.HWND, callback, w.LPARAM]
    api.SendMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    api.PostMessageW.argtypes = [w.HWND, w.UINT, w.WPARAM, w.LPARAM]
    api.IsWindowVisible.argtypes = [w.HWND]

    def windows(parent=None):
        rows = []
        @callback
        def add(hwnd, _):
            owner = w.DWORD()
            api.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
            if owner.value == pid:
                title, cls = ctypes.create_unicode_buffer(1024), ctypes.create_unicode_buffer(90)
                api.GetClassNameW(hwnd, cls, len(cls))
                api.GetWindowTextW(hwnd, title, len(title))
                if cls.value == "Edit":
                    api.SendMessageW(hwnd, 13, len(title), ctypes.addressof(title))
                rows.append((hwnd, cls.value, title.value))
            return True
        api.EnumChildWindows(parent, add, 0)
        return rows

    limit = time.monotonic() + 25
    while time.monotonic() < limit:
        rows = windows()
        matched = [h for h,c,t in rows if c=="#32770" and t=="Xel 3D Studio - Save As"]
        if matched:
            hwnd = matched[0]
            children = windows(hwnd)
            edits = [(h,t) for h,c,t in children if c=="Edit" and t.startswith("Trail-108")]
            if edits:
                break
        page.wait_for_timeout(200)
    else:
        raise AssertionError(("Windows picker unavailable",rows,windows(matched[0]) if matched else []))
    edit, suggestion = edits[0]
    print("Native picker suggested", suggestion, flush=True)
    if path:
        default = "Trail-108-R1"
        assert suggestion in (default+path.suffix,default), (suggestion,path)
        # Wait for the shell to finish populating its initial directory. Edit
        # through EM_REPLACESEL so the picker also updates its filename model.
        page.wait_for_timeout(900)
        api.SendMessageW(edit, 0xB1, 0, -1)
        text = ctypes.create_unicode_buffer(str(path))
        api.SendMessageW(edit, 0xC2, 1, ctypes.addressof(text))
        page.wait_for_timeout(500)
        names = [t for h,c,t in windows(hwnd) if h==edit]
        assert names == [str(path)], (names,path)
        print("Native picker filename before Save",names[0],flush=True)
    assert api.PostMessageW(hwnd, 273, 1 if path else 2, 0)


def exercise(page, ui, initial, server, saved):
    global deny
    page.set_default_timeout(45000)
    page.set_viewport_size({"width":1240,"height":932})
    loc = lambda k: ui.locator("#"+k)
    box = loc("saveDialog")
    def state(key):
        expect(box).to_have_attribute("data-state",key,timeout=45000)
    def snap(key):
        page.wait_for_timeout(150)
        page.screenshot(path=OUT/("Export-"+key+".png"))
    def close():
        loc("saveClose").click()
        expect(box).to_be_hidden()
    def choose(key):
        loc(key).click()
        state("ready")
        expect(loc("saveLocal")).to_be_visible()
    model = initial["structuredContent"]
    assert model["revision"]==1
    expect(loc("rev")).to_have_text("R1",timeout=60000)
    loc("exportTab").click()
    choose("assembly3mf")
    loc("saveHost").click()
    state("host")
    assert hashlib.sha256(saved.read_bytes()).hexdigest()==model["mechanism"]["printProject"]["sha256"]
    close()
    choose("assemblyZip")
    expect(loc("saveName")).to_have_text("Trail-108-R1.zip")
    assert loc("saveBar").evaluate("e => e.max===e.value && e.value>1000")
    snap("ready")
    page.set_viewport_size({"width":375,"height":925})
    assert box.evaluate("e=>e.scrollWidth<=e.clientWidth+1")
    page.set_viewport_size({"width":1240,"height":932})
    deny=True
    loc("saveHost").click()
    state("failed")
    expect(loc("saveAlert")).to_contain_text("declined")
    expect(loc("saveFolder")).to_be_hidden()
    deny=False
    loc("saveRetry").click()
    state("host")
    expect(loc("saveDetail")).to_contain_text("did not confirm")
    expect(loc("saveFolder")).to_be_hidden()
    assert hashlib.sha256(saved.read_bytes()).hexdigest()==model["mechanism"]["archiveHash"]
    with zipfile.ZipFile(saved) as z:
        assert not z.testzip() and any(k.endswith(".3mf") for k in z.namelist())
    print("PASS ZIP, short name, narrow panel, host rejection and retry, unconfirmed location",flush=True)
    loc("saveLocal").click()
    page.wait_for_function("() => !!window.resumeChunk")
    assert loc("saveBar").evaluate("e => e.value===196608 && e.value<e.max")
    expect(loc("saveStage")).to_have_text("Transferring")
    snap("progress")
    page.evaluate("() => window.resumeChunk()")
    print("PASS progress reflects the first acknowledged 192 KiB",flush=True)
    if os.name!="nt":
        state("failed")
        expect(loc("saveAlert")).to_contain_text("unavailable")
        close()
        return
    state("choosing")
    picker(page,server.proc.pid)
    state("cancelled")
    snap("cancelled")
    expect(loc("saveFolder")).to_be_hidden()
    with tempfile.TemporaryDirectory(prefix="Xel Windows ") as root:
        dest=Path(root).resolve()/"Modèles"
        dest.mkdir()
        for key,ext in [("assemblyZip","zip"),("exportStep","step"),("exportMesh","stl")]:
            if ext=="zip":
                loc("saveRetry").click()
            else:
                choose(key)
                loc("saveLocal").click()
            state("choosing")
            target=dest/("Renamed model.stl" if ext=="stl" else "Trail-108-R1."+ext)
            picker(page,server.proc.pid,target)
            state("saved")
            actual=Path(loc("savePath").input_value())
            assert actual.name==target.name and actual.samefile(target),(actual,target)
            assert target.is_file() and target.stat().st_size>100
            if ext=="zip":
                assert target.read_bytes()==saved.read_bytes()
                snap("verified")
                loc("saveFolder").click()
                for _ in range(60):
                    if folder_results: break
                    page.wait_for_timeout(200)
                assert folder_results and not folder_results[-1].get("isError"), folder_results
                expect(loc("saveAlert")).to_be_empty()
                print("PASS Open folder returned success for the verified directory",flush=True)
            elif ext=="step":
                assert hashlib.sha256(target.read_bytes()).hexdigest()==model["asset"]
            else:
                data=target.read_bytes()
                assert len(data)==84+50*int.from_bytes(data[80:84],"little")
            print("PASS Windows native Save As, exact path and readback",ext,target.stat().st_size,flush=True)
            close()
        assert len(list(dest.iterdir()))==3
    assert len(page.context.pages)==1 and len(page.frames)==2
    print("PASS one workspace, three native exports and no leftover temp files",flush=True)


folder_results=[]
