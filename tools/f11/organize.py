"""Sort the loose files of one folder into category subfolders.

Two passes: extension rules (data/organize.json, no AI), then optionally an AI that sees only
file names, sizes and dates and may group by meaning ("Invoices", "Project X").
The result is a plan (saved, reviewable, with an id); executing it is a separate step that
journals every move so `f11 undo` can put every file back.
"""

from __future__ import annotations

import json
import os
import sys
import re
import secrets
import tempfile
from datetime import datetime, timezone
from importlib import resources
from pathlib import Path

from . import journal
from .paths import F11Error, data_home
from .folders import check_folder
from .winfolder import ICO_PREFIX

PLAN_VERSION = 1
_BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
_RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))}
SKIP_NAMES = {"desktop.ini", "thumbs.db", ".ds_store", "icon\r"}
PARTIAL_EXT = {"crdownload", "part", "partial", "download", "tmp", "!ut"}


# ---------------------------------------------------------------- rules

def load_rules() -> dict:
    custom = os.environ.get("F11_RULES")
    text = Path(custom).read_text(encoding="utf-8") if custom else \
        resources.files("f11").joinpath("data/organize.json").read_text(encoding="utf-8")
    rules = json.loads(text)
    by_ext = {}
    for cat in rules["categories"]:
        for ext in cat["ext"]:
            by_ext.setdefault(ext.lower(), cat)
    rules["by_ext"] = by_ext
    return rules


def safe_folder_name(name: str) -> str:
    n = _BAD_CHARS.sub(" ", name).strip().strip(".")
    n = re.sub(r"\s+", " ", n)[:60].strip()
    if not n or n.lower() in _RESERVED or n in {".", ".."}:
        raise F11Error(f"Unusable folder name: {name!r}")
    return n


# ---------------------------------------------------------------- scanning

def _is_hidden(path: Path) -> bool:
    if path.name.startswith("."):
        return True
    try:
        st = os.stat(path, follow_symlinks=False)
        if hasattr(st, "st_file_attributes"):                 # Windows: hidden or system
            return bool(st.st_file_attributes & 0x6)
        return bool(getattr(st, "st_flags", 0) & 0x8000)      # macOS: UF_HIDDEN
    except (AttributeError, OSError):
        return False


def protect(root: Path, force: bool) -> Path:
    root = check_folder(root, force)
    if force:
        return root
    home = Path.home().resolve()
    blocked = [home] + [Path(os.environ[v]).resolve() for v in ("APPDATA", "LOCALAPPDATA") if os.environ.get(v)]
    if sys.platform == "darwin":
        blocked.append(home / "Library")
    temp = Path(tempfile.gettempdir()).resolve()
    for b in blocked:
        inside_temp = temp in root.parents
        if root == b or (b != home and b in root.parents and not inside_temp):
            raise F11Error(f"Refusing to organize {root} (use --force if you are sure)")
    if (root / ".git").exists():
        raise F11Error(f"{root} is a git repository; organizing it would break the project (use --force to override)")
    return root


def scan(root: Path) -> tuple[list[Path], list[dict]]:
    files, skipped = [], []
    for p in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not p.is_file() or p.is_symlink():
            continue
        ext = p.suffix.lower().lstrip(".")
        if p.name.lower() in SKIP_NAMES or p.name.startswith(ICO_PREFIX) or _is_hidden(p):
            skipped.append({"src": p.name, "reason": "hidden or system file"})
        elif ext in PARTIAL_EXT:
            skipped.append({"src": p.name, "reason": "unfinished download or temp file"})
        else:
            files.append(p)
    return files, skipped


