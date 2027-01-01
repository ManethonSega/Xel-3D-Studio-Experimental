"""Check the real Structure picker when the host changes color schemes."""
from playwright.sync_api import expect
from workflow import OUT


def check_menus(page, ui):
    component = ui.locator("#studioHost #fea-component")
    case = ui.locator("#studioHost #fea-case")
    previous = case.input_value()
    case.select_option("solid")
    expect(component).to_be_visible()
    root = ui.locator("html")
    original = root.evaluate("e=>e.style.colorScheme")
    try:
        for scheme, forced in [("dark", "none"), ("light", "none"), ("dark", "active"), ("light", "active")]:
            page.emulate_media(color_scheme=scheme, forced_colors=forced)
            root.evaluate("(e,s)=>e.style.colorScheme=s", scheme)
            expect(component).to_be_enabled()
            # Test every generated option, including those outside the visible popup.
            opts = ui.locator("#studioHost #feaForm select option")
            def verify():
                rows = opts.evaluate_all("""list=>list.map(o=>{
                  const s=getComputedStyle(o);
                  const rgb=c=>c.match(/[0-9.]+/g).map(Number);
                  const light=c=>c.slice(0,3).reduce((v,x,i)=>{
                    x=x/255;
                    return v+[.2126,.7152,.0722][i]*(x<=.04045?x/12.92:((x+.055)/1.055)**2.4);
                  },0);
                  const bg=rgb(s.backgroundColor);
                  // System Highlight can be translucent. Check both ends of the
                  // possible backdrop range instead of assuming opaque paint.
                  const alpha=bg[3]??1, a=light(rgb(s.color));
                  const lo=light(bg.map(x=>alpha*x));
                  const hi=light(bg.map(x=>alpha*x+(1-alpha)*255));
                  const b=Math.max(lo,Math.min(hi,a));
                  return [o.text, s.colorScheme, s.color, s.backgroundColor,
                    (Math.max(a,b)+.05)/(Math.min(a,b)+.05)];
                })""")
                assert len(rows) >= 12
                assert all(x[4] >= 4.5 for x in rows), [x for x in rows if x[4]<4.5]
                if forced == "none":
                    assert all("light" in x[1] and "dark" not in x[1] for x in rows)
                return min(x[4] for x in rows)
            lowest = verify()
            if component.evaluate("e=>getComputedStyle(e).appearance==='base-select'"):
                component.click()
                expect(component).to_have_js_property("selectedIndex", 0)
                second = component.locator("option").nth(1)
                expect(second).to_be_visible()
                second.hover()
                lowest = min(lowest, verify())
                if scheme == "dark" and forced == "none":
                    page.screenshot(path=OUT/"DfAM-component-menu.png")
                second.click()
                expect(component).to_have_js_property("selectedIndex", 1)
                component.click()
                page.keyboard.press("Home")
                page.keyboard.press("Enter")
                expect(component).to_have_js_property("selectedIndex", 0)
                component.click()
                page.keyboard.press("Escape")
                expect(second).to_be_hidden()
                expect(component).to_be_visible()
                expect(case).to_have_value("solid")
            else:
                component.select_option(index=1)
                expect(component).to_have_js_property("selectedIndex", 1)
                component.select_option(index=0)
            print("PASS Structure menu", scheme, "forced colors", forced,
                  "options", opts.count(), "minimum contrast", round(lowest,2))
    finally:
        root.evaluate("(e,s)=>e.style.colorScheme=s", original)
        page.emulate_media(color_scheme="no-preference", forced_colors="none")
        case.select_option(previous)
