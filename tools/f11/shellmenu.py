"""Explorer right-click menu (per user, HKCU - no admin rights needed).

Adds to folders and to the background inside a folder:
  Organize with Folder11   -> f11 auto "<folder>"   (shows the plan, asks before moving)
  Folder11 icon...         -> asks for an icon name and applies it
"""

from __future__ import annotations

import shutil
import sys

from .paths import F11Error

ROOTS = (r"Software\Classes\Directory\shell\Folder11",
         r"Software\Classes\Directory\Background\shell\Folder11")



def _command_prefix() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = shutil.which("f11")
    if exe:
        return f'"{exe}"'
    return f'"{sys.executable}" -m f11'


def entries(prefix: str | None = None) -> dict[str, dict[str, str]]:
    prefix = prefix or _command_prefix()
    out = {}
    for root in ROOTS:
        target = "%V" if "Background" in root else "%1"
        out[root] = {
            "MUIVerb": "Folder11",
            "SubCommands": "",
            "Icon": "imageres.dll,3",
        }
        out[root + r"\shell\1organize"] = {
            "": "Organize with Folder11",
            "command": f'cmd.exe /k {prefix} auto "{target}"',
        }
        out[root + r"\shell\2icon"] = {
            "": "Folder11 icon...",
            "command": ('powershell.exe -NoProfile -Command "$n = Read-Host \'Icon name or word (e.g. pictures, صور)\'; '
                        f'& {prefix} apply \'{target}\' $n; Read-Host \'Press Enter\'"'),
        }
    return out


def install(hive=None) -> list[str]:
    if sys.platform != "win32":
        raise F11Error("The right-click menu is for Windows Explorer only.")
    import winreg
    hive = hive or winreg.HKEY_CURRENT_USER
    written = []
    for path, values in entries().items():
        command = values.pop("command", None)
        with winreg.CreateKeyEx(hive, path, 0, winreg.KEY_SET_VALUE) as key:
            for name, value in values.items():
                winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        if command:
            with winreg.CreateKeyEx(hive, path + r"\command", 0, winreg.KEY_SET_VALUE) as key:
                winreg.SetValueEx(key, "", 0, winreg.REG_SZ, command)
        written.append(path)
    return written


def _delete_tree(hive, path: str) -> None:
    import winreg
    try:
        with winreg.OpenKey(hive, path, 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            while True:
                try:
                    child = winreg.EnumKey(key, 0)
                except OSError:
                    break
                _delete_tree(hive, path + "\\" + child)
        winreg.DeleteKey(hive, path)
    except FileNotFoundError:
        pass


def uninstall(hive=None) -> None:
    if sys.platform != "win32":
        raise F11Error("The right-click menu is for Windows Explorer only.")
    import winreg
    hive = hive or winreg.HKEY_CURRENT_USER
    for root in ROOTS:
        _delete_tree(hive, root)