def file_facts(p: Path) -> dict:
    st = p.stat()
    return {"name": p.name, "ext": p.suffix.lower().lstrip("."), "size": st.st_size,
            "modified": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d")}


# ---------------------------------------------------------------- planning

def make_plan(root: Path, lang: str = "en", provider=None, ai_all: bool = False, force: bool = False,
              instructions: str = "", agent_groups: list | None = None) -> dict:
    """Build (and save) a plan. `provider` is an f11.providers.Provider or None for rules only."""
    root = protect(root, force)
    rules = load_rules()
    files, skipped = scan(root)
    assignments: dict[str, dict] = {}   # file name -> {"folder", "icon"}
    unmatched = []
    for f in files:
        cat = None if ai_all else rules["by_ext"].get(f.suffix.lower().lstrip("."))
        if cat:
            name = cat["names"].get(lang) or cat["names"]["en"]
            assignments[f.name] = {"folder": name, "icon": f"existing:{cat['icon']}", "by": "rule"}
        else:
            unmatched.append(f)

    if agent_groups and unmatched:
        # Groups proposed by the calling agent (e.g. over MCP): same checks as a model's answer.
        from .ai import validate_assignments
        for item in validate_assignments(agent_groups, {f.name for f in unmatched}):
            assignments[item["file"]] = {"folder": item["folder"], "icon": item["icon"], "by": "agent"}
        unmatched = [f for f in unmatched if f.name not in assignments]

    if provider is not None and unmatched:
        from .ai import classify
        existing = sorted({a["folder"] for a in assignments.values()})
        result = classify(provider, [file_facts(f) for f in unmatched], existing, lang, instructions)
        for item in result:
            assignments[item["file"]] = {"folder": item["folder"], "icon": item["icon"], "by": "ai"}
        unmatched = [f for f in unmatched if f.name not in assignments]

    for f in unmatched:
        skipped.append({"src": f.name, "reason": "no rule matched" + ("" if provider else " (use --ai to sort the rest)")})

    folders: dict[str, str] = {}
    moves = []
    for f in files:
        a = assignments.get(f.name)
        if not a:
            continue
        folder = safe_folder_name(a["folder"])
        folders.setdefault(folder, a["icon"])
        moves.append({"src": f.name, "dst": f"{folder}/{f.name}", "by": a["by"]})

    plan = {
        "version": PLAN_VERSION,
        "id": f"plan-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(2)}",
        "created": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "root": str(root),
        "lang": lang,
        "moves": moves,
        "folders": [{"path": name, "icon": icon, "exists": (root / name).is_dir()} for name, icon in sorted(folders.items())],
        "skipped": skipped,
    }
    save_plan(plan)
    return plan


def _plans_dir() -> Path:
    d = data_home() / "plans"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_plan(plan: dict) -> Path:
    path = _plans_dir() / f"{plan['id']}.json"
    path.write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load_plan(plan_id: str) -> dict:
    if not re.fullmatch(r"plan-[0-9]{8}-[0-9]{6}-[0-9a-f]{4}", plan_id):
        raise F11Error(f"Not a plan id: {plan_id!r}")
    path = _plans_dir() / f"{plan_id}.json"
    if not path.is_file():
        raise F11Error(f"No plan '{plan_id}'. Make one with: f11 organize <folder> --plan-only")
    return json.loads(path.read_text(encoding="utf-8"))


def validate_plan(plan: dict) -> Path:
    """Re-check a stored plan before running it: every path must stay inside the root."""
    if plan.get("version") != PLAN_VERSION:
        raise F11Error("Unsupported plan version.")
    root = Path(plan["root"]).resolve()
    for m in plan["moves"]:
        src, dst = (root / m["src"]).resolve(), (root / m["dst"]).resolve()
        if src.parent != root or dst.parent.parent != root:
            raise F11Error(f"Plan move escapes the folder: {m}")
        safe_folder_name(dst.parent.name)
    for f in plan["folders"]:
        if (root / f["path"]).resolve().parent != root:
            raise F11Error(f"Plan folder escapes the folder: {f['path']}")
    return root


# ---------------------------------------------------------------- executing

def _free_target(dst: Path) -> Path:
    if not dst.exists():
        return dst
    stem, suffix = dst.stem, dst.suffix
    n = 2
    while (dst.parent / f"{stem} ({n}){suffix}").exists():
        n += 1
    return dst.parent / f"{stem} ({n}){suffix}"


def execute(plan: dict, entry: dict) -> dict:
    """Run the moves of a plan, journaling each one into `entry` as it happens."""
    root = validate_plan(plan)
    moved, failed = [], []
    for f in plan["folders"]:
        d = root / f["path"]
        if not d.exists():
            d.mkdir()
            entry["ops"].append({"kind": "mkdir", "path": str(d)})
    journal.save(entry)
    for m in plan["moves"]:
        src = root / m["src"]
        if not src.is_file():
            failed.append({"src": m["src"], "reason": "file is gone"})
            continue
        dst = _free_target(root / m["dst"])
        try:
            os.rename(src, dst)          # same folder tree, so a rename: fast and atomic
        except PermissionError:
            failed.append({"src": m["src"], "reason": "file is open in another program"})
            continue
        except OSError as exc:
            failed.append({"src": m["src"], "reason": str(exc)})
            continue
        entry["ops"].append({"kind": "move", "src": str(src), "dst": str(dst)})
        moved.append({"src": m["src"], "dst": str(dst.relative_to(root)).replace("\\", "/")})
        if len(moved) % 50 == 0:
            journal.save(entry)
    journal.save(entry)
    return {"moved": moved, "failed": failed}


def undo_op(op: dict) -> str | None:
    """Reverse one journaled op. Returns a warning string instead of raising, so undo keeps going."""
    if op["kind"] == "move":
        src, dst = Path(op["src"]), Path(op["dst"])
        if not dst.exists():
            return f"{dst} is gone; cannot move it back"
        if src.exists():
            return f"{src} exists again; left {dst} where it is"
        os.rename(dst, src)
    elif op["kind"] == "mkdir":
        d = Path(op["path"])
        ours = ("desktop.ini", ".ds_store", "icon\r")             # icon files f11 made, Finder's view cache
        leftovers = [p for p in d.iterdir() if not (p.name.lower() in ours or p.name.startswith(ICO_PREFIX))] \
            if d.is_dir() else []
        if leftovers:
            return f"{d} is not empty; kept it"
        if d.is_dir():
            if sys.platform == "win32":
                from .winfolder import FILE_ATTRIBUTE_READONLY, _remove_file, get_attrs, set_attrs
                for p in d.iterdir():
                    _remove_file(p)
                set_attrs(d, get_attrs(d) & ~FILE_ATTRIBUTE_READONLY)
            else:
                for p in d.iterdir():
                    p.unlink()
            d.rmdir()
    return None
