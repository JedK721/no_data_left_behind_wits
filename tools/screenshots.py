"""Screenshot every dashboard page. Usage: .venv/bin/python tools/screenshots.py [port]  (server must be running)"""
import pathlib
import sys

from playwright.sync_api import sync_playwright

PORT = sys.argv[1] if len(sys.argv) > 1 else "8599"
OUT = pathlib.Path(__file__).resolve().parents[1] / "build" / "screens"
OUT.mkdir(parents=True, exist_ok=True)
PAGES = ["", "spread", "what-if", "university?uni=WITS", "models", "data"]

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1500, "height": 1000})
    for name in PAGES:
        page.goto(f"http://localhost:{PORT}/{name}", wait_until="load")
        page.wait_for_timeout(9000)
        file = OUT / f"{(name.split('?')[0] or 'watch')}.png"
        page.screenshot(path=str(file), full_page=True)
        print("saved", file)
    browser.close()
