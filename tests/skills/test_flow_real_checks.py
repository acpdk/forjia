"""`forjia flow` runs the skills' real check scripts: a finished delivery fixture passes the
depth and delivery stages, and a wow demo with no progression fails depth."""

import json

from delivery_project import make_project

from forjia.flow import stages


def every_stage(root):
    result = stages.evaluate(stages.load_context(root), every=True)
    return {row["id"]: row for row in result["stages"]}


def test_depth_and_delivery_pass_on_a_finished_game(tmp_path):
    root = make_project(tmp_path / "game")
    rows = every_stage(root)
    assert rows["depth"]["state"] == "passed", rows["depth"]
    assert rows["delivery"]["state"] == "passed", rows["delivery"]
    assert rows["kickoff"]["state"] != "passed"  # the fixture has no brief: kickoff comes first


def test_a_wow_demo_fails_depth(tmp_path):
    root = make_project(tmp_path / "game")
    log = root / ".forjia/bot-runs/final-review/game/events.jsonl"
    kept = [line for line in log.read_text(encoding="utf-8").splitlines()
            if json.loads(line)["event"] != "context"]
    log.write_text("\n".join(kept) + "\n", encoding="utf-8")
    rows = every_stage(root)
    assert rows["depth"]["state"] == "failing"
    assert any("never appeared" in p for p in rows["depth"]["problems"])
