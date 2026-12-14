# Instructions for AI agents

This fork adds `f11`, a CLI for Windows 11 style folder icons (see `tools/f11/README.md`).
Do not edit `svg/` or `small/` unless asked to add an icon; follow the README's icon rules if you do.

## Giving folders icons

1. Find an icon: `f11 search "<word>" --json` (English or Arabic words; aliases in `tools/f11/data/aliases.json`).
2. Apply it: `f11 apply "<folder>" <icon-name> --json`. Keep the returned `journal` id.
3. If the user does not like it: `f11 undo <journal-id> --json`.

Always use `--json` and check `ok`. Never pass `--force` unless the user explicitly asked to change a system folder.
Do not edit `desktop.ini` by hand; `f11` keeps it consistent and undoable.

## Not built yet

Designing new icons (`f11 design`), organizing a folder (`f11 organize`, `f11 auto`) and the MCP server are
planned phases; don't promise them as working.
