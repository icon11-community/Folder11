import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))


@pytest.fixture(autouse=True)
def isolated_home(tmp_path_factory, monkeypatch):
    """Journal and ICO cache go to a temp folder, never the user's real data folder."""
    home = tmp_path_factory.mktemp("f11home")
    monkeypatch.setenv("F11_HOME", str(home))
    monkeypatch.setenv("F11_REPO", str(REPO))
    return home
