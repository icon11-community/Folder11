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
    raise F11Error(
        "Folder11 icons not found. Run f11 inside the Folder11 checkout "
        "or set F11_REPO to its path."
    )


def data_home() -> Path:
    """Per-user data folder (journal, ICO cache). F11_HOME overrides it."""
    env = os.environ.get("F11_HOME")
    if env:
        base = Path(env)
    else:
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share") / "Folder11"
    base.mkdir(parents=True, exist_ok=True)
    return base
