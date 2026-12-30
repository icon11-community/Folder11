"""What f11 asks a model to do, and the checks applied to every answer.

The model only ever sees file names, extensions, sizes and dates, never file contents.
Its answers are validated here; anything that does not fit is dropped, not trusted.
"""

from __future__ import annotations

import json

from . import catalog, svgsafe
from .organize import safe_folder_name
from .paths import F11Error

GOOD_MATCH = 75.0   # catalog score needed to reuse an existing icon instead of designing one

CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "assignments": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "file": {"type": "string"},
                    "folder": {"type": "string"},
                    "icon_query": {"type": "string"},
                },
                "required": ["file", "folder", "icon_query"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["assignments"],
    "additionalProperties": False,
}

EMBLEM_SCHEMA = {
    "type": "object",
    "properties": {"svg": {"type": "string"}, "color": {"type": "string"}},
    "required": ["svg", "color"],
    "additionalProperties": False,
}

CLASSIFY_SYSTEM = """You sort the loose files of one Windows folder into a few subfolders.
You see only names, extensions, sizes and modification dates.
Group by what the files are for (e.g. invoices, a trip, a project, school, receipts), not only by type.
Reuse an existing folder name when it fits. Keep the number of new folders small (ideally 3-8).
Folder names: short, human, in the requested language, no slashes or special characters.
icon_query: one or two English words describing the folder (e.g. "money", "travel", "school"); it is used to pick an icon.
Assign every file you are given exactly once, using its exact name."""

EMBLEM_SYSTEM = """You design a small emblem for a Windows 11 folder icon.
Return one SVG with viewBox="0 0 24 24" made of simple filled paths (like a Material or Fluent icon):
bold shapes that stay readable at 16 px, no text, no gradients, no <image>, no scripts, no external links,
no fill colours (the folder decides the colour; use fill="currentColor" or leave fill unset).
Also return a folder colour as a hex value (e.g. "#3B82F6") that suits the subject."""


def classify(provider, files: list[dict], existing_folders: list[str], lang: str, instructions: str = "") -> list[dict]:
    """Ask the model to group `files`; return validated [{file, folder, icon}] items."""
    language = {"ar": "Arabic", "en": "English"}.get(lang, lang)
    user = json.dumps({"language_for_folder_names": language, "existing_folders": existing_folders,
                       "extra_instructions": instructions, "files": files}, ensure_ascii=False)
    data = provider.complete_json(CLASSIFY_SYSTEM, user, CLASSIFY_SCHEMA)
    return validate_assignments(data.get("assignments", []), {f["name"] for f in files})


def validate_assignments(items, wanted: set[str]) -> list[dict]:
    """Keep only well-formed assignments of files we listed, each file once, with a safe folder name."""
    seen, out = set(), []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        name = item.get("file")
        if name not in wanted or name in seen:
            continue                     # unknown or duplicate file: ignore, never move what we did not list
        try:
            folder = safe_folder_name(str(item.get("folder", "")))
        except F11Error:
            continue
        seen.add(name)
        out.append({"file": name, "folder": folder, "icon": pick_icon(str(item.get("icon_query", "")), folder)})
    return out


def pick_icon(query: str, folder: str) -> str:
    """existing:<name> when the catalog has a good match, otherwise design:<description>."""
    for q in (query, folder):
        hits = catalog.search(q, limit=1) if q.strip() else []
        if hits and hits[0][1] >= GOOD_MATCH:
            return f"existing:{hits[0][0].name}"
    return f"design:{query or folder}"


def design_emblem(provider, description: str) -> tuple[str, str]:
    """Ask the model for an emblem SVG + folder colour; both are checked before use."""
    data = provider.complete_json(EMBLEM_SYSTEM, f"Emblem for a folder about: {description}", EMBLEM_SCHEMA)
    svg = str(data.get("svg", ""))
    svgsafe.clean_emblem(svg)            # raises if it is unsafe or malformed
    color = str(data.get("color", "")).strip()
    from .design import DEFAULT_COLOR, parse_color
    try:
        parse_color(color)
    except F11Error:
        color = DEFAULT_COLOR
    return svg, color
