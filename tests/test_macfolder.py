import json
import sys
from pathlib import Path

import pytest

from f11 import cli, folders, macfolder
from f11.paths import F11Error

mac = pytest.mark.skipif(sys.platform != "darwin", reason="macOS only")


def inner_files(folder: Path) -> dict:
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.name != macfolder.ICON_FILE and p.is_file()}


def test_undo_made_on_other_system_is_refused():
    other = {"folder": "/x"} if sys.platform == "darwin" else {"platform": "darwin", "folder": "/Users/x/a"}
    with pytest.raises(F11Error, match="undo it there"):
        folders.restore(other)


def test_mac_protected_folders(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "platform", "darwin")
    with pytest.raises(F11Error):
        folders.check_folder(tmp_path / "missing")
    app = tmp_path / "Thing.app"
    app.mkdir()
    with pytest.raises(F11Error, match="package"):
        folders.check_folder(app)
    assert folders.check_folder(app, force=True) == app.resolve()
    assert folders.check_folder(tmp_path) == tmp_path.resolve()          # temp folders are allowed


@mac
def test_apply_and_undo_on_mac(tmp_path, capsys):
    proj = tmp_path / "Photos"
    proj.mkdir()
    (proj / "a.jpg").write_bytes(b"photo")
    before = inner_files(proj)
    assert folders.current_icon(proj) is None
    assert cli.main(["apply", str(proj), "pictures", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert (proj / macfolder.ICON_FILE).exists()
    assert folders.current_icon(proj)
    info = macfolder.get_xattr(proj, macfolder.FINDER_INFO)
    assert info and info[8] & macfolder.HAS_CUSTOM_ICON
    assert inner_files(proj) == before                      # the folder's own files are untouched
    assert cli.main(["undo", out["journal"]]) == 0
    assert not (proj / macfolder.ICON_FILE).exists()
    assert folders.current_icon(proj) is None
    assert inner_files(proj) == before


@mac
def test_undo_brings_back_the_previous_custom_icon(tmp_path, capsys):
    proj = tmp_path / "Music"
    proj.mkdir()
    assert cli.main(["apply", str(proj), "pictures"]) == 0
    first = macfolder.snapshot(proj)
    capsys.readouterr()
    assert cli.main(["apply", str(proj), "music", "--json"]) == 0
    second = json.loads(capsys.readouterr().out)["journal"]
    assert macfolder.snapshot(proj)["icon_file"]["rsrc_b64"] != first["icon_file"]["rsrc_b64"]
    assert cli.main(["undo", second]) == 0
    assert macfolder.snapshot(proj) == first                # byte for byte


@mac
def test_reset_and_status_on_mac(tmp_path, capsys):
    proj = tmp_path / "Docs"
    proj.mkdir()
    assert cli.main(["apply", str(proj), "pictures"]) == 0
    applied = macfolder.snapshot(proj)
    capsys.readouterr()
    assert cli.main(["reset", str(proj), "--json"]) == 0
    reset_id = json.loads(capsys.readouterr().out)["journal"]
    assert folders.current_icon(proj) is None
    assert not (proj / macfolder.ICON_FILE).exists()
    assert cli.main(["status", str(proj)]) == 0
    assert cli.main(["undo", reset_id]) == 0                # undoing the reset brings the icon back exactly
    assert macfolder.snapshot(proj) == applied
