import ctypes
import sys
from pathlib import Path

import pytest

from f11 import cli, winfolder

pytestmark = [pytest.mark.windows_only,
              pytest.mark.skipif(sys.platform != "win32", reason="Windows only")]


def shell_icon_location(folder: Path) -> str:
    """What the Windows shell itself reports as the folder's icon file."""
    class SHFILEINFOW(ctypes.Structure):
        _fields_ = [("hIcon", ctypes.c_void_p), ("iIcon", ctypes.c_int), ("dwAttributes", ctypes.c_uint32),
                    ("szDisplayName", ctypes.c_wchar * 260), ("szTypeName", ctypes.c_wchar * 80)]
    ctypes.windll.ole32.CoInitialize(None)  # the shell only reads desktop.ini with COM initialised
    info = SHFILEINFOW()
    SHGFI_ICONLOCATION = 0x1000
    ctypes.windll.shell32.SHGetFileInfoW(str(folder), 0, ctypes.byref(info), ctypes.sizeof(info), SHGFI_ICONLOCATION)
    return info.szDisplayName


@pytest.fixture
def folder(tmp_path):
    f = tmp_path / "مجلد تجربة"   # Arabic name on purpose
    f.mkdir()
    (f / "note.txt").write_text("hello", encoding="utf-8")
    return f


def run(*args):
    assert cli.main(list(args)) == 0


def test_apply_sets_everything_windows_needs(folder):
    run("apply", str(folder), "claude")
    ini = folder / "desktop.ini"
    assert ini.read_bytes().startswith(b"\xff\xfe")                       # UTF-16 LE
    icon = winfolder.current_icon(folder)
    assert icon.startswith(".f11-") and icon.endswith(".ico,0")
    ico = folder / icon.split(",")[0]
    assert ico.is_file()
    hs = winfolder.FILE_ATTRIBUTE_HIDDEN | winfolder.FILE_ATTRIBUTE_SYSTEM
    assert winfolder.get_attrs(ini) & hs == hs
    assert winfolder.get_attrs(ico) & hs == hs
    assert winfolder.get_attrs(folder) & winfolder.FILE_ATTRIBUTE_READONLY
    assert Path(shell_icon_location(folder)).name == ico.name             # the shell sees it


def test_reapply_replaces_icon_file(folder):
    run("apply", str(folder), "claude")
    first = winfolder.current_icon(folder)
    run("apply", str(folder), "pictures")
    second = winfolder.current_icon(folder)
    assert first != second
    assert len(list(folder.glob(".f11-*.ico"))) == 1


def test_reset_and_undo_restore_exactly(folder):
    original_attrs = winfolder.get_attrs(folder)
    run("apply", str(folder), "music")
    run("reset", str(folder))
    assert not (folder / "desktop.ini").exists()
    assert not list(folder.glob(".f11-*.ico"))
    assert winfolder.get_attrs(folder) == original_attrs
    run("undo")                      # undo the reset -> icon back
    assert winfolder.current_icon(folder).startswith(".f11-")
    run("undo")                      # undo the apply -> pristine
    assert not (folder / "desktop.ini").exists()
    assert winfolder.get_attrs(folder) == original_attrs
    assert sorted(p.name for p in folder.iterdir()) == ["note.txt"]


def test_existing_desktop_ini_is_preserved(folder):
    ini = folder / "desktop.ini"
    original = "[.ShellClassInfo]\r\nInfoTip=keep me\r\n".encode("utf-16")
    ini.write_bytes(original)
    winfolder.set_attrs(ini, winfolder.FILE_ATTRIBUTE_HIDDEN | winfolder.FILE_ATTRIBUTE_SYSTEM)
    run("apply", str(folder), "books")
    assert "InfoTip=keep me" in winfolder.read_text(ini)
    run("reset", str(folder))
    assert winfolder.read_text(ini) == "[.ShellClassInfo]\r\nInfoTip=keep me\r\n"
    run("undo"); run("undo")
    assert ini.read_bytes() == original


def test_refuses_system_and_root_folders(tmp_path):
    assert cli.main(["apply", "C:\\Windows", "claude"]) == 1
    assert cli.main(["apply", "C:\\", "claude"]) == 1


def test_svg_and_ico_paths_work(folder, tmp_path):
    from f11.paths import repo_root
    run("apply", str(folder), str(repo_root() / "svg" / "7zip.svg"))
    assert winfolder.current_icon(folder)
    ico = tmp_path / "x.ico"
    run("convert", "git", "-o", str(ico))
    run("apply", str(folder), str(ico))
    assert len(list(folder.glob(".f11-*.ico"))) == 1
