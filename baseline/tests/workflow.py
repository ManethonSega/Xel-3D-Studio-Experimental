"""Test the packaged native server from a path containing spaces."""
import os
import shutil
import base64
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import tempfile
import zipfile
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "build"
FILES = ["assets/xel.svg", "assets/xel-dark.svg", "occt.wasm.gz","sections.wasm.gz","EDITOR-LICENSES.txt","plugin.json", "mcp.json", "workspace.html", "xel.exe", "xel", "install.py", "surface", "plate.step.in", "GO-LICENSE.txt", "skills/xel-plate/SKILL.md","skills/xel-creative/SKILL.md"]

FILES += ["assets/xel.png", "assets/xel-dark.png",
          "assets/logo.png", "assets/logo-dark.png", "assets/icon.png", "assets/icon-dark.png",
          "skills/xel-plate/agents/openai.yaml", "skills/xel-creative/agents/openai.yaml"]
FILES += sorted(p.relative_to(ROOT / "xel-3d-studio").as_posix()
                for p in (ROOT / "xel-3d-studio/assets/screenshots").glob("*.png"))


def check_listing(archive, manifest):
    info = manifest["extensions"]["com.openai"]["interface"]
    assert manifest["homepage"] == manifest["repository"]
    assert info["websiteURL"] == manifest["repository"] + "/blob/main/docs/Gallery.md"
    assert info["supportURL"] == manifest["repository"] + "/issues"
    gallery = (ROOT / "docs/Gallery.md").read_text(encoding="utf-8")
    assert info["category"] == "Creativity"
    assert 0 < len(info["shortDescription"]) <= 30
    assert len(manifest["description"]) < len(info["longDescription"]) <= 4000

    def png(path):
        assert path.startswith("./assets/") and ".." not in path
        data = archive.read(path[2:])
        assert data[:8] == bytes.fromhex("89504e470d0a1a0a") and data[12:16] == b"IHDR"
        return struct.unpack(">II", data[16:24])

    for suffix in ("", "Dark"):
        logo = info["logo"+suffix]
        assert png(info["composerIcon"+suffix]) == (128, 128)
        assert "../xel-3d-studio/" + logo[2:] in gallery
        assert png(logo) == (512, 512)
    assert info["logo"] != info["logoDark"]
    assert len(set(info["screenshots"])) == len(info["screenshots"]) == 5
    for shot in info["screenshots"]:
        assert "../xel-3d-studio/" + shot[2:] in gallery
        width, height = png(shot)
        assert width >= 1000 and height >= 700


