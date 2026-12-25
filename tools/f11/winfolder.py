"""Give a Windows folder a custom icon via desktop.ini, take it away, and restore a saved state.

How Windows does it: the folder must carry the read-only (or system) attribute, and
desktop.ini inside it (hidden + system) names the icon under [.ShellClassInfo].
The ICO is copied into the folder, so the icon survives moving or copying the folder.
Each applied ICO gets a content-based name (.f11-<hash>.ico) so Explorer's icon cache
never shows a stale picture after the icon changes.
"""

from __future__ import annotations

import base64
import os
import sys
from pathlib import Path

from .paths import F11Error

FILE_ATTRIBUTE_READONLY = 0x01
FILE_ATTRIBUTE_HIDDEN = 0x02
FILE_ATTRIBUTE_SYSTEM = 0x04
INVALID_FILE_ATTRIBUTES = 0xFFFFFFFF

SECTION = "[.ShellClassInfo]"
ICON_KEYS = ("iconresource", "iconfile", "iconindex")
ICO_PREFIX = ".f11-"


# ---------------------------------------------------------------- Windows APIs

def _require_windows() -> None:
    if sys.platform != "win32":
        raise F11Error("Applying folder icons needs Windows.")


def get_attrs(path: Path) -> int:
    _require_windows()
    import ctypes
    attrs = ctypes.windll.kernel32.GetFileAttributesW(str(path))
    if attrs == INVALID_FILE_ATTRIBUTES:
        raise F11Error(f"Cannot read attributes of {path}")
    return attrs


def set_attrs(path: Path, attrs: int) -> None:
    _require_windows()
    import ctypes
    # Only the settable bits; directory/archive flags etc. are ignored by the API anyway.
    if not ctypes.windll.kernel32.SetFileAttributesW(str(path), attrs & 0xFFFF):
        raise F11Error(f"Cannot set attributes of {path} (error {ctypes.GetLastError()})")


def notify_shell(folder: Path) -> None:
    """Tell Explorer the folder changed so it redraws the icon without a restart."""
    if sys.platform != "win32":
        return
    import ctypes
    SHCNE_UPDATEDIR, SHCNE_UPDATEITEM = 0x1000, 0x2000
    SHCNF_PATHW, SHCNF_FLUSHNOWAIT = 0x0005, 0x3000
    shell32 = ctypes.windll.shell32
    for event, target in ((SHCNE_UPDATEITEM, folder), (SHCNE_UPDATEDIR, folder), (SHCNE_UPDATEDIR, folder.parent)):
        shell32.SHChangeNotify(event, SHCNF_PATHW | SHCNF_FLUSHNOWAIT, ctypes.c_wchar_p(str(target)), None)


# ---------------------------------------------------------------- safety

def _protected_roots() -> list[Path]:
    roots = []
    for var in ("WINDIR", "ProgramFiles", "ProgramFiles(x86)", "ProgramData"):
        v = os.environ.get(var)
        if v:
            roots.append(Path(v))
    return [r.resolve() for r in roots]


def check_folder(folder: Path, force: bool = False) -> Path:
    folder = folder.expanduser().resolve()
    if not folder.is_dir():
        raise F11Error(f"Not a folder: {folder}")
    if folder.parent == folder:
        raise F11Error(f"Refusing to change a drive root: {folder}")
    if not force:
        for root in _protected_roots():
            if folder == root or root in folder.parents:
                raise F11Error(f"Refusing to change a system folder: {folder} (use --force if you are sure)")
    return folder


# ---------------------------------------------------------------- desktop.ini text

def read_text(path: Path) -> str | None:
    if not path.is_file():
        return None
    raw = path.read_bytes()
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16")
    if raw.startswith(b"\xef\xbb\xbf"):
        return raw[3:].decode("utf-8")
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("mbcs" if sys.platform == "win32" else "latin-1")


def _split_lines(text: str | None) -> list[str]:
    return text.splitlines() if text else []


def with_icon(text: str | None, icon_resource: str) -> str:
    """desktop.ini text with IconResource set, keeping every other line as it was."""
    lines = _split_lines(text)
    out, in_section, placed = [], False, False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("["):
            if in_section and not placed:
                out.append(f"IconResource={icon_resource}")
                placed = True
            in_section = stripped.lower() == SECTION.lower()
            out.append(line)
            if in_section and not placed:
                out.append(f"IconResource={icon_resource}")
                placed = True
            continue
        if in_section and stripped.split("=", 1)[0].strip().lower() in ICON_KEYS:
            continue
        out.append(line)
    if not placed:
        if out and out[-1].strip():
            out.append("")
        out += [SECTION, f"IconResource={icon_resource}"]
    return "\r\n".join(out) + "\r\n"


