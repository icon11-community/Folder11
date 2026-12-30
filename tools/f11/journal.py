"""Journal of every change f11 makes, so each run can be undone exactly."""

from __future__ import annotations

import json
import secrets
import time
from datetime import datetime, timezone
from pathlib import Path

from .paths import F11Error, data_home


def _dir() -> Path:
    d = data_home() / "journal"
    d.mkdir(parents=True, exist_ok=True)
    return d


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new(action: str, args: dict) -> dict:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    return {"id": f"{stamp}-{secrets.token_hex(2)}", "created": now(), "seq": time.time_ns(), "action": action,
            "args": args, "ops": [], "undone": None}


def save(entry: dict) -> Path:
    path = _dir() / f"{entry['id']}.json"
    path.write_text(json.dumps(entry, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load(entry_id: str) -> dict:
    if entry_id == "last":
        entries = list_entries(include_undone=False)
        if not entries:
            raise F11Error("Nothing to undo.")
        entry_id = entries[0]["id"]
    path = _dir() / f"{entry_id}.json"
    if not path.is_file():
        raise F11Error(f"No journal entry '{entry_id}'. See: f11 journal")
    return json.loads(path.read_text(encoding="utf-8"))


def list_entries(include_undone: bool = True) -> list[dict]:
    entries = []
    for p in _dir().glob("*.json"):
        try:
            e = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if include_undone or not e.get("undone"):
            entries.append(e)
    return sorted(entries, key=lambda e: (e.get("seq", 0), e["id"]), reverse=True)
