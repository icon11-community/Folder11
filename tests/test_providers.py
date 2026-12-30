import pytest

from f11 import providers
from f11.paths import F11Error


def test_get_and_aliases(monkeypatch):
    monkeypatch.delenv("F11_AI", raising=False)
    assert providers.get(None) is None and providers.get("none") is None
    assert providers.get("claude").name == "anthropic"
    assert providers.get("local").name == "ollama"
    with pytest.raises(F11Error):
        providers.get("nope")


def test_ollama_falls_back_to_json_mode(monkeypatch):
    calls = []

    def fake_post(url, body, headers, timeout=300):
        calls.append(body["format"])
        assert body["think"] is False
        return {"message": {"content": "" if isinstance(body["format"], dict) else '{"svg": "<svg/>", "color": "#fff"}'}}

    monkeypatch.setattr(providers, "_post", fake_post)
    out = providers.get("ollama", "m").complete_json("sys", "user", {"type": "object"})
    assert out == {"svg": "<svg/>", "color": "#fff"} and calls[1] == "json"


def test_missing_keys_are_clear(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(F11Error, match="OPENAI_API_KEY"):
        providers.get("openai").complete_json("s", "u", {})
