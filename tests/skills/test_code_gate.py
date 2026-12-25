"""Tests for skills/game-orchestrator/scripts/code_gate.py, through orchestrate.py."""

import json

import pytest
from test_game_orchestrator import BRIEFS, brief_of, by_part, init, load, run

RULES = "game-code-quality"


def put(plan, tid, status, **fields):
    """Set a task's status in the file, without walking the state machine."""
    data = load(plan)
    next(t for t in data["tasks"] if t["id"] == tid).update(status=status, **fields)
    plan.write_text(json.dumps(data), encoding="utf-8")


def task(plan, tid):
    return next(t for t in load(plan)["tasks"] if t["id"] == tid)


def write_lines(root, path, count):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("let x = 1;\n" * count, encoding="utf-8")


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_code_task_gets_the_rules_in_every_plan(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    writers = [tid for tid in ("core-loop", "enemies-ai", "multiplayer", "save", "audio-system",
                               "integration", "model-swap", "hud", "menus") if tid in tasks]
    assert {"core-loop", "integration", "hud"} <= set(writers)
    for tid in writers:
        assert RULES in tasks[tid]["skills"], tid
        assert any("check_code_size.py" in a for a in tasks[tid]["accept"]), tid
    assert load(plan)["joined"] or RULES not in tasks["music"]["skills"]


def test_a_huge_file_keeps_the_task_out_of_review(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-3d-web"))
    put(plan, "core-loop", "doing")
    owned = task(plan, "core-loop")["owns"][0]
    assert owned.startswith("src/")
    write_lines(tmp_path, f"{owned}game.js", 501)
    write_lines(tmp_path, "src/other/theirs.js", 900)  # another task's file
    code, out = run("set", plan, "core-loop", "review")
    assert code == 1 and "stays doing" in out["summary"]
    assert out["data"]["problems"] == [f"{owned}game.js: 501 lines exceed the limit 500"]
    assert task(plan, "core-loop")["status"] == "doing"
    write_lines(tmp_path, f"{owned}game.js", 500)
    assert run("set", plan, "core-loop", "review")[0] == 0


def test_integration_checks_the_whole_game(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-3d-web"))
    put(plan, "integration", "doing")
    write_lines(tmp_path, "src/levels/level-01/script.ts", 900)
    write_lines(tmp_path, "node_modules/three/build/three.js", 9000)
    write_lines(tmp_path, "dist/assets/index.js", 9000)
    code, out = run("set", plan, "integration", "review")
    assert code == 1
    assert out["data"]["problems"] == [
        "src/levels/level-01/script.ts: 900 lines exceed the limit 500"]


def test_code_sent_back_needs_its_root_cause(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-3d-web"))
    put(plan, "core-loop", "review")
    assert run("set", plan, "core-loop", "todo", "--note", "jump height changes at 144 Hz")[0] == 0
    assert run("set", plan, "core-loop", "doing")[0] == 0
    code, out = run("set", plan, "core-loop", "review")
    assert code == 2 and "root cause" in out["summary"]
    code, out = run("set", plan, "core-loop", "review", "--note",
                    "cause: speed added per frame, not per second; test at two frame rates")
    assert code == 0, out


def test_an_added_programmer_task_gets_the_rules(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-3d-web"))
    base = {"phase": "systems", "title": "Fix the jump", "owns": ["src/fix/"],
            "accept": ["the test passes"], "depends": ["integration"]}
    for tid, role in (("fix-jump", "programmer"), ("fix-song", "audio")):
        code, out = run("add", plan, "--task", json.dumps({**base, "id": tid, "role": role,
                                                           "owns": [f"src/{tid}/"]}))
        assert code == 0, out
    assert RULES in task(plan, "fix-jump")["skills"]
    assert RULES not in task(plan, "fix-song")["skills"]
