from f11 import winfolder


def test_new_ini():
    assert winfolder.with_icon(None, ".f11-a.ico,0") == "[.ShellClassInfo]\r\nIconResource=.f11-a.ico,0\r\n"


def test_keeps_other_settings_and_replaces_old_icon():
    before = ("[.ShellClassInfo]\r\nLocalizedResourceName=@%SystemRoot%\\system32\\shell32.dll,-21798\r\n"
              "IconFile=old.ico\r\nIconIndex=0\r\n[ViewState]\r\nMode=\r\n")
    after = winfolder.with_icon(before, ".f11-b.ico,0")
    assert "LocalizedResourceName" in after and "[ViewState]" in after
    assert "IconFile" not in after and "IconIndex" not in after
    assert after.count("IconResource=") == 1


def test_adds_section_when_missing():
    after = winfolder.with_icon("[ViewState]\r\nMode=\r\n", "x.ico,0")
    assert after.endswith("[.ShellClassInfo]\r\nIconResource=x.ico,0\r\n")


def test_without_icon():
    assert winfolder.without_icon("[.ShellClassInfo]\r\nIconResource=x.ico,0\r\n") is None
    kept = winfolder.without_icon("[.ShellClassInfo]\r\nIconResource=x.ico,0\r\nInfoTip=hi\r\n")
    assert kept == "[.ShellClassInfo]\r\nInfoTip=hi\r\n"
