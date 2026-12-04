from pathlib import Path
from playwright.sync_api import sync_playwright

PROFILE = Path("auth/browser_profile")
PROMPT = ("Create a sophisticated Baroque oil-painting-inspired cinematic scene in a 17th-century "
          "European palace corridor. A solitary aristocratic figure stands in the foreground, his face "
          "partially obscured by deep architectural shadow. Vertical 9:16 composition. No text, no watermark.")

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE), headless=False,
        viewport={"width":1280,"height":900},
        args=["--disable-blink-features=AutomationControlled"],
    )
    page = ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto("https://perchance.org/ai-photo-generator", wait_until="domcontentloaded", timeout=60000)
    page.wait_for_timeout(4000)
    gf = None
    for f in page.frames:
        if f is not page.main_frame and "perchance.org" in f.url and "ai-photo" in f.url:
            try:
                if f.get_by_role("button", name="✨ generate").count() > 0:
                    gf = f; break
            except Exception: pass
    if gf is None:
        print("NO FRAME"); ctx.close(); raise SystemExit
    desc = gf.locator("textarea").nth(1)
    desc.fill(PROMPT)
    try:
        gf.locator("select").nth(0).select_option(label="Oil Painting - Old")
        print("style set ok")
    except Exception as e:
        print("style err", e)
    gf.get_by_role("button", name="✨ generate").click()
    print("clicked generate")
    page.wait_for_timeout(45000)
    # examine iframes
    imgs = gf.locator("iframe")
    print("iframe count", imgs.count())
    for i in range(imgs.count()):
        try:
            inner = imgs.nth(i).content_frame()
            src = inner.locator("main img").first.get_attribute("src") if inner else None
            print("  ifr", i, "src?", (src or "")[:40] if src else None)
        except Exception as e:
            print("  ifr", i, "err", e)
    ctx.close()
