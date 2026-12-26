import sys, json, urllib.request
from playwright.sync_api import sync_playwright
BASE = "http://localhost:8003"
tag = sys.argv[1]
data = json.load(urllib.request.urlopen(f"{BASE}/api/overlay-starters", timeout=120))
for st in data.get("starters", []):
    if st["id"] in ("starter-library-flags", "starter-awards-season-oscars"):
        req = urllib.request.Request(f"{BASE}/api/overlay-starters/{st['id']}/install", method="POST")
        print(st["id"], urllib.request.urlopen(req, timeout=120).status)
if tag == "before":
    sys.exit(0)
with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1600, "height": 1000}, color_scheme="dark", device_scale_factor=1)
    pg = ctx.new_page()
    pg.goto(BASE + "/overlays", wait_until="networkidle")
    pg.wait_for_timeout(1500)
    pg.locator(".config-item", has_text="Library flags").get_by_role("button", name="Edit").click()
    pg.wait_for_selector(".element-card", timeout=20000)
    pg.wait_for_timeout(2500)
    card = pg.locator(".element-card").filter(has_text="Leaving").first
    if "element-collapsed" in (card.get_attribute("class") or ""):
        card.locator(".element-header").click()
    pg.wait_for_timeout(500)
    card.locator(".el-tabs button", has_text="Position").click()
    pg.wait_for_timeout(1500)
    card.scroll_into_view_if_needed()
    pg.screenshot(path="shot-after-queue-editor.png")
    card.locator(".q").screenshot(path="shot-after-queue-close.png")
    b.close()
print("ok")
