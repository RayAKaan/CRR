"""Capture screenshots of the primary Value Scan customer screens."""
import os
import sys
sys.path.insert(0, "src")
from playwright.sync_api import sync_playwright

BASE = os.environ.get("CRR_BASE_URL", "http://127.0.0.1:8390")
KEY = os.environ.get("CRR_API_KEY", "crr_demo_synthetic_only")
OUT = "H:/CRR/docs/launch/screenshots"
os.makedirs(OUT, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)
    page = browser.new_page(viewport={"width": 1280, "height": 900})
    page.goto(f"{BASE}/workspace/login", timeout=30000)
    page.screenshot(path=f"{OUT}/01-login.png", full_page=True)
    page.fill("input[name='api_key']", KEY)
    page.click("button[type='submit']")
    page.wait_for_load_state("domcontentloaded")
    page.goto(f"{BASE}/workspace/value-scan", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    page.screenshot(path=f"{OUT}/02-value-scan-home.png", full_page=True)
    page.goto(f"{BASE}/workspace/value-scan/new", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    page.screenshot(path=f"{OUT}/03-new-scan-input.png", full_page=True)
    page.click("form[action='/workspace/value-scan/sample'] button") if False else None
    page.goto(f"{BASE}/workspace/value-scan", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    page.click("form[action='/workspace/value-scan/sample'] button")
    page.wait_for_load_state("domcontentloaded")
    page.screenshot(path=f"{OUT}/04-results.png", full_page=True)
    scan_id = page.url.rstrip("/").split("/")[-1]
    page.goto(f"{BASE}/workspace/value-scan/{scan_id}/sensitivity?freight_per_lot=2700", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    page.screenshot(path=f"{OUT}/05-sensitivity.png", full_page=True)
    page.goto(f"{BASE}/workspace/value-scan/{scan_id}/report", timeout=30000)
    page.wait_for_load_state("domcontentloaded")
    page.screenshot(path=f"{OUT}/06-report.png", full_page=True)
    browser.close()
print("screenshots written to", OUT)
for f in sorted(os.listdir(OUT)):
    print(" ", f, os.path.getsize(os.path.join(OUT, f)), "bytes")
