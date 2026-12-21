"""`f11 setup`: connect Folder11 to the Claude apps on this computer in one step.

Claude Code: `claude mcp add folder11 --scope user` (every project). Claude Desktop: adds `folder11` to
claude_desktop_config.json (a .bak copy is kept). Both run this same installed `f11` with `mcp`, so the
server starts fast and works offline; running the installer again updates it.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .paths import F11Error

NAME = "folder11"


def f11_command() -> str:
    """The absolute path of the f11 being run (the uv tool's stable link, not a temporary copy)."""
    here = Path(sys.argv[0]).absolute()
    if here.is_file() and here.stem.lower() == "f11":
        return str(here)
    for p in (shutil.which("f11"), Path.home() / ".local" / "bin" / ("f11.exe" if sys.platform == "win32" else "f11")):
        if p and Path(p).is_file():
            return str(Path(p).absolute())
    raise F11Error("Can't find the installed f11. Run the Folder11 installer first.")


def desktop_config() -> Path | None:
    if sys.platform == "darwin":
        d = Path.home() / "Library" / "Application Support" / "Claude"
    elif sys.platform == "win32":
        d = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming") / "Claude"
    else:
        d = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "Claude"
    return d / "claude_desktop_config.json" if d.is_dir() else None


def _claude() -> str | None:
    found = shutil.which("claude")
    if found:
        return found
    for p in (Path.home() / ".claude" / "local" / "claude", Path.home() / ".local" / "bin" / "claude"):
        if p.is_file():
            return str(p)
    return None


def setup_code(cmd: str, remove: bool = False) -> str:
    claude = _claude()
    if not claude:
        return "Claude Code: not found (skipped)"
    subprocess.run([claude, "mcp", "remove", NAME, "--scope", "user"], capture_output=True, text=True)
    if remove:
        return "Claude Code: removed"
    r = subprocess.run([claude, "mcp", "add", NAME, "--scope", "user", "--", cmd, "mcp"], capture_output=True, text=True)
    if r.returncode != 0:
        return f"Claude Code: could not add ({(r.stderr or r.stdout).strip()[:200]})"
    return "Claude Code: ready in every project"


def setup_desktop(cmd: str, remove: bool = False) -> str:
    cfg = desktop_config()
    if cfg is None:
        return "Claude Desktop: not found (skipped)"
    data = {}
    if cfg.is_file():
        text = cfg.read_text(encoding="utf-8")
        try:
            data = json.loads(text) if text.strip() else {}
        except ValueError:
            return f"Claude Desktop: {cfg} is not valid JSON, left as it is"
        cfg.with_suffix(".json.bak").write_text(text, encoding="utf-8")
    servers = data.setdefault("mcpServers", {})
    if remove:
        servers.pop(NAME, None)
    else:
        servers[NAME] = {"command": cmd, "args": ["mcp"]}
    cfg.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return "Claude Desktop: removed" if remove else "Claude Desktop: ready (restart the app once)"


def run(code: bool = True, desktop: bool = True, remove: bool = False) -> dict:
    cmd = f11_command()
    done = []
    if code:
        done.append(setup_code(cmd, remove))
    if desktop:
        done.append(setup_desktop(cmd, remove))
    return {"command": cmd, "results": done}
