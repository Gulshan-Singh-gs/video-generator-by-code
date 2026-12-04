import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE = Path("auth/browser_profile")
use_profile = "--profile" in sys.argv

with sync_playwright() as p:
    if use_profile:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE),
            headless=False,
            viewport={"width":1280,"height":900},
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
    else:
        browser = p.chromium.launch(headless=False, args=["--disable-blink-features=AutomationControlled"])
        page = browser.new_page(viewport={"width":1280,"height":900})
    page.goto("https://perchance.org/ai-photo-generator", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(6000)
    print("URL:", page.url)
    print("TITLE:", page.title())
    body = page.evaluate("() => document.body ? document.body.innerText.slice(0,300) : 'NOBODY'")
    print("BODY:", body.replace("\n"," | ")[:300])
    if use_profile:
        ctx.close()
    else:
        browser.close()
