"""Browser checks (needs: pip install playwright && playwright install chromium).
Start the fake-AI server first:  python tests/fake_ai_server.py"""
import sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:5056"
fails = []
def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: fails.append(name)

with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1100, "height": 900})
    errors = []
    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errors.append(str(e)))
    pg.goto(BASE)
    check("page title", pg.title() == "Kazakhstan Trip Planner")
    check("plan card hidden at start", not pg.is_visible("#plan-card"))

    pg.select_option("#city", "Almaty"); pg.select_option("#days", "2")
    pg.check('input[value="nature"]', force=True); pg.check('input[value="active"]', force=True)
    pg.click("#plan-btn"); pg.wait_for_selector("#plan-card:not(.hidden)")
    check("AI plan note", "Suggested by AI" in pg.inner_text("#source-note"))
    check("2 day cards", pg.locator(".day").count() == 2)
    check("6 stops", pg.locator(".stop").count() == 6)
    check("save disabled before confirm", pg.is_disabled("#save-btn"))
    pg.screenshot(path="/tmp/trip_plan.png", full_page=True)

    pg.fill(".stop-name >> nth=0", "My own place")
    pg.locator(".rm").nth(1).click()
    check("stop removed", pg.locator(".stop").count() == 5)
    pg.check("#confirm"); check("save enabled after confirm", pg.is_enabled("#save-btn"))
    pg.fill(".stop-note >> nth=0", "Edited note")
    check("confirm cleared by edit", not pg.is_checked("#confirm"))
    check("save disabled after edit", pg.is_disabled("#save-btn"))
    pg.check("#confirm")

    pg.select_option("#budget", "low")
    check("stale note shown", pg.is_visible("#stale-note"))
    check("save disabled when stale", pg.is_disabled("#save-btn"))
    check("confirm cleared when form changes", not pg.is_checked("#confirm"))
    pg.select_option("#budget", "medium")
    check("stale note gone when form restored", not pg.is_visible("#stale-note"))
    pg.check("#confirm"); pg.click("#save-btn")
    pg.wait_for_selector("#save-msg.ok")
    check("saved message", "TRIP-001" in pg.inner_text("#save-msg"))
    check("trip listed", pg.locator(".trip").count() == 1)
    pg.click(".trip summary")
    check("edited name saved", "My own place" in pg.inner_text(".trip"))

    pg.fill("#notes", "OUTAGE please"); pg.click("#plan-btn")
    pg.locator("#source-note", has_text="built-in").wait_for()
    check("outage shows built-in notice", "warn" in pg.get_attribute("#source-note", "class"))
    pg.screenshot(path="/tmp/trip_builtin.png", full_page=True)

    pg.fill("#notes", "PRICE please"); pg.click("#plan-btn")
    pg.locator("#source-note", has_text="rejected").wait_for()
    check("price answer rejected", True)

    pg.fill("#notes", "SLOW"); pg.click("#plan-btn")
    pg.select_option("#days", "3")  # change while waiting
    pg.wait_for_timeout(2200)
    check("old answer ignored after form change", pg.locator(".day").count() == 2 or pg.locator(".day").count() == 0)
    check("button re-enabled", pg.is_enabled("#plan-btn"))
    pg.click("#plan-btn"); pg.locator(".day").nth(2).wait_for(timeout=8000)
    check("3 day plan after re-plan", True)

    pg.click(".trip .del"); pg.wait_for_selector(".empty")
    check("trip deleted", pg.locator(".trip").count() == 0)

    pg2 = b.new_page(viewport={"width": 390, "height": 800})
    pg2.goto(BASE); pg2.click("#plan-btn"); pg2.wait_for_selector("#plan-card:not(.hidden)")
    overflow = pg2.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth")
    check("no horizontal scroll on phone", not overflow)
    pg2.screenshot(path="/tmp/trip_mobile.png", full_page=False)
    check("no console errors", not errors)
    if errors: print(errors)
    b.close()
print("FAILED:" if fails else "ALL OK", fails)
sys.exit(1 if fails else 0)
