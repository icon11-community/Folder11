"""The local control panel: token and host checks, previews, answers, and the MCP tools."""

import json
import urllib.error
import urllib.request

import pytest
from PIL import Image
import io

from f11 import panel, styles

LOGO_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 60">'
            '<circle cx="30" cy="30" r="25" fill="#C8102E"/></svg>')


@pytest.fixture
def opened(tmp_path):
    for name in ("Bank", "Cafe"):
        (tmp_path / name).mkdir()
    (tmp_path / "Bank" / "logo.svg").write_text(LOGO_SVG)
    out = panel.open_panel(str(tmp_path), "ar", browser=False)
    yield out
    panel.stop()


def _get(url, headers=None):
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers or {})) as r:
        return r.status, r.headers.get("Content-Type"), r.read()


def _post(url, data):
    req = urllib.request.Request(url, json.dumps(data).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


def test_needs_the_token_and_a_local_host(opened):
    base = opened["url"].split("?")[0]
    with pytest.raises(urllib.error.HTTPError) as e:
        _get(base + "?t=wrong")
    assert e.value.code == 403
    with pytest.raises(urllib.error.HTTPError) as e:
        _get(opened["url"], {"Host": "evil.example"})
    assert e.value.code == 403
    code, ctype, body = _get(opened["url"])
    assert code == 200 and "text/html" in ctype and b"/api/preview" in body


def test_info_suggests_the_system_style_and_lists_folders(opened):
    url = opened["url"].replace("/?", "/api/info?")
    info = json.loads(_get(url)[2])
    assert info["suggested"]["style"] == styles.default_style()
    assert info["folders"] == ["Bank", "Cafe"] and len(info["purposes"]) == 5


def test_previews_for_styles_custom_and_a_folder_logo(opened):
    base = opened["url"].replace("/?", "/api/preview?")
    for q in ("&style=macos_light", "&style=windows11_dark", "&style=custom&shape=macos&front=solid&front_colors=%23F07AA3,%23E0B84C",
              "&style=macos_light&folder=0", "&style=windows11_light&folder=1"):
        code, ctype, body = _get(base + q)
        assert code == 200 and ctype == "image/png"
        assert Image.open(io.BytesIO(body)).size == (256, 256)
    with pytest.raises(urllib.error.HTTPError) as e:
        _get(base + "&style=custom&tab_color=notacolour")
    assert e.value.code == 400


def test_submit_returns_the_plan(opened):
    url = opened["url"].replace("/?", "/api/submit?")
    code, out = _post(url, {"purpose": "nope", "style": "macos_light"})
    assert code == 400
    assert panel.answers(opened["panel_id"])["status"] == "waiting"
    code, out = _post(url, {"purpose": "client", "style": "custom", "folders": [1],
                            "custom": {"style_name": "panel_test", "shape": "windows11", "front": "dark", "front_colors": "#222831"}})
    assert code == 200 and out["style"] == "panel_test" and out["only_folders"] == ["Cafe"]
    got = panel.wait(opened["panel_id"], 1)
    assert got["status"] == "ready" and got["purpose"] == "client"
    assert styles.get("panel_test").front_colors == ["#222831"]


def test_mcp_tools():
    pytest.importorskip("mcp")
    import asyncio
    from mcp import Client
    from f11 import mcp_server

    async def run():
        async with Client(mcp_server.server) as c:
            res = await c.call_tool("open_panel", {"open_browser": False, "lang": "en"})
            opened = json.loads(res.content[0].text)
            res = await c.call_tool("panel_answers", {"panel_id": opened["panel_id"], "wait_seconds": 0})
            return opened, json.loads(res.content[0].text)
    try:
        opened, ans = asyncio.run(run())
    finally:
        panel.stop()
    assert opened["url"].startswith("http://127.0.0.1:") and ans["status"] == "waiting"


def test_choose_the_folder_on_the_page(tmp_path, monkeypatch):
    (tmp_path / "Clients" / "Bank").mkdir(parents=True)
    (tmp_path / "Clients" / "Bank" / "logo.svg").write_text(LOGO_SVG)
    (tmp_path / "Clients" / "Plain").mkdir()
    opened = panel.open_panel(None, "en", browser=False)
    try:
        api = opened["url"].replace("/?", "/api/{}?")
        info = json.loads(_get(api.format("info"))[2])
        assert info["folder"] is None and info["folders"] == []
        code, out = _post(api.format("submit"), {"purpose": "client", "style": "macos_light"})
        assert code == 400 and "folder" in out["error"].lower()

        listing = json.loads(_get(api.format("browse") + "&path=" + str(tmp_path).replace(" ", "%20"))[2])
        assert [d["name"] for d in listing["dirs"]] == ["Clients"] and listing["places"]

        code, info = _post(api.format("folder"), {"path": str(tmp_path / "Clients")})
        assert code == 200 and info["folders"] == ["Bank", "Plain"] and info["folder_name"] == "Clients"
        assert json.loads(_get(api.format("folder_info") + "&folder=0")[2])["logo"] == "logo.svg"
        plain = json.loads(_get(api.format("folder_info") + "&folder=1")[2])
        assert plain["logo"] is None and plain["color"] is None
        assert _get(api.format("preview") + "&style=macos_dark&folder=1&size=128")[0] == 200

        code, out = _post(api.format("folder"), {"path": "relative/path"})
        assert code == 400

        monkeypatch.setattr(panel, "native_pick", lambda prompt: str(tmp_path / "Clients" / "Bank"))
        code, info = _post(api.format("pick"), {})
        assert code == 200 and info["folder_name"] == "Bank"
        monkeypatch.setattr(panel, "native_pick", lambda prompt: None)
        assert _post(api.format("pick"), {})[1] == {"cancelled": True}

        req = urllib.request.Request(api.format("folder"), b"path=/", {"Content-Type": "application/x-www-form-urlencoded"})
        with pytest.raises(urllib.error.HTTPError) as e:
            urllib.request.urlopen(req)
        assert e.value.code == 415

        code, out = _post(api.format("submit"), {"purpose": "talents", "style": "macos_light"})
        assert code == 200 and out["folder"].endswith("Bank")
    finally:
        panel.stop()


def test_mac_folder_window_gets_arabic_prompt_as_argument(monkeypatch):
    import subprocess
    import sys
    calls = []

    class R:
        def __init__(self, code, out="", err=""):
            self.returncode, self.stdout, self.stderr = code, out, err

    monkeypatch.setattr(sys, "platform", "darwin")
    monkeypatch.setattr(subprocess, "run", lambda args, **kw: calls.append(args) or R(0, "/Users/x/Clients/\n"))
    assert panel.native_pick("اختر المجلد") == "/Users/x/Clients"
    script = " ".join(calls[0][1:-1])
    assert calls[0][-1] == "اختر المجلد" and "اختر" not in script and "item 1 of argv" in script

    monkeypatch.setattr(subprocess, "run", lambda args, **kw: R(1, "", "execution error: User canceled. (-128)"))
    assert panel.native_pick("x") is None
    monkeypatch.setattr(subprocess, "run", lambda args, **kw: R(1, "", "syntax error (-2741)"))
    with pytest.raises(panel.F11Error, match="did not open"):
        panel.native_pick("x")


def test_page_is_fixed_when_the_server_starts_and_says_its_api(opened):
    info = json.loads(_get(opened["url"].replace("/?", "/api/info?"))[2])
    assert info["api"] == panel.API >= 2
    assert _get(opened["url"])[2] == panel.PAGE_HTML and b"info.api >= 2" in panel.PAGE_HTML
