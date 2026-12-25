"""The questions before starting (get_started), styles, custom styles and the macOS shape."""

import asyncio
import json

import pytest
from PIL import Image

pytest.importorskip("mcp")
from mcp import Client
from mcp.types import ElicitResult

from f11 import brand, intake, macshape, styles
from f11.paths import F11Error

LOGO_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 60">'
            '<circle cx="30" cy="30" r="25" fill="#1F5FA8"/><rect x="60" y="10" width="35" height="40" fill="#1F5FA8"/></svg>')


def _server():
    from f11 import mcp_server
    return mcp_server.server


def _call(tool, args, elicit=None):
    async def run():
        kw = {"elicitation_callback": elicit} if elicit else {}
        async with Client(_server(), **kw) as c:
            res = await c.call_tool(tool, args)
            assert not res.is_error, res.content[0].text
            return json.loads(res.content[0].text)
    return asyncio.run(run())


# ---------------------------------------------------------------- styles

def test_builtin_styles_and_aliases():
    names = [s["name"] for s in styles.listing()]
    assert {"windows11_light", "windows11_solid", "macos_light", "macos_solid", "macos_dark", "macos_auto"} <= set(names)
    assert styles.get("light").name == "windows11_light"
    assert styles.get("macos_auto").front in ("light", "dark")
    with pytest.raises(F11Error):
        styles.get("nope")


def test_custom_style_saved_and_checked():
    s = styles.save_custom("zamakan_gold", "macos", "solid", "one_color", logo_color="#FFF3C4",
                           front_colors=["#F07AA3", "#E0B84C"])
    assert styles.get("zamakan_gold").front_colors == ["#F07AA3", "#E0B84C"]
    assert s.custom and "zamakan_gold" in [r["name"] for r in styles.listing()]
    for bad in (dict(name="Bad Name"), dict(name="macos_light"), dict(name="x", shape="linux"),
                dict(name="x", logo="one_color"), dict(name="x", tab_color="red")):
        with pytest.raises(F11Error):
            styles.save_custom(**bad)


def test_macos_shape_is_1024_and_dark_lifts_dark_logos():
    dark_logo = Image.new("RGBA", (100, 50), (20, 20, 30, 255))
    img = macshape.compose(dark_logo, "#1F5FA8", "dark")
    assert img.size == (1024, 1024)
    r, g, b, a = img.getpixel((512, 590))                    # the logo's middle
    assert a == 255 and (r + g + b) / 3 > 180                # lifted to near white on the dark front
    light = macshape.compose(dark_logo, "#1F5FA8", "light").getpixel((512, 590))
    assert sum(light[:3]) / 3 < 60                           # stays dark on a white front


def test_brand_build_per_style(tmp_path):
    (tmp_path / "logo.svg").write_text(LOGO_SVG)
    win = brand.build(tmp_path / "logo.svg", style="light")
    assert win["icon"].endswith(".ico") and win["style"] == "windows11_light"
    mac = brand.build(tmp_path / "logo.svg", style="macos_light")
    assert Image.open(mac["png"]).size == (1024, 1024) and (256, 256) in Image.open(mac["ico"]).info["sizes"]


# ---------------------------------------------------------------- get_started

def test_questions_when_the_app_has_no_forms():
    out = _call("get_started", {"lang": "ar"})
    assert out["status"] == "ask_user"
    ids = [q["id"] for q in out["questions"]]
    assert ids[:3] == ["purpose", "details", "style"]
    purposes = [o["value"] for o in out["questions"][0]["options"]]
    assert purposes == ["client", "talents", "organize", "decorate", "other"]
    assert "custom" in [o["value"] for o in out["questions"][2]["options"]]


def test_answers_passed_by_the_ai():
    out = _call("get_started", {"purpose": "client", "style": "macos_light", "details": "زمكان"})
    assert out["status"] == "ready" and out["style"] == "macos_light"
    assert "brand_icon" in out["next_steps"] and "'macos_light'" in out["next_steps"]
    out = _call("get_started", {"purpose": "decorate", "style": "custom",
                                "custom": {"shape": "windows11", "front": "solid", "logo": "white", "style_name": "my_blue",
                                           "tab_color": "#1F5FA8"}})
    assert out["style"] == "my_blue" and styles.get("my_blue").tab_color == "#1F5FA8"


def test_form_flow_with_a_custom_style():
    seen = []

    async def answer(context, params):
        props = params.requested_schema["properties"]
        seen.append(sorted(props))
        if "purpose" in props:
            assert [o["const"] for o in props["purpose"]["oneOf"]][0] == "client"
            return ElicitResult(action="accept", content={"purpose": "talents", "details": "تصوير"})
        if "style" in props:
            return ElicitResult(action="accept", content={"style": "custom"})
        return ElicitResult(action="accept", content={"shape": "macos", "front": "dark", "logo": "original",
                                                      "front_colors": "#222831, #393E46", "style_name": "night"})

    out = _call("get_started", {"lang": "ar"}, elicit=answer)
    assert out["status"] == "ready" and out["purpose"] == "talents" and out["style"] == "night"
    assert len(seen) == 3 and styles.get("night").front_colors == ["#222831", "#393E46"]


def test_form_cancelled():
    async def decline(context, params):
        return ElicitResult(action="decline")
    assert _call("get_started", {}, elicit=decline)["status"] == "cancelled"


def test_styled_design_icon():
    emblem = '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8"/></svg>'
    out = _call("design_icon", {"name": "camera", "emblem_svg": emblem, "color": "#3B82F6", "style": "macos_dark"})
    assert out["front"] == "dark" and out["png"] and Image.open(out["png"]).size == (1024, 1024)
    classic = _call("design_icon", {"name": "camera", "emblem_svg": emblem})
    assert classic["svg"].endswith(".svg")


def test_list_styles_tool():
    out = _call("list_styles", {"lang": "ar"})
    assert out["default"] == styles.default_style() and out["default"].endswith("_auto")
    assert any(s["name"] == "macos_dark" for s in out["styles"])
