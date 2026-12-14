"""f11 command line. Every command takes --json for machine-readable output (for AI agents)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import __version__, catalog, convert, journal, winfolder
from .paths import F11Error, repo_root


# ---------------------------------------------------------------- helpers

def _icon_dict(icon: catalog.Icon, score: float | None = None) -> dict:
    d = {"name": icon.name, "base": icon.base, "variant": icon.variant,
         "svg": icon.svg, "small": icon.small}
    if score is not None:
        d["score"] = score
    return d


def resolve_ico(spec: str) -> tuple[Path, str]:
    """ICON argument -> (ico file, human label). Accepts a catalog name/alias, an .svg or an .ico path."""
    p = Path(spec).expanduser()
    if p.suffix.lower() == ".ico" and p.is_file():
        return p, p.name
    if p.suffix.lower() == ".svg" and p.is_file():
        return convert.cached_ico(p, None), p.name
    icon = catalog.get(spec)
    root = repo_root()
    return convert.cached_ico(icon.svg_path(root), icon.small_path(root), icon.name), icon.name


def _key(ico: Path) -> str:
    return hashlib.sha1(ico.read_bytes()).hexdigest()[:12]


# ---------------------------------------------------------------- commands

def cmd_index(a) -> dict:
    out = catalog.write_index()
    count = json.loads(out.read_text(encoding="utf-8"))["count"]
    return {"catalog": str(out), "count": count, "_text": f"Indexed {count} icons -> {out}"}


def cmd_search(a) -> dict:
    hits = catalog.search(a.query, limit=a.limit, all_variants=a.all_variants)
    rows = [_icon_dict(i, s) for i, s in hits]
    text = "\n".join(f"{r['score']:6.1f}  {r['name']}" for r in rows) or "No matches."
    return {"query": a.query, "results": rows, "_text": text}


def cmd_info(a) -> dict:
    icon = catalog.get(a.name)
    d = _icon_dict(icon)
    d["variants"] = catalog.variants_of(icon.base)
    text = (f"{icon.name}\n  svg:      {icon.svg}\n  small:    {icon.small or '-'}\n"
            f"  variants: {', '.join(d['variants'])}")
    return {"icon": d, "_text": text}


def cmd_convert(a) -> dict:
    p = Path(a.icon)
    if p.suffix.lower() == ".svg" and p.is_file():
        svg, small, name = p, None, p.stem
    else:
        icon = catalog.get(a.icon)
        root = repo_root()
        svg, small, name = icon.svg_path(root), icon.small_path(root), icon.name
    out = convert.build_ico(svg, Path(a.out), small) if a.out else convert.cached_ico(svg, small, name)
    sizes = convert.ico_sizes(out)
    return {"ico": str(out), "sizes": sizes, "used_small": bool(small),
            "_text": f"{out}  ({', '.join(map(str, sizes))} px{', small/ for <=32px' if small else ''})"}


def cmd_apply(a) -> dict:
    ico, label = resolve_ico(a.icon)
    entry = journal.new("apply", {"folder": a.folder, "icon": a.icon})
    op = winfolder.apply(Path(a.folder), ico, _key(ico), force=a.force)
    entry["ops"].append(op)
    journal.save(entry)
    folder = op["before"]["folder"]
    return {"folder": folder, "icon": label, "journal": entry["id"],
            "_text": f"Applied '{label}' to {folder}\nUndo with: f11 undo {entry['id']}"}


def cmd_reset(a) -> dict:
    entry = journal.new("reset", {"folders": a.folders})
    done = []
    for f in a.folders:
        op = winfolder.reset(Path(f), force=a.force)
        entry["ops"].append(op)
        done.append(op["before"]["folder"])
    journal.save(entry)
    return {"folders": done, "journal": entry["id"],
            "_text": "Reset: " + ", ".join(done) + f"\nUndo with: f11 undo {entry['id']}"}


def cmd_status(a) -> dict:
    folder = Path(a.folder).expanduser().resolve()
    if not folder.is_dir():
        raise F11Error(f"Not a folder: {folder}")
    icon = winfolder.current_icon(folder)
    return {"folder": str(folder), "icon_resource": icon,
            "_text": f"{folder}: {icon or 'no custom icon'}"}


def cmd_undo(a) -> dict:
    entry = journal.load(a.id)
    if entry.get("undone"):
        raise F11Error(f"Journal entry {entry['id']} was already undone at {entry['undone']}.")
    for op in reversed(entry["ops"]):
        if op["kind"] == "folder_state":
            winfolder.restore(op["before"])
    entry["undone"] = journal.now()
    journal.save(entry)
    folders = [op["before"]["folder"] for op in entry["ops"]]
    return {"undone": entry["id"], "action": entry["action"], "folders": folders,
            "_text": f"Undid {entry['action']} {entry['id']}: " + ", ".join(folders)}


def cmd_journal(a) -> dict:
    entries = journal.list_entries()[: a.limit]
    rows = [{"id": e["id"], "action": e["action"], "created": e["created"], "undone": e.get("undone"),
             "folders": [op["before"]["folder"] for op in e["ops"]]} for e in entries]
    text = "\n".join(f"{r['id']}  {r['action']:<6} {'(undone) ' if r['undone'] else ''}{', '.join(r['folders'])}"
                     for r in rows) or "Journal is empty."
    return {"entries": rows, "_text": text}


# ---------------------------------------------------------------- parser

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="machine-readable output")

    p = argparse.ArgumentParser(prog="f11", parents=[common],
                                description="Folder11: find, convert and apply Windows 11 style folder icons.")
    p.add_argument("--version", action="version", version=f"f11 {__version__}")
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("index", parents=[common], help="write catalog.json for the svg/ folder")
    s.set_defaults(func=cmd_index)

    s = sub.add_parser("search", parents=[common], help="find icons by name, alias or category word")
    s.add_argument("query")
    s.add_argument("--limit", type=int, default=10)
    s.add_argument("--all-variants", action="store_true", help="list every numbered variant")
    s.set_defaults(func=cmd_search)

    s = sub.add_parser("info", parents=[common], help="details and variants of one icon")
    s.add_argument("name")
    s.set_defaults(func=cmd_info)

    s = sub.add_parser("convert", parents=[common], help="build a multi-size .ico from an icon or .svg")
    s.add_argument("icon", help="catalog name/alias or path to an .svg")
    s.add_argument("-o", "--out", help="output .ico path (default: per-user cache)")
    s.set_defaults(func=cmd_convert)

    s = sub.add_parser("apply", parents=[common], help="give a folder a custom icon")
    s.add_argument("folder")
    s.add_argument("icon", help="catalog name/alias, or path to an .svg or .ico")
    s.add_argument("--force", action="store_true", help="allow system folders")
    s.set_defaults(func=cmd_apply)

    s = sub.add_parser("reset", parents=[common], help="remove the custom icon from folders")
    s.add_argument("folders", nargs="+")
    s.add_argument("--force", action="store_true", help="allow system folders")
    s.set_defaults(func=cmd_reset)

    s = sub.add_parser("status", parents=[common], help="show a folder's current custom icon")
    s.add_argument("folder")
    s.set_defaults(func=cmd_status)

    s = sub.add_parser("undo", parents=[common], help="undo an apply/reset (default: the last one)")
    s.add_argument("id", nargs="?", default="last")
    s.set_defaults(func=cmd_undo)

    s = sub.add_parser("journal", parents=[common], help="list recent changes")
    s.add_argument("--limit", type=int, default=20)
    s.set_defaults(func=cmd_journal)
    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    args = build_parser().parse_args(argv)
    try:
        result = args.func(args)
    except F11Error as exc:
        if args.json:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        else:
            print(f"f11: {exc}", file=sys.stderr)
        return 1
    text = result.pop("_text", "")
    if args.json:
        print(json.dumps({"ok": True, **result}, ensure_ascii=False, indent=1))
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
