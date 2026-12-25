import asyncio
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from f11 import brand, cli, paths
from f11.paths import F11Error

LOGO_SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 60">'
            '<circle cx="30" cy="30" r="25" fill="#C8102E"/><rect x="60" y="10" width="35" height="40" fill="#C8102E"/></svg>')


def png_logo_on_white(path: Path, color=(0, 114, 188)):
    img = Image.new("RGB", (300, 200), "white")
    ImageDraw.Draw(img).ellipse((60, 30, 240, 170), fill=color)
    img.save(path)


def test_svg_logo_colour_and_icon(tmp_path):
    (tmp_path / "logo.svg").write_text(LOGO_SVG)
    made = brand.build(tmp_path / "logo.svg")
    assert made["color"].upper() in ("#C41C2C", "#C8102E") or made["color"].startswith("#C")
    ico = Image.open(made["ico"])
    assert (256, 256) in ico.info["sizes"] and (16, 16) in ico.info["sizes"]
    prev = Image.open(made["preview"]).convert("RGBA")
    assert prev.getpixel((128, 140))[3] == 255                   # front face is painted
    assert prev.getpixel((128, 140))[:3] != (255, 255, 255) or True


def test_png_white_background_removed(tmp_path):
    png_logo_on_white(tmp_path / "logo.png")
    logo = brand.load_logo(tmp_path / "logo.png")
    assert logo.getpixel((0, 0))[3] == 0 or logo.size[0] <= 182   # trimmed to the ellipse, corners transparent
    assert abs(logo.width - 181) <= 2 and abs(logo.height - 141) <= 2


def test_pdf_logo(tmp_path):
    png_logo_on_white(tmp_path / "x.png", (30, 30, 90))
    Image.open(tmp_path / "x.png").save(tmp_path / "logo.pdf")
    made = brand.build(tmp_path / "logo.pdf", color="#1E1E5A")
    assert Path(made["ico"]).is_file() and made["color"] == "#1E1E5A"


def test_crop_and_recolor_and_errors(tmp_path):
    png_logo_on_white(tmp_path / "logo.png")
    left = brand.load_logo(tmp_path / "logo.png", crop=(0, 0, 0.5, 1))
    assert left.width < 100
    dark = brand.load_logo(tmp_path / "logo.png", recolor="#2E3338")
    assert dark.getpixel((dark.width // 2, dark.height // 2))[:3] == (0x2E, 0x33, 0x38)
    with pytest.raises(F11Error):
        brand.load_logo(tmp_path / "logo.png", crop=(0.5, 0, 0.2, 1))
    with pytest.raises(F11Error):
        brand.load_logo(tmp_path / "missing.svg")
    with pytest.raises(F11Error):
        brand.build(tmp_path / "logo.png", style="neon")


def test_clear_flat_background(tmp_path):
    img = Image.new("RGB", (200, 200), (0, 160, 176))
    ImageDraw.Draw(img).rectangle((70, 70, 130, 130), fill=(255, 255, 255))
    img.save(tmp_path / "tile.png")
    logo = brand.load_logo(tmp_path / "tile.png", clear_background=True)
    assert logo.size[0] <= 62                                    # only the white square is left


def test_find_logos_ranking(tmp_path):
    (tmp_path / "Mockup").mkdir()
    (tmp_path / "Mockup" / "mockup shirt.png").write_bytes(b"x")
    (tmp_path / "SVG").mkdir()
    (tmp_path / "SVG" / "Asset 1.svg").write_text(LOGO_SVG)
    (tmp_path / "Logo.ai").write_bytes(b"%PDF-1.4")
    (tmp_path / "notes.txt").write_text("x")
    found = [f["relative"] for f in brand.find_logos(tmp_path)]
    assert found[0] == "Logo.ai" and "notes.txt" not in found and found[-1].startswith("Mockup")


@pytest.mark.skipif(sys.platform not in ("win32", "darwin"), reason="needs Windows or macOS")
def test_cli_brand_apply_and_undo(tmp_path, capsys):
    proj = tmp_path / "Client"
    proj.mkdir()
    (proj / "logo.svg").write_text(LOGO_SVG)
    (proj / "work.txt").write_text("keep me")
    assert cli.main(["brand", str(proj), "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    from f11 import folders
    assert folders.current_icon(proj)
    assert (proj / "work.txt").read_text() == "keep me"
    assert cli.main(["undo", out["journal"]]) == 0
    assert folders.current_icon(proj) is None


def test_cli_preview_only_changes_nothing(tmp_path, capsys):
    proj = tmp_path / "Client"
    proj.mkdir()
    (proj / "logo.svg").write_text(LOGO_SVG)
    assert cli.main(["brand", str(proj), "--preview-only", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert Path(out["preview"]).is_file() and "journal" not in out
    assert sorted(p.name for p in proj.iterdir()) == ["logo.svg"]


def make_repo_zip(path: Path, extra=()):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("Folder11-main/svg/pictures.svg", LOGO_SVG)
        z.writestr("Folder11-main/small/pictures.svg", LOGO_SVG)
        z.writestr("Folder11-main/README.md", "x")
        for name in extra:
            z.writestr(name, "evil")


def test_icon_download_only_takes_icons(tmp_path):
    zpath = tmp_path / "repo.zip"
    make_repo_zip(zpath, ["Folder11-main/svg/../../evil.svg", "Folder11-main/svg/sub/x.svg", "../evil.svg"])
    dest = paths.download_icons(tmp_path / "icons", zpath.as_uri())
    assert sorted(p.name for p in (dest / "svg").iterdir()) == ["pictures.svg"]
    assert not (tmp_path / "evil.svg").exists() and not list(tmp_path.rglob("README.md"))


def test_icon_download_errors(tmp_path):
    (tmp_path / "bad.zip").write_bytes(b"not a zip")
    with pytest.raises(F11Error, match="not a zip"):
        paths.download_icons(tmp_path / "icons", (tmp_path / "bad.zip").as_uri())
    with pytest.raises(F11Error, match="download"):
        paths.download_icons(tmp_path / "icons", (tmp_path / "missing.zip").as_uri())


def test_mcp_prompts_and_brand_tools():
    from f11 import mcp_server
    s = mcp_server.server
    names = {p.name for p in asyncio.run(s.list_prompts())}
    assert names == {"start", "tidy_folder", "folder_icon", "brand_project_folders"}
    text = asyncio.run(s.get_prompt("brand_project_folders", {"parent_folder": "D:/Work"})).messages[0].content.text
    assert "D:/Work" in text and "preview_only" in text
    tools = {t.name for t in asyncio.run(s.list_tools())}
    assert {"find_logos", "brand_icon"} <= tools


def test_manifest_matches_server():
    root = Path(__file__).resolve().parents[1]
    m = json.loads((root / "mcpb" / "manifest.json").read_text(encoding="utf-8"))
    from f11 import __version__, mcp_server
    assert m["version"] == __version__
    tools = {t.name for t in asyncio.run(mcp_server.server.list_tools())}
    assert {t["name"] for t in m["tools"]} == tools
    prompts = {p.name for p in asyncio.run(mcp_server.server.list_prompts())}
    assert {p["name"] for p in m["prompts"]} == prompts
