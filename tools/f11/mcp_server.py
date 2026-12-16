"""MCP server: lets Claude Desktop, Cursor or any MCP client drive f11.

Run with `f11 mcp` (stdio). The calling AI can design emblems itself (design_icon takes SVG)
and group files itself (plan_organize takes groups), so no API key is needed on this machine.
Files only move through execute_plan, which accepts nothing but a plan_id that plan_organize made.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from mcp.server.mcpserver import Image, MCPServer
from mcp.types import ToolAnnotations

from . import brand, catalog, cli, convert, design, journal, lint, organize, pipeline, providers
from .paths import F11Error, repo_root

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
MOVES = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=False)

server = MCPServer(
    name="folder11",
    title="Folder11 icons",
    instructions=(
        "Windows 11 style folder icons, on Windows and macOS. Typical flow to tidy a folder: plan_organize(folder) -> show the user "
        "the plan -> execute_plan(plan_id) -> tell the user the journal id; undo(journal_id) reverts everything. "
        "To give one folder an icon: search_icons, then apply_icon. To make a new icon, call design_icon with "
        "a simple 24x24 emblem SVG you draw yourself. For a client/project folder, find_logos then brand_icon puts the "
        "project's own logo on a folder in its brand colour (show icon_preview first). "
        "Ask the user before execute_plan unless they asked you to go ahead."
    ),
)


def _strip(result: dict) -> dict:
    result.pop("_text", None)
    return result


def _ns(**kw) -> SimpleNamespace:
    return SimpleNamespace(json=True, **kw)


@server.tool(annotations=READ)
def search_icons(query: str, limit: int = 10) -> dict:
    """Find Folder11 icons by name or topic word (English or Arabic), best match first."""
    return _strip(cli.cmd_search(_ns(query=query, limit=limit, all_variants=False)))


@server.tool(annotations=READ)
def icon_preview(icon: str, size: int = 128) -> Image:
    """PNG preview of a catalog icon (name), or of an .svg, .ico or .png path (e.g. brand_icon's preview)."""
    import io
    from PIL import Image as PILImage
    p = Path(icon)
    size = max(16, min(size, 512))
    if p.suffix.lower() in (".ico", ".png") and p.is_file():
        img = PILImage.open(p)
        if p.suffix.lower() == ".ico":
            img.size = max(img.info.get("sizes", [img.size]))
        img = img.convert("RGBA").resize((size, size))
    else:
        svg = p if p.suffix.lower() == ".svg" and p.is_file() else catalog.get(icon).svg_path(repo_root())
        img = convert.render_png(svg, size)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return Image(data=buf.getvalue(), format="png")


@server.tool(annotations=WRITE)
def design_icon(name: str, emblem_svg: str | None = None, text: str | None = None,
                color: str | None = None, emblem_color: str | None = None, one_color: bool = True) -> dict:
    """Make a new folder icon. Give emblem_svg (a simple viewBox="0 0 24 24" vector, no images or text)
    or text (1-3 characters). The folder shape comes from Folder11's template, so it always fits.
    one_color=True paints the emblem in one colour that contrasts with the folder.
    Returns the svg path to pass to apply_icon, plus lint results."""
    emblem = emblem_svg or (design.text_emblem(text) if text else None)
    made = design.save(name, emblem, color or design.DEFAULT_COLOR, emblem_color, recolor=one_color)
    return {"name": made.name, "svg": made.svg, "small": made.small, "lint": lint.lint(Path(made.svg))}


@server.tool(annotations=READ)
def lint_icon(svg_path: str) -> dict:
    """Check an SVG against the Folder11 rules (vector only, 1:1 canvas, margins, naming)."""
    return {"svg": svg_path, "issues": lint.lint(Path(svg_path))}


@server.tool(annotations=WRITE)
def apply_icon(folder: str, icon: str) -> dict:
    """Set a folder's icon (catalog name, alias, .svg or .ico path). Returns a journal id for undo."""
    return _strip(cli.cmd_apply(_ns(folder=folder, icon=icon, force=False)))


@server.tool(annotations=WRITE)
def reset_icon(folder: str) -> dict:
    """Remove a folder's custom icon (other desktop.ini settings stay on Windows). Undoable."""
    return _strip(cli.cmd_reset(_ns(folders=[folder], force=False)))


@server.tool(annotations=READ)
def folder_status(folder: str) -> dict:
    """The folder's current custom icon, if any."""
    return _strip(cli.cmd_status(_ns(folder=folder)))


@server.tool(annotations=READ)
def plan_organize(folder: str, lang: str = "en", groups: list[dict] | None = None,
                  regroup_all: bool = False, ai: str | None = None, instructions: str = "") -> dict:
    """Plan how to sort the loose files of a folder into subfolders. Nothing moves yet.

    Extension rules sort known types. For the rest (listed in 'skipped'), call again with
    groups=[{"file": exact name, "folder": short name, "icon_query": "one or two English words"}];
    regroup_all=True lets your groups cover every file. ai= uses a configured provider instead.
    Returns the plan and its plan_id for execute_plan."""
    plan = organize.make_plan(Path(folder), lang=lang, provider=providers.get(ai or "none"),
                              ai_all=regroup_all, instructions=instructions, agent_groups=groups)
    return {"plan_id": plan["id"], "plan": plan, "summary": cli._plan_text(plan)}


@server.tool(annotations=MOVES)
def execute_plan(plan_id: str, set_icons: bool = True) -> dict:
    """Move the files of a plan made by plan_organize and give each new folder an icon. Journaled: undo(journal_id)."""
    plan = organize.load_plan(plan_id)
    return pipeline.run_plan(plan, None, icons=set_icons, action="execute")


@server.tool(annotations=WRITE)
def undo(journal_id: str = "last") -> dict:
    """Revert an apply, reset or execute exactly (files moved back, icons and desktop.ini restored)."""
    return _strip(cli.cmd_undo(_ns(id=journal_id)))


@server.tool(annotations=READ)
def recent_changes(limit: int = 10) -> dict:
    """Recent f11 changes with their journal ids."""
    return _strip(cli.cmd_journal(_ns(limit=limit)))


@server.tool(annotations=READ)
def find_logos(folder: str, limit: int = 10) -> dict:
    """Likely logo files inside a project folder (svg/png/pdf/ai), best match first."""
    return {"folder": folder, "logos": brand.find_logos(folder, limit)}


@server.tool(annotations=WRITE)
def brand_icon(folder: str, logo: str | None = None, color: str | None = None, style: str = "light",
               crop: list[float] | None = None, clear_background: bool = False, recolor: str | None = None,
               preview_only: bool = False) -> dict:
    """Give a project folder an icon made from its own logo, on a folder in the brand colour.

    logo: a file path (default: best match from find_logos). color: #RRGGBB tab colour (default: from the logo).
    style: "light" = white front, coloured tab, logo in its colours; "solid" = all brand colour, white logo.
    crop: [left, top, right, bottom] fractions to cut a logo out of a bigger page. clear_background: drop a flat
    coloured background around the logo. recolor: paint a logo one colour (e.g. a white logo -> "#2E3338").
    preview_only: build it and return the preview path for icon_preview without changing the folder.
    The folder's own files are never touched; undo(journal_id) restores the previous icon."""
    return _strip(cli.cmd_brand(_ns(folder=folder, logo=logo, color=color, style=style,
                                    crop=",".join(str(c) for c in crop) if crop else None,
                                    clear_background=clear_background, recolor=recolor,
                                    preview_only=preview_only, force=False)))


@server.prompt(title="Tidy a folder")
def tidy_folder(folder: str, language: str = "ar") -> str:
    """Sort the loose files of a folder into named subfolders with matching icons."""
    return (f"Tidy the folder {folder!r} with the folder11 tools. Call plan_organize(folder, lang={language!r}). "
            "For files left in 'skipped', propose sensible groups yourself and call plan_organize again with groups. "
            "Show me the plan as a short list (folder, number of files, icon) and wait for my OK. "
            "Then execute_plan and tell me the journal id I can use to undo.")


@server.prompt(title="Icon for a folder")
def folder_icon(folder: str, idea: str = "") -> str:
    """Pick or design a Folder11 icon for one folder."""
    about = f" about {idea!r}" if idea else ""
    return (f"Give the folder {folder!r}{about} a fitting Folder11 icon. Use search_icons first (English or Arabic words). "
            "Show the best 3 with icon_preview. If none fits, draw a simple 24x24 emblem SVG yourself and call design_icon, "
            "then preview it. Apply my choice with apply_icon and tell me the journal id.")


@server.prompt(title="Brand icons for project folders")
def brand_project_folders(parent_folder: str) -> str:
    """Give every project folder inside a parent folder an icon made from the project's own logo."""
    return (f"For each subfolder of {parent_folder!r} (each is a client or project): call find_logos, choose the real "
            "logo (prefer a clean SVG/AI/PDF of the logo itself, not a mockup or guideline page), then "
            "brand_icon(..., preview_only=True) and show all previews with icon_preview. Skip folders with no logo and "
            "folders that already have a custom icon unless I say otherwise. Never touch files inside the folders. "
            "After I approve, apply them with brand_icon and list the journal ids.")


def serve() -> None:
    server.run("stdio")
