"""Generate real Perchance AI Photo Generator images for one scene prompt and
SAVE them to disk as actual image files (not screenshots).

Uses the persistent browser profile in headed mode to satisfy Perchance's
anti-bot check, fills the Description textarea, ensures the Art Style dropdown
is "Oil Painting - Old", clicks generate, waits for results, then scans every
frame on the page for real `data:image/*` <img> elements and decodes them to
files.

Usage:
    .venv\\Scripts\\python.exe gen_scene_images.py "<prompt>" <out_dir> [count]
"""
import base64
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

GENERATOR_URL = "https://perchance.org/ai-photo-generator"
PROFILE = Path("auth/browser_profile")
ART_STYLE = "Oil Painting - Old"


def _find_generator_page(page):
    for f in page.frames:
        if "perchance.org" in f.url and "ai-photo-generator" in f.url and f is not page.main_frame:
            try:
                if f.get_by_role("button", name="✨ generate").count() > 0:
                    return f
            except Exception:
                pass
    return None


def _set_art_style(gf) -> None:
    selects = gf.locator("select")
    if selects.count() == 0:
        return
    style = selects.nth(0)
    try:
        cur = style.input_value(timeout=1500)
    except Exception:
        cur = ""
    if ART_STYLE.lower() in cur.lower():
        return
    # try label match first, then option-text match
    try:
        style.select_option(label=ART_STYLE)
        return
    except Exception:
        pass
    try:
        style.select_option(ART_STYLE)
        return
    except Exception:
        pass
    # last resort: set via JS on the matching option
    try:
        gf.evaluate(
            """(sel, label) => {
                const opts = [...sel.options];
                const o = opts.find(x => x.textContent.trim() === label);
                if (o) { sel.value = o.value; sel.dispatchEvent(new Event('change', {bubbles:true})); }
            }""",
            style.element_handle(),
            ART_STYLE,
        )
    except Exception:
        pass


def _collect_data_images(page, n_expected, timeout_ms=100000):
    deadline = time.time() + timeout_ms / 1000.0
    while time.time() < deadline:
        got = []
        for f in page.frames:
            try:
                imgs = f.locator("img[src^='data:image']")
                for i in range(min(imgs.count(), 12)):
                    try:
                        src = imgs.nth(i).get_attribute("src") or ""
                        if src.startswith("data:image") and "," in src:
                            got.append(src.split(",", 1)[1])
                    except Exception:
                        continue
            except Exception:
                continue
        # dedupe preserving order
        seen, uniq = set(), []
        for b in got:
            if b not in seen:
                seen.add(b)
                uniq.append(b)
        if len(uniq) >= n_expected:
            return uniq[:n_expected]
        time.sleep(2.0)
    return uniq[:n_expected]


def generate_scene_images(prompt: str, out_dir: Path, count: int = 3) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE),
            headless=False,
            viewport={"width": 1280, "height": 900},
            args=["--disable-blink-features=AutomationControlled"],
        )
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(GENERATOR_URL, wait_until="domcontentloaded", timeout=60000)
            page.wait_for_timeout(5000)
            gf = _find_generator_page(page)
            if gf is None:
                raise RuntimeError("Could not locate the Perchance generator iframe.")

            desc = None
            for i in range(gf.locator("textarea").count()):
                t = gf.locator("textarea").nth(i)
                try:
                    dn = t.get_attribute("data-name") or ""
                    if t.is_visible(timeout=600) and not dn.startswith("scratchpad"):
                        desc = t
                        break
                except Exception:
                    continue
            if desc is None:
                desc = gf.locator("textarea").nth(1) if gf.locator("textarea").count() > 1 else gf.locator("textarea").first
            desc.fill(prompt)

            _set_art_style(gf)

            try:
                howmany = gf.locator("select").nth(2)
                howmany.select_option(str(count))
            except Exception:
                pass

            gf.get_by_role("button", name="✨ generate").click()
            page.wait_for_timeout(2500)

            payloads = _collect_data_images(page, count)

            written = []
            for i, b64 in enumerate(payloads):
                data = base64.b64decode(b64)
                out = out_dir / f"img_{i}.jpg"
                out.write_bytes(data)
                written.append(out)
            return written
        finally:
            ctx.close()


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("usage: gen_scene_images.py <prompt> <out_dir> [count]")
        sys.exit(2)
    prompt = sys.argv[1]
    out_dir = Path(sys.argv[2])
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    files = generate_scene_images(prompt, out_dir, count)
    for f in files:
        print(f, f.stat().st_size)
