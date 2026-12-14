"""Icon catalog: every SVG in svg/ (plus its small/ twin) and fuzzy search over it."""

from __future__ import annotations

import difflib
import hashlib
import json
import re
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from functools import lru_cache
from importlib import resources
from pathlib import Path

from .paths import F11Error, repo_root

_VARIANT = re.compile(r"^(?P<base>.+?)-(?P<n>\d+)$")
_SEP = re.compile(r"[\s_\-.]+")


@dataclass(frozen=True)
class Icon:
    name: str           # file stem, e.g. "obsidian-2"
    base: str           # stem without variant, e.g. "obsidian"
    variant: int        # 0 for the first icon, then 1, 2, ...
    svg: str            # path relative to the repo, forward slashes
    small: str | None   # small/ twin if there is one
    sha1: str

    def svg_path(self, root: Path) -> Path:
        return root / self.svg

    def small_path(self, root: Path) -> Path | None:
        return root / self.small if self.small else None


def normalize(text: str) -> str:
    return _SEP.sub(" ", text.strip().lower()).strip()


def split_name(stem: str) -> tuple[str, int]:
    m = _VARIANT.match(stem)
    if m:
        return m.group("base"), int(m.group("n"))
    return stem, 0


def build(root: Path | None = None) -> list[Icon]:
    root = root or repo_root()
    small_dir = root / "small"
    icons = []
    for svg in sorted((root / "svg").glob("*.svg"), key=lambda p: p.name.lower()):
        base, variant = split_name(svg.stem)
        small = small_dir / svg.name
        digest = hashlib.sha1(svg.read_bytes()).hexdigest()
        icons.append(Icon(
            name=svg.stem,
            base=base,
            variant=variant,
            svg=f"svg/{svg.name}",
            small=f"small/{svg.name}" if small.is_file() else None,
            sha1=digest,
        ))
    return icons


def write_index(root: Path | None = None) -> Path:
    root = root or repo_root()
    icons = build(root)
    out = root / "catalog.json"
    out.write_text(json.dumps({
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(icons),
        "icons": [asdict(i) for i in icons],
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    return out


@lru_cache(maxsize=1)
def aliases() -> dict[str, list[str]]:
    raw = json.loads(resources.files("f11").joinpath("data/aliases.json").read_text(encoding="utf-8"))
    return {normalize(k): v for k, v in raw.items() if not k.startswith("_")}


def load(root: Path | None = None) -> list[Icon]:
    """Icons from the svg/ folder (always fresh; scanning 1.8k files takes well under a second)."""
    return build(root)


def score(query: str, icon: Icon) -> float:
    q = normalize(query)
    base = normalize(icon.base)
    name = normalize(icon.name)
    if not q:
        return 0.0
    if q == name:
        s = 100.0
    elif q == base:
        s = 99.0
    elif icon.base in aliases().get(q, []):
        s = 95.0 - aliases()[q].index(icon.base) * 0.5
    elif base.startswith(q):
        s = 85.0
    elif q in base.split(" "):
        s = 78.0
    elif all(t in base.split(" ") for t in q.split(" ")):
        s = 74.0
    elif q in base:
        s = 65.0
    else:
        s = 60.0 * difflib.SequenceMatcher(None, q, base).ratio()
    return round(s - icon.variant * 0.01, 2)


def search(query: str, icons: list[Icon] | None = None, limit: int = 10,
           all_variants: bool = False) -> list[tuple[Icon, float]]:
    """Best matches first. By default one entry per base name (its best-scoring variant)."""
    icons = icons if icons is not None else load()
    ranked = sorted(((i, score(query, i)) for i in icons), key=lambda t: (-t[1], t[0].name.lower()))
    out, seen = [], set()
    for icon, s in ranked:
        if s < 30 or len(out) >= limit:
            break
        if not all_variants:
            if icon.base.lower() in seen:
                continue
            seen.add(icon.base.lower())
        out.append((icon, s))
    return out


def variants_of(base: str, icons: list[Icon] | None = None) -> list[str]:
    icons = icons if icons is not None else load()
    return [i.name for i in sorted(icons, key=lambda i: i.variant) if i.base.lower() == base.lower()]


def get(name: str, icons: list[Icon] | None = None) -> Icon:
    """Exact icon by file stem (case-insensitive), else by alias."""
    icons = icons if icons is not None else load()
    by_name = {i.name.lower(): i for i in icons}
    hit = by_name.get(name.lower())
    if hit:
        return hit
    for target in aliases().get(normalize(name), []):
        hit = by_name.get(target.lower())
        if hit:
            return hit
    suggestions = [i.name for i, _ in search(name, icons, limit=5)]
    raise F11Error(f"No icon named '{name}'." + (f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""))
