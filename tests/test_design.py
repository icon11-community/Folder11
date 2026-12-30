from pathlib import Path

import pytest

from f11 import design, lint, svgsafe
from f11.paths import F11Error

STAR = '<svg viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path id="p" d="M12 2l3 7h7l-5.5 4.5L18.5 21 12 16.5 5.5 21l2-7.5L2 9h7z"/></svg>'


def test_designed_icons_pass_lint():
    for emblem in (STAR, design.text_emblem("ع"), None):
        made = design.save("lint_check", emblem, "#2E7D32")
        assert lint.lint(Path(made.svg)) == []
        assert lint.lint(Path(made.small), check_name=False) == []


def test_never_overwrites_existing_names():
    a = design.save("twice", STAR)
    b = design.save("twice", STAR)
    assert a.name == "twice" and b.name == "twice-1"
    from f11.paths import repo_root
    made = design.save("claude", STAR).name                     # repo already has claude, claude-1, ...
    assert made.startswith("claude-") and not (repo_root() / "svg" / f"{made}.svg").exists()


def test_bad_names_and_colours_rejected():
    with pytest.raises(F11Error):
        design.save("Bad Name", STAR)
    with pytest.raises(F11Error):
        design.palette("blue")


@pytest.mark.parametrize("evil", [
    '<svg viewBox="0 0 24 24"><image href="data:image/png;base64,AAAA"/></svg>',
    '<svg viewBox="0 0 24 24"><script>alert(1)</script></svg>',
    '<svg viewBox="0 0 24 24"><path onload="x()" d="M0 0h1v1z"/></svg>',
    '<svg viewBox="0 0 24 24"><use href="http://evil/x.svg#a"/></svg>',
    '<!DOCTYPE svg [<!ENTITY x "y">]><svg viewBox="0 0 24 24"/>',
    'no svg here',
])
def test_unsafe_emblems_rejected(evil):
    with pytest.raises(F11Error):
        design.compose(evil)


def test_emblem_ids_are_prefixed():
    out = design.compose('<svg viewBox="0 0 24 24"><defs><linearGradient id="g"/></defs>'
                         '<path d="M0 0h24v24z" fill="url(#g)"/></svg>')
    assert 'id="f11e-g"' in out and "url(#f11e-g)" in out


def test_lint_flags_rule_breakers(tmp_path):
    wide = tmp_path / "wide.svg"
    wide.write_text('<svg viewBox="0 0 300 256" xmlns="http://www.w3.org/2000/svg"><rect width="300" height="256"/></svg>')
    assert any("1:1" in i for i in lint.lint(wide))
    full = tmp_path / "full.svg"
    full.write_text('<svg viewBox="0 0 256 256" xmlns="http://www.w3.org/2000/svg"><rect width="256" height="256"/></svg>')
    assert any("margins" in i for i in lint.lint(full))


def test_existing_icons_mostly_pass():
    from f11.paths import repo_root
    sample = sorted((repo_root() / "svg").glob("*.svg"))[::60]
    passed = sum(1 for p in sample if not lint.lint(p, check_name=False))
    assert passed / len(sample) > 0.9


def test_recolor_makes_emblem_one_colour():
    out = design.compose('<svg viewBox="0 0 24 24"><rect fill="black" stroke="#f00" width="9" height="9"/>'
                         '<path fill="none" stroke="red" d="M0 0h9"/></svg>', "#3B82F6", "#FFFFFF", recolor=True)
    emblem = out[out.index("<svg x="):]
    emblem = emblem[:emblem.index("</svg>")]
    assert 'fill="#FFFFFF" stroke="#FFFFFF"' in emblem and 'fill="none"' in emblem
    assert "black" not in emblem and "#f00" not in emblem and "red" not in emblem
