from f11 import catalog


def test_split_name():
    assert catalog.split_name("obsidian-2") == ("obsidian", 2)
    assert catalog.split_name("obsidian") == ("obsidian", 0)
    assert catalog.split_name("Cursor AI") == ("Cursor AI", 0)


def test_catalog_covers_svg_folder():
    icons = catalog.load()
    assert len(icons) > 1500
    claude = catalog.get("claude", icons)
    assert claude.svg == "svg/claude.svg" and claude.small == "small/claude.svg"


def test_search_ranks_obvious_matches_first():
    names = [i.name for i, _ in catalog.search("code", limit=3)]
    assert "visual_studio_code" in names
    assert catalog.search("photoshop")[0][0].base.startswith("adobe_photoshop")


def test_search_collapses_variants_by_default():
    names = [i.base for i, _ in catalog.search("obsidian")]
    assert len(names) == len(set(names))
    all_names = [i.name for i, _ in catalog.search("obsidian", all_variants=True)]
    assert {"obsidian", "obsidian-1", "obsidian-2", "obsidian-3"} <= set(all_names)


def test_arabic_aliases():
    assert catalog.get("صور").base == "pictures"
    assert catalog.search("فواتير")[0][0].base == "money"


def test_unknown_name_suggests():
    import pytest
    from f11.paths import F11Error
    with pytest.raises(F11Error, match="Did you mean"):
        catalog.get("vscod")
