# f11 — Folder11 command-line tool

Find an icon among the ~1,770 Folder11 SVGs, turn it into a Windows `.ico`, and put it on a folder — from a terminal or from an AI agent.

## Install (Windows)

```powershell
cd path\to\Folder11
pipx install -e .        # or: uv tool install -e .
f11 --version
```

Run `f11` from inside the Folder11 checkout, or set `F11_REPO` to its path.

## Commands

| Command | What it does |
|---|---|
| `f11 search pictures` | Best matching icons (aliases work too: `f11 search صور`) |
| `f11 info obsidian` | One icon and its numbered variants |
| `f11 convert claude [-o out.ico]` | Multi-size ICO: 16, 20, 24, 32, 48, 64, 256 px; ≤32 px use `small/` when it exists |
| `f11 apply "D:\Photos" pictures` | Give a folder an icon (catalog name, alias, `.svg` or `.ico`) |
| `f11 reset "D:\Photos"` | Remove the custom icon, keep other `desktop.ini` settings |
| `f11 status "D:\Photos"` | Show the folder's current icon |
| `f11 undo [id]` | Undo the last change (or a given journal id) exactly |
| `f11 journal` | Recent changes |
| `f11 index` | Write `catalog.json` |

Add `--json` to any command for machine-readable output: `{"ok": true, ...}` or `{"ok": false, "error": "..."}`, exit code 1 on error.

## How applying works

1. The ICO is copied into the folder as a hidden system file `.f11-<hash>.ico`, so the icon travels with the folder. The name changes with the content, so Explorer's icon cache never shows an old picture.
2. `desktop.ini` (UTF-16, hidden + system) gets `IconResource=.f11-<hash>.ico,0` under `[.ShellClassInfo]`; other lines stay untouched.
3. The folder gets the read-only attribute (Windows only reads `desktop.ini` then).
4. Explorer is notified (`SHChangeNotify`), no restart needed.

Every apply/reset first snapshots the folder into a journal (`%LOCALAPPDATA%\Folder11\journal`, or `F11_HOME`), so `f11 undo` restores the exact bytes and attributes. Drive roots and Windows/Program Files folders are refused unless you pass `--force`.

## Tests

```powershell
uv venv; uv pip install -e ".[test]"; .venv\Scripts\python -m pytest
```
