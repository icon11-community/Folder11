"""Folder icons on whichever system f11 runs on: Windows (desktop.ini) or macOS (Icon\\r).

Every operation returns a journal op {"kind": "folder_state", "before": <snapshot>, ...};
restore(before) puts the folder back exactly, on the system that made the snapshot.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

from . import macfolder, winfolder
from .paths import F11Error

MAC_PROTECTED = ("/System", "/Library", "/usr", "/bin", "/sbin", "/private", "/opt", "/cores")


def platform() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "other"


def _unsupported() -> F11Error:
    return F11Error("Folder icons need Windows or macOS.")


def check_folder(folder: Path, force: bool = False) -> Path:
    folder = Path(folder).expanduser().resolve()
    if not folder.is_dir():
        raise F11Error(f"Not a folder: {folder}")
    if folder.parent == folder or (sys.platform != "win32" and os.path.ismount(folder)):
        raise F11Error(f"Refusing to change a drive root: {folder}")
    if not force:
        if sys.platform == "win32":
            winfolder.check_folder(folder, force)
        else:
            temp = Path(tempfile.gettempdir()).resolve()      # /private/var/folders/... is fine
            for root in MAC_PROTECTED:
                r = Path(root)
                if (folder == r or r in folder.parents) and not (temp == folder or temp in folder.parents):
                    raise F11Error(f"Refusing to change a system folder: {folder} (use --force if you are sure)")
            if folder.suffix.lower() in (".app", ".bundle", ".framework", ".photoslibrary"):
                raise F11Error(f"Refusing to change a macOS package: {folder} (use --force if you are sure)")
    return folder


def apply(folder: Path, ico: Path, key: str, label: str | None = None, force: bool = False) -> dict:
    folder = check_folder(folder, force)
    if sys.platform == "win32":
        return winfolder.apply(folder, ico, key, force=True)
    if sys.platform == "darwin":
        return macfolder.apply(folder, ico, label or ico.name)
    raise _unsupported()


def reset(folder: Path, force: bool = False) -> dict:
    folder = check_folder(folder, force)
    if sys.platform == "win32":
        return winfolder.reset(folder, force=True)
    if sys.platform == "darwin":
        return macfolder.reset(folder)
    raise _unsupported()


def restore(state: dict) -> None:
    made_on_mac = state.get("platform") == "darwin"
    if made_on_mac != (sys.platform == "darwin"):
        raise F11Error(f"This change to {state.get('folder')} was made on "
                       f"{'macOS' if made_on_mac else 'Windows'}; undo it there.")
    (macfolder if made_on_mac else winfolder).restore(state)


def current_icon(folder: Path) -> str | None:
    if sys.platform == "darwin":
        return macfolder.current_icon(folder)
    return winfolder.current_icon(folder)
