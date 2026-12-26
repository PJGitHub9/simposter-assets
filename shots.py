import sys, json, urllib.request
from playwright.sync_api import sync_playwright
BASE = "http://localhost:8003"
tag = sys.argv[1]
if tag == "before":
    data = json.load(urllib.request.urlopen(f"{BASE}/api/overlay-starters", timeout=120))
    for st in [x for x in data.get("starters", []) if not x.get("needs_version")][:9]:
        try:
            req = urllib.request.Request(f"{BASE}/api/overlay-starters/{st['id']}/install", method="POST")
            print(st["id"], urllib.request.urlopen(req, timeout=120).status)
        except Exception as e:
            print(st["id"], e)
with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((1440, 900), (2560, 1330), (2000, 1100)):
        ctx = b.new_context(viewport={"width": w, "height": h}, color_scheme="dark", device_scale_factor=1)
        pg = ctx.new_page()
        pg.goto(BASE + "/overlays", wait_until="networkidle")
        pg.wait_for_timeout(2000)
        el = pg.locator(".section-card").nth(0)
        pg.locator(".configs-list").scroll_into_view_if_needed()
        pg.wait_for_timeout(500)
        pg.screenshot(path=f"shot-{tag}-overlays-{w}.png")
        pg.get_by_text("Starter overlays", exact=False).first.click()
        pg.wait_for_selector(".so-card", timeout=20000)
        pg.wait_for_timeout(5000)
        pg.screenshot(path=f"shot-{tag}-starters-{w}.png")
        if tag == "after" and w == 2000:
            pg.locator(".so-tab", has_text="Title cards").click()
            pg.wait_for_timeout(2500)
            pg.screenshot(path="shot-after-starters-cards.png")
            pg.locator(".so-tab", has_text="Thumb art").click()
            pg.wait_for_timeout(1500)
            pg.screenshot(path="shot-after-starters-thumb.png")
        ctx.close()
    ctx2 = b.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark", device_scale_factor=2)
    m = ctx2.new_page()
    m.goto(BASE + "/overlays", wait_until="networkidle")
    m.wait_for_timeout(1500)
    m.locator(".configs-list").scroll_into_view_if_needed()
    m.screenshot(path=f"shot-{tag}-overlays-phone.png")
    m.get_by_text("Starter overlays", exact=False).first.click()
    m.wait_for_selector(".so-card", timeout=20000)
    m.wait_for_timeout(4000)
    m.screenshot(path=f"shot-{tag}-starters-phone.png")
    b.close()
print("ok")
