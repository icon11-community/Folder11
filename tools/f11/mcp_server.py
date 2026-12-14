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

from . import catalog, cli, convert, design, journal, lint, organize, pipeline, providers, winfolder
from .paths import F11Error, repo_root

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
MOVES = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=False)

server = MCPServer(
    name="folder11",
    title="Folder11 icons",
    instructions=(
        "Windows 11 style folder icons. Typical flow to tidy a folder: plan_organize(folder) -> show the user "
        "the plan -> execute_plan(plan_id) -> tell the user the journal id; undo(journal_id) reverts everything. "
        "To give one folder an icon: search_icons, then apply_icon. To make a new icon, call design_icon with "
        "a simple 24x24 emblem SVG you draw yourself. Ask the user before execute_plan unless they asked you to go ahead."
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
    """PNG preview of a catalog icon (name) or of an .svg path, to show the user before applying."""
    p = Path(icon)
    svg = p if p.suffix.lower() == ".svg" and p.is_file() else catalog.get(icon).svg_path(repo_root())
    img = convert.render_png(svg, max(16, min(size, 512)))
    import io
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
    """Remove a folder's custom icon (other desktop.ini settings stay). Undoable."""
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


def serve() -> None:
    server.run("stdio")
