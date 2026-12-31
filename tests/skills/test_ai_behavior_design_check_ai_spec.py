"""Tests for skills/ai-behavior-design/scripts/check_ai_spec.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/ai-behavior-design"
SCRIPT = SKILL / "scripts/check_ai_spec.py"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def verdict(tmp_path, spec):
    path = tmp_path / "ai.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, out = run(path, "--json")
    return code, "\n".join(json.loads(out).get("data", {}).get("problems", []))


def test_a_filled_spec_passes_and_the_blank_template_does_not():
    code, out = run(SKILL.parents[1] / "tests/fixtures/craft/ai-spec.json", "--json")
    assert code == 0, out
    code, out = run(SKILL / "assets/ai-spec.json", "--json")
    assert code != 0, out


def test_the_shape_of_a_character_is_free(tmp_path):
    """One that always attacks, notices at once and never lets go is a design, not a mistake."""
    cues = {"cues": ["anim"]}
    spec = {"group": {"max_group_size": 40, "readable_because": "all come from the front"},
            "archetypes": [{"name": "swarm", "states": [{"name": "asleep", "is": "calm", **cues},
                                                        {"name": "rush", "is": "fights", **cues}],
                            "perception": {"sight_m": 30, "fov_deg": 360, "notice_ms": 0},
                            "attacks": [{"name": "touch", "telegraph_ms": 0, **cues,
                                         "fair_because": "seen from afar and outrun"}]}]}
    assert verdict(tmp_path, spec) == (0, "")
    spec["archetypes"][0]["can_be_avoided"] = True
    code, problems = verdict(tmp_path, spec)
    assert code == 1
    for text in ("no step before", "never gives up", "notices instantly"):
        assert text in problems


def test_a_part_that_does_not_exist_is_bad_input(tmp_path):
    state = {"name": "x", "is": "angry", "cues": ["anim"]}
    assert verdict(tmp_path, {"archetypes": [{"name": "a", "states": [state]}]})[0] == 2


def test_unreadable_unfair_archetypes(tmp_path):
    spec = {"group": {}, "archetypes": [
        {"name": "sniper", "can_be_avoided": True, "states": [{"name": "patrol", "cues": []},
                                       {"name": "combat", "cues": ["anim"]}],
         "perception": {"sight_m": 80, "fov_deg": 360, "notice_ms": 0},
         "attacks": [{"name": "shot", "telegraph_ms": 100, "cues": []}]},
        {"name": "dog", "states": [{"name": "idle", "cues": ["anim"]}]},
    ]}
    path = tmp_path / "ai.json"
    path.write_text(json.dumps(spec))
    code, out = run(path, "--json")
    envelope = json.loads(out)
    problems = "\n".join(envelope["data"]["problems"])
    assert code == 1
    for text in ("no step before", "sniper.patrol: no cue", "notices instantly",
                 "no telegraph cue", "under 317"):
        assert text in problems
    assert "group" not in problems  # only one of the two fights
    warnings = "\n".join(envelope["warnings"])
    assert "360-degree" in warnings and "in silence" in warnings


def test_a_group_says_how_its_fight_is_read(tmp_path):
    fights = {"states": [{"name": "combat", "cues": ["sfx"]}]}
    spec = {"archetypes": [{"name": "a", **fights}, {"name": "b", **fights}]}
    assert "neither max_attackers" in verdict(tmp_path, spec)[1]
    assert verdict(tmp_path, {**spec, "group": {"max_attackers": 1}})[0] == 0


def test_bad_input(tmp_path):
    path = tmp_path / "ai.json"
    path.write_text(json.dumps({"archetypes": []}))
    assert run(path)[0] == 2


def test_characters_that_never_fight_need_no_attack_tokens(tmp_path):
    calm = {"states": [{"name": "thinks", "cues": ["anim"]}, {"name": "plays", "cues": ["sfx"]}]}
    path = tmp_path / "ai.json"
    path.write_text(json.dumps({"archetypes": [{"name": "a", **calm}, {"name": "b", **calm}]}))
    code, out = run(path, "--json")
    assert code == 0, out
