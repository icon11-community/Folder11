"""Check an icon against the Folder11 contribution rules (README "Icon Specification")."""

from __future__ import annotations

from pathlib import Path

from . import convert, svgsafe
from .design import NAME_RE, SAFE_BOX
from .paths import F11Error

ALPHA_SOLID = 128   # pixels at least this opaque count as content (the soft drop shadow does not)
TOLERANCE = 2       # px of anti-aliasing slack


def lint(svg: Path, check_name: bool = True) -> list[str]:
    issues: list[str] = []
    try:
        text = svg.read_text(encoding="utf-8")
        root = svgsafe.parse(text)
    except (OSError, UnicodeDecodeError, F11Error) as exc:
        return [f"cannot read SVG: {exc}"]
    issues += svgsafe.problems(root)
    try:
        _, _, w, h = svgsafe.view_box(root)
        if abs(w - h) > 0.01:
            issues.append(f"canvas must be 1:1, got {w:g}x{h:g}")
    except F11Error as exc:
        issues.append(str(exc))
    if check_name and not NAME_RE.match(svg.stem):
        issues.append(f"file name {svg.stem!r} should be snake_case with an optional -N variant")
    if not issues:
        img = convert.render_png(svg, 256)
        alpha = img.getchannel("A").point(lambda a: 255 if a >= ALPHA_SOLID else 0)
        bbox = alpha.getbbox()
        if bbox is None:
            issues.append("icon renders empty")
        else:
            x0, y0, x1, y1 = bbox
            l, t, r, b = SAFE_BOX
            if x0 < l - TOLERANCE or y0 < t - TOLERANCE or x1 > r + TOLERANCE or y1 > b + TOLERANCE:
                issues.append(f"content {bbox} goes outside the margins {SAFE_BOX} (left 17, right 15, top 34, bottom 46)")
    return issues