def package():
    OUT.mkdir(exist_ok=True)
    path = OUT / "xel-3d-studio.zip"
    # Parallel acceptance clients can build the same archive concurrently.
    staging=path.with_suffix("."+str(os.getpid())+".tmp")
    with zipfile.ZipFile(staging, "w", zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            if name in ("xel","xel.exe","occt.wasm.gz","sections.wasm.gz","EDITOR-LICENSES.txt"):
                src = OUT / name
            elif name in ("install.py","surface"):
                src = ROOT / "packaging" / name
            else:
                src = ROOT / "xel-3d-studio" / name
            # The Windows zip writer does not otherwise preserve POSIX execute bits.
            info = zipfile.ZipInfo.from_file(src, name)
            info.create_system = 3
            info.external_attr = (0o100755 if name in ("xel", "xel.exe", "surface") else 0o100644) << 16
            z.writestr(info, src.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    os.replace(staging,path)
    with zipfile.ZipFile(path) as z:
        assert not z.testzip() and sorted(z.namelist()) == sorted(FILES)
        assert z.read("xel")[:4] == b"\x7fELF" and z.read("xel.exe")[:2] == b"MZ"
        assert z.getinfo("xel").external_attr >> 16 & 0o111
        manifest = json.loads(z.read("plugin.json"))
        check_listing(z, manifest)
        icons = []
        for source in ("assets/xel.svg", "assets/xel-dark.svg"):
            icon = ET.fromstring(z.read(source))
            assert icon.get("width") == icon.get("height") == "128"
            assert icon.get("viewBox") == "-13 42 1152 1152"
            assert [node.get("fill") for node in icon.findall("{*}ellipse")] == ["#FFFFFF", "#F9801B"]
            icons.append(icon)
        light, dark = icons
        assert light[0].get("fill") != dark[0].get("fill")
        assert [node.get("d") for node in light.findall("{*}path")] == [
            node.get("d") for node in dark.findall("{*}path")]
        banner = ET.parse(ROOT / "docs/studio.svg")
        assert [node.attrib for node in dark] == [
            node.attrib for node in banner.find(".//{*}g[@id='xel-chameleon']")]
        notices = z.read("EDITOR-LICENSES.txt")
        for label in (b"Copyright 2026 The Open3DBuilds contributors", b"Apache License", b"three/LICENSE", b"fflate/LICENSE", b"cannon-es/LICENSE", b"license.occt.txt"):
            assert label in notices, label
        assert json.loads(z.read("plugin.json"))["name"] == "xel-3d-studio"
        assert json.loads(z.read("mcp.json"))["mcpServers"]["xel-3d-studio"]["type"] == "stdio"
    return path


def extract_plugin(root):
    with zipfile.ZipFile(package()) as z:
        z.extractall(root)
        if os.name != "nt":
            for entry in z.infolist():
                if entry.external_attr >> 16 & 0o111:
                    (root/entry.filename).chmod(0o755)


class Server:
    def __init__(self):
        self.temp = tempfile.TemporaryDirectory(prefix="Xel test ")
        root = Path(self.temp.name)
        extract_plugin(root)
        server = json.loads((root / "mcp.json").read_text())["mcpServers"]["xel-3d-studio"]
        args = [x.replace("${PLUGIN_ROOT}", str(root)) for x in server["args"]]
        # Portable commands must be bare names or contained ./ paths. The
        # plugin loader expands variables in args and cwd, never in command.
        assert server["command"] == "./xel" and not args
        self.cmd = str(root / ("xel.exe" if os.name=="nt" else "xel"))
        self.proc = subprocess.Popen([self.cmd, *args], cwd=root,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     encoding="utf-8")
        self.n = 0
        result = self.request("initialize", {"protocolVersion": "2025-11-25",
            "clientInfo": {"name": "local-check", "version": "1"}, "capabilities": {}})
        assert "resources" in result["capabilities"]
        self.request("notifications/initialized", {}, notify=True)

    def request(self, method, params, notify=False):
        self.n += 1
        msg = {"jsonrpc":"2.0", "method":method, "params":params}
        if not notify:
            msg["id"] = self.n
        self.proc.stdin.write(json.dumps(msg)+"\n")
        self.proc.stdin.flush()
        if not notify:
            line = self.proc.stdout.readline()
            assert line, "No stdio response"
            response = json.loads(line)
            assert response["id"] == self.n and "error" not in response, response
            if method in ("server/discover","tools/list","resources/read","resources/list","resources/templates/list"):
                assert response["result"]["cacheScope"]=="private" and response["result"]["ttlMs"]>=0
            return response["result"]

    def call(self, name, bad=False, **args):
        r = self.request("tools/call", {"name":name, "arguments":args})
        assert bool(r.get("isError")) == bad, r.get("content")
        return r

    def close(self):
        self.proc.stdin.close()
        assert self.proc.wait(timeout=45) == 0
        self.temp.cleanup()


def workflow(s):
    tools = s.request("tools/list", {})["tools"]
    assert {t["name"] for t in tools} == {"export_file","live_build","workspace_event","present_design","show_plate","plate_job","plate_file","reopen_plate","open_revision","save_revision","project_list","design_model","design_asset","cad_part","cad_setup","open_studio","assembly","structural","improve"}
    save = next(t for t in tools if t["name"]=="export_file")
    assert save["_meta"]["ui"] == {"visibility":["app"]} and save["_meta"]["openai/widgetAccessible"]
    uri = next(t for t in tools if t["name"]=="open_studio")["_meta"]["ui"]["resourceUri"]
    entry = next(t for t in tools if t["name"]=="open_studio")["_meta"]["openai/ui"]
    assert {e["type"] for e in entry["entrypoints"]}=={"thread","global"}
    discover = s.request("server/discover",{})
    assert discover["resultType"]=="complete" and "2026-07-28" in discover["supportedVersions"]
    assert discover["_meta"]["io.modelcontextprotocol/serverInfo"]["version"]=="0.40.0"
    view = s.request("resources/read", {"uri":uri})["contents"][0]
    assert view["mimeType"] == "text/html;profile=mcp-app" and "ui/initialize" in view["text"]
    s.call("show_plate", bad=True, diameter=41)
    s.call("show_plate", bad=True, diameter="9.375")
    default = s.call("show_plate")
    assert default["structuredContent"]["diameter"]==8
    stopped = default["structuredContent"]["id"]
    s.call("plate_job", job_id=stopped, action="cancel")
    s.call("plate_job", bad=True, job_id=stopped, action="advance")
    last = None
    for d in (8, 12, 2, 40, 9.375):
        shown = s.call("show_plate", diameter=d)
        job = shown["structuredContent"]["id"]
        assert [c["type"] for c in shown["content"]]==["text"]
        def act(action):
            return s.call("plate_job", job_id=job, action=action)["structuredContent"]
        assert act("advance")["percent"] == 25
        assert act("pause")["state"] == "paused"
        s.call("plate_job", bad=True, job_id=job, action="advance")
        assert act("resume")["percent"] == 25
        for p in (50,75,100):
            assert act("advance")["percent"] == p
        r = act("status")
        assert r["state"] == "complete" and r["readback"]["hole"] == d
        encoded = s.call("plate_file", job_id=job)["_meta"]["blob"]
        data = base64.b64decode(encoded)
        assert hashlib.sha256(data).hexdigest() == r["sha256"]
        (OUT / f"plate-{d}.step").write_bytes(data)
        with tempfile.TemporaryDirectory(prefix="Xel preview ") as dest:
            result = subprocess.run([s.cmd, "preview",str(d)],cwd=dest,capture_output=True,check=True)
            generated = json.loads(result.stdout)
            paths = [Path(generated[k]) for k in ("preview","step")]
            assert all(p.is_relative_to(Path(dest)) for p in paths)
            assert paths[1].read_bytes()==data
            img=paths[0].read_bytes()
            assert img.startswith(b"\x89PNG")
            (OUT/f"plate-{d}.png").write_bytes(img)
            assert set(p.suffix for p in Path(dest).rglob("*") if p.is_file())=={".png",".step"}
        if last:
            s.call("reopen_plate", bad=True, job_id=job, blob=last)
        last = encoded
        check = s.call("reopen_plate", job_id=job, blob=encoded)["structuredContent"]
        assert check["reopened"]["hole"] == d
        print("PASS", d, check["reopened"])
    assert len({(OUT/f"plate-{d}.png").read_bytes() for d in (8,12,2,40,9.375)})==5


if __name__ == "__main__":
    server = Server()
    try:
        workflow(server)
    finally:
        server.close()
