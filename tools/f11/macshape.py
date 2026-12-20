"""A macOS-style folder (the rounded Big Sur look), drawn here from scratch, with a logo or emblem on its front.

Rendered at 1024 px: on a Mac the PNG goes straight to Finder (an ICO stops at 256 px).
Fronts: "light" (white front, brand-colour tab), "solid" (all brand colour), "dark" (dark front with a
brand tint, for dark mode: dark parts of a logo are lifted so they stay readable).
"""

from __future__ import annotations

import io

from PIL import Image, ImageFilter

from . import design

SIZE = 1024
ZONE = (180, 372, 844, 808)          # where a logo may go on the front face (x0, y0, x1, y1)


def _hex(rgb) -> str:
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in rgb)


def mix(color: str, other: str, t: float) -> str:
    a, b = design.parse_color(color), design.parse_color(other)
    return _hex([x + (y - x) * t for x, y in zip(a, b)])


def lighten(color: str, t: float) -> str:
    return mix(color, "#FFFFFF", t)


def darken(color: str, t: float) -> str:
    return mix(color, "#000000", t)


def brightness(color: str) -> float:
    r, g, b = design.parse_color(color)
    return 0.299 * r + 0.587 * g + 0.114 * b


def folder_svg(back_top: str, back_bottom: str, front_stops: list[tuple[float, str]]) -> str:
    stops = "".join(f'<stop offset="{o}" stop-color="{c}"/>' for o, c in front_stops)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{SIZE}" height="{SIZE}" viewBox="0 0 1024 1024">
<defs>
 <linearGradient id="b" x1="0" y1="170" x2="0" y2="830" gradientUnits="userSpaceOnUse"><stop stop-color="{back_top}"/><stop offset="1" stop-color="{back_bottom}"/></linearGradient>
 <linearGradient id="f" x1="0" y1="300" x2="0" y2="864" gradientUnits="userSpaceOnUse">{stops}</linearGradient>
 <linearGradient id="hl" x1="0" y1="300" x2="0" y2="330" gradientUnits="userSpaceOnUse"><stop stop-color="#FFFFFF" stop-opacity=".55"/><stop offset="1" stop-color="#FFFFFF" stop-opacity="0"/></linearGradient>
 <filter id="sh" x="-10%" y="-10%" width="120%" height="130%"><feGaussianBlur in="SourceAlpha" stdDeviation="14"/><feOffset dy="14"/><feComponentTransfer><feFuncA type="linear" slope=".28"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
 <filter id="fs" x="-10%" y="-10%" width="120%" height="130%"><feGaussianBlur in="SourceAlpha" stdDeviation="7"/><feOffset dy="-3"/><feComponentTransfer><feFuncA type="linear" slope=".22"/></feComponentTransfer><feMerge><feMergeNode/><feMergeNode in="SourceGraphic"/></feMerge></filter>
</defs>
<g filter="url(#sh)">
 <path d="M150 172H366C392 172 408 182 424 200L448 228C458 240 470 244 486 244H874Q930 244 930 300V786Q930 842 874 842H150Q94 842 94 786V228Q94 172 150 172Z" fill="url(#b)"/>
 <g filter="url(#fs)"><path d="M150 300H874Q930 300 930 356V808Q930 864 874 864H150Q94 864 94 808V356Q94 300 150 300Z" fill="url(#f)"/></g>
 <path d="M150 300H874Q930 300 930 356V364Q930 312 874 312H150Q94 312 94 364V356Q94 300 150 300Z" fill="url(#hl)"/>
</g>
</svg>'''


def colours(color: str, front: str, front_colors: list[str] | None = None, back_color: str | None = None) -> tuple:
    """(back_top, back_bottom, front_stops) for a front kind. front_colors overrides the front gradient."""
    if front == "light":
        back, stops = (lighten(color, .12), darken(color, .12)), [(0, "#FFFFFF"), (1, lighten(color, .86))]
    elif front == "dark":
        back, stops = (lighten(color, .06), darken(color, .22)), [(0, mix("#3C3C40", color, .12)), (1, mix("#242427", color, .07))]
    elif front == "solid":
        if brightness(color) < 85:                     # very dark folders stay clear of a dark desktop
            back, stops = (darken(color, .08), darken(color, .18)), [(0, lighten(color, .12)), (1, color)]
        else:
            back, stops = (darken(color, .30), darken(color, .42)), [(0, lighten(color, .10)), (1, darken(color, .06))]
    else:
        raise ValueError(f"unknown front {front!r}")
    if back_color:
        back = (lighten(back_color, .06), darken(back_color, .14))
    if front_colors:
        n = len(front_colors)
        stops = [(0 if n == 1 else i / (n - 1), c) for i, c in enumerate(front_colors)]
    return back[0], back[1], stops


def folder_image(color: str, front: str = "light", size: int = SIZE, front_colors=None, back_color=None) -> Image.Image:
    import resvg_py
    bt, bb, stops = colours(color, front, front_colors, back_color)
    png = resvg_py.svg_to_bytes(svg_string=folder_svg(bt, bb, stops), width=size, height=size)
    return Image.open(io.BytesIO(bytes(png))).convert("RGBA")


def lift_for_dark(img: Image.Image) -> Image.Image:
    """Dark parts of a logo would vanish on a dark front: lift them toward white, keep a hint of their hue."""
    img = img.copy()
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a and (0.299 * r + 0.587 * g + 0.114 * b) < 105:
                px[x, y] = tuple(round(c + (255 - c) * .86) for c in (r, g, b)) + (a,)
    return img


def place(base: Image.Image, logo: Image.Image, scale: float = .80, shadow: bool = False) -> Image.Image:
    """Fit the logo into the front face, centred. scale is the share of the face it may fill."""
    f = base.width / SIZE
    x0, y0, x1, y1 = (v * f for v in ZONE)
    bw, bh = (x1 - x0) * scale, (y1 - y0) * scale
    k = min(bw / logo.width, bh / logo.height)
    w, h = max(1, round(logo.width * k)), max(1, round(logo.height * k))
    lg = logo.resize((w, h), Image.LANCZOS)
    pos = (round(x0 + (x1 - x0 - w) / 2), round(y0 + (y1 - y0 - h) / 2))
    if shadow:
        s = Image.new("RGBA", lg.size, (0, 0, 0, 0))
        s.putalpha(lg.getchannel("A").point(lambda v: round(v * .35)))
        pad = Image.new("RGBA", base.size, (0, 0, 0, 0))
        pad.alpha_composite(s, (pos[0], pos[1] + round(8 * f)))
        base.alpha_composite(pad.filter(ImageFilter.GaussianBlur(10 * f)))
    base.alpha_composite(lg, pos)
    return base


def compose(logo: Image.Image | None, color: str, front: str = "light", size: int = SIZE,
            scale: float = .80, front_colors=None, back_color=None) -> Image.Image:
    base = folder_image(color, front, size, front_colors, back_color)
    if logo is None:
        return base
    if front == "dark" and not front_colors:
        logo = lift_for_dark(logo)
    return place(base, logo, scale, shadow=front != "light")
