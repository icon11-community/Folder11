<p align="center">
  <img src="https://github.com/Icon11-community.png?size=250" alt="logo"/>
</p>

> Icons may or may not contain trademarks, registered trademarks, or branded logos. You are allowed to use these icons for personal purposes only. You are not allowed to use them for any other purpose, including but not limited to commercial use, without the express permission of the copyright holder of the trademark, registered trademark, or branded logo.

[![English](https://img.shields.io/badge/-English-E4405F?style=for-the-badge)
](/README.md)
[![Bahasa](https://img.shields.io/badge/-Bahasa%20Indonesia-E4405F?style=for-the-badge)
](/README.id.md)
[![简体中文](https://img.shields.io/badge/Chinese%20Simplified-E4405F?style=for-the-badge)
](/README.zh_cn.md)

Folder11 is Windows 11-like custom directory icon. See [Folder11-ico](https://github.com/icon11-community/Folder11-ico) for ICO format.

## Use Folder11 from Claude (MCP)

Give folders icons, make icons from each client's logo, or tidy a folder, on **Windows and macOS**, just by asking
Claude in English or Arabic. Nothing inside your folders is edited, and every change can be undone.

**Install with one line.** It sets up everything (uv included) and connects Folder11 to Claude Code and
Claude Desktop. Run it again any time to update.

Mac (Terminal):

```bash
curl -LsSf https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.sh | sh
```

Windows (PowerShell):

```powershell
irm https://raw.githubusercontent.com/Mulhamx4/Folder11/main/install.ps1 | iex
```

Or **one file** for Claude Desktop: download the `.mcpb` from the [releases page](https://github.com/Mulhamx4/Folder11/releases)
and double-click it.

**Use it with a few words.** Open a new chat and say *"folder icons"* or «أيقونات لمجلداتي». A small **control
panel** opens in your browser:

1. choose the folder (your system's folder window, or browse on the page);
2. pick what the icons are for: clients, talents and hobbies, tidying, decorating, or something else;
3. pick a style while watching live previews on a light or dark desktop. The style that matches your system's
   light or dark mode is already suggested, or build your own style (shape, colours, logo) and keep it;
4. see your folders in that style with their own logos, untick any you want left alone, and press **Start**.

Claude then shows the icons and waits for your OK before applying anything. Say "undo that" to go back.

Other apps (Claude Desktop, Cursor, VS Code...) and all tools: [mcpb/README.md](mcpb/README.md).
Command line (`f11 panel <folder>`, `f11 brand`, `f11 auto`...): [tools/f11/README.md](tools/f11/README.md).

## Table of Contents

- [Table of Contents](#table-of-contents)
- [Use Folder11 from Claude (MCP)](#use-folder11-from-claude-mcp)
- [Contributing Guidelines](#contributing-guidelines)
  - [Icon Specification](#icon-specification)
  - [File Naming](#file-naming)
  - [Commit Naming](#commit-naming)

## Contributing Guidelines

Folder11 is just awesome because of your contributions. Your contributions are greatly appreciated, but you must follow this contributing guidelines.

### Icon Specification

We provided svg, ai, and fig template to make it easier. The specifications include the following:

- We do not oblige to use specific vector program.
- Icon must be svg formated vector.
- Icon should not have embedded raster image.
- You should not replace existing icon.
- Canvas have 1:1 ratio.
- Assuming the canvas is 256px height, then the margins are as follows:
  - Left margin is 17px (0.06640625vh).
  - Right margin is 15px (0.05859375vh).
  - Bottom margin is 46px (0.1796875vh).
  - Top margin for "back" is 34px (0.1328125vh).
  - Top margin for "front" is 62px (0.2421875vh).

### Small Icon Variants

- The `small` folder is optional and contains smaller versions of the icons.
- These icons are optimized for smaller pixel sizes commonly used in Windows folder icons, such as 32px, 24px, 20px, and 16px.
- Contributors are encouraged to provide these smaller variants to ensure consistency across different icon sizes.
- The naming and structure of the `small` folder should mirror that of the `svg` folder for easy maintenance and updates.

### File Naming

- File name is starts with icon name and ends with variant number, -- separated with dash.
- Name of the icon must be written in snake case.
- Because of we should not replace existing icon, new icon must be numbered that starts with 1.
- First icon must be not numbered.

```
Folder11
├──📁 svg/
│   ├──📄 my_folder.svg
│   ├──📄 my_folder-1.svg
│   └──📄 my_folder-2.svg
└──📁 small/
    ├──📄 my_folder.svg
    ├──📄 my_folder-1.svg
    └──📄 my_folder-2.svg
```

### Commit Naming

- `feat:`  
  A `feat` type commit introduces new icon or modification to existing one.
- `docs:`  
  A `docs` type commit introduces new documentation or modifications to existing one.
- `chore:`  
  A `chore` type commit introduces changes that user won't see, e.g: `.gitkeep` and `.gitignore`.
- `ci:`  
  A `ci` type commit introduces new or modification to action workflow.

Break changes uses exclamation mark as commit type suffix, e.g: `feat!: changes existing icon`. And commit message is written in english.
