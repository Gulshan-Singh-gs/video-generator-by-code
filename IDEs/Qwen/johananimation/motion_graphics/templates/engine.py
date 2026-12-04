"""Per-template drawing. Each function returns an RGBA Image with the graphic
drawn on a transparent canvas, or None for the 'minimal'/no-graphics case.

Only supplied content/data is drawn — these functions never invent facts.
"""
from __future__ import annotations

from typing import Callable, Optional

from PIL import Image, ImageDraw

PALETTE = {
    "charcoal": (18, 18, 22, 255),
    "near_black": (10, 10, 14, 255),
    "ivory": (244, 241, 234, 255),
    "muted_gold": (212, 175, 55, 255),
    "steel": (138, 141, 152, 255),
}

_TXT = "ivory"
_ACCENT = "muted_gold"
_MUTED = "steel"
_BG = "near_black"


def _uniq(items) -> list:
    seen = set()
    out = []
    for i in items:
        if i not in seen:
            seen.add(i)
            out.append(i)
    return out


def _solid_alpha(color, alpha=255):
    r, g, b, _ = color
    return (r, g, b, alpha)


def _card(w: int, h: int, alpha: int = 235) -> Image.Image:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=18, fill=_solid_alpha(PALETTE[_BG], alpha))
    d.rectangle([0, 0, 6, h - 1], fill=PALETTE[_ACCENT])  # accent edge
    return img


def _text_image(text: str, font, fill, max_width: int) -> tuple:
    """Draw wrapped text onto a tight transparent image. Returns (img, width, height)."""
    d = ImageDraw.Draw(Image.new("RGBA", (4, 4)))
    # wrap by measuring
    words = text.split()
    lines = []
    cur = ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if d.textlength(trial, font=font) <= max_width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    line_h = font.size + 8
    height = line_h * len(lines) + 8
    width = max(int(d.textlength(line, font=font)) for line in lines) + 16
    img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    dd = ImageDraw.Draw(img)
    y = 4
    for line in lines:
        dd.text((8, y), line, font=font, fill=fill)
        y += line_h
    return img, width, height


def draw_section_title(el, font_fn: Callable, canvas_w: int, canvas_h: int) -> Optional[Image.Image]:
    text = (el.content or "").strip() or " "
    big = font_fn(64)
    img, w, h = _text_image(text, big, PALETTE[_TXT], int(canvas_w * 0.7))
    card = _card(w + 40, h + 40)
    card.paste(img, (20, 20), img)
    return card


def draw_dramatic_reveal(el, font_fn, canvas_w, canvas_h) -> Optional[Image.Image]:
    return draw_section_title(el, font_fn, canvas_w, canvas_h)


def draw_keyword_emphasis(el, font_fn, canvas_w, canvas_h) -> Optional[Image.Image]:
    text = (el.content or "").strip() or " "
    big = font_fn(88)
    img, w, h = _text_image(text, big, PALETTE[_ACCENT], int(canvas_w * 0.8))
    card = _card(w + 48, h + 48, alpha=200)
    card.paste(img, (24, 24), img)
    return card


