"""Tests for skills/ai-behavior-design/scripts/check_ai_run.py."""

import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills/ai-behavior-design/scripts/check_ai_run.py"


def check(tmp_path, samples, *args, need=None):
    """`samples`: one dict per tick of 0.1 s for the character `a`."""
    run = tmp_path / "runs" / "one"
    run.mkdir(parents=True, exist_ok=True)
    lines = [{"event": "run_start", "t": 0}]
    lines += [{"event": "npc", "id": "a", "t": round(i / 10, 3), **s}
              for i, s in enumerate(samples)]
    (run / "events.jsonl").write_text("\n".join(map(json.dumps, lines)), encoding="utf-8")
    if need is not None:
        (tmp_path / "need.json").write_text(json.dumps(need), encoding="utf-8")
        args = (*args, "--need", tmp_path / "need.json")
    done = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path / "runs"), "--json",
                           *map(str, args)], capture_output=True, text=True, encoding="utf-8",
                          check=False)
    answer = json.loads(done.stdout)
    return done.returncode, "\n".join(answer.get("data", {}).get("problems", [])), answer


def walk(ticks, speed=2.0, start=0.0, **more):
    return [{"at": [start + i * speed / 10, 0], "to": [100, 0], **more} for i in range(ticks)]


def test_a_character_that_arrives_and_waits_passes(tmp_path):
    waits = [{"at": [10, 0], "state": "waits"}] * 100
    code, problems, _ = check(tmp_path, walk(50, state="walks") + waits)
    assert code == 0, problems


@pytest.mark.parametrize("scale", [1, 50])  # metres or pixels: the unit does not matter
def test_a_stuck_character_is_named_in_any_unit(tmp_path, scale):
    jam = [{"at": [10 * scale + (i % 2) * 0.02 * scale, 0], "to": [100, 0], "state": "walks"}
           for i in range(40)]
    code, problems, _ = check(tmp_path, walk(50, 2 * scale) + jam)
    assert code == 1 and "a is stuck" in problems and "walks" in problems


def test_one_that_never_moved_is_stuck_too(tmp_path):
    assert "is stuck" in check(tmp_path, [{"at": [1, 2, 3], "to": [9, 2, 3]}] * 40)[1]


def test_a_short_jam_is_not_a_problem(tmp_path):
    jam = [{"at": [10, 0], "to": [100, 0]}] * 20
    assert check(tmp_path, walk(50) + jam + walk(50, start=10))[0] == 0


def test_circling_a_point_is_a_problem_and_a_patrol_is_not(tmp_path):
    ring = [{"at": [math.cos(i / 5), math.sin(i / 5)], "to": [0, 0]} for i in range(200)]
    code, problems, _ = check(tmp_path, ring)
    assert code == 1 and "goes round" in problems
    leg = walk(40)
    back = [{**s, "to": [0, 0]} for s in reversed(leg)]
    assert check(tmp_path, (leg + back) * 5)[0] == 0


def test_changing_its_mind_all_the_time_is_a_problem(tmp_path):
    flips = [{"at": [0, 0], "state": "ab"[i // 3 % 2]} for i in range(60)]
    assert "dithers" in check(tmp_path, flips)[1]
    slow = [{"at": [0, 0], "state": "ab"[i // 10 % 2]} for i in range(100)]
    assert check(tmp_path, slow)[0] == 0


def test_seeing_through_a_wall_needs_a_reason(tmp_path):
    hidden = [{"at": [0, 0], "kind": "k", "sees": True, "clear": i < 5} for i in range(30)]
    spec = {"archetypes": [{"name": "k"}]}
    assert "through something solid" in check(tmp_path, hidden, need=spec)[1]
    spec["archetypes"][0]["senses_through_walls"] = "it smells, and the player sees it sniff"
    assert check(tmp_path, hidden, need=spec)[0] == 0
    just_hidden = [{"at": [0, 0], "sees": i < 8, "clear": i < 5} for i in range(30)]
    assert check(tmp_path, just_hidden)[0] == 0
    # Three short looks past a corner are not one long one.
    glimpses = [{"at": [0, 0], "sees": True, "clear": i % 10 > 3} for i in range(60)]
    assert check(tmp_path, glimpses)[0] == 0


def test_sight_that_nobody_can_check_is_a_problem(tmp_path):
    assert "without 'clear'" in check(tmp_path, [{"at": [0, 0], "sees": True}] * 9)[1]


def test_who_was_never_met_is_named(tmp_path):
    spec = {"archetypes": [{"name": "k", "states": [{"name": "s"}, {"name": "z"}]}, {"name": "m"}]}
    code, problems, answer = check(tmp_path, [{"kind": "k", "state": "s", "at": [0]}], need=spec)
    assert code == 1 and "m: in no run" in problems
    assert answer["warnings"] == ["k: no run reached z"]
    npcs = {"npcs": [{"id": "a"}, {"id": "b"}]}
    assert "b: in no run" in check(tmp_path, [{"at": [0]}], need=npcs)[1]


def test_runs_that_say_nothing_do_not_pass(tmp_path):
    assert "no run says" in check(tmp_path, [])[1]


def test_bad_input(tmp_path):
    done = subprocess.run([sys.executable, str(SCRIPT), str(tmp_path)], capture_output=True,
                          text=True, check=False)
    assert done.returncode == 2 and "no events.jsonl" in done.stdout
    assert check(tmp_path, [{"at": "here", "to": [1]}] * 40)[0] == 2
