---
name: folder11
description: Design Windows 11 style folder icons, apply them to folders, and tidy a whole folder into icon-labelled subfolders with one command, using the f11 CLI or its MCP server. Use when the user wants folder icons, a custom folder look, or to organize/sort/clean up a folder on Windows (Arabic: رتب مجلد، أيقونة مجلد، نظم الملفات).
---

# Folder11 (f11)

Requires `f11` on PATH (`uv tool install -e ".[all]"` in the Folder11 repo, or `dist\f11\f11.exe`).
Always add `--json`; every change returns a `journal` id that `f11 undo <id>` reverts exactly.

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
