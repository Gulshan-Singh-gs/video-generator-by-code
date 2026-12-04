from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE = Path("auth/browser_profile")
with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE), headless=False,
        viewport={"width":1280,"height":900},
        args=["--disable-blink-features=AutomationControlled"],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://perchance.org/ai-photo-generator", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    print("URL:", page.url)
    # find iframes
    for i, f in enumerate(page.frames):
        print("frame", i, f.url[:70])
    # inspect the host iframe content
    frames = [f for f in page.frames if "perchance.org" in f.url and f is not page.main_frame]
    print("host candidates:", len(frames))
    for f in frames:
        try:
            n = f.locator("textarea").count()
            btns = f.locator("button").count()
            print("  frame textareas:", n, "buttons:", btns)
            for b in range(min(btns,8)):
                try:
                    print("     btn:", repr(f.locator("button").nth(b).inner_text(timeout=1500)))
                except Exception:
                    pass
        except Exception as e:
            print("  err", e)
    ctx.close()