def without_icon(text: str | None) -> str | None:
    """desktop.ini text with the icon lines removed; None if nothing meaningful is left."""
    out, in_section = [], False
    for line in _split_lines(text):
        stripped = line.strip()
        if stripped.startswith("["):
            in_section = stripped.lower() == SECTION.lower()
        elif in_section and stripped.split("=", 1)[0].strip().lower() in ICON_KEYS:
            continue
        out.append(line)
    meaningful = [l for l in out if l.strip() and not l.strip().startswith((";", "["))]
    if not meaningful:
        return None
    return "\r\n".join(out) + "\r\n"


# ---------------------------------------------------------------- file helpers

def _write_file(path: Path, data: bytes, attrs: int | None) -> None:
    if path.exists():
        set_attrs(path, 0x80)  # FILE_ATTRIBUTE_NORMAL, else hidden/system files refuse to open for writing
    path.write_bytes(data)
    if attrs is not None:
        set_attrs(path, attrs)


def _remove_file(path: Path) -> None:
    if path.exists():
        set_attrs(path, 0x80)
        path.unlink()


def _f11_icos(folder: Path) -> list[Path]:
    return sorted(p for p in folder.glob(f"{ICO_PREFIX}*.ico") if p.is_file())


def snapshot(folder: Path) -> dict:
    """Everything apply/reset may touch, so restore() can put it back."""
    ini = folder / "desktop.ini"
    ini_raw = ini.read_bytes() if ini.is_file() else None
    return {
        "folder": str(folder),
        "folder_attrs": get_attrs(folder),
        "ini_b64": base64.b64encode(ini_raw).decode() if ini_raw is not None else None,
        "ini_attrs": get_attrs(ini) if ini_raw is not None else None,
        "icos": {p.name: base64.b64encode(p.read_bytes()).decode() for p in _f11_icos(folder)},
    }


# ---------------------------------------------------------------- operations

def current_icon(folder: Path) -> str | None:
    text = read_text(folder / "desktop.ini")
    in_section = False
    for line in _split_lines(text):
        s = line.strip()
        if s.startswith("["):
            in_section = s.lower() == SECTION.lower()
        elif in_section and s.split("=", 1)[0].strip().lower() == "iconresource":
            return s.split("=", 1)[1].strip()
    return None


def apply(folder: Path, ico: Path, key: str, force: bool = False) -> dict:
    """Copy `ico` into `folder` and point desktop.ini at it. Returns the journal op."""
    _require_windows()
    folder = check_folder(folder, force)
    if not ico.is_file():
        raise F11Error(f"ICO not found: {ico}")
    before = snapshot(folder)

    target = folder / f"{ICO_PREFIX}{key}.ico"
    for old in _f11_icos(folder):
        if old != target:
            _remove_file(old)
    _write_file(target, ico.read_bytes(), FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM)

    ini = folder / "desktop.ini"
    text = with_icon(read_text(ini), f"{target.name},0")
    _write_file(ini, text.encode("utf-16"), FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM)

    set_attrs(folder, get_attrs(folder) | FILE_ATTRIBUTE_READONLY)
    notify_shell(folder)
    return {"kind": "folder_state", "before": before, "icon": target.name}


def reset(folder: Path, force: bool = False) -> dict:
    """Remove the custom icon, leaving any other desktop.ini settings alone."""
    _require_windows()
    folder = check_folder(folder, force)
    before = snapshot(folder)
    for old in _f11_icos(folder):
        _remove_file(old)
    ini = folder / "desktop.ini"
    if ini.is_file():
        text = without_icon(read_text(ini))
        if text is None:
            _remove_file(ini)
            set_attrs(folder, get_attrs(folder) & ~FILE_ATTRIBUTE_READONLY)
        else:
            _write_file(ini, text.encode("utf-16"), before["ini_attrs"])
    notify_shell(folder)
    return {"kind": "folder_state", "before": before}


def restore(state: dict) -> None:
    """Put a folder back exactly as snapshot() saw it."""
    _require_windows()
    folder = Path(state["folder"])
    if not folder.is_dir():
        raise F11Error(f"Folder no longer exists: {folder}")
    wanted = state["icos"]
    for p in _f11_icos(folder):
        if p.name not in wanted:
            _remove_file(p)
    for name, b64 in wanted.items():
        _write_file(folder / name, base64.b64decode(b64), FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM)
    ini = folder / "desktop.ini"
    if state["ini_b64"] is None:
        _remove_file(ini)
    else:
        _write_file(ini, base64.b64decode(state["ini_b64"]), state["ini_attrs"])
    set_attrs(folder, state["folder_attrs"])
    notify_shell(folder)
