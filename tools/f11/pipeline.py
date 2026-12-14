"""The one-command flow: plan -> move files -> give every category folder an icon. All journaled."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path

from . import catalog, convert, design, journal, organize, winfolder
from .paths import F11Error, repo_root


def slugify(text: str) -> str:
    ascii_text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-z0-9]+", "_", ascii_text.lower()).strip("_")
    if not slug:
        slug = "folder_" + hashlib.sha1(text.encode("utf-8")).hexdigest()[:6]
    return slug[:40].strip("_")


def icon_for(spec: str, folder_name: str, provider=None) -> tuple[Path, str] | None:
    """Turn a plan icon spec into an ICO file. Returns (ico, label) or None for 'none'."""
    kind, _, value = spec.partition(":")
    if kind == "none" or not spec:
        return None
    if kind == "existing":
        icon = catalog.get(value)
        root = repo_root()
        return convert.cached_ico(icon.svg_path(root), icon.small_path(root), icon.name), icon.name
    if kind == "design":
        if provider is not None:
            from .ai import design_emblem
            emblem, color = design_emblem(provider, value or folder_name)
        else:
            emblem, color = design.text_emblem(folder_name[:1].upper()), design.DEFAULT_COLOR
        made = design.save(slugify(value or folder_name), emblem, color, recolor=provider is not None)
        return convert.cached_ico(Path(made.svg), Path(made.small), made.name), made.name
    raise F11Error(f"Unknown icon spec {spec!r}")


def run_plan(plan: dict, provider=None, icons: bool = True, action: str = "execute") -> dict:
    entry = journal.new(action, {"root": plan["root"], "plan": plan["id"]})
    result = organize.execute(plan, entry)
    applied, icon_errors = [], []
    if icons:
        root = Path(plan["root"])
        for f in plan["folders"]:
            folder = root / f["path"]
            if not folder.is_dir():
                continue
            if f.get("exists") and winfolder.current_icon(folder):
                continue                        # the user's own folder already has an icon: leave it
            try:
                got = icon_for(f["icon"], f["path"], provider)
                if got is None:
                    continue
                ico, label = got
                op = winfolder.apply(folder, ico, convert.cache_key(ico, None))
                entry["ops"].append(op)
                journal.save(entry)
                applied.append({"folder": f["path"], "icon": label})
            except F11Error as exc:
                icon_errors.append({"folder": f["path"], "error": str(exc)})
    journal.save(entry)
    return {"journal": entry["id"], **result, "icons": applied, "icon_errors": icon_errors}


def undo(entry: dict) -> list[str]:
    warnings = []
    for op in reversed(entry["ops"]):
        try:
            if op["kind"] == "folder_state":
                winfolder.restore(op["before"])
            else:
                w = organize.undo_op(op)
                if w:
                    warnings.append(w)
        except (F11Error, OSError) as exc:
            warnings.append(str(exc))
    return warnings
