"""Tests for skills/npc-daily-life/scripts/check_npcs.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "skills/npc-daily-life/scripts/check_npcs.py"
PLAN = {
    "clock": {"day_min": 1440, "s_per_min": 1},
    "places": {"a": {"at": [0, 0]}, "b": {"at": [60, 0], "holds": 1, "open": ["08:00", "18:00"]}},
    "facts": {"f": {"set_by": "the player does it", "ends": "never"}},
    "npcs": [{"id": "one", "noticed": "it moves", "speed": 1,
              "reacts": [{"to": "f", "shows": "it looks up"}],
              "days": [{"when": "rain", "plan": [{"at": "09:00", "place": "a", "does": "waits"}]},
                       {"when": "always", "plan": [{"at": "09:00", "place": "b", "does": "works"},
                                                   {"at": "18:00", "place": "a", "does": "x"}]}]}],
}


def check(tmp_path, change=lambda plan: None):
    plan = copy.deepcopy(PLAN)
    change(plan)
    path = tmp_path / "npcs.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    done = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"], capture_output=True,
                          text=True, encoding="utf-8", check=False)
    answer = json.loads(done.stdout)
    return done.returncode, "\n".join(answer.get("data", {}).get("problems", [])), answer


def usual(plan):
    return plan["npcs"][0]["days"][-1]["plan"]


def test_a_sound_plan_passes(tmp_path):
    code, _, answer = check(tmp_path)
    assert code == 0 and answer["warnings"] == []


@pytest.mark.parametrize(("change", "said"), [
    (lambda p: p["npcs"][0].update(speed=0.05), "in a straight line"),
    (lambda p: usual(p)[0].update(at="07:00"), "closed"),
    (lambda p: usual(p)[1].update(at="19:00"), "closed"),
    (lambda p: usual(p)[1].update(at="08:00"), "not in order"),
    (lambda p: usual(p)[0].update(place="nowhere"), "does not exist"),
    (lambda p: p["npcs"][0]["days"].reverse(), "never chosen"),
    (lambda p: p["npcs"][0]["days"].pop(), "must be the usual one"),
    (lambda p: p["npcs"][0].pop("reacts"), "no character shows it"),
    (lambda p: p["npcs"][0]["reacts"][0].update(to="g"), "not in 'facts'"),
    (lambda p: p["npcs"][0].update(noticed="<what the player sees>"), "'noticed'"),
    (lambda p: p["npcs"].append({"id": "two", "noticed": "it is there"}), "has no place"),
    (lambda p: p["npcs"].append({"id": "t", "noticed": "x", "needs": {"n": []}}), "nothing meets"),
    (lambda p: p["npcs"].append({"id": "two", "noticed": "x", "stays": "b"}), "holds 1 and has 2"),
    (lambda p: p["npcs"].append(p["npcs"][0]), "two characters")])
def test_each_mistake_is_named(tmp_path, change, said):
    code, problems, _ = check(tmp_path, change)
    assert code == 1 and said in problems, problems


def test_a_place_may_be_open_across_midnight(tmp_path):
    def night(plan):
        plan["places"]["b"]["open"] = ["22:00", "04:00"]
        plan["npcs"][0]["days"][-1]["plan"] = [{"at": "03:00", "place": "a", "does": "rests"},
                                               {"at": "23:00", "place": "b", "does": "works"}]
    assert check(tmp_path, night)[0] == 0


def test_a_character_that_only_stays_or_has_needs_wants_no_clock(tmp_path):
    def still(plan):
        del plan["clock"]
        plan["facts"] = {}
        plan["npcs"] = [{"id": "s", "noticed": "x", "stays": "a"},
                        {"id": "n", "noticed": "x", "needs": {"rest": ["a"]}}]
    code, _, answer = check(tmp_path, still)
    assert code == 0 and len(answer["warnings"]) == 2


@pytest.mark.parametrize("change", [lambda p: usual(p)[0].update(at="25:00"),
                                    lambda p: p.pop("clock"), lambda p: p.update(npcs=[]),
                                    lambda p: p["npcs"][0].pop("speed")])
def test_bad_input(tmp_path, change):
    assert check(tmp_path, change)[0] == 2
