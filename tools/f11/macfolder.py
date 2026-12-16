"""Give a macOS folder a custom icon, take it away, and restore a saved state exactly.

How macOS does it: the icon lives inside the folder, in the resource fork of an invisible file
named "Icon\\r", and the folder's Finder info has the "has custom icon" flag. NSWorkspace sets both;
we call it through osascript's JavaScript-ObjC bridge, which ships with every Mac, so no extra
package is needed. For undo, snapshot() keeps the Icon\\r resource fork and both Finder-info
attributes byte for byte. Nothing else inside the folder is read or written.
"""

from __future__ import annotations

import base64
import os
import subprocess
import sys
from pathlib import Path

from .paths import F11Error

ICON_FILE = "Icon\r"
FINDER_INFO = "com.apple.FinderInfo"
HAS_CUSTOM_ICON = 0x04            # kHasCustomIcon, in byte 8 of the folder's 32-byte FinderInfo

_JXA = r"""
ObjC.import('AppKit');
function run(argv) {
  var ws = $.NSWorkspace.sharedWorkspace;
  var mode = argv[0], folder = argv[1];
  if (mode === 'set') {
    var img = $.NSImage.alloc.initWithContentsOfFile(argv[2]);
    if (!img || img.isNil()) { return 'error: macOS could not read the icon image'; }
    return ws.setIconForFileOptions(img, folder, 0) ? 'ok' : 'error: macOS refused to set the icon';
  }
  if (mode === 'refresh') { ws.noteFileSystemChanged(folder); return 'ok'; }
  return 'error: unknown mode';
}
"""


def _require_mac() -> None:
    if sys.platform != "darwin":
        raise F11Error("This needs macOS.")


def _run(args: list[str], check: bool = True) -> subprocess.CompletedProcess:
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise F11Error(f"{args[0]} failed: {exc}") from exc
    if check and r.returncode != 0:
        raise F11Error(f"{args[0]} failed: {(r.stderr or r.stdout).strip()}")
    return r


def _workspace(mode: str, folder: Path, image: Path | None = None) -> None:
    args = ["osascript", "-l", "JavaScript", "-e", _JXA, mode, str(folder)] + ([str(image)] if image else [])
    out = _run(args).stdout.strip()
    if out != "ok":
        raise F11Error(out.removeprefix("error: ") or f"osascript returned nothing for {mode}")


# ---------------------------------------------------------------- extended attributes (via /usr/bin/xattr)

def get_xattr(path: Path, name: str) -> bytes | None:
    r = _run(["xattr", "-px", name, str(path)], check=False)
    if r.returncode != 0:
        return None                                    # attribute not set
    return bytes.fromhex("".join(r.stdout.split()))


def set_xattr(path: Path, name: str, value: bytes | None) -> None:
    if value is None:
        if get_xattr(path, name) is not None:
            _run(["xattr", "-d", name, str(path)])
    else:
        _run(["xattr", "-wx", name, value.hex(), str(path)])


def _rsrc(path: Path) -> Path:
    return path / "..namedfork" / "rsrc"


# ---------------------------------------------------------------- state

def snapshot(folder: Path) -> dict:
    icon = folder / ICON_FILE
    info = get_xattr(folder, FINDER_INFO)
    state = {"platform": "darwin", "folder": str(folder),
             "finder_info": info.hex() if info is not None else None, "icon_file": None}
    if icon.exists():
        rsrc = _rsrc(icon)
        data = rsrc.read_bytes() if rsrc.exists() else b""
        icon_info = get_xattr(icon, FINDER_INFO)
        state["icon_file"] = {"rsrc_b64": base64.b64encode(data).decode(),
                              "data_b64": base64.b64encode(icon.read_bytes()).decode(),
                              "finder_info": icon_info.hex() if icon_info is not None else None}
    return state


def current_icon(folder: Path) -> str | None:
    if not (folder / ICON_FILE).exists():
        return None
    info = get_xattr(folder, FINDER_INFO) if sys.platform == "darwin" else None
    if info is not None and len(info) > 8 and not info[8] & HAS_CUSTOM_ICON:
        return None                                      # leftover Icon\r, Finder ignores it
    return "custom icon (Icon\\r)"


def apply(folder: Path, ico: Path, label: str) -> dict:
    _require_mac()
    if not ico.is_file():
        raise F11Error(f"Icon file not found: {ico}")
    before = snapshot(folder)
    _workspace("set", folder, ico)
    _workspace("refresh", folder)
    return {"kind": "folder_state", "before": before, "icon": label}


def reset(folder: Path) -> dict:
    _require_mac()
    before = snapshot(folder)
    icon = folder / ICON_FILE
    if icon.exists():
        icon.unlink()
    if before["finder_info"]:                            # clear "has custom icon", keep the other Finder flags
        info = bytearray.fromhex(before["finder_info"])
        if len(info) > 8 and info[8] & HAS_CUSTOM_ICON:
            info[8] &= ~HAS_CUSTOM_ICON & 0xFF
            set_xattr(folder, FINDER_INFO, bytes(info) if any(info) else None)
    os.utime(folder)
    _workspace("refresh", folder)
    return {"kind": "folder_state", "before": before}


def restore(state: dict) -> None:
    """Put the folder's icon back exactly as snapshot() saw it."""
    _require_mac()
    folder = Path(state["folder"])
    if not folder.is_dir():
        raise F11Error(f"Folder no longer exists: {folder}")
    icon = folder / ICON_FILE
    saved = state["icon_file"]
    if saved is None:
        if icon.exists():
            icon.unlink()
    else:
        icon.write_bytes(base64.b64decode(saved["data_b64"]))
        _rsrc(icon).write_bytes(base64.b64decode(saved["rsrc_b64"]))
        set_xattr(icon, FINDER_INFO, bytes.fromhex(saved["finder_info"]) if saved["finder_info"] else None)
    set_xattr(folder, FINDER_INFO, bytes.fromhex(state["finder_info"]) if state["finder_info"] else None)
    os.utime(folder)                                     # nudges Finder to redraw
    _workspace("refresh", folder)
