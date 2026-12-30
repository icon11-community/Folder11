from PIL import Image, ImageChops

from f11 import catalog, convert
from f11.paths import repo_root


def test_ico_has_every_size(tmp_path):
    icon = catalog.get("7zip")
    out = convert.build_ico(icon.svg_path(repo_root()), tmp_path / "7zip.ico")
    assert convert.ico_sizes(out) == list(convert.SIZES)


def test_small_twin_used_for_small_sizes(tmp_path):
    root = repo_root()
    icon = catalog.get("claude")
    out = convert.build_ico(icon.svg_path(root), tmp_path / "c.ico", icon.small_path(root))
    with Image.open(out) as im:
        im.size = (16, 16)
        im.load()
        frame16 = im.convert("RGBA")
    expected = convert.render_png(icon.small_path(root), 16)
    assert ImageChops.difference(frame16, expected).getbbox() is None


def test_cache_reuses_file(tmp_path):
    icon = catalog.get("7zip")
    a = convert.cached_ico(icon.svg_path(repo_root()))
    mtime = a.stat().st_mtime_ns
    b = convert.cached_ico(icon.svg_path(repo_root()))
    assert a == b and b.stat().st_mtime_ns == mtime
