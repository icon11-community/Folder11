"""Compose a new Folder11 icon: the shared Windows 11 folder shape + an emblem on its front.

The AI (or a person) only supplies the emblem; the folder itself always comes from here,
so every result keeps the official geometry and margins from the README:
canvas 256, left 17, right 15, bottom 46, back top 34, front top 62.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from . import svgsafe
from .paths import F11Error, data_home, repo_root

BACK = ("M104.425 42.3784C100.056 37.0733 93.5437 34 86.6712 34H29C22.3726 34 17 39.3726 17 46V58.1371V68.2V160"
        "C17 166.627 22.3726 172 29 172H229C235.627 172 241 166.627 241 160V70.1371C241 63.5097 235.627 58.1371 229 "
        "58.1371H117.404L104.425 42.3784Z")
FRONT = ("M92.789 74C97.7642 74 102.605 72.3868 106.586 69.4024L116.459 62H229C235.627 62 241 67.3726 241 74V108V198"
         "C241 204.627 235.627 210 229 210H29C22.3726 210 17 204.627 17 198L17 108V86C17 79.3726 22.3726 74 29 74H87H92.789Z")
SHADOW = ("M92.789 74C97.7642 74 102.605 72.3868 106.586 69.4024L116.459 62H229C235.627 62 241 67.3726 241 74V108V160"
          "C241 166.627 235.627 172 229 172H29C22.3726 172 17 166.627 17 160L17 108V86C17 79.3726 22.3726 74 29 74H87H92.789Z")

# Where the emblem goes on the front face: (x, y, size). Small icons get a larger emblem to stay legible.
EMBLEM_ZONE = (87.0, 98.0, 84.0)
EMBLEM_ZONE_SMALL = (72.0, 88.0, 114.0)
# Content must stay inside these (README margins), drop shadow aside.
SAFE_BOX = (17, 34, 241, 210)

DEFAULT_COLOR = "#F5B731"   # Windows 11 folder yellow
NAME_RE = re.compile(r"^[a-z0-9]+(?:_[a-z0-9]+)*(?:-\d+)?$")

_TEMPLATE = """<svg width="256" height="256" viewBox="0 0 256 256" fill="none" xmlns="http://www.w3.org/2000/svg">
<path fill-rule="evenodd" clip-rule="evenodd" d="{back}" fill="url(#f11-back)"/>
<mask id="f11-mask" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="17" y="34" width="224" height="138">
<path fill-rule="evenodd" clip-rule="evenodd" d="{back}" fill="#000"/>
</mask>
<g mask="url(#f11-mask)">
<g style="mix-blend-mode:multiply" filter="url(#f11-blur)">
<path fill-rule="evenodd" clip-rule="evenodd" d="{shadow}" fill="black" fill-opacity="0.3"/>
</g>
</g>
<g filter="url(#f11-drop)">
<path fill-rule="evenodd" clip-rule="evenodd" d="{front}" fill="url(#f11-front)"/>
</g>
{emblem}
<defs>
<filter id="f11-blur" x="-20" y="25" width="298" height="184" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">
<feGaussianBlur stdDeviation="18.5"/>
</filter>
<filter id="f11-drop" x="13" y="62" width="232" height="156" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">
<feFlood flood-opacity="0" result="bg"/>
<feColorMatrix in="SourceAlpha" type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 127 0" result="a"/>
<feOffset dy="4"/>
<feGaussianBlur stdDeviation="2"/>
<feComposite in2="a" operator="out"/>
<feColorMatrix type="matrix" values="0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0.25 0"/>
<feBlend mode="normal" in2="bg" result="drop"/>
<feBlend mode="normal" in="SourceGraphic" in2="drop"/>
</filter>
<linearGradient id="f11-back" x1="19.4" y1="32.6" x2="140" y2="228.3" gradientUnits="userSpaceOnUse">
<stop stop-color="{back_top}"/><stop offset="1" stop-color="{back_bottom}"/>
</linearGradient>
<linearGradient id="f11-front" x1="19.4" y1="60.5" x2="152.6" y2="262" gradientUnits="userSpaceOnUse">
<stop stop-color="{front_top}"/><stop offset="1" stop-color="{front_bottom}"/>
</linearGradient>
</defs>
</svg>
"""


# ---------------------------------------------------------------- colour

def parse_color(value: str) -> tuple[int, int, int]:
    v = value.strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    if not re.fullmatch(r"[0-9a-fA-F]{6}", v):
        raise F11Error(f"Colour must be a hex value like #3B82F6, got {value!r}")
    return tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _hex(rgb) -> str:
    return "#" + "".join(f"{max(0, min(255, round(c))):02X}" for c in rgb)


def _mix(rgb, other, t: float):
    return tuple(a + (b - a) * t for a, b in zip(rgb, other))


def luminance(rgb) -> float:
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def palette(color: str) -> dict[str, str]:
    rgb = parse_color(color)
    white, black = (255, 255, 255), (0, 0, 0)
    return {
        "front_top": _hex(_mix(rgb, white, 0.30)),
        "front_bottom": _hex(rgb),
        "back_top": _hex(_mix(rgb, black, 0.12)),
        "back_bottom": _hex(_mix(rgb, black, 0.32)),
    }


def default_emblem_color(color: str) -> str:
    rgb = parse_color(color)
    return _hex(_mix(rgb, (0, 0, 0), 0.62)) if luminance(rgb) > 0.45 else "#FFFFFF"


# ---------------------------------------------------------------- emblems

def text_emblem(text: str) -> str:
    """A no-AI emblem: one to three characters (works for Arabic too)."""
    t = text.strip()[:3]
    if not t:
        raise F11Error("Emblem text is empty.")
    size = {1: 72, 2: 54, 3: 40}[len(t)]
    esc = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return (f'<svg viewBox="0 0 100 100" xmlns="http://www.w3.org/2000/svg">'
            f'<text x="50" y="52" text-anchor="middle" dominant-baseline="central" '
            f'font-family="Segoe UI, Tahoma, Arial, sans-serif" font-weight="700" font-size="{size}">{esc}</text></svg>')


def _recolor(root: ET.Element, color: str) -> None:
    """Make an emblem one colour: every painted fill/stroke becomes `color` (none and gradients stay)."""
    for el in root.iter():
        for attr in ("fill", "stroke"):
            v = el.get(attr)
            if v and v.strip().lower() not in ("none", "transparent") and not v.strip().startswith("url("):
                el.set(attr, color)
        style = el.get("style")
        if style:
            el.set("style", re.sub(r"(fill|stroke)\s*:\s*(?!none)[^;]+", lambda m: f"{m.group(1)}:{color}", style))


def _emblem_markup(emblem_svg: str, zone, color: str, uid: str, recolor: bool = False) -> str:
    root = svgsafe.clean_emblem(emblem_svg)
    vx, vy, vw, vh = svgsafe.view_box(root)
    if recolor:
        _recolor(root, color)
    svgsafe.prefix_ids(root, f"{uid}-")
    x, y, size = zone
    inner = "".join(ET.tostring(child, encoding="unicode") for child in root)
    inner = re.sub(r'\sxmlns(:\w+)?="[^"]+"', "", inner)
    inner = inner.replace("ns0:", "").replace("html:", "")
    return (f'<svg x="{x}" y="{y}" width="{size}" height="{size}" viewBox="{vx} {vy} {vw} {vh}" '
            f'preserveAspectRatio="xMidYMid meet" overflow="hidden" fill="{color}">{inner}</svg>')


# ---------------------------------------------------------------- compose

@dataclass
class Design:
    name: str
    svg: str
    small: str


def compose(emblem_svg: str | None, color: str = DEFAULT_COLOR, emblem_color: str | None = None,
            small: bool = False, recolor: bool = False) -> str:
    pal = palette(color)
    emblem = ""
    if emblem_svg:
        zone = EMBLEM_ZONE_SMALL if small else EMBLEM_ZONE
        emblem = _emblem_markup(emblem_svg, zone, emblem_color or default_emblem_color(color), "f11e", recolor)
    return _TEMPLATE.format(back=BACK, front=FRONT, shadow=SHADOW, emblem=emblem, **pal)


def check_name(name: str) -> None:
    if not NAME_RE.match(name):
        raise F11Error(f"Icon name {name!r} must be snake_case with an optional -N variant, e.g. my_folder or my_folder-1.")


def designs_dir() -> Path:
    d = data_home() / "designs"
    (d / "svg").mkdir(parents=True, exist_ok=True)
    (d / "small").mkdir(parents=True, exist_ok=True)
    return d


def target_dirs(to_repo: bool) -> tuple[Path, Path]:
    base = repo_root() if to_repo else designs_dir()
    return base / "svg", base / "small"


def next_free_name(name: str, to_repo: bool) -> str:
    """README rule: never replace an icon; new ones get the next variant number."""
    svg_dir, _ = target_dirs(to_repo)
    existing = {p.stem.lower() for p in svg_dir.glob("*.svg")}
    if to_repo is False:
        existing |= {p.stem.lower() for p in (repo_root() / "svg").glob("*.svg")}
    if name.lower() not in existing:
        return name
    base = re.sub(r"-\d+$", "", name)
    n = 1
    while f"{base}-{n}".lower() in existing:
        n += 1
    return f"{base}-{n}"


def save(name: str, emblem_svg: str | None, color: str = DEFAULT_COLOR, emblem_color: str | None = None,
         to_repo: bool = False, overwrite: bool = False, recolor: bool = False) -> Design:
    check_name(name)
    if not overwrite:
        name = next_free_name(name, to_repo)
    svg_dir, small_dir = target_dirs(to_repo)
    big = compose(emblem_svg, color, emblem_color, recolor=recolor)
    small = compose(emblem_svg, color, emblem_color, small=True, recolor=recolor)
    svg_path, small_path = svg_dir / f"{name}.svg", small_dir / f"{name}.svg"
    svg_path.write_text(big, encoding="utf-8")
    small_path.write_text(small, encoding="utf-8")
    return Design(name=name, svg=str(svg_path), small=str(small_path))
