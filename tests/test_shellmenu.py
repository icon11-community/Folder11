import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


def test_install_and_uninstall_in_scratch_key(monkeypatch):
    import winreg
    from f11 import shellmenu
    base = r"Software\Folder11Test\Classes"
    monkeypatch.setattr(shellmenu, "ROOTS", (base + r"\Directory\shell\Folder11",
                                             base + r"\Directory\Background\shell\Folder11"))
    shellmenu.install()
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, shellmenu.ROOTS[0] + r"\shell\1organize\command") as k:
            cmd, _ = winreg.QueryValueEx(k, "")
        assert " auto " in cmd and '"%1"' in cmd
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, shellmenu.ROOTS[1] + r"\shell\1organize\command") as k:
            assert '"%V"' in winreg.QueryValueEx(k, "")[0]
    finally:
        shellmenu.uninstall()
        shellmenu._delete_tree(winreg.HKEY_CURRENT_USER, r"Software\Folder11Test")
    with pytest.raises(FileNotFoundError):
        winreg.OpenKey(winreg.HKEY_CURRENT_USER, shellmenu.ROOTS[0])
