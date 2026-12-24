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


def test_template_passes():
    code, out = run(SKILL / "assets/ai-spec.json", "--json")
    assert code == 0, out


def test_unreadable_unfair_archetypes(tmp_path):
    spec = {"group": {}, "archetypes": [
        {"name": "sniper", "states": [{"name": "patrol", "cues": []},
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
    for text in ("straight to combat", "sniper.patrol: no cue", "no sound cue",
                 "notices instantly", "no telegraph cue", "under 317", "no max_attackers"):
        assert text in problems
    assert any("360-degree" in w for w in envelope["warnings"])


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
