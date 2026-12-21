# Folder11 for Claude and other AI apps (MCP)

Folder11 gives your AI app tools to **tidy folders**, **give folders icons**, and **make project icons from a
client's logo** on Windows and macOS. Nothing inside your folders is edited, and every change can be undone.

## Install — pick one

### 1. One line: Claude Code and Claude Desktop together (recommended)

Mac (Terminal): `curl -LsSf https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.sh | sh`

Windows (PowerShell): `irm https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.ps1 | iex`

It installs [uv](https://docs.astral.sh/uv/) if needed, installs `f11`, and runs `f11 setup`, which adds Folder11
to Claude Code (every project) and to Claude Desktop's config (a `.bak` copy is kept). Restart Claude Desktop once,
then open a new chat and say *"folder icons"* or «أيقونات لمجلداتي». Run the line again to update;
`f11 setup --remove` disconnects it.

Already have uv? `claude mcp add folder11 --scope user -- uvx --from git+https://github.com/Mulhamx4/Folder11 f11 mcp`

### 2. Claude Desktop: one click (no Python needed)

1. From the [releases page](https://github.com/Mulhamx4/Folder11/releases) download
   **Windows:** `folder11-<version>.mcpb` · **Mac (Apple silicon, M1 and later):** `folder11-<version>-macos.mcpb`.
2. Double-click it (or drag it into **Claude Desktop → Settings → Extensions**) and press **Install**.

Intel Mac: use option 1 or 3, or build it yourself (below).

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

Before any work Claude opens a small **control panel** in your browser (a page on your own computer only):

1. **What the icons are for:** clients and projects, talents and hobbies, tidying up, decorating, or something else.
2. **Which style**, with live previews on a light or dark desktop: Windows 11 or macOS, light, solid, dark, or
   *auto* (follows your system's light/dark mode, and is suggested by default). Or **build your own style**
   (shape, front colours, tab colour, how the logo is painted, logo size); it is saved for next time.
3. **Your folders**, previewed with their own logos. Untick any you want left alone, then press **Start**.

Without a browser Claude asks the same questions as a form or in chat. `f11 panel <folder>` opens the panel from a
terminal, and **Start** in the **+** menu begins the same way.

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
| `open_panel`, `panel_answers` | The control panel: purpose, style and live previews before starting |
| `get_started`, `list_styles`, `save_style` | The same questions without a browser; styles, including your own |

## Build the extension yourself

```powershell
.\scripts\build-mcpb.ps1 -Rebuild    # Windows: needs Python 3.10+, uv and Node.js; writes dist\folder11-<version>.mcpb
```

```bash
./scripts/build-mac.sh                # Mac: needs Python 3.10+ and Node.js; writes dist/folder11-<version>-macos.mcpb
```

Pushing a tag like `v0.2.0` makes the `f11 release` workflow test on Windows and macOS, then publish the Windows `.mcpb` and zip and the macOS `.mcpb`.
Keep `version` in `mcpb/manifest.json` equal to the package version (a test checks it).
