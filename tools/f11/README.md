# f11 — Folder11 command-line tool

Find, design and apply Windows 11 style folder icons, and tidy a whole folder with one command.
Built so that **any AI** can drive it: every command speaks `--json`, there is an MCP server, and
`AGENTS.md` / `skills/folder11/SKILL.md` tell agents how to use it.

## Install (Windows and macOS)

**For Claude Desktop, Claude Code, Cursor and other AI apps, see [mcpb/README.md](../../mcpb/README.md)**
(one-click `.mcpb` extension, or one command).

As a command-line tool:

```powershell
curl -LsSf https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.sh | sh   # Mac/Linux: f11 + Claude setup
uv tool install git+https://github.com/Mulhamx4/Folder11    # just the tool; `f11 setup` connects Claude
# or from a checkout:  uv tool install -e ".[all]"
f11 --version
```

Or build a standalone `f11.exe` with all icons inside (no Python needed): `.\scripts\build-exe.ps1` → `dist\f11\f11.exe`.

## The one command

```powershell
f11 auto "D:\Downloads"                 # shows the plan, asks, then moves files and sets icons
f11 auto "D:\Downloads" --yes --lang ar # Arabic folder names, no question
f11 auto "D:\Downloads" --ai anthropic  # an AI also groups files the rules don't know (invoices, a trip, ...)
f11 undo                                # puts every file and icon back exactly
```

What happens: known file types go to category folders (`tools/f11/data/organize.json`, editable; `F11_RULES` points to your own copy);
with `--ai`, the rest is grouped by meaning (the model sees **only names, sizes and dates**); every new folder gets
a matching Folder11 icon, or a newly designed one when none fits. Subfolders you already have are never touched,
unfinished downloads and hidden/system files stay, name clashes become `name (2).ext`.
Drive roots, Windows/Program Files, your profile folder, AppData and git repositories are refused unless `--force`;
on macOS also /System, /Library, ~/Library and app bundles. On a Mac the icon is stored in the folder's invisible `Icon\r` file.

## All commands

| Command | What it does |
|---|---|
| `f11 search pictures` | Best matching icons (`f11 search صور` works too) |
| `f11 info obsidian` | One icon and its numbered variants |
| `f11 convert claude [-o x.ico]` | Multi-size ICO 16–256 px; ≤32 px use `small/` |
| `f11 apply "D:\Photos" pictures` | Icon on a folder (catalog name, alias, `.svg` or `.ico`) |
| `f11 reset "D:\Photos"` / `f11 status "D:\Photos"` | Remove / show the custom icon |
| `f11 design my_icon --emblem e.svg --color "#3B82F6"` | New icon: Folder11 folder shape + your emblem |
| `f11 design my_icon --text ع` / `--prompt "travel" --ai ollama` | Emblem from text, or drawn by an AI |
| `f11 lint svg\*.svg` | Check icons against the README rules (vector only, 1:1, margins, naming) |
| `f11 logos "D:\Clients\Acme"` | Likely logo files inside a project folder, best first |
| `f11 brand "D:\Clients\Acme"` | Icon from the project's own logo on a folder in its brand colour (`--logo`, `--color`, `--style solid`, `--crop`, `--clear-background`, `--recolor`, `--preview-only`) |
| `f11 organize D:\X` | Like `auto` without icons |
| `f11 auto D:\X --plan-only` then `f11 execute <plan-id>` | Review first, run later |
| `f11 undo [id]` / `f11 journal` | Undo anything exactly / list changes |
| `f11 mcp` | MCP server on stdio |
| `f11 shell install` / `uninstall` | Explorer right-click menu: "Organize with Folder11", "Folder11 icon..." (Windows only) |

Designs go to `%LOCALAPPDATA%\Folder11\designs` (or `F11_HOME`); `--to-repo` writes them into `svg/` and `small/`
for a contribution. Names follow the README: snake_case, and an existing name gets the next `-N`, never overwritten.

## AI providers

| `--ai` | Needs | Default model (`F11_MODEL` overrides) |
|---|---|---|
| `anthropic` (`claude`) | `pip install "f11[anthropic]"`, then `ant auth login` or `ANTHROPIC_API_KEY` | `claude-opus-5-5` |
| `openai` | `OPENAI_API_KEY` | `gpt-5` |
| `gemini` | `GEMINI_API_KEY` | `gemini-2.5-flash` |
| `ollama` (`local`) | Ollama running locally, offline | `llama3.1` (tested with `qwen2.5vl:7b`) |

`F11_AI` sets the default provider. Keys are read from the environment only and never written anywhere.
Every answer is checked: unknown or duplicate files are ignored, folder names are sanitised, emblem SVGs with
images, scripts, external links or entities are rejected. Small local models group files well but draw plain emblems.

## Claude Desktop / Claude Code / Cursor (MCP)

Install steps: [mcpb/README.md](../../mcpb/README.md). With `f11` already on PATH:

```json
{ "mcpServers": { "folder11": { "command": "f11", "args": ["mcp"] } } }
```

`open_panel` / `f11 panel <folder>` opens a local control panel (127.0.0.1, one-time token) with the same questions,
live previews and the system's light/dark style suggested; `panel_answers` returns the choices.
Before any work the AI calls `get_started`, which asks what the folders are for and which style (a form when the app
supports MCP elicitation, otherwise the AI asks in chat). Styles: `windows11_light`, `windows11_solid`, `macos_light`,
`macos_solid`, `macos_dark`, `macos_auto`, and custom ones saved with `save_style` (kept in `<F11_HOME>/styles`).
macOS styles give a 1024 px PNG, which `apply_icon` uses as is on a Mac.

Tools: `get_started`, `list_styles`, `save_style`, `search_icons`, `icon_preview`, `design_icon`, `lint_icon`, `apply_icon`, `reset_icon`, `folder_status`,
`find_logos`, `brand_icon`, `plan_organize`, `execute_plan`, `undo`, `recent_changes`. Prompts: `tidy_folder`,
`folder_icon`, `brand_project_folders`. The connected AI can draw emblems and group files itself
(`design_icon(emblem_svg=...)`, `plan_organize(groups=[...])`), so no API key is needed on the machine.
Files only move through `execute_plan`, which accepts only a plan id that `plan_organize` created.

## How applying works

The ICO is copied into the folder as hidden `.f11-<hash>.ico` (the name changes with the content, so Explorer's
icon cache never shows an old picture); `desktop.ini` (UTF-16, hidden + system) gets `IconResource=` under
`[.ShellClassInfo]`, other lines untouched; the folder gets the read-only attribute; Explorer is notified.
Each change is journaled first (`%LOCALAPPDATA%\Folder11\journal`) so `f11 undo` restores exact bytes and attributes.

## Tests

```powershell
uv venv; uv pip install -e ".[test]"; .venv\Scripts\python -m pytest
```
