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
    page.wait_for_timeout(5000)
    print("URL:", page.url)
    for i, f in enumerate(page.frames):
        print("frame", i, f.url[:80])
    # find generator frame
    gf = None
    for f in page.frames:
        if f is page.main_frame:
            continue
        try:
            nbtn = f.get_by_role("button", name="✨ generate").count()
        except Exception:
            nbtn = -1
        print("  cand", f.url[:60], "genbtn", nbtn)
        if nbtn > 0:
            gf = f
    if gf is None:
        print("NO GENERATOR FRAME")
    else:
        print("USING FRAME", gf.url[:60])
        print("textareas", gf.locator("textarea").count())
        for i in range(gf.locator("textarea").count()):
            t = gf.locator("textarea").nth(i)
            try:
                print("  ta", i, "visible", t.is_visible(timeout=800), "data-name", t.get_attribute("data-name"), "placeholder", (t.get_attribute("placeholder") or "")[:40])
            except Exception as e:
                print("  ta", i, "err", e)
        # selects
        for i in range(gf.locator("select").count()):
            s = gf.locator("select").nth(i)
            try:
                val = s.input_value()
                opts = s.locator("option").count()
                print("  select", i, "value", val, "options", opts)
            except Exception as e:
                print("  select", i, "err", e)
    ctx.close()
