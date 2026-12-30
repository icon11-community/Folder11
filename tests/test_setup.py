"""`f11 setup`: connects to Claude Desktop without losing other settings, and removes cleanly."""

import json

from f11 import setup


def test_desktop_config_added_and_removed(tmp_path, monkeypatch):
    cfg = tmp_path / "claude_desktop_config.json"
    cfg.write_text(json.dumps({"mcpServers": {"other": {"command": "x"}}, "theme": "dark"}))
    monkeypatch.setattr(setup, "desktop_config", lambda: cfg)
    monkeypatch.setattr(setup, "_claude", lambda: None)
    monkeypatch.setattr(setup, "f11_command", lambda: "/opt/f11")

    out = setup.run()
    assert "Claude Code: not found (skipped)" in out["results"]
    data = json.loads(cfg.read_text())
    assert data["mcpServers"]["folder11"] == {"command": "/opt/f11", "args": ["mcp"]}
    assert data["mcpServers"]["other"] == {"command": "x"} and data["theme"] == "dark"
    assert json.loads((tmp_path / "claude_desktop_config.json.bak").read_text())["theme"] == "dark"

    setup.run(remove=True)
    data = json.loads(cfg.read_text())
    assert "folder11" not in data["mcpServers"] and "other" in data["mcpServers"]


def test_broken_desktop_config_is_left_alone(tmp_path, monkeypatch):
    cfg = tmp_path / "claude_desktop_config.json"
    cfg.write_text("{ not json")
    monkeypatch.setattr(setup, "desktop_config", lambda: cfg)
    assert "not valid JSON" in setup.setup_desktop("/opt/f11")
    assert cfg.read_text() == "{ not json"


def test_no_desktop_app(monkeypatch):
    monkeypatch.setattr(setup, "desktop_config", lambda: None)
    assert setup.setup_desktop("/opt/f11") == "Claude Desktop: not found (skipped)"
