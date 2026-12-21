"""MCP server: lets Claude Desktop, Cursor or any MCP client drive f11.

Run with `f11 mcp` (stdio). The calling AI can design emblems itself (design_icon takes SVG)
and group files itself (plan_organize takes groups), so no API key is needed on this machine.
Files only move through execute_plan, which accepts nothing but a plan_id that plan_organize made.
"""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import functools
import hashlib
from typing import Annotated, Any

from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Image, MCPServer, Resolve
from mcp.types import ToolAnnotations
from pydantic import Field, create_model

from . import brand, catalog, cli, convert, design, intake, journal, lint, organize, panel, pipeline, providers, styles
from .paths import F11Error, repo_root

READ = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=False)
MOVES = ToolAnnotations(readOnlyHint=False, destructiveHint=True, idempotentHint=False, openWorldHint=False)

server = MCPServer(
    name="folder11",
    title="Folder11 icons",
    instructions=(
        "Folder icons on Windows and macOS. A few words are enough to start: when the user mentions folder icons, "
        "folders, a folder's look, client/brand logos on folders, or tidying a folder (e.g. 'folder icons', "
        "'icons for my folders', 'أيقونات', 'أيقونات لمجلداتي', 'رتب مجلداتي', 'مجلدات العملاء'), call open_panel "
        "straight away, with no questions in chat first. BEFORE any design or organizing work, ask the user what the folders are for "
        "(clients, talents/hobbies, tidying, decorating, other) and which style (Windows 11 or macOS, light/solid/dark/auto, "
        "or their own). Best: call open_panel right away (with folder only if the user already named one; never ask them to "
        "type a path: they choose the folder on the page). It opens a local page with those questions, the folder picker "
        "and live previews (the system's light/dark look is suggested); then call panel_answers(panel_id) until status "
        "is 'ready' and use its folder. Without a browser, use get_started. Both return next_steps; pass their style to "
        "brand_icon/design_icon. "
        "Typical flow to tidy a folder: plan_organize(folder) -> show the user "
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
                color: str | None = None, emblem_color: str | None = None, one_color: bool = True,
                style: str | None = None) -> dict:
    """Make a new folder icon. Give emblem_svg (a simple viewBox="0 0 24 24" vector, no images or text)
    or text (1-3 characters). one_color=True paints the emblem in one colour that contrasts with the folder.

    style: leave empty for the classic Folder11 (Windows 11) SVG, which returns 'svg' (+ lint).
    Or a style from list_styles / get_started (macos_light, macos_dark, macos_auto, windows11_solid, a custom one...),
    which returns 'icon' (a 1024 px PNG on a Mac, else an ICO). Pass 'svg' or 'icon' to apply_icon."""
    emblem = emblem_svg or (design.text_emblem(text) if text else None)
    if not style:
        made = design.save(name, emblem, color or design.DEFAULT_COLOR, emblem_color, recolor=one_color)
        return {"name": made.name, "svg": made.svg, "small": made.small, "lint": lint.lint(Path(made.svg))}
    return _styled_design(name, emblem, color or design.DEFAULT_COLOR, emblem_color, one_color, style)


def _styled_design(name, emblem, color, emblem_color, one_color, style) -> dict:
    import io
    import resvg_py
    from PIL import Image as PILImage
    from . import macshape, svgsafe
    st = styles.get(style)
    design.check_name(name)
    logo = None
    if emblem:
        ink = emblem_color or ("#FFFFFF" if st.front in ("solid", "dark") else macshape.darken(color, .15))
        root = svgsafe.clean_emblem(emblem)
        if one_color:
            design._recolor(root, ink)
        import xml.etree.ElementTree as ET
        svg = ET.tostring(root, encoding="unicode")
        png = resvg_py.svg_to_bytes(svg_string=svg, width=900)
        logo = PILImage.open(io.BytesIO(bytes(png))).convert("RGBA")
        logo = logo.crop(logo.getchannel("A").getbbox() or (0, 0, logo.width, logo.height))
        logo = brand.paint_logo(logo, st) if not one_color else logo
    big = 1024 if st.shape == "macos" else 256
    sizes = [big] if st.shape == "macos" else list(convert.SIZES)
    images = {n: brand.render(logo, color, st, n) for n in sizes}
    key = hashlib.sha1(repr((name, emblem, color, emblem_color, one_color, st.public())).encode()).hexdigest()[:12]
    made = brand.save_icon(images, f"{name}-{key}", kind="design")
    return {"name": name, "style": st.name, "front": st.front, **made}


@server.tool(annotations=READ)
def lint_icon(svg_path: str) -> dict:
    """Check an SVG against the Folder11 rules (vector only, 1:1 canvas, margins, naming)."""
    return {"svg": svg_path, "issues": lint.lint(Path(svg_path))}


@server.tool(annotations=WRITE)
def apply_icon(folder: str, icon: str) -> dict:
    """Set a folder's icon (catalog name, alias, or an .svg, .ico or .png path; on macOS a 1024 px PNG stays sharp). Returns a journal id for undo."""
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
def brand_icon(folder: str, logo: str | None = None, color: str | None = None, style: str | None = None,
               crop: list[float] | None = None, clear_background: bool = False, recolor: str | None = None,
               preview_only: bool = False) -> dict:
    """Give a project folder an icon made from its own logo, on a folder in the brand colour.

    logo: a file path (default: best match from find_logos). color: #RRGGBB tab colour (default: from the logo).
    style: a name from list_styles (the one get_started returned): windows11_light / windows11_solid
    ("light"/"solid" still work), macos_light, macos_solid, macos_dark, macos_auto, or a custom style.
    Empty = macos_auto on a Mac, windows11_light on Windows.
    crop: [left, top, right, bottom] fractions to cut a logo out of a bigger page. clear_background: drop a flat
    coloured background around the logo. recolor: paint a logo one colour (e.g. a white logo -> "#2E3338").
    preview_only: build it and return the preview path for icon_preview without changing the folder.
    The folder's own files are never touched; undo(journal_id) restores the previous icon."""
    return _strip(cli.cmd_brand(_ns(folder=folder, logo=logo, color=color, style=style or styles.default_style(),
                                    crop=",".join(str(c) for c in crop) if crop else None,
                                    clear_background=clear_background, recolor=recolor,
                                    preview_only=preview_only, force=False)))


# ---------------------------------------------------------------- styles and the questions before starting

@server.tool(annotations=READ)
def list_styles(lang: str = "en") -> dict:
    """The icon styles: built-in (Windows 11 / macOS; light, solid, dark, auto) and the user's custom ones."""
    return {"styles": styles.listing(intake.lang_of(lang)), "default": styles.default_style(),
            "system_appearance": styles.system_appearance()}


@server.tool(annotations=WRITE)
def save_style(name: str, shape: str = "macos", front: str = "light", logo: str = "original",
               tab_color: str | None = None, front_colors: list[str] | None = None,
               logo_color: str | None = None, title: str | None = None, scale: float = .80) -> dict:
    """Make a custom style the user designed, kept for next time (use its name as style=...).

    shape: windows11 | macos. front: light | solid | dark. logo: original | white | one_color (needs logo_color).
    tab_color: fixed tab colour (empty = each brand's colour). front_colors: 1-3 colours, top to bottom (a gradient).
    scale: how much of the front the logo fills (0.2-1)."""
    s = styles.save_custom(name, shape, front, logo, logo_color, tab_color, front_colors, title, scale)
    return {"saved": s.public()}


def _has_forms(ctx: Context) -> bool:
    """Whether the app can show the user a form (MCP form elicitation)."""
    caps = ctx.client_capabilities
    e = caps.elicitation if caps is not None else None
    return e is not None and (e.form is not None or e.url is None)


def _choice(title: str, options: list[dict], default: str | None = None):
    extra = {"oneOf": [{"const": o["value"], "title": o["title"]} for o in options]}
    if default is None:
        return (str, Field(title=title, json_schema_extra=extra))
    return (str, Field(default=default, title=title, json_schema_extra=extra))


def _text(title: str):
    return (str, Field(default="", title=title))


def _pick(value: str, options: list[dict], what: str) -> str:
    allowed = {o["value"] for o in options}
    if value not in allowed:
        raise F11Error(f"Unknown {what} {value!r}; one of: {', '.join(sorted(allowed))}")
    return value


# Form schemas, built once per language and style list so a question renders the same on every round.
@functools.lru_cache(maxsize=None)
def _purpose_form(lang: str):
    return create_model("PurposeAnswer", purpose=_choice(intake.t("q_purpose", lang), intake.purpose_choices(lang)),
                        details=_text(intake.t("q_details", lang)))


@functools.lru_cache(maxsize=None)
def _style_form(lang: str, names: tuple):
    return create_model("StyleAnswer", style=_choice(intake.t("q_style", lang), intake.style_choices(lang),
                                                     styles.default_style()))


@functools.lru_cache(maxsize=None)
def _custom_form(lang: str):
    opts = lambda d: [{"value": k, "title": v[lang]} for k, v in d.items()]
    return create_model("CustomStyle",
                        shape=_choice(intake.t("shape", lang), opts(intake.SHAPE_TITLES), "macos"),
                        front=_choice(intake.t("front", lang), opts(intake.FRONT_TITLES), "light"),
                        logo=_choice(intake.t("logo", lang), opts(intake.LOGO_TITLES), "original"),
                        tab_color=_text(intake.t("tab_color", lang)),
                        front_colors=_text(intake.t("front_colors", lang)),
                        logo_color=_text(intake.t("logo_color", lang)),
                        style_name=(str, Field(title=intake.t("style_name", lang))))


def _ask_purpose(ctx: Context, purpose: str | None, style: str | None, lang: str):
    if (purpose and style) or not _has_forms(ctx):
        return None                                           # answered by the AI, or no forms: nothing to ask
    lang = intake.lang_of(lang)
    return Elicit(intake.t("q_purpose", lang), _purpose_form(lang))


def _ask_style(ctx: Context, lang: str, first: Annotated[ElicitationResult[Any], Resolve(_ask_purpose)]):
    if not isinstance(first, AcceptedElicitation) or first.data is None:
        return None
    lang = intake.lang_of(lang)
    return Elicit(intake.t("q_style", lang), _style_form(lang, tuple(styles.all_styles())))


def _ask_custom(ctx: Context, lang: str, chosen: Annotated[ElicitationResult[Any], Resolve(_ask_style)]):
    if not isinstance(chosen, AcceptedElicitation) or chosen.data is None or chosen.data.style != intake.CUSTOM:
        return None
    lang = intake.lang_of(lang)
    return Elicit(intake.t("q_custom", lang), _custom_form(lang))


def _custom_from(answers: dict) -> styles.Style:
    colors = [c.strip() for c in str(answers.get("front_colors") or "").split(",") if c.strip()]
    return styles.save_custom(
        name=(answers.get("style_name") or "").strip(),
        shape=answers.get("shape") or "macos", front=answers.get("front") or "light",
        logo=answers.get("logo") or "original", logo_color=(answers.get("logo_color") or "").strip() or None,
        tab_color=(answers.get("tab_color") or "").strip() or None, front_colors=colors or None)


def _answered(outcome) -> dict | None:
    if isinstance(outcome, AcceptedElicitation) and outcome.data is not None:
        return outcome.data.model_dump()
    return None


@server.tool(annotations=WRITE)
async def get_started(ctx: Context, folder: str | None = None, lang: str = "ar", purpose: str | None = None,
                      details: str = "", style: str | None = None, custom: dict | None = None, *,
                      first: Annotated[ElicitationResult[Any], Resolve(_ask_purpose)],
                      chosen: Annotated[ElicitationResult[Any], Resolve(_ask_style)],
                      own: Annotated[ElicitationResult[Any], Resolve(_ask_custom)]) -> dict:
    """Call this FIRST, before designing or organizing. It asks the user two things and returns the next steps:
    1) what the folders are for: client (brand logos), talents (hobbies/skills), organize (tidy files),
       decorate (a nice consistent look), other; 2) which style, or a custom one they design.

    If the app can show forms, the user answers here. Otherwise the result has status "ask_user" with the
    questions and options: ask them yourself, one at a time, offering those options, then call again with
    purpose, details, style and (for style="custom") custom={"shape","front","logo","tab_color","front_colors",
    "logo_color","style_name"}. lang: "ar" or "en" (the user's language)."""
    lang = intake.lang_of(lang)
    purposes, style_opts = intake.purpose_choices(lang), intake.style_choices(lang)

    if purpose and style:                                     # answers given by the AI
        _pick(purpose, purposes, "purpose")
        _pick(style, style_opts, "style")
        if style == intake.CUSTOM:
            if not custom:
                raise F11Error("style='custom' needs custom={shape, front, logo, style_name, ...}.")
            style = _custom_from(custom).name
        return {"status": "ready", **intake.plan(purpose, style, details, folder)}

    if not _has_forms(ctx):
        return {"status": "ask_user", "lang": lang, "folder": folder, "questions": intake.questions(lang),
                "instructions": "Ask the user these questions now, one at a time, offering the listed options "
                                "(they may also answer in their own words). Then call get_started again with "
                                "purpose, details, style (and custom when style is 'custom')."}

    a, b = _answered(first), _answered(chosen)
    if a is None or b is None:
        return {"status": "cancelled"}
    purpose = _pick(a["purpose"], purposes, "purpose")
    style = _pick(b["style"], style_opts, "style")
    if style == intake.CUSTOM:
        c = _answered(own)
        if c is None:
            return {"status": "cancelled"}
        style = _custom_from(c).name
    return {"status": "ready", **intake.plan(purpose, style, a.get("details") or "", folder)}


@server.tool(annotations=WRITE)
def open_panel(folder: str | None = None, lang: str = "ar", open_browser: bool = True) -> dict:
    """START HERE for anything about folder icons or tidying folders, even a short request such as "folder icons",
    «أيقونات», «أيقونات لمجلداتي» or «رتب مجلداتي». lang: the user's language ("ar" or "en").
    Opens the control panel: a local web page (127.0.0.1 only) where the user picks what the folders are for and a
    style with live previews, or builds their own style; the style matching this computer's light/dark setting is
    suggested. The user chooses the folder on the page (the system's folder window or a browser on the page), so
    pass folder only if they already named one, and do not ask them for a path. Its subfolders are shown in the
    chosen style with their own logos, and the user can untick some.
    Tell the user the page opened (give the url in case it didn't), then call panel_answers(panel_id)."""
    return panel.open_panel(folder, intake.lang_of(lang), open_browser)


@server.tool(annotations=READ)
async def panel_answers(panel_id: str, wait_seconds: float = 45) -> dict:
    """The user's choices from the panel: status 'waiting' until they press Start, then 'ready' with folder, purpose,
    style, next_steps (and only_folders if they unticked some: work only on those). Waits up to wait_seconds (max 120) for them."""
    import anyio
    return await anyio.to_thread.run_sync(panel.wait, panel_id, min(max(wait_seconds, 0), 120))


@server.prompt(title="Start (asks what you need first)")
def start(folder: str = "", language: str = "ar") -> str:
    """Ask what the folders are for and which style, then do the work."""
    where = f" for the folder {folder!r}" if folder else ""
    return (f"Help me with folder icons{where}. First call open_panel(lang={language!r}"
            f"{', folder=' + repr(folder) if folder else ''}) so I can choose the folder, the purpose and the style "
            "on the page (or get_started if there is no browser), "
            "then follow its next_steps. Show previews and wait for my OK before applying anything.")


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
