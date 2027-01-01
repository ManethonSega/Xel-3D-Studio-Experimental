"""Check the real packaged workspace, Studio and replay in the host harness."""
import json
from pathlib import Path
from playwright.sync_api import expect


def start(server):
    return server.call("design_model", action="create", title="Alignment block", kind="box")


def exercise(page, ui, initial, server, saved):
    page.set_default_timeout(25000)
    dialog = ui.locator("#xelAbout")
    page.set_viewport_size({"width": 1240, "height": 920})
    home = ui.locator("#root > header")
    surface = ui.locator("#studioHost .page > header")
    plugin = Path(__file__).resolve().parents[1] / "xel-3d-studio"
    artwork = (plugin / "assets/xel.svg").read_text(encoding="utf-8")
    version = json.loads((plugin / "plugin.json").read_bytes())["version"]
    def check_mark(view):
        svg = view.locator("[data-xel-mark] svg")
        expect(svg).to_be_visible()
        assert svg.evaluate("""(svg, source) => {
            const expected = new DOMParser().parseFromString(source, "image/svg+xml").documentElement;
            return svg.isEqualNode(expected);
        }""", artwork), "Embedded mark differs from the packaged chameleon"

    def check(view, label):
        expect(view.locator("[data-xel-name]")).to_have_text("Xel 3D Studio")
        check_mark(view)
        expect(view).not_to_contain_text("Open3DBuilds")
        about = view.locator("[data-about]")
        about.click()
        expect(dialog).to_be_visible()
        check_mark(dialog)
        expect(dialog).to_contain_text(f"Mechanical Design · v{version}")
        dialog.locator("summary").click()
        text = dialog.locator("pre")
        expect(text).to_contain_text("Copyright 2026 The Open3DBuilds contributors")
        expect(text).to_contain_text("Apache License")
        expect(text).to_contain_text("Copyright 2009 The Go Authors")
        page.keyboard.press("Escape")
        expect(dialog).to_be_hidden()
        for width in (320, 375, 640, 680, 820, 861, 1031, 1151, 1240):
            page.set_viewport_size({"width": width, "height": 920})
            page.wait_for_timeout(100)
            expect(view.locator("[data-xel-mark] svg")).to_be_visible()
            assert view.evaluate("""h => {
              const outer = h.getBoundingClientRect();
              const boxes = Array.from(h.querySelectorAll('button, [data-xel-mark] svg, [data-xel-name]'),
                n => n.getBoundingClientRect()).filter(b => b.width && b.height);
              return boxes.every((b,i) => b.left >= outer.left-1 && b.right <= outer.right+1 &&
                b.top >= outer.top-1 && b.bottom <= outer.bottom+1 &&
                boxes.slice(i+1).every(c => b.left >= c.right-1 || c.left >= b.right-1 ||
                  b.top >= c.bottom-1 || c.top >= b.bottom-1));
            }"""), (label, width, view.inner_text())
            if width == 375:
                about.click()
                dialog.get_by_role("button", name="Close").click()
        print("PASS", label, "branding, offline notices, keyboard and nine header widths", flush=True)

    expect(ui.locator("#openBuilds")).to_have_text("Open Studio")
    check(home, "Workspace")
    ui.locator("#openBuilds").click()
    expect(surface.locator("#tagline")).to_have_text("Mechanical Design")
    expect(surface.locator("#back")).to_have_text("Home")
    check(surface, "Studio")
    surface.locator("#language").click()
    expect(surface.locator('[data-act="home"]')).to_have_text("Home")
    check(surface, "Replay")
    surface.locator('[data-act="home"]').click()
    expect(ui.locator("#openBuilds")).to_be_visible()
    expect(ui.locator("#designName")).to_have_value("Alignment block")
    ui.locator("#plateMode").click()
    expect(ui.locator("#plates")).to_be_visible()
    check_mark(home)
    print("PASS Replay Home retains project, calibration mark visible")
