import asyncio
import json
import sys

import pytest

from f11 import cli, journal, organize, pipeline, winfolder

pytestmark = pytest.mark.skipif(sys.platform != "win32", reason="Windows only")


def test_one_command_with_icons_and_undo(tmp_path, capsys):
    for n in ("a.jpg", "b.png", "c.mp3", "d.pdf", "notes.qqq"):
        (tmp_path / n).write_bytes(n.encode())
    assert cli.main(["auto", str(tmp_path), "--yes", "--json"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["executed"] and len(out["moved"]) == 4 and len(out["icons"]) == 3
    for folder in ("Pictures", "Music", "PDFs"):
        assert winfolder.current_icon(tmp_path / folder).startswith(".f11-")
    assert (tmp_path / "notes.qqq").is_file()                         # nothing matched it, no AI: stays

    assert cli.main(["undo", out["journal"]]) == 0
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.jpg", "b.png", "c.mp3", "d.pdf", "notes.qqq"]


def test_designed_icon_for_new_category(tmp_path):
    from test_organize import FakeProvider
    (tmp_path / "trip notes.xyz").write_bytes(b"x")
    plan = organize.make_plan(tmp_path, provider=FakeProvider())
    result = pipeline.run_plan(plan, FakeProvider())
    assert result["icons"] and result["icons"][0]["folder"] == "Oman Trip"
    assert winfolder.current_icon(tmp_path / "Oman Trip")
    pipeline.undo(journal.load(result["journal"]))
    assert sorted(p.name for p in tmp_path.iterdir()) == ["trip notes.xyz"]


def test_existing_folder_icon_is_kept(tmp_path):
    (tmp_path / "Pictures").mkdir()
    assert cli.main(["apply", str(tmp_path / "Pictures"), "claude"]) == 0
    mine = winfolder.current_icon(tmp_path / "Pictures")
    (tmp_path / "a.jpg").write_bytes(b"x")
    assert cli.main(["auto", str(tmp_path), "--yes"]) == 0
    assert winfolder.current_icon(tmp_path / "Pictures") == mine


def test_mcp_tools_end_to_end(tmp_path):
    from f11 import mcp_server
    (tmp_path / "a.jpg").write_bytes(b"x")
    (tmp_path / "budget.qqq").write_bytes(b"y")
    s = mcp_server.server

    def call(tool, **args):
        result = asyncio.run(s.call_tool(tool, args))
        assert not result.is_error, result.content
        return json.loads(result.content[0].text)

    hits = call("search_icons", query="photos")
    assert hits["results"][0]["name"] == "pictures"
    planned = call("plan_organize", folder=str(tmp_path),
                   groups=[{"file": "budget.qqq", "folder": "Money", "icon_query": "money"}])
    assert {m["src"] for m in planned["plan"]["moves"]} == {"a.jpg", "budget.qqq"}
    done = call("execute_plan", plan_id=planned["plan_id"])
    assert (tmp_path / "Money" / "budget.qqq").is_file()
    designed = call("design_icon", name="mcp_star", text="★", color="#0EA5E9")
    assert designed["lint"] == []
    call("undo", journal_id=done["journal"])
    assert sorted(p.name for p in tmp_path.iterdir()) == ["a.jpg", "budget.qqq"]
