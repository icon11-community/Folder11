"""Check and clean SVG that came from someone else (a file or an AI) before we embed or render it."""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from .paths import F11Error

SVG_NS = "http://www.w3.org/2000/svg"
XLINK = "{http://www.w3.org/1999/xlink}href"
FORBIDDEN_TAGS = {"image", "script", "foreignObject", "iframe", "audio", "video", "use_external"}
_ID_REF = re.compile(r"url\(\s*#([^)\s]+)\s*\)")

ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def problems(root: ET.Element) -> list[str]:
    """Reasons this SVG may not be used (rasters, scripts, external links)."""
    out = []
    for el in root.iter():
        name = local(el.tag)
        if name in FORBIDDEN_TAGS:
            out.append(f"<{name}> is not allowed (icons must be pure vector, no scripts)")
        for attr, value in el.attrib.items():
            a = local(attr)
            if re.fullmatch(r"on[a-z]+", a.lower()):
                out.append(f"event attribute {a} is not allowed")
            if a == "href" and not value.startswith("#"):
                out.append(f"external link {value[:40]!r} is not allowed")
            if "data:" in value.replace(" ", ""):
                out.append("embedded data: URI (raster image) is not allowed")
    return sorted(set(out))


def parse(text: str) -> ET.Element:
    if "<!DOCTYPE" in text or "<!ENTITY" in text:
        raise F11Error("SVG with DOCTYPE/ENTITY declarations is not allowed.")
    m = re.search(r"<svg[\s>]", text)
    if not m:
        raise F11Error("No <svg> element found.")
    text = text[m.start():]
    end = text.rfind("</svg>")
    if end != -1:
        text = text[: end + 6]
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise F11Error(f"Invalid SVG: {exc}") from exc
    if local(root.tag) != "svg":
        raise F11Error("Root element is not <svg>.")
    return root


def view_box(root: ET.Element) -> tuple[float, float, float, float]:
    vb = root.get("viewBox")
    if vb:
        parts = [float(x) for x in re.split(r"[\s,]+", vb.strip())]
        if len(parts) == 4 and parts[2] > 0 and parts[3] > 0:
            return tuple(parts)  # type: ignore[return-value]
    try:
        w = float(re.sub(r"[a-z%]+$", "", root.get("width", "")))
        h = float(re.sub(r"[a-z%]+$", "", root.get("height", "")))
        return (0.0, 0.0, w, h)
    except ValueError:
        raise F11Error("SVG needs a viewBox (or numeric width and height).") from None


def prefix_ids(root: ET.Element, prefix: str) -> None:
    """Rename every id (and every reference to it) so two SVGs can share one document."""
    ids = {el.get("id") for el in root.iter() if el.get("id")}
    if not ids:
        return
    for el in root.iter():
        if el.get("id") in ids:
            el.set("id", prefix + el.get("id"))
        for attr, value in list(el.attrib.items()):
            if local(attr) == "href" and value.startswith("#") and value[1:] in ids:
                el.set(attr, "#" + prefix + value[1:])
            elif "url(" in value:
                el.set(attr, _ID_REF.sub(lambda m: f"url(#{prefix}{m.group(1)})" if m.group(1) in ids else m.group(0), value))
        if local(el.tag) == "style" and el.text:
            el.text = _ID_REF.sub(lambda m: f"url(#{prefix}{m.group(1)})" if m.group(1) in ids else m.group(0), el.text)


def clean_emblem(text: str) -> ET.Element:
    root = parse(text)
    bad = problems(root)
    if bad:
        raise F11Error("Emblem rejected: " + "; ".join(bad))
    view_box(root)
    return root