def draw_historical_date(el, font_fn, canvas_w, canvas_h) -> Optional[Image.Image]:
    data = el.data or {}
    year = str(data.get("year") or data.get("date") or "")
    label = str(data.get("label") or "")
    yfont = font_fn(120)
    yimg, yw, yh = _text_image(year, yfont, PALETTE[_ACCENT], int(canvas_w * 0.8))
    card_w = yw + 56
    card_h = yh + 40
    if label:
        lfont = font_fn(30)
        limg, lw, lh = _text_image(label, lfont, PALETTE[_TXT], int(canvas_w * 0.7))
        card_w = max(card_w, lw + 56)
        card_h += lh + 8
    card = _card(card_w, card_h)
    yy = 20
    card.paste(yimg, ((card_w - yw) // 2, yy), yimg)
    if label:
        yy += yh
        card.paste(limg, ((card_w - lw) // 2, yy + 4), limg)
    return card


def draw_lower_third(el, font_fn, canvas_w, canvas_h) -> Optional[Image.Image]:
    data = el.data or {}
    name = str(data.get("name") or el.content or "")
    role = str(data.get("role") or data.get("place") or data.get("source") or "")
    nfont = font_fn(40)
    nimg, nw, nh = _text_image(name, nfont, PALETTE[_TXT], int(canvas_w * 0.5))
    card_w = nw + 48
    card_h = nh + 32
    if role:
        rfont = font_fn(28)
        rimg, rw, rh = _text_image(role, rfont, PALETTE[_MUTED], int(canvas_w * 0.5))
        card_w = max(card_w, rw + 48)
        card_h += rh + 6
    card = _card(card_w, card_h)
    card.paste(nimg, (24, 16), nimg)
    if role:
        card.paste(rimg, (24, 16 + nh), rimg)
    return card


def draw_timeline(el, font_fn, canvas_w, canvas_h) -> Optional[Image.Image]:
    items = [i for i in (el.data or {}).get("items", []) if isinstance(i, str)]
    if not items:
        return None
    font = font_fn(24)
    card_w = int(canvas_w * 0.8)
    marker = 36
    row = 40
    card_h = marker + row * len(items) + 24
    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    d.line([24, marker, card_w - 24, marker], fill=PALETTE[_MUTED], width=3)
    y = marker
    for i, label in enumerate(items):
        d.ellipse([24 - 6, y - 6, 24 + 6, y + 6], fill=PALETTE[_ACCENT])
        limg, lw, lh = _text_image(label, font, PALETTE[_TXT], card_w - 60)
        card.paste(limg, (48, y - lh // 2), limg)
        y += row
    return card


def draw_infographic(el, font_fn, canvas_w, canvas_h) -> Optional[Image.Image]:
    bars = el.data.get("bars", [])
    if not isinstance(bars, list) or not bars:
        return None
    font = font_fn(22)
    vfont = font_fn(30)
    W = int(canvas_w * 0.7)
    n = len(bars)
    gap = 24
    bw = (W - gap * (n - 1)) // max(1, n)
    _H = 260
    baseline = _H - 20
    max_v = 1.0
    vals = []
    for b in bars:
        try:
            v = float(b.get("value", 0) if isinstance(b, dict) else b)
        except (TypeError, ValueError):
            v = 0.0
        vals.append(v)
    if vals:
        max_v = max(max_v, max(vals))
    card_w = W + 60
    card_h = _H + 70
    card = Image.new("RGBA", (card_w, card_h), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    x = 30
    for i, b in enumerate(bars):
        label = b.get("label", "") if isinstance(b, dict) else ""
        v = vals[i]
        h = int((v / max_v) * (baseline - 40))
        d.rounded_rectangle([x, baseline - h, x + bw, baseline], radius=6, fill=PALETTE[_ACCENT])
        # value label
        vimg, vw, vh = _text_image(f"{v:g}", vfont, PALETTE[_TXT], bw)
        card.paste(vimg, (x + (bw - vw) // 2, baseline - h - vh - 4), vimg)
        if label:
            limg, lw, lh = _text_image(str(label), font, PALETTE[_MUTED], bw)
            card.paste(limg, (x + (bw - lw) // 2, baseline + 8), limg)
        x += bw + gap
    return card


def draw_diagram(el, font_fn, canvas_w, canvas_h) -> Optional[Image.Image]:
    nodes = el.data.get("nodes", [])
    edges = el.data.get("edges", [])
    if not nodes:
        return None
    font = font_fn(24)
    n = len(nodes)
    W = int(canvas_w * 0.8)
    box_w = min(200, int(W / max(1, n)))
    box_h = 64
    spacing = 28
    total_w = n * box_w + (n - 1) * spacing
    card = Image.new("RGBA", (total_w + 40, box_h + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(card)
    x = 20
    y = 20

    def node_img(label: str) -> Image.Image:
        nim, nw, nh = _text_image(label, font, PALETTE[_TXT], box_w - 16)
        box = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
        dd = ImageDraw.Draw(box)
        dd.rounded_rectangle([0, 0, box_w - 1, box_h - 1], radius=10, fill=_solid_alpha(PALETTE[_BG], 235), outline=PALETTE[_ACCENT], width=2)
        box.paste(nim, ((box_w - nw) // 2, (box_h - nh) // 2), nim)
        return box

    boxes = [node_img(str(n)) for n in nodes]
    for i, box in enumerate(boxes):
        card.paste(box, (x, y), box)
        x += box_w + spacing
    # arrows between boxes
    ax = 20 + box_w
    for i in range(len(boxes) - 1):
        cx = ax + spacing // 2
        cy = y + box_h // 2
        if i < len(edges):
            pass  # drawn simply
        d.line([ax, cy, ax + spacing, cy], fill=PALETTE[_MUTED], width=2)
        d.polygon([(ax + spacing, cy), (ax + spacing - 10, cy - 6), (ax + spacing - 10, cy + 6)], fill=PALETTE[_MUTED])
        ax += box_w + spacing
    return card


_TEMPLATE_DRAWERS = {
    "dramatic_reveal": draw_dramatic_reveal,
    "keyword_emphasis": draw_keyword_emphasis,
    "historical_date": draw_historical_date,
    "lower_third": draw_lower_third,
    "section_title": draw_section_title,
    "timeline": draw_timeline,
    "infographic": draw_infographic,
    "diagram": draw_diagram,
}


def draw_template(template: str, el, font_fn, canvas_w: int, canvas_h: int) -> Optional[Image.Image]:
    drawer = _TEMPLATE_DRAWERS.get(template)
    if drawer is None:
        return None  # minimal / unknown -> nothing
    return drawer(el, font_fn, canvas_w, canvas_h)
