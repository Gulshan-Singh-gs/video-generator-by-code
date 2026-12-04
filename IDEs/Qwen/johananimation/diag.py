import json
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width":1280,"height":900})
    page.goto("https://perchance.org/ai-photo-generator", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(5000)
    print("URL:", page.url)
    print("TITLE:", page.title())
    # list all frames
    print("== frames ==")
    for f in page.frames:
        print(" frame url startswith", f.url[:80])
    # dump body text
    body = page.evaluate("() => document.body ? document.body.innerText.slice(0,600) : 'NOBODY'")
    print("== body preview ==")
    print(body)
    browser.close()
