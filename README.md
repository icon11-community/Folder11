<p align="center">
  <img src="https://github.com/Icon11-community.png?size=250" alt="Folder11 logo" width="160"/>
</p>

<h1 align="center">Folder11</h1>

<p align="center">
  1,700+ Windows 11 style folder icons, and a tool that puts them on your folders for you,<br>
  on <b>Windows and macOS</b>, from a few words to Claude or from the command line.
</p>

> Icons may or may not contain trademarks, registered trademarks, or branded logos. You are allowed to use these
> icons for personal purposes only. You are not allowed to use them for any other purpose, including but not limited
> to commercial use, without the express permission of the copyright holder of the trademark, registered trademark,
> or branded logo.

## Contents

- [What you get](#what-you-get)
- [Install](#install)
- [Use it](#use-it)
- [Styles](#styles)
- [Safe by design](#safe-by-design)
- [Command line](#command-line)
- [Update or remove](#update-or-remove)
- [بالعربي](#بالعربي)
- [Contributing icons](#contributing-icons)
- [More documentation](#more-documentation)

## What you get

- **The icon set:** 1,772 SVG icons in [`svg/`](svg) (about 1,360 subjects, many with variants) and small-size
  versions in [`small/`](small). Ready-made ICO files: [Folder11-ico](https://github.com/icon11-community/Folder11-ico).
- **Brand icons:** a folder icon made from each client's or project's own logo (SVG, PNG, PDF, AI) in its brand colour.
- **Icons for any topic:** find one of the 1,700+ icons by name or topic (English or Arabic), or design a new one.
- **Tidy a folder:** sort loose files into named subfolders, each with a matching icon.
- **Windows 11 and macOS looks**, light, solid or dark, one that follows your system's light/dark mode, or your own.
- **A small control panel** in your browser to choose the folder, the purpose and the style, with live previews.
- **Undo for everything**, exactly as it was.

## Install

**One line.** It installs everything it needs ([uv](https://docs.astral.sh/uv/) included) and connects Folder11 to
Claude Code and Claude Desktop.

Mac (Terminal):

```bash
curl -LsSf https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.ps1 | iex
```

Restart Claude Desktop once if it was open.

**Or one file**, for Claude Desktop only: download `folder11-<version>.mcpb` (Windows) or
`folder11-<version>-macos.mcpb` (Mac with Apple silicon) from the
[releases page](https://github.com/Mulhamx4/Folder11/releases) and double-click it.

**Other AI apps** (Cursor, Windsurf, VS Code...): add this MCP server to the app's settings.

```json
{ "mcpServers": { "folder11": { "command": "uvx", "args": ["--from", "git+https://github.com/Mulhamx4/Folder11", "f11", "mcp"] } } }
```

## Use it

Open a new chat and say a few words, for example *"folder icons"*, *"icons for my client folders"* or
«أيقونات لمجلداتي». A control panel opens in your browser:

1. **Choose the folder**, in your system's own folder window or by browsing on the page.
2. **Say what the icons are for:** clients and projects, talents and hobbies, tidying up, decorating, or something else.
3. **Pick a style** while watching a live preview on a light or dark desktop. The style that matches your system is
   already suggested. Or build your own: folder shape, front colours, tab colour, how the logo is painted and how big.
4. **Check your folders**, shown in that style with their own logos. Untick any you want left as they are.
5. Press **Start**.

Claude then shows you the icons and waits for your OK before applying anything. Say *"undo that"* to go back.

Without a browser, Claude asks the same questions in the chat.

## Styles

| Style | Looks like |
|---|---|
| `windows11_light` | Windows 11 folder, white front, tab in the brand colour |
| `windows11_solid` | Windows 11 folder all in the brand colour, white logo |
| `windows11_dark` | Windows 11 folder, dark front, tab in the brand colour |
| `macos_light` | macOS folder, white front, tab in the brand colour |
| `macos_solid` | macOS folder all in the brand colour |
| `macos_dark` | macOS folder, dark front, tab in the brand colour |
| `windows11_auto`, `macos_auto` | Light or dark, following the computer's setting at the time |
| your own | Saved from the panel (or `save_style`) and reused by name |

macOS styles are made at 1024 px, so they stay sharp in Finder at any size.

## Safe by design

- **Your files are never edited, moved or renamed** when setting icons. Only the folder's icon changes.
- **Moving files only happens after you approve a plan**, and the plan is shown first.
- **Every change has an undo id.** Undo puts back the previous icon or the files exactly.
- **Where the icon lives:** on Windows, a hidden `.f11-….ico` and `desktop.ini` inside the folder; on macOS, the
  folder's invisible `Icon\r` file, the same place Finder's "Paste icon" uses. The icon moves with the folder.
- **The control panel is local:** it runs on `127.0.0.1` only, behind a one-time link.

## Command line

The installer also gives you `f11`:

```bash
f11 panel ~/Clients                          # the control panel for a folder
f11 brand ~/Clients/Acme --logo logo.svg     # an icon from a logo (add --preview-only to look first)
f11 search camera                            # find icons (English or Arabic)
f11 apply ~/Photos camera                    # set an icon
f11 auto ~/Downloads --plan-only             # plan tidying a folder; then f11 execute <plan_id>
f11 undo                                     # undo the last change
```

Add `--json` for machine-readable output. All commands: `f11 --help` and [tools/f11/README.md](tools/f11/README.md).

## Update or remove

- **Update:** run the install line again.
- **Disconnect from Claude:** `f11 setup --remove`.
- **Remove the tool:** `uv tool uninstall f11`.

## بالعربي

**التثبيت بسطر واحد:** انسخ السطر الخاص بنظامك من قسم [Install](#install) والصقه في Terminal (ماك) أو
PowerShell (ويندوز). يثبّت كل شي ويربط Folder11 مع Claude Code وClaude Desktop.

**الاستخدام:** افتح محادثة جديدة وقل «أيقونات لمجلداتي» أو «رتب مجلداتي». تنفتح لوحة صغيرة في المتصفح:
تختار المجلد، ثم الغرض (عملاء ومشاريع، مواهب وهوايات، ترتيب، تزيين، أو سبب آخر)، ثم الستايل مع معاينة
مباشرة على خلفية فاتحة أو داكنة، وتشوف مجلداتك بشعاراتها قبل ما تضغط «ابدأ». الستايل المناسب لوضع جهازك
(فاتح أو داكن) يكون مقترح، وتقدر تصمم ستايلك الخاص وتحفظه.

ملفاتك ما تتعدل أبداً، وكل تغيير تقدر تتراجع عنه.

## Contributing icons

Contributions to the icon set are very welcome. Please keep to these rules so every icon fits the set.

**Drawing.** Templates are in [`template/`](template) (`.ai` and `.fig`). Any vector program is fine.

- SVG vector only, with no embedded raster images, on a square (1:1) canvas.
- On a 256 px canvas the margins are: left 17 px, right 15 px, bottom 46 px, top 34 px for the back and 62 px for
  the front.
- Don't replace an existing icon; add a numbered variant instead.
- `f11 lint svg/your_icon.svg` checks these rules for you.

**Small sizes (optional).** [`small/`](small) holds versions tuned for 32, 24, 20 and 16 px, with the same file
names as in `svg/`.

**File names.** snake_case. The first icon of a subject has no number; variants are numbered from 1:

```
svg/my_folder.svg
svg/my_folder-1.svg
svg/my_folder-2.svg
small/my_folder.svg
```

**Commit messages**, in English: `feat:` for a new or changed icon, `docs:` for documentation, `chore:` for changes
users won't see, `ci:` for workflows. Add `!` for a breaking change, e.g. `feat!: replace an existing icon`.

## More documentation

- [mcpb/README.md](mcpb/README.md): the MCP server, its tools and prompts, and building the Claude Desktop extension.
- [tools/f11/README.md](tools/f11/README.md): the `f11` command line in full.
- [skills/folder11/SKILL.md](skills/folder11/SKILL.md): a skill for AI agents that use the command line.
