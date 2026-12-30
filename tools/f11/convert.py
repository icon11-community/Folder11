"""SVG -> multi-size Windows ICO. Sizes of 32px and below use the small/ twin when it exists."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

import resvg_py
from PIL import Image

from .paths import F11Error, data_home

SIZES = (16, 20, 24, 32, 48, 64, 256)
SMALL_MAX = 32


def render_png(svg: Path, size: int) -> Image.Image:
    try:
        data = resvg_py.svg_to_bytes(svg_path=str(svg), width=size, height=size)
    except ValueError as exc:
        raise F11Error(f"Could not render {svg.name}: {exc}") from exc
    return Image.open(io.BytesIO(bytes(data))).convert("RGBA")


def build_ico(svg: Path, out: Path, small: Path | None = None, sizes=SIZES) -> Path:
    if not svg.is_file():
        raise F11Error(f"SVG not found: {svg}")
    frames = [render_png(small if (small and s <= SMALL_MAX) else svg, s) for s in sizes]
    out.parent.mkdir(parents=True, exist_ok=True)
    largest = frames[-1]
    largest.save(out, format="ICO", sizes=[(s, s) for s in sizes], append_images=frames[:-1])
    return out


def cache_key(svg: Path, small: Path | None) -> str:
    h = hashlib.sha1(svg.read_bytes())
    if small and small.is_file():
        h.update(small.read_bytes())
    return h.hexdigest()[:12]


def cached_ico(svg: Path, small: Path | None = None, name: str | None = None) -> Path:
    """Build (or reuse) the ICO for an SVG in the per-user cache."""
    name = name or svg.stem
    key = cache_key(svg, small)
    out = data_home() / "ico" / f"{name}.{key}.ico"
    if not out.is_file():
        build_ico(svg, out, small)
    return out


def ico_sizes(path: Path) -> list[int]:
    with Image.open(path) as im:
        return sorted(w for w, _ in im.info.get("sizes", set()))
