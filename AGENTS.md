# Instructions for AI agents

This fork adds `f11` (see `tools/f11/README.md`): Windows 11 style folder icons and one-command folder tidying.
Do not edit `svg/` or `small/` unless asked to add an icon; follow the README's icon rules if you do.

## Always

- Use `--json` and check `"ok"`. Keep the `journal` id from every change and tell the user; `f11 undo <id>` reverts it.
- Never pass `--force` unless the user explicitly asked to touch a protected folder.
- Never edit `desktop.ini` by hand.

## Tidy a folder ("رتب مجلد التنزيلات")

1. `f11 auto "<folder>" --plan-only --json` and show the user the plan (folders, file counts, what stays).
2. Files the rules left in `skipped` can be grouped by you: over MCP call `plan_organize(folder, groups=[...])`;
   from the CLI use `--ai <provider>` if one is configured.
3. When the user agrees: `f11 execute <plan_id> --json` (or `f11 auto "<folder>" --yes --json` if they said go ahead).

## Give one folder an icon

`f11 search "<word>" --json` → `f11 apply "<folder>" <name> --json`.
No good match (score below ~75)? Design one: write a simple `viewBox="0 0 24 24"` emblem SVG (filled paths,
no text, no images), save it, then `f11 design <snake_name> --emblem <file> --color "#RRGGBB" --emblem-color "#FFFFFF" --json`
and apply the returned `svg`. Check the returned `lint` list is empty.

## MCP

`f11 mcp` serves the same features as tools, plus three prompts (`tidy_folder`, `folder_icon`,
`brand_project_folders`); see `skills/folder11/SKILL.md`. Install for users: `mcpb/README.md`.
For a client or project folder, `f11 brand <folder>` (MCP: `find_logos` then `brand_icon`, preview first)
puts the project's own logo on a folder in its brand colour; files inside are never touched.
Keep `mcpb/manifest.json` (version, tools, prompts) in step with the server; `tests/test_brand.py` checks it.
Folder icons work on Windows (`winfolder.py`, desktop.ini) and macOS (`macfolder.py`, `Icon\r` via osascript);
always go through `folders.py`, which picks one and keeps undo exact. macOS tests run only on a Mac (CI).
