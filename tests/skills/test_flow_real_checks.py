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


def test_a_game_that_never_ends_is_held_at_the_ending_stage(tmp_path):
    root = make_project(tmp_path / "game")
    assert every_stage(root)["ending"]["state"] == "passed"
    log = root / ".forjia/bot-runs/final-review/game/events.jsonl"
    kept = [line for line in log.read_text(encoding="utf-8").splitlines()
            if json.loads(line)["event"] != "ending"]
    log.write_text("\n".join(kept) + "\n", encoding="utf-8")
    rows = every_stage(root)
    assert rows["depth"]["state"] == "passed" and rows["ending"]["state"] == "failing"
    assert rows["delivery"]["state"] == "failing"


def test_a_tech_demo_owes_only_what_it_shows(tmp_path):
    root = tmp_path / "g"
    (root / "docs").mkdir(parents=True)
    (root / "game.yaml").write_text("game:\n  name: water-test\n  deliverable: tech-demo\n"
                                    "collaboration:\n  mode: guided\n", encoding="utf-8")
    rows = every_stage(root)
    assert set(rows) == {"kickoff", "design", "ending", "delivery"}
    assert rows["design"]["problems"] == ["docs/completion.json is missing"]
    (root / "docs/completion.json").write_text(json.dumps(
        {"deliverable": "tech-demo", "shows": [
            {"id": "water", "what": "waves", "pass": "60 fps"}]}), encoding="utf-8")
    assert every_stage(root)["design"]["state"] == "passed"
