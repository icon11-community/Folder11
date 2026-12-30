"""f11 command line. Every command takes --json for machine-readable output (for AI agents)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

from . import __version__, brand, catalog, convert, design, folders, journal, lint, organize, pipeline, providers
from .paths import F11Error, repo_root


# ---------------------------------------------------------------- helpers

def _icon_dict(icon: catalog.Icon, score: float | None = None) -> dict:
    d = {"name": icon.name, "base": icon.base, "variant": icon.variant,
         "svg": icon.svg, "small": icon.small}
    if score is not None:
        d["score"] = score
    return d


def resolve_ico(spec: str) -> tuple[Path, str]:
    """ICON argument -> (icon file, human label). Accepts a catalog name/alias, an .svg, .ico or .png path.

    On macOS a .png is used as is (Finder icons go up to 1024 px, an ICO stops at 256);
    on Windows it is turned into a multi-size ICO first."""
    p = Path(spec).expanduser()
    if p.suffix.lower() == ".ico" and p.is_file():
        return p, p.name
    if p.suffix.lower() == ".png" and p.is_file():
        if sys.platform == "darwin":
            return p, p.name
        return _png_to_ico(p), p.name
    if p.suffix.lower() == ".svg" and p.is_file():
        return convert.cached_ico(p, None), p.name
    icon = catalog.get(spec)
    root = repo_root()
    return convert.cached_ico(icon.svg_path(root), icon.small_path(root), icon.name), icon.name


def _png_to_ico(png: Path) -> Path:
    from PIL import Image
    from .paths import data_home
    out = data_home() / "png"
    out.mkdir(parents=True, exist_ok=True)
    ico = out / f"png-{hashlib.sha1(png.read_bytes()).hexdigest()[:12]}.ico"
    if not ico.exists():
        img = Image.open(png).convert("RGBA")
        frames = [img.resize((n, n), Image.LANCZOS) for n in convert.SIZES]
        frames[-1].save(ico, sizes=[(n, n) for n in convert.SIZES], append_images=frames[:-1])
    return ico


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
    op = folders.apply(Path(a.folder), ico, _key(ico), label, force=a.force)
    entry["ops"].append(op)
    journal.save(entry)
    folder = op["before"]["folder"]
    return {"folder": folder, "icon": label, "journal": entry["id"],
            "_text": f"Applied '{label}' to {folder}\nUndo with: f11 undo {entry['id']}"}


def cmd_reset(a) -> dict:
    entry = journal.new("reset", {"folders": a.folders})
    done = []
    for f in a.folders:
        op = folders.reset(Path(f), force=a.force)
        entry["ops"].append(op)
        done.append(op["before"]["folder"])
    journal.save(entry)
    return {"folders": done, "journal": entry["id"],
            "_text": "Reset: " + ", ".join(done) + f"\nUndo with: f11 undo {entry['id']}"}


def cmd_status(a) -> dict:
    folder = Path(a.folder).expanduser().resolve()
    if not folder.is_dir():
        raise F11Error(f"Not a folder: {folder}")
    icon = folders.current_icon(folder)
    return {"folder": str(folder), "icon_resource": icon,
            "_text": f"{folder}: {icon or 'no custom icon'}"}


def _entry_paths(entry: dict) -> list[str]:
    out = []
    for op in entry["ops"]:
        p = op["before"]["folder"] if op["kind"] == "folder_state" else op.get("path") or op.get("src")
        if p and p not in out:
            out.append(p)
    return out


def cmd_undo(a) -> dict:
    entry = journal.load(a.id)
    if entry.get("undone"):
        raise F11Error(f"Journal entry {entry['id']} was already undone at {entry['undone']}.")
    warnings = pipeline.undo(entry)
    entry["undone"] = journal.now()
    journal.save(entry)
    paths = _entry_paths(entry)
    summary = f"{len(paths)} item(s)" if len(paths) > 3 else ", ".join(paths)
    text = f"Undid {entry['action']} {entry['id']}: {summary}"
    if warnings:
        text += "\nWarnings:\n  " + "\n  ".join(warnings)
    return {"undone": entry["id"], "action": entry["action"], "paths": paths, "warnings": warnings, "_text": text}


def cmd_journal(a) -> dict:
    entries = journal.list_entries()[: a.limit]
    rows = [{"id": e["id"], "action": e["action"], "created": e["created"], "undone": e.get("undone"),
             "ops": len(e["ops"]), "root": e["args"].get("root") or e["args"].get("folder")
             or ", ".join(e["args"].get("folders", []))} for e in entries]
    text = "\n".join(f"{r['id']}  {r['action']:<8} {'(undone) ' if r['undone'] else ''}{r['ops']:>4} ops  {r['root']}"
                     for r in rows) or "Journal is empty."
    return {"entries": rows, "_text": text}


def cmd_design(a) -> dict:
    provider = providers.get(a.ai) if a.prompt else None
    color = a.color
    if a.emblem:
        emblem = Path(a.emblem).read_text(encoding="utf-8")
    elif a.text:
        emblem = design.text_emblem(a.text)
    elif a.prompt:
        if provider is None:
            raise F11Error("--prompt needs an AI provider: add --ai anthropic|openai|gemini|ollama (or set F11_AI).")
        from .ai import design_emblem
        emblem, ai_color = design_emblem(provider, a.prompt)
        color = color or ai_color
    else:
        emblem = None
    recolor = bool(a.prompt) or bool(a.emblem and a.emblem_color)
    made = design.save(a.name, emblem, color or design.DEFAULT_COLOR, a.emblem_color, to_repo=a.to_repo, recolor=recolor)
    issues = lint.lint(Path(made.svg))
    ico = convert.cached_ico(Path(made.svg), Path(made.small), made.name)
    text = f"Designed {made.name}\n  svg:   {made.svg}\n  small: {made.small}\n  ico:   {ico}"
    text += "\n  lint:  " + ("ok" if not issues else "; ".join(issues))
    text += f"\nApply with: f11 apply <folder> \"{made.svg}\""
    return {"name": made.name, "svg": made.svg, "small": made.small, "ico": str(ico), "lint": issues, "_text": text}


def cmd_lint(a) -> dict:
    results = {}
    for f in a.files:
        results[f] = lint.lint(Path(f), check_name=not a.no_name)
    bad = {k: v for k, v in results.items() if v}
    text = "\n".join(f"{k}: {'; '.join(v)}" for k, v in bad.items()) or f"{len(results)} file(s) ok"
    if bad:
        raise F11Error(text)
    return {"results": results, "_text": text}


def cmd_logos(a) -> dict:
    found = brand.find_logos(a.folder, a.limit)
    text = "\n".join(f"{f['score']:6.1f}  {f['relative']}" for f in found) or "No logo-like files found."
    return {"folder": a.folder, "logos": found, "_text": text}


def _crop(value):
    if not value:
        return None
    parts = [float(x) for x in value.split(",")]
    if len(parts) != 4:
        raise F11Error("--crop needs four numbers: left,top,right,bottom (fractions 0-1)")
    return parts


def cmd_brand(a) -> dict:
    logo = a.logo
    if not logo:
        found = brand.find_logos(a.folder, 1)
        if not found:
            raise F11Error(f"No logo found in {a.folder}; pass one with --logo.")
        logo = found[0]["path"]
    made = brand.build(logo, a.color, a.style, _crop(a.crop), a.clear_background, a.recolor)
    out = {"folder": a.folder, "logo": logo, "color": made["color"], "style": made["style"], "ico": made["ico"], "icon": made["icon"], "preview": made["preview"]}
    if a.preview_only:
        out["_text"] = f"Preview: {made['preview']}\n  logo:  {logo}\n  color: {made['color']}\nNothing applied."
        return out
    applied = cmd_apply(argparse.Namespace(folder=a.folder, icon=made["icon"], force=a.force))
    out["journal"] = applied["journal"]
    out["_text"] = (f"Brand icon on {applied['folder']}\n  logo:  {logo}\n  color: {made['color']}\n"
                    f"Undo with: f11 undo {applied['journal']}")
    return out


def _plan_text(plan: dict) -> str:
    lines = [f"Plan {plan['id']} for {plan['root']}"]
    by_folder: dict[str, list[str]] = {}
    for m in plan["moves"]:
        by_folder.setdefault(m["dst"].split("/")[0], []).append(m["src"])
    icons = {f["path"]: f["icon"] for f in plan["folders"]}
    for folder, files in sorted(by_folder.items()):
        lines.append(f"  {folder}/  ({len(files)} files, icon {icons.get(folder, '-')})")
        for name in files[:5]:
            lines.append(f"      {name}")
        if len(files) > 5:
            lines.append(f"      ... {len(files) - 5} more")
    if plan["skipped"]:
        lines.append(f"  left in place: {len(plan['skipped'])} file(s)")
        for s in plan["skipped"][:5]:
            lines.append(f"      {s['src']}  ({s['reason']})")
    return "\n".join(lines)


def _confirm(a, plan: dict) -> bool:
    if a.yes:
        return True
    if a.json or not sys.stdin.isatty():
        return False
    if not plan["moves"]:
        return False
    print(_plan_text(plan))
    answer = input(f"Move {len(plan['moves'])} file(s) and set folder icons? [y/N] ").strip().lower()
    return answer in ("y", "yes", "نعم", "ن")


def _organize(a, icons: bool) -> dict:
    provider = providers.get(a.ai)
    plan = organize.make_plan(Path(a.folder), lang=a.lang, provider=provider, ai_all=a.ai_all,
                              force=a.force, instructions=a.instructions or "")
    if a.plan_only or not _confirm(a, plan):
        hint = f"\nNothing moved yet. Run it with: f11 execute {plan['id']}" if plan["moves"] else "\nNothing to move."
        return {"executed": False, "plan": plan, "_text": _plan_text(plan) + hint}
    result = pipeline.run_plan(plan, provider, icons=icons and not a.no_icons, action="auto" if icons else "organize")
    text = (f"Moved {len(result['moved'])} file(s) into {len(plan['folders'])} folder(s); "
            f"{len(result['icons'])} folder icon(s) set.")
    if result["failed"]:
        text += f"\nNot moved ({len(result['failed'])}): " + ", ".join(f["src"] for f in result["failed"][:10])
    if result["icon_errors"]:
        text += "\nIcon problems: " + "; ".join(f"{e['folder']}: {e['error']}" for e in result["icon_errors"])
    text += f"\nUndo everything with: f11 undo {result['journal']}"
    return {"executed": True, "plan_id": plan["id"], **result, "_text": text}


def cmd_organize(a) -> dict:
    return _organize(a, icons=False)


def cmd_auto(a) -> dict:
    return _organize(a, icons=True)


def cmd_execute(a) -> dict:
    plan = organize.load_plan(a.plan_id)
    provider = providers.get(a.ai)
    result = pipeline.run_plan(plan, provider, icons=not a.no_icons, action="execute")
    text = f"Moved {len(result['moved'])} file(s); {len(result['icons'])} folder icon(s) set."
    if result["failed"]:
        text += f"\nNot moved ({len(result['failed'])}): " + ", ".join(f["src"] for f in result["failed"][:10])
    if result["icon_errors"]:
        text += "\nIcon problems: " + "; ".join(f"{e['folder']}: {e['error']}" for e in result["icon_errors"])
    text += f"\nUndo everything with: f11 undo {result['journal']}"
    return {"plan_id": plan["id"], **result, "_text": text}


def cmd_mcp(a) -> dict:
    from .mcp_server import serve
    serve()
    return {"_text": ""}


def cmd_panel(a) -> dict:
    """Open the control panel in the browser and wait for the choices (Ctrl+C to stop)."""
    from . import panel
    opened = panel.open_panel(a.folder, a.lang, browser=not a.no_browser)
    print(f"Folder11 panel: {opened['url']}", file=sys.stderr, flush=True)
    try:
        while True:
            out = panel.wait(opened["panel_id"], 3600)
            if out.get("status") != "waiting":
                break
    finally:
        panel.stop()
    return {**out, "_text": json.dumps(out, ensure_ascii=False, indent=1)}


def cmd_setup(a) -> dict:
    from . import setup
    out = setup.run(code=not a.no_code, desktop=not a.no_desktop, remove=a.remove)
    lines = [*out["results"]]
    if not a.remove:
        lines += ["", "Open a new chat and say, for example:", "  «سو أيقونات لمجلداتي»  or  \"folder icons\"",
                  "Folder11 opens a small page to choose the folder, the purpose and the style."]
    return {**out, "_text": "\n".join(lines)}


def cmd_shell(a) -> dict:
    from . import shellmenu
    if a.action == "install":
        keys = shellmenu.install()
        return {"installed": keys, "_text": "Explorer menu installed (right-click a folder, or inside a folder): "
                                            "'Organize with Folder11', 'Folder11 icon...'"}
    shellmenu.uninstall()
    return {"installed": [], "_text": "Explorer menu removed."}


# ---------------------------------------------------------------- parser

def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--json", action="store_true", help="machine-readable output")

    p = argparse.ArgumentParser(prog="f11", parents=[common],
                                description="Folder11: find, convert and apply Windows 11 style folder icons (Windows and macOS).")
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

    s = sub.add_parser("design", parents=[common], help="make a new icon: folder template + emblem")
    s.add_argument("name", help="snake_case icon name; a free variant number is added if it exists")
    g = s.add_mutually_exclusive_group()
    g.add_argument("--emblem", help="emblem .svg file (vector only)")
    g.add_argument("--text", help="1-3 characters as the emblem, e.g. A or ع")
    g.add_argument("--prompt", help="describe the emblem; an AI draws it (needs --ai)")
    s.add_argument("--color", help="folder colour, hex (default Windows yellow)")
    s.add_argument("--emblem-color", help="emblem colour, hex (default: contrasting)")
    s.add_argument("--ai", help="provider for --prompt: anthropic, openai, gemini, ollama")
    s.add_argument("--to-repo", action="store_true", help="write into svg/ and small/ of the Folder11 repo")
    s.set_defaults(func=cmd_design)

    s = sub.add_parser("lint", parents=[common], help="check SVG icons against the Folder11 rules")
    s.add_argument("files", nargs="+")
    s.add_argument("--no-name", action="store_true", help="skip the file-name rule")
    s.set_defaults(func=cmd_lint)

    s = sub.add_parser("logos", parents=[common], help="list likely logo files inside a project folder")
    s.add_argument("folder")
    s.add_argument("--limit", type=int, default=15)
    s.set_defaults(func=cmd_logos)

    s = sub.add_parser("brand", parents=[common], help="project icon: its own logo on a folder in the brand colour")
    s.add_argument("folder")
    s.add_argument("--logo", help="logo file (svg, png, jpg, pdf, ai); default: best match from 'f11 logos'")
    s.add_argument("--color", help="tab colour, #RRGGBB; default: taken from the logo")
    s.add_argument("--style", default="light",
                   help="light (Windows 11, white front + coloured tab, default), solid, or any style from "
                        "`f11 styles`: macos_light, macos_solid, macos_dark, macos_auto, or a custom one")
    s.add_argument("--crop", help="cut the logo out of a bigger page: left,top,right,bottom as fractions 0-1")
    s.add_argument("--clear-background", action="store_true", help="remove a flat coloured background around the logo")
    s.add_argument("--recolor", help="paint the whole logo one colour, e.g. a white logo made dark: #2E3338")
    s.add_argument("--preview-only", action="store_true", help="build and show the icon without applying it")
    s.add_argument("--force", action="store_true")
    s.set_defaults(func=cmd_brand)

    org = argparse.ArgumentParser(add_help=False)
    org.add_argument("folder")
    org.add_argument("--ai", help="also sort what rules cannot: anthropic, openai, gemini, ollama, none")
    org.add_argument("--ai-all", action="store_true", help="let the AI group every file by meaning, not only leftovers")
    org.add_argument("--instructions", help="extra guidance for the AI, e.g. 'group invoices by year'")
    org.add_argument("--lang", default="en", choices=["en", "ar"], help="language for new folder names")
    org.add_argument("--plan-only", action="store_true", help="save and show the plan, move nothing")
    org.add_argument("--yes", "-y", action="store_true", help="do it without asking")
    org.add_argument("--force", action="store_true", help="allow protected folders")

    s = sub.add_parser("organize", parents=[common, org], help="sort loose files into subfolders")
    s.add_argument("--no-icons", action="store_true", help=argparse.SUPPRESS)
    s.set_defaults(func=cmd_organize)

    s = sub.add_parser("auto", parents=[common, org], help="ONE COMMAND: organize a folder and give every subfolder an icon")
    s.add_argument("--no-icons", action="store_true", help="only move files")
    s.set_defaults(func=cmd_auto)

    s = sub.add_parser("execute", parents=[common], help="run a saved plan (from --plan-only)")
    s.add_argument("plan_id")
    s.add_argument("--ai", help="provider for icons the plan asks to design")
    s.add_argument("--no-icons", action="store_true")
    s.set_defaults(func=cmd_execute)

    s = sub.add_parser("mcp", parents=[common], help="run the MCP server on stdio (for Claude Desktop, Cursor, ...)")
    s.set_defaults(func=cmd_mcp)

    s = sub.add_parser("setup", parents=[common], help="connect Folder11 to Claude Code and Claude Desktop")
    s.add_argument("--remove", action="store_true", help="disconnect it again")
    s.add_argument("--no-code", action="store_true", help="leave Claude Code alone")
    s.add_argument("--no-desktop", action="store_true", help="leave Claude Desktop alone")
    s.set_defaults(func=cmd_setup)

    s = sub.add_parser("panel", parents=[common], help="open the local control panel: purpose, style and live previews")
    s.add_argument("folder", nargs="?")
    s.add_argument("--lang", default="ar")
    s.add_argument("--no-browser", action="store_true", help="only print the link")
    s.set_defaults(func=cmd_panel)

    s = sub.add_parser("shell", parents=[common], help="add or remove the Explorer right-click menu")
    s.add_argument("action", choices=["install", "uninstall"])
    s.set_defaults(func=cmd_shell)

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
    elif text:                                   # `f11 mcp` returns no text: stdout must stay pure JSON-RPC
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
