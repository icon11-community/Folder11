# Folder11 for Claude and other AI apps (MCP)

Folder11 gives your AI app tools to **tidy folders**, **give folders icons**, and **make project icons from a
client's logo** on Windows and macOS. Nothing inside your folders is edited, and every change can be undone.

## Install — pick one

### 1. Claude Desktop: one click (recommended, no Python needed)

1. From the [latest release](https://github.com/Mulhamx4/Folder11/releases/latest) download
   **Windows:** `folder11-<version>.mcpb` · **Mac (Apple silicon, M1 and later):** `folder11-<version>-macos.mcpb`.
2. Double-click it (or drag it into **Claude Desktop → Settings → Extensions**) and press **Install**.

Intel Mac: use option 2 or 3 below.

### 2. Claude Code: one command (needs [uv](https://docs.astral.sh/uv/))

```powershell
claude mcp add folder11 -- uvx --from git+https://github.com/Mulhamx4/Folder11 f11 mcp
```

### 3. Any other MCP app (Cursor, Windsurf, VS Code, ...)

```json
{ "mcpServers": { "folder11": { "command": "uvx", "args": ["--from", "git+https://github.com/Mulhamx4/Folder11", "f11", "mcp"] } } }
```

No uv? Windows: unzip `f11-windows-<version>.zip` from the release and use `"command": "C:\\path\\to\\f11\\f11.exe", "args": ["mcp"]`.

The first time a tool needs the icons, the uv install downloads them once (about 10 MB) to
`%LOCALAPPDATA%\Folder11\icons` (Windows) or `~/Library/Application Support/Folder11/icons` (Mac).
The `.mcpb` files already include them. Mac without uv: `brew install uv`.

**Where the icon goes:** Windows keeps it as a hidden `.f11-….ico` plus `desktop.ini` inside the folder; macOS keeps
it in the folder's invisible `Icon\r` file, the way Finder's own "Paste icon" does. Either way the icon moves with
the folder, and undo restores the previous icon exactly. Undo a change on the system that made it.

## Use it

Just ask, in English or Arabic, or pick one of the ready prompts from the **+** menu:

Claude first asks two short questions (a form, or in chat): **what the icons are for** — clients and projects,
talents and hobbies, tidying up, decorating, or something else — and **which style**: Windows 11 or macOS, light,
solid, dark, *auto* (follows your Mac's light/dark setting), or **your own style** (shape, colours, how the logo is
painted), which is saved for next time. Pick **Start** from the **+** menu to begin that way. Where a browser is available Claude opens a small **control panel**
instead: a local page with live previews of every style on a light or dark desktop, the style that matches your
system already suggested, and your folders previewed with their own logos (`f11 panel <folder>` opens it too).

| Prompt | Example request |
|---|---|
| **Tidy a folder** | "Tidy my Downloads folder" · «رتب مجلد التنزيلات» |
| **Icon for a folder** | "Give D:\Photos a nice icon" · «حط أيقونة لمجلد الصور» |
| **Brand icons for project folders** | "Make icons from each client's logo in D:\Clients" · «سوّ أيقونات من شعار كل مشروع» |

Claude shows you the plan or a preview first and waits for your OK. To go back, say "undo that" — every change
has an undo id.

| Tool | What it does |
|---|---|
| `search_icons`, `icon_preview` | Find one of 1,700+ icons and show it |
| `apply_icon`, `reset_icon`, `folder_status` | Set, remove or read a folder's icon |
| `design_icon`, `lint_icon` | Make a new icon from an emblem Claude draws, or from 1-3 letters |
| `find_logos`, `brand_icon` | Icon from a project's own logo (SVG, PNG, PDF, AI) in its brand colour |
| `plan_organize`, `execute_plan` | Sort loose files into named subfolders with icons (moves only after a plan) |
| `undo`, `recent_changes` | Undo anything exactly |
| `get_started`, `list_styles`, `save_style` | The questions before starting; styles, including your own |

## Build the extension yourself

```powershell
.\scripts\build-mcpb.ps1 -Rebuild    # Windows: needs Python 3.10+, uv and Node.js; writes dist\folder11-<version>.mcpb
```

```bash
./scripts/build-mac.sh                # Mac: needs Python 3.10+ and Node.js; writes dist/folder11-<version>-macos.mcpb
```

Pushing a tag like `v0.2.0` makes the `f11 release` workflow test on Windows and macOS, then publish the Windows `.mcpb` and zip and the macOS `.mcpb`.
Keep `version` in `mcpb/manifest.json` equal to the package version (a test checks it).
