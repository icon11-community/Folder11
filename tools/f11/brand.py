"""Brand icons: a project's own logo on a Folder11 folder in the brand's colour.

Style (the one used for client project folders): the back tab in the brand colour, the front
almost white with a light brand tint, the logo in its real colours on the front.
Logos can be SVG, PNG/JPG/WebP, or PDF/AI (PDF and AI need the optional `pypdfium2` package).
"""

from __future__ import annotations

import hashlib
import io
import re
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

from . import convert, design
from .paths import F11Error, data_home

LOGO_TYPES = (".svg", ".png", ".jpg", ".jpeg", ".webp", ".pdf", ".ai")
LOGO_WORDS = ("logo", "شعار", "لوجو", "brand", "symbol", "icon", "favicon", "mark")
MAX_PIXELS = 40_000_000


def _render(path: Path, size: int = 1200) -> Image.Image:
    ext = path.suffix.lower()
    if ext == ".svg":
        import resvg_py
        png = resvg_py.svg_to_bytes(svg_path=str(path), width=size)
        return Image.open(io.BytesIO(bytes(png))).convert("RGBA")
    if ext in (".pdf", ".ai"):                                # .ai files saved with PDF compatibility
        try:
            import pypdfium2 as pdfium
        except ImportError as exc:
            raise F11Error('PDF and AI logos need pypdfium2: pip install "f11[pdf]" (or use an SVG/PNG logo).') from exc
        try:
            doc = pdfium.PdfDocument(str(path))
            page = doc[0]
            w, h = page.get_size()
            img = page.render(scale=size / max(w, h), fill_color=(0, 0, 0, 0)).to_pil().convert("RGBA")
            doc.close()
            return img
        except pdfium.PdfiumError as exc:
            raise F11Error(f"Can't read {path.name} as PDF (an .ai file must be saved with 'Create PDF Compatible File').") from exc
    if ext in (".png", ".jpg", ".jpeg", ".webp"):
        Image.MAX_IMAGE_PIXELS = MAX_PIXELS
        return Image.open(path).convert("RGBA")
    raise F11Error(f"Unsupported logo type {ext}; use one of {', '.join(LOGO_TYPES)}.")


def _trim(img: Image.Image) -> Image.Image:
    bbox = img.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
    return img.crop(bbox) if bbox else img


def load_logo(path: Path, crop: tuple[float, float, float, float] | None = None,
              clear_background: bool = False, recolor: str | None = None) -> Image.Image:
    """The logo as a trimmed RGBA image. A solid white page background becomes transparent."""
    path = Path(path).expanduser()
    if not path.is_file():
        raise F11Error(f"Logo file not found: {path}")
    img = _render(path)
    if crop:
        w, h = img.size
        x0, y0, x1, y1 = crop
        if not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
            raise F11Error("crop must be four fractions 0-1: left, top, right, bottom.")
        img = img.crop((int(x0 * w), int(y0 * h), int(x1 * w), int(y1 * h)))
    if clear_background:                                     # any flat background colour, from the corners
        img = _flood_clear(img)
    elif img.getchannel("A").getextrema()[0] == 255:        # opaque: drop a white background
        r, g, b, _ = img.split()
        darkest = ImageChops.darker(ImageChops.darker(r, g), b)
        img.putalpha(darkest.point(lambda v: 0 if v > 235 else 255))
    if recolor:
        a = img.getchannel("A")
        img = Image.new("RGBA", img.size, design.parse_color(recolor) + (255,))
        img.putalpha(a)
    img = _trim(img)
    if img.width < 4 or img.height < 4:
        raise F11Error(f"Nothing visible in {path.name} (after crop/background removal).")
    return img


def _flood_clear(img: Image.Image) -> Image.Image:
    img = img.copy()
    w, h = img.size
    for xy in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if img.getpixel(xy)[3] > 0:                          # fill the background with transparent
            ImageDraw.floodfill(img, xy, (0, 0, 0, 0), thresh=60)
    return img


