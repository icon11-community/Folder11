import hashlib
import os
from pathlib import Path

import pytest

from f11 import ai, cli, journal, organize, pipeline
from f11.paths import F11Error


def make_messy(root: Path, n: int = 200) -> dict[str, str]:
    exts = ["jpg", "png", "mp4", "mp3", "pdf", "docx", "xlsx", "zip", "exe", "py", "psd", "ttf", "epub", "xyz", "invoice"]
    hashes = {}
    for i in range(n):
        name = f"file {i:03d}.{exts[i % len(exts)]}"
        data = os.urandom(64) + name.encode()
        (root / name).write_bytes(data)
        hashes[name] = hashlib.sha256(data).hexdigest()
    (root / "own folder").mkdir()
    (root / "own folder" / "keep.txt").write_text("untouched")
    (root / "half.crdownload").write_bytes(b"partial")
    return hashes


def snapshot(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file()}


def test_rules_plan_and_exact_undo(tmp_path):
    root = tmp_path / "Downloads"
    root.mkdir()
    make_messy(root)
    before = snapshot(root)

    plan = organize.make_plan(root)
    names = {f["path"] for f in plan["folders"]}
    assert {"Pictures", "Videos", "Music", "PDFs", "Documents", "Archives", "Programs", "Code"} <= names
    skipped = {s["src"] for s in plan["skipped"]}
    assert "half.crdownload" in skipped and "file 013.xyz" in skipped
    assert not any(m["src"].startswith("own folder") for m in plan["moves"])

    entry = journal.new("organize", {"root": str(root)})
    result = organize.execute(plan, entry)
    assert len(result["moved"]) == len(plan["moves"]) and not result["failed"]
    assert (root / "Pictures" / "file 000.jpg").is_file()

    warnings = pipeline.undo(entry)
    assert warnings == []
    assert snapshot(root) == before
    assert sorted(p.name for p in root.iterdir() if p.is_dir()) == ["own folder"]


def test_arabic_folder_names(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"x")
    plan = organize.make_plan(tmp_path, lang="ar")
    assert plan["folders"][0]["path"] == "صور"


def test_name_clash_gets_suffix(tmp_path):
    (tmp_path / "Pictures").mkdir()
    (tmp_path / "Pictures" / "a.jpg").write_bytes(b"old")
    (tmp_path / "a.jpg").write_bytes(b"new")
    plan = organize.make_plan(tmp_path)
    entry = journal.new("organize", {})
    organize.execute(plan, entry)
    assert (tmp_path / "Pictures" / "a.jpg").read_bytes() == b"old"
    assert (tmp_path / "Pictures" / "a (2).jpg").read_bytes() == b"new"
    pipeline.undo(entry)
    assert (tmp_path / "a.jpg").read_bytes() == b"new"
    assert (tmp_path / "Pictures").is_dir()                          # existed before: kept


def test_refuses_git_repos_and_home(tmp_path):
    (tmp_path / ".git").mkdir()
    with pytest.raises(F11Error, match="git"):
        organize.make_plan(tmp_path)
    with pytest.raises(F11Error):
        organize.make_plan(Path.home())


def test_stored_plan_cannot_escape(tmp_path):
    (tmp_path / "a.jpg").write_bytes(b"x")
    plan = organize.make_plan(tmp_path)
    plan["moves"][0]["dst"] = "../../evil/a.jpg"
    with pytest.raises(F11Error, match="escapes"):
        organize.validate_plan(plan)
    with pytest.raises(F11Error):
        organize.load_plan("../../etc/passwd")


class FakeProvider:
    """Stands in for a model: groups by keywords, and also tries to misbehave."""
    name = "fake"

    def complete_json(self, system, user, schema, max_tokens=8000):
        if "emblem" in system.lower():
            return {"svg": '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9"/></svg>', "color": "#7C3AED"}
        return {"assignments": [
            {"file": "invoice march.xyz", "folder": "Invoices", "icon_query": "money"},
            {"file": "trip notes.xyz", "folder": "Oman Trip", "icon_query": "zzqqxx"},
            {"file": "../../windows/system32/x", "folder": "Evil", "icon_query": "x"},     # not listed: ignored
            {"file": "invoice march.xyz", "folder": "Again", "icon_query": "x"},           # duplicate: ignored
            {"file": "bad name.xyz", "folder": "../..", "icon_query": "x"},                # unsafe folder: ignored
        ]}


def test_ai_groups_are_validated(tmp_path):
    for n in ("invoice march.xyz", "trip notes.xyz", "bad name.xyz", "photo.jpg"):
        (tmp_path / n).write_bytes(b"x")
    plan = organize.make_plan(tmp_path, provider=FakeProvider())
    moves = {m["src"]: m["dst"] for m in plan["moves"]}
    assert moves == {"invoice march.xyz": "Invoices/invoice march.xyz",
                     "trip notes.xyz": "Oman Trip/trip notes.xyz",
                     "photo.jpg": "Pictures/photo.jpg"}
    icons = {f["path"]: f["icon"] for f in plan["folders"]}
    assert icons["Invoices"] == "existing:money"
    assert icons["Oman Trip"].startswith("design:")
    assert "bad name.xyz" in {s["src"] for s in plan["skipped"]}


def test_agent_groups(tmp_path):
    (tmp_path / "x.unknown").write_bytes(b"x")
    plan = organize.make_plan(tmp_path, agent_groups=[{"file": "x.unknown", "folder": "Misc", "icon_query": "archive"}])
    assert plan["moves"] == [{"src": "x.unknown", "dst": "Misc/x.unknown", "by": "agent"}]


def test_pick_icon():
    assert ai.pick_icon("pictures", "Photos") == "existing:pictures"
    assert ai.pick_icon("qqqzzz", "صور") == "existing:pictures"     # falls back to the folder name alias
    assert ai.pick_icon("qqqzzz", "Wxyzq") == "design:qqqzzz"


def test_cli_plan_only_does_not_move(tmp_path, capsys):
    (tmp_path / "a.jpg").write_bytes(b"x")
    assert cli.main(["auto", str(tmp_path), "--plan-only", "--json"]) == 0
    assert (tmp_path / "a.jpg").is_file()
