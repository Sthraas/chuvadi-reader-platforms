"""AT-50 (D-245) on the portal: Arrange's desk ⋯ menu is a bottom sheet on phone and tablet (every item reachable, ≥ 44 px),
and the desktop keeps its menu. Usage: python3 at50_desk_sheet.py <base-url> <chromium|firefox|webkit> <out folder>"""
import sys, time
sys.path.insert(0, "/home/claude/wt-verify/tests/web-e2e")
from pdfs import sign_in_as
from playwright.sync_api import sync_playwright

B, BR, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
SIZES = [("phone", 412, 915), ("phone", 915, 412), ("tablet", 800, 1280), ("tablet", 1280, 800), ("desktop", 1440, 900)]
ITEMS = r"""() => [...document.querySelectorAll('.ph-sheet .desk-menu > button, .desk-menu > button')].filter(e => e.offsetParent).map(e => {
  e.scrollIntoView({block: 'nearest'}); const q = e.getBoundingClientRect(); const cx = q.left + q.width / 2, cy = q.top + q.height / 2;
  const top = document.elementFromPoint(cx, cy); return {t: e.innerText.trim().slice(0, 24), h: Math.round(q.height),
  reach: cy > 0 && cy < innerHeight && cx > 0 && cx < innerWidth && !!top && (top === e || e.contains(top))}; })"""


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'} [{BR}] {name}" + (f" — {detail}" if not ok else ""))


with sync_playwright() as p:
    b = getattr(p, BR).launch()
    for ff, w, h in SIZES:
        touch = ff != "desktop"
        c = b.new_context(viewport={"width": w, "height": h}, has_touch=touch, is_mobile=ff == "phone" and BR != "firefox")
        sign_in_as(c, B, f"at50-{BR}-{ff}-{w}-{int(time.time()) % 100000}"); pg = c.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)[:100]))
        pg.goto(B + "/", wait_until="commit"); pg.wait_for_selector("input[type=file]", state="attached", timeout=30000); pg.wait_for_timeout(1500)
        pg.set_input_files("input[type=file]", "/tmp/corpus/text-13.pdf"); pg.wait_for_selector(".rpage", timeout=60000); pg.wait_for_timeout(1500)
        pg.goto(B + "/bench", wait_until="commit"); pg.wait_for_selector(".desk-more", timeout=30000); pg.wait_for_timeout(1500)
        more = pg.locator(".desk-more").first
        (more.tap() if touch else more.click()); pg.wait_for_timeout(1000)
        sheet = pg.locator(".ph-sheet").locator("visible=true").count()
        items = pg.evaluate(ITEMS); small = [i for i in items if i["h"] < 44]; unreach = [i["t"] for i in items if not i["reach"]]
        pg.screenshot(path=f"{OUT}/at50-{BR}-{ff}-{w}x{h}.png")
        label = f"{ff} {w}×{h}"
        if touch:
            check(f"AT-50 {label}: the desk menu is a bottom sheet", sheet >= 1, f"sheets {sheet}")
            check(f"AT-50 {label}: every item is reachable and ≥ 44 px", items and not unreach and not small, (len(items), unreach, small[:3]))
        else:
            check(f"AT-50 {label}: the desktop keeps its menu (no sheet)", sheet == 0 and len(items) > 0 and not unreach, (sheet, len(items), unreach))
        check(f"AT-50 {label}: no script errors", not errs, errs[:2])
        c.close()
    b.close()
