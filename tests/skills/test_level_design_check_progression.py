"""Tests for skills/level-design/scripts/check_progression.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/level-design"
SCRIPT = SKILL / "scripts/check_progression.py"
EXAMPLE = json.loads((DESIGN / "level-progression.json").read_text(encoding="utf-8"))
SHEET = DESIGN / "mechanics-sheet.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout)


def check(tmp_path, data, *extra):
    path = tmp_path / "progression.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return run(path, *extra)


def problems(result):
    return "\n".join(result["data"]["problems"])


def test_example_passes_against_the_example_sheet(tmp_path):
    code, result = check(tmp_path, EXAMPLE, "--mechanics", SHEET)
    assert code == 0, result
    assert result["data"]["levels"] == 6


def test_one_new_mechanic_per_level_taught_before_use(tmp_path):
    data = copy.deepcopy(EXAMPLE)
    data["levels"][0]["purpose"] = "test"
    data["levels"][1]["new"] = ["oil_refuel", "walk_noise"]
    data["levels"][2]["uses"].append("flare_lure")
    data["levels"][3]["new"] = ["lantern_radius"]
    code, result = check(tmp_path, data)
    found = problems(result)
    assert code == 1
    assert "first level 'level-01' has purpose 'test'" in found
    assert "introduces 2 mechanics (oil_refuel, walk_noise)" in found
    assert "uses 'flare_lure' before any level introduces it" in found
    assert "'lantern_radius' was already introduced in level 'level-01'" in found


def test_basics_may_be_used_from_the_first_level_without_a_lesson(tmp_path):
    data = copy.deepcopy(EXAMPLE)
    data["levels"][0]["uses"] = ["move", "pickup"]
    code, result = check(tmp_path, data)
    assert code == 1 and "uses 'move' before any level introduces it" in problems(result)
    data["basics"] = ["move", "pickup"]
    code, result = check(tmp_path, data)
    assert code == 0, result
    assert result["data"]["basics"] == ["move", "pickup"]


def test_basics_are_few_and_not_taught_twice(tmp_path):
    data = copy.deepcopy(EXAMPLE)
    data["basics"] = ["move", "jump", "look", "crouch", "lantern_radius"]
    code, result = check(tmp_path, data)
    found = problems(result)
    assert code == 1
    assert "5 basics" in found and "at most 4" in found
    assert "'lantern_radius' is in 'basics' and introduced here" in found
    data["basics"] = "move"
    assert check(tmp_path, data)[0] == 2


def test_a_core_mechanic_may_be_a_basic(tmp_path):
    data = copy.deepcopy(EXAMPLE)
    data["basics"] = ["lantern_radius"]
    data["levels"][0]["new"] = []
    code, result = check(tmp_path, data, "--mechanics", SHEET)
    assert code == 0, result


def test_a_mechanic_never_used_again_warns(tmp_path):
    data = copy.deepcopy(EXAMPLE)
    data["levels"][1]["new"] = ["walk_noise"]
    data["levels"][2]["uses"] = ["lantern_radius"]
    data["levels"][3]["uses"] = []
    data["levels"][5]["uses"] = ["lantern_radius", "flare_lure"]
    code, result = check(tmp_path, data)
    assert code == 0, result
    assert any("'walk_noise' is introduced in level 'level-02' and never used again" in w
               for w in result["warnings"])


def test_core_mechanics_must_each_get_a_level(tmp_path):
    data = copy.deepcopy(EXAMPLE)
    data["levels"][3]["new"] = ["glow_moth"]
    for level in data["levels"][4:]:
        level["uses"] = [m if m != "flare_lure" else "glow_moth" for m in level["uses"]]
    code, result = check(tmp_path, data, "--mechanics", SHEET)
    assert code == 1
    assert "core mechanic 'flare_lure' is never introduced" in problems(result)
    assert any("'glow_moth' is not a mechanic id or verb" in w for w in result["warnings"])


def test_difficulty_rises_in_waves(tmp_path):
    data = copy.deepcopy(EXAMPLE)
    for level, value in zip(data["levels"], [0.1, 0.2, 0.3, 0.4, 0.95, 0.5], strict=True):
        level["intensity"] = value
    code, result = check(tmp_path, data)
    found = problems(result)
    assert code == 1
    assert "level 'level-05': difficulty jumps by 0.55" in found
    assert "level 'level-05': 4 harder levels in a row" in found
    assert "the last level 'level-06' (0.5) is not among the hardest" in found
    flat = copy.deepcopy(EXAMPLE)
    for level in flat["levels"]:
        level["intensity"] = 0.5
    assert "last third of the game is not harder" in problems(check(tmp_path, flat)[1])


def test_level_specs_use_only_introduced_mechanics(tmp_path):
    folder = tmp_path / "levels"
    folder.mkdir()
    spec = {"beats": [{"room": "a", "type": "teach", "intensity": 0.1,
                       "mechanic": "flare_lure"}]}
    (folder / "level-01.json").write_text(json.dumps(spec), encoding="utf-8")
    code, result = check(tmp_path, EXAMPLE, "--levels", folder)
    assert code == 1
    assert "level 'level-01': a beat uses 'flare_lure'" in problems(result)
    assert any("level 'level-02': no spec" in w for w in result["warnings"])


def test_bad_input(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    assert check(tmp_path, {"levels": []})[0] == 2
    data = copy.deepcopy(EXAMPLE)
    data["levels"][1]["intensity"] = 2
    assert check(tmp_path, data)[0] == 2
    data["levels"][1]["intensity"] = 0.3
    data["levels"][1]["id"] = "level-01"
    assert check(tmp_path, data)[0] == 2


def test_the_whole_core_is_never_assumed(tmp_path):
    """A game of one familiar gesture put it in basics, and no level taught what it does."""
    sheet = tmp_path / "mechanics.json"
    sheet.write_text(json.dumps({"mechanics": [{"id": "lantern_radius", "core": True}]}),
                     encoding="utf-8")
    data = copy.deepcopy(EXAMPLE)
    data["basics"] = ["lantern_radius"]
    data["levels"][0]["new"] = []
    code, result = check(tmp_path, data, "--mechanics", sheet)
    assert code == 1 and "every core mechanic (lantern_radius) is in 'basics'" in problems(result)
