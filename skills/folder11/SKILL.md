---
name: folder11
description: Design Windows 11 style folder icons, apply them to folders, and tidy a whole folder into icon-labelled subfolders with one command, using the f11 CLI or its MCP server. Use when the user wants folder icons, a custom folder look, to make project folder icons from a client's logo, or to organize/sort/clean up a folder on Windows or macOS (Arabic: رتب مجلد، أيقونة مجلد، نظم الملفات، أيقونة من الشعار).
---

# Folder11 (f11)

Requires `f11` on PATH (`uv tool install git+https://github.com/Mulhamx4/Folder11`, or `dist\f11\f11.exe`).
Always add `--json`; every change returns a `journal` id that `f11 undo <id>` reverts exactly.

## Before you start (MCP)
Prefer `open_panel(folder)`: a local page (127.0.0.1) with the questions, every style with live previews
(the system's light/dark style is suggested), a custom-style builder and the subfolders previewed with their own logos.
Then `panel_answers(panel_id)` until `status` is `ready`. CLI: `f11 panel "<folder>"`. Without a browser, call `get_started`. It asks the user what the folders are for (clients, talents/hobbies, tidying, decorating,
other) and which style: Windows 11 or macOS, light / solid / dark, `macos_auto` (follows the Mac's light or dark
setting), or a custom style they design (shape, front colours, tab colour, how the logo is painted). If the app has no
forms it returns `status: "ask_user"` with the questions and options: ask them one at a time, then call it again
with the answers. Pass the returned `style` to `brand_icon` / `design_icon` and follow `next_steps`.
CLI: `f11 brand ... --style macos_light` (any name from `list_styles`).

## Tidy a folder
1. `f11 auto "<folder>" --plan-only --json` → summarise the plan for the user.
2. Unsorted files (`plan.skipped` with reason "no rule matched"): propose groups yourself, or rerun with `--ai <provider>`.
3. On approval: `f11 execute <plan_id> --json`. Report moved count, icons set, and the journal id.

## Icon for one folder
1. `f11 search "<topic>" --json` (Arabic words work).
2. Good match (score ≥ 75): `f11 apply "<folder>" <name> --json`.
3. Otherwise design: write a 24×24 emblem SVG of simple filled paths (no text/images/scripts) to a file, then
   `f11 design <snake_case_name> --emblem <file> --color "<hex>" --emblem-color "#FFFFFF" --json`,
   confirm `lint` is empty, and `f11 apply "<folder>" "<returned svg>" --json`.

## Rules
- Ask before moving files unless the user already said to go ahead.
- Never use `--force`; never edit `desktop.ini` yourself.
- If the user is unhappy: `f11 undo <journal id> --json`.

## Icon from a project's logo
For client or project folders. Never edit, move or rename anything inside them.
1. `f11 logos "<folder>" --json` → pick the real logo (a clean SVG/AI/PDF of the logo, not a mockup or guideline page).
2. `f11 brand "<folder>" --logo "<file>" --preview-only --json` → show the user `preview` (256 px PNG).
   Default style: white front, tab in the brand colour, logo in its own colours. `--style solid` = coloured folder, white logo.
   Fix a bad preview with `--color "#RRGGBB"`, `--crop l,t,r,b` (fractions, to cut a logo out of a page),
   `--clear-background` (logo sits on a coloured box), or `--recolor "#2E3338"` (white logo invisible on the light front).
3. After approval run it without `--preview-only`. Skip folders that already have a custom icon unless asked
   (`f11 status`).
