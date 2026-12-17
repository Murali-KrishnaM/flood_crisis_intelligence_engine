"""End-to-end local dashboard checks using the existing Playwright installation."""
import threading
from urllib.parse import urlparse

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import app


def check_observation_quality(page, dates):
    def select_day(day):
        page.locator("#slider").evaluate(
            "(slider, i) => {slider.value=i; slider.dispatchEvent(new Event('input'));}", dates.index(day))
        expect(page.locator("#replay-date")).to_have_text(day)

    select_day("2023-02-07")
    expect(page.locator("#stations")).to_contain_text("Excluded negative daily value (-0.2)")
    select_day("2023-04-07")
    expect(page.locator("#reservoirs")).to_contain_text("Water level withheld")
    expect(page.locator("#reservoirs")).not_to_contain_text("1947.")
    select_day("2023-12-05")
    page.locator("#reservoir-cutoff").fill("12:00")
    expect(page.locator("#reservoirs .quality-note")).to_have_count(4)
    expect(page.locator("#reservoirs")).to_contain_text("12:00 PM")
    page.locator("#day-end").click()
    expect(page.locator("#reservoirs .res-row")).to_have_count(5)
    expect(page.locator("#reservoirs .quality-note")).to_have_count(0)
    expect(page.locator("#reservoir-cutoff")).to_have_value("")


def test_dashboard_profiles(monkeypatch):
    monkeypatch.delenv("CIE_TRIGGER_PROFILE", raising=False)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    errors = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(args=[
                "--disable-background-networking", "--no-proxy-server",
                "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1",
            ])
            context = browser.new_context(service_workers="block")
            page = context.new_page()
            page.on("pageerror", lambda exc: errors.append(str(exc)))
            page.on("console", lambda msg: errors.append(msg.text) if msg.type == "error" else None)

            def local_only(route):
                request = urlparse(route.request.url)
                if request.scheme == "http" and request.netloc == urlparse(base).netloc:
                    route.continue_()
                else:
                    errors.append("External request")
                    route.abort()

            context.route("**/*", local_only)
            page.on("websocket", lambda _: errors.append("Unexpected WebSocket"))
            for query, profile, labels, state in [
                ("", "phase1_demo_v1", ["HIGH 0.10", "TRIGGER 0.15", "CRITICAL 0.18"], "ACTIVE"),
                ("?profile=legacy_trigger_v1", "legacy_trigger_v1",
                 ["HIGH 0.70", "TRIGGER 0.70", "CRITICAL 0.85"], "CLEAR"),
            ]:
                page.goto(base + "/" + query, wait_until="networkidle")
                expect(page.locator("#trigger-config")).to_contain_text(profile)
                expect(page.locator(".meter-labels span")).to_have_text(labels)
                expect(page.locator("#risk-chart svg")).to_be_visible()
                dates = page.request.get(base + "/api/replay" + query).json()["dates"]
                index = dates.index("2024-10-13")
                page.locator("#slider").evaluate(
                    "(slider, i) => {slider.value=i; slider.dispatchEvent(new Event('input'));}", index)
                expect(page.locator("#replay-date")).to_have_text("2024-10-13")
                expect(page.locator("#trigger-state")).to_have_text(state)
                expect(page.locator("#streak")).to_have_text("3 / 3 days" if state == "ACTIVE" else "0 / 3 days")
                if state == "ACTIVE":
                    page.locator("#demo-event").click()
                    expect(page.locator("#replay-date")).to_have_text("2022-11-04")
                    check_observation_quality(page, dates)
            page.goto(base + "/?profile=missing", wait_until="networkidle")
            expect(page.locator("#trigger-state")).to_have_text("DEGRADED")
            expect(page.locator("#demo-event")).to_be_disabled()
            expect(page.locator(".meter-labels span")).to_have_count(0)
            expect(page.locator("#pipeline")).to_contain_text("DEGRADED")
            expect(page.locator("#rain-chart svg")).to_be_visible()
            browser.close()
    finally:
        server.shutdown()
        server.server_close()
        thread.join()
    assert not errors