def dominant_color(img: Image.Image) -> str:
    """The most common saturated colour of a logo (falls back to its darkest common colour)."""
    small = img.copy()
    small.thumbnail((96, 96))
    counts: dict[tuple[int, int, int], int] = {}
    for r, g, b, a in getattr(small, "get_flattened_data", small.getdata)():
        if a < 200:
            continue
        key = (r // 24 * 24 + 12, g // 24 * 24 + 12, b // 24 * 24 + 12)
        sat = max(key) - min(key)
        weight = 3 if sat > 60 else 1
        if max(key) > 235 and sat < 30:                       # near white: ignore
            continue
        counts[key] = counts.get(key, 0) + weight
    if not counts:
        return "#3A3F45"
    r, g, b = max(counts, key=counts.get)
    return f"#{min(r, 255):02X}{min(g, 255):02X}{min(b, 255):02X}"


def _tint(color: str, t: float) -> str:
    r, g, b = design.parse_color(color)
    return "#%02X%02X%02X" % tuple(round(255 + (c - 255) * t) for c in (r, g, b))


def folder_image(color: str, size: int, style: str = "light") -> Image.Image:
    import resvg_py
    svg = design.compose(None, color, small=size <= 32)
    if style == "light":
        svg = re.sub(r'(<linearGradient id="f11-front"[^>]*>)\s*<stop[^>]*/>\s*<stop[^>]*/>',
                     lambda m: m.group(1) + f'<stop stop-color="#FFFFFF"/>'
                                            f'<stop offset="1" stop-color="{_tint(color, 0.18)}"/>', svg)
    png = resvg_py.svg_to_bytes(svg_string=svg, width=size, height=size)
    return Image.open(io.BytesIO(bytes(png))).convert("RGBA")


def compose_icon(logo: Image.Image, color: str, size: int, style: str = "light") -> Image.Image:
    base = folder_image(color, size, style)
    s = size / 256
    x0, y0, x1, y1 = 38 * s, 92 * s, 218 * s, 194 * s         # front face, with margins
    bw, bh = x1 - x0, y1 - y0
    k = min(bw / logo.width, bh / logo.height)
    w, h = max(1, round(logo.width * k)), max(1, round(logo.height * k))
    base.alpha_composite(logo.resize((w, h), Image.LANCZOS), (round(x0 + (bw - w) / 2), round(y0 + (bh - h) / 2)))
    return base


def build(logo_path: str | Path, color: str | None = None, style: str = "light",
          crop=None, clear_background: bool = False, recolor: str | None = None) -> dict:
    """Make the ICO (cached by content). Returns ico path, the colour used and a 256 px preview path."""
    if style not in ("light", "solid"):
        raise F11Error("style must be 'light' (white front, coloured tab) or 'solid' (all brand colour).")
    logo_path = Path(logo_path).expanduser().resolve()
    logo = load_logo(logo_path, tuple(crop) if crop else None, clear_background, recolor)
    if style == "solid" and not recolor:                     # a white logo reads best on a solid colour
        a = logo.getchannel("A")
        logo = Image.new("RGBA", logo.size, (255, 255, 255, 255))
        logo.putalpha(a)
    used = color or dominant_color(load_logo(logo_path, tuple(crop) if crop else None, clear_background))
    design.parse_color(used)
    frames = [compose_icon(logo, used, n, style) for n in convert.SIZES]
    key = hashlib.sha1(logo_path.read_bytes() + repr((used, style, crop, clear_background, recolor)).encode()).hexdigest()[:12]
    out = data_home() / "brand"
    out.mkdir(parents=True, exist_ok=True)
    ico = out / f"brand-{key}.ico"
    frames[-1].save(ico, sizes=[(n, n) for n in convert.SIZES], append_images=frames[:-1])
    preview = out / f"brand-{key}.png"
    frames[-1].save(preview)
    return {"ico": str(ico), "preview": str(preview), "color": used}


def find_logos(folder: str | Path, limit: int = 15) -> list[dict]:
    """Likely logo files inside a project folder, best first (by name, type and depth)."""
    root = Path(folder).expanduser().resolve()
    if not root.is_dir():
        raise F11Error(f"Not a folder: {root}")
    found = []
    for p in root.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in LOGO_TYPES or p.name.startswith("."):
            continue
        rel = p.relative_to(root)
        depth = len(rel.parts) - 1
        if depth > 4:
            continue
        name = p.stem.lower()
        score = 0.0
        score += 40 if any(w in name for w in LOGO_WORDS) else 0
        score += 15 if any(w in str(rel.parent).lower() for w in ("logo", "شعار", "brand", "svg")) else 0
        score += {".svg": 20, ".ai": 14, ".pdf": 8, ".png": 10}.get(p.suffix.lower(), 0)
        score -= depth * 4
        score -= 10 if any(w in name for w in ("mockup", "guideline", "artboard", "untitled", "copy")) else 0
        size = p.stat().st_size
        score -= 15 if size > 20_000_000 else 0
        found.append({"path": str(p), "relative": str(rel), "score": round(score, 1), "bytes": size})
    found.sort(key=lambda f: -f["score"])
    return found[:limit]
