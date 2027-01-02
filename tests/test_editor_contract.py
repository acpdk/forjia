"""docs/EDITOR-CONTRACT.md: what ForjIA Editor reads is there, with the names that it lists."""

import json
import re
import sys
from pathlib import Path

import pytest

from flow_games import game
from forjia.flow import stages
from forjia.play.check import PROVING, verdict
from forjia.play.route import POLICIES
from forjia.play.run import _finish
from test_play import ROUTE, play

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = (ROOT / "docs/EDITOR-CONTRACT.md").read_text(encoding="utf-8")
for skill in ("game-orchestrator", "level-design"):
    sys.path.insert(0, str(ROOT / "skills" / skill / "scripts"))
import check_progression  # noqa: E402
import plan_build  # noqa: E402
import plan_check  # noqa: E402


def names(field: str) -> list[str]:
    row = next(ln for ln in CONTRACT.splitlines() if ln.startswith(f"| {field} |"))
    return re.findall(r"`([\w-]+)`", row.split("|")[2])


@pytest.mark.parametrize("name", ["indie-3d-godot", "jam-2d-web"])
@pytest.mark.parametrize("mode", ["oneshot", "phased"])
def test_a_new_plan_has_what_the_editor_reads(name, mode):
    brief = json.loads((ROOT / f"evals/one-shot/{name}.json").read_text(encoding="utf-8"))
    template = json.loads(plan_build_template().read_text(encoding="utf-8"))
    plan = plan_build.build_plan({**brief, "mode": mode}, template)
    assert plan["format"] == 1 and set(plan["phases"]) <= set(names("`phase`"))
    ids = {task["id"] for task in plan["tasks"]}
    assert "level-01" in ids
    for task in plan["tasks"]:
        for field in ("id", "title", "phase", "role", "status"):
            assert isinstance(task[field], str) and task[field]
        assert set(task["depends"]) <= ids and all(isinstance(a, str) for a in task["accept"])
        assert task["attempts"] == 0
        assert task["role"] in names("`role`") and task["status"] in names("`status`")
    assert any(t["role"] == "orchestrator" for t in plan["tasks"]) == (mode == "phased")


def plan_build_template() -> Path:
    return ROOT / "skills/game-orchestrator/assets/plan-template.json"


def test_the_names_of_a_plan_are_the_ones_that_the_contract_lists():
    assert names("`phase`") == list(plan_check.PHASES)
    assert names("`role`") == list(plan_check.ROLES)
    assert names("`status`") == list(plan_check.STATUSES)


@pytest.mark.parametrize("log", ["", "ERROR: boom\n"])
def test_the_result_of_a_play_has_what_the_editor_reads(tmp_path, log):
    (tmp_path / "engine.log").write_text(log, encoding="utf-8")
    _finish(play(tmp_path, ROUTE), tmp_path, tmp_path / "engine.log", [])
    result = json.loads((tmp_path / "result.json").read_text(encoding="utf-8"))
    assert result["format"] == 1 and result["passed"] is (log == "")
    assert result["level"] == ROUTE["level"] and result["policy"] == "scripted"
    assert isinstance(result["reason"], str) and isinstance(result["seconds"], int | float)
    pictures = [Path(p) for p in result["captures"]]
    assert pictures and all(p.suffix == ".png" and p.parent.name == "captures" for p in pictures)
    assert names("`policy`") == list(POLICIES) and names("`policy`")[:2] == list(PROVING)


def test_the_levels_have_what_the_editor_reads(tmp_path):
    path = ROOT / "skills/level-design/assets/level-progression.json"
    blank = json.loads(path.read_text(encoding="utf-8"))
    assert blank["format"] == 1
    assert all({"id", "purpose", "remember", "intensity"} <= set(lv) for lv in blank["levels"])
    assert set(names("`purpose`")) == check_progression.PURPOSES
    # `start` is what the check of the levels compares with where each run began.
    run = {"policy": "scripted", "outcome": "win", "passed": True, "start": "scenes/a.json",
           "_file": "result.json"}
    assert verdict("level-01", [run], "scenes/a.json")["passed"]
    assert not verdict("level-01", [run], "scenes/b.json")["passed"]


def test_the_game_file_has_what_the_editor_reads():
    schema = json.loads((ROOT / "schemas/game.schema.json").read_text(encoding="utf-8"))
    sections = schema["properties"]
    assert {"name", "pitch"} <= set(sections["game"]["required"])
    assert "forjia" in sections["engine"]["properties"]["name"]["enum"]


def test_the_stages_have_what_the_editor_reads(forjia, tmp_path):
    assert names("stage") == [stage.id for stage in stages.STAGES]
    folder = game(tmp_path / "g")
    for every, states in ((["--all"], {"current", "failing"}), ([], {"current", "pending"})):
        _, envelope = forjia("flow", "status", *every, "--root", folder)
        rows = envelope["data"]["stages"]
        assert [r["id"] for r in rows] == names("stage")
        assert {r["state"] for r in rows} <= states <= set(names("state of a stage"))
        assert all(isinstance(r["problems"], list) for r in rows if r["state"] != "pending")
    _, envelope = forjia("flow", "status", "--all", "--root", tmp_path / "nothing")
    assert "stages" not in (envelope["data"] or {})


def test_the_verdict_of_each_level_has_what_the_editor_reads(forjia, tmp_path):
    folder = game(tmp_path / "g")
    levels = [{"id": f"level.{n}", "start": "a"} for n in ("one", "two", "three")]
    (folder / "docs/levels").mkdir(parents=True)
    (folder / "docs/levels/progression.json").write_text(json.dumps({"levels": levels}),
                                                         encoding="utf-8")
    for level, passed in (("one", True), ("two", False)):
        run = folder / ".forjia/bot-runs" / level
        run.mkdir(parents=True)
        (run / "result.json").write_text(json.dumps(
            {"level": f"level.{level}", "policy": "scripted", "passed": passed, "seconds": 9,
             "reason": "stuck", "outcome": "win" if passed else "lose", "start": "a"}),
            encoding="utf-8")
    _, envelope = forjia("flow", "status", "--root", folder)
    rows = envelope["data"]["levels"]
    assert [r["id"] for r in rows] == [level["id"] for level in levels]
    assert all({"id", "state", "reason", "seconds", "result"} <= set(r) for r in rows)
    assert {r["state"] for r in rows} == set(names("state of a level"))
    assert [r["result"] for r in rows] == [".forjia/bot-runs/one/result.json",
                                           ".forjia/bot-runs/two/result.json", None]
