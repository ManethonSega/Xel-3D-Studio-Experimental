"""Packaged stdio, real OS dialogs, first-use provisioning and targeted repair."""
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from workflow import Server

def native_dialog(server, target):
    if os.name == "nt":
        from export_check import picker
        class Wait:
            @staticmethod
            def wait_for_timeout(ms):
                time.sleep(ms/1000)
        picker(Wait, server.proc.pid, target)
        return
    def x(*args):
        return subprocess.check_output(["xdotool",*args],text=True,timeout=20).strip()
    wid=x("search","--sync","--onlyvisible","--name","^Xel 3D Studio - Save As$").splitlines()[0]
    x("windowfocus","--sync",wid)
    time.sleep(.4)
    # The temporary home is the picker's starting folder. Accept the actual
    # suggested name without depending on keyboard layout or editor bindings.
    x("key","Return" if target else "Escape")

def dialogs():
    with tempfile.TemporaryDirectory(prefix="Xel dialog ") as directory:
        root=Path(directory).resolve()
        os.environ["LOCALAPPDATA"]=directory
        system_path=os.environ["PATH"]
        if os.name!="nt":
            # Use a real Tk picker on a disposable X display, even on GTK desktops.
            (root/"python3").symlink_to(sys.executable)
            os.environ["HOME"]=directory
            os.environ["PATH"]=directory
        try:
            server=Server()
        finally:
            os.environ["PATH"]=system_path
        try:
            plate=server.call("show_plate",diameter=12)["structuredContent"]["id"]
            for _ in range(4):
                server.call("plate_job",action="advance",job_id=plate)
            blob=server.call("plate_file",job_id=plate)["_meta"]["blob"]
            data=base64.b64decode(blob)
            def send(**args):
                reply=server.request("tools/call",dict(name="export_file",arguments=args))
                assert not reply.get("isError"),reply.get("content")
                return reply["_meta"]
            for path in (None,root/"Trail-108-R1.step"):
                job=send(action="begin",name="Trail-108-R1.step",size=len(data),hash=hashlib.sha256(data).hexdigest())
                key=job["id"]
                send(action="chunk",id=key,offset=0,blob=blob)
                send(action="save",id=key)
                native_dialog(server,path)
                for _ in range(100):
                    reply=send(action="status",id=key)
                    if reply["state"] in ("failed","cancelled","saved"):
                        break
                    time.sleep(.1)
                assert reply["state"]==("saved" if path else "cancelled"),reply
                if path:
                    actual=Path(reply["path"])
                    assert actual.name==path.name and actual.samefile(path),(actual,path)
                    assert path.read_bytes()==data
            print("PASS native picker cancellation, save and exact STEP readback")
        finally:
            server.close()

def engines():
    def ready():
        for _ in range(650):
            info=server.call("cad_setup",poll=True)["structuredContent"]
            assert not info.get("failure"),info
            if info["ready"]:
                assert list(info["checks"].values())==["Ready"]*6
                return
            time.sleep(2)
        raise TimeoutError("Engine check did not complete")
    # Only damage this test's own disposable installation.
    with tempfile.TemporaryDirectory(prefix="Xel repair ") as profile:
        os.environ["LOCALAPPDATA"]=profile
        if os.name!="nt":
            os.environ["XEL_ENGINE_DIR"]=str(Path(profile)/"engines")
        server=Server()
        try:
            assert server.call("open_studio",mode="home")["structuredContent"]["workspaceStart"]
            ready()
            print("PASS packaged desktop automatic installation and all six engine groups")
            folder=Path(profile)
            path=next(folder.glob("**/quiddity/__init__.py"))
            before=path.read_bytes()
            path.unlink()
            server.call("cad_setup",poll=True,retry=True)
            ready()
            assert path.read_bytes()==before
            print("PASS repaired missing recognition library in place")
        finally:
            server.close()

if __name__=="__main__":
    if "--engines" in sys.argv:
        engines()
    else:
        dialogs()
