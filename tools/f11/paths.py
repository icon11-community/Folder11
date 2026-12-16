"""Where things live: the icon repository and the per-user data folder."""

from __future__ import annotations

import os
import sys
from pathlib import Path


class F11Error(Exception):
    """An error meant to be shown to the user (or the AI) as-is."""


def repo_root() -> Path:
    """The Folder11 checkout that holds svg/ and small/.

    F11_REPO wins; otherwise walk up from this file, then from the cwd.
    """
    env = os.environ.get("F11_REPO")
    candidates = [Path(env)] if env else []
    if getattr(sys, "frozen", False):                      # f11.exe built with PyInstaller: icons are bundled
        candidates.append(Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent)))
    candidates += [Path(__file__).resolve(), Path.cwd().resolve()]
    for start in candidates:
        for p in [start, *start.parents]:
            if (p / "svg").is_dir() and (p / "small").is_dir():
                return p
    # Installed with pip/uvx and no checkout around: use (or fetch once) a copy of the icons.
    cache = data_home() / "icons"
    if (cache / "svg").is_dir() and (cache / "small").is_dir():
        return cache
    if os.environ.get("F11_OFFLINE"):
        raise F11Error("Folder11 icons not found. Set F11_REPO to a Folder11 checkout.")
    return download_icons(cache)


ICONS_URL = "https://codeload.github.com/Mulhamx4/Folder11/zip/refs/heads/main"


def download_icons(dest: Path, url: str | None = None) -> Path:
    """Fetch only svg/ and small/ from the Folder11 repository zip into dest (one time, ~10 MB)."""
    import io
    import shutil
    import tempfile
    import urllib.request
    import zipfile

    url = url or os.environ.get("F11_ICONS_URL") or ICONS_URL
    print(f"Folder11: downloading the icon set once from {url} ...", file=sys.stderr, flush=True)
    try:
        with urllib.request.urlopen(url, timeout=120) as r:
            data = r.read()
    except OSError as exc:
        raise F11Error(f"Could not download the Folder11 icons ({exc}). "
                       "Check the internet connection or set F11_REPO to a Folder11 checkout.") from exc
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="icons-", dir=dest.parent))
    count = 0
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            for info in z.infolist():
                parts = info.filename.split("/")
                # <repo>-<ref>/svg/name.svg  or  <repo>-<ref>/small/name.svg ; nothing else, no subfolders
                if (len(parts) != 3 or parts[1] not in ("svg", "small") or info.is_dir()
                        or not parts[2].lower().endswith(".svg") or parts[2].startswith(".")
                        or "\\" in parts[2] or ":" in parts[2]):
                    continue
                (tmp / parts[1]).mkdir(exist_ok=True)
                (tmp / parts[1] / parts[2]).write_bytes(z.read(info))
                count += 1
        if not (tmp / "svg").is_dir() or not (tmp / "small").is_dir():
            raise F11Error(f"The download from {url} has no svg/ and small/ folders.")
        if dest.exists():
            shutil.rmtree(dest)
        tmp.rename(dest)
    except zipfile.BadZipFile as exc:
        raise F11Error(f"The download from {url} is not a zip file.") from exc
    finally:
        if tmp.exists():
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"Folder11: {count} icons saved to {dest}", file=sys.stderr, flush=True)
    return dest


def data_home() -> Path:
    """Per-user data folder (journal, ICO cache). F11_HOME overrides it."""
    env = os.environ.get("F11_HOME")
    if env:
        base = Path(env)
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support" / "Folder11"
    else:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "Folder11"
    base.mkdir(parents=True, exist_ok=True)
    return base
