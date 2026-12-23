"""Tests for skills/find-the-fun/scripts/check_fun_gate.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import run_script_with_limits

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
SKILL = Path(__file__).resolve().parents[2] / "skills/find-the-fun"
SCRIPT = SKILL / "scripts/check_fun_gate.py"
EXAMPLE = json.loads((DESIGN / "fun-gate.json").read_text(encoding="utf-8"))


def run(*args, cwd=None):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8", cwd=cwd)
    return result.returncode, result.stdout


def check(tmp_path, gate, *extra):
    path = tmp_path / "fun-gate.json"
    path.write_text(json.dumps(gate), encoding="utf-8")
    code, out = run(path, "--json", *extra)
    return code, json.loads(out)


def check_text(tmp_path, text):
    path = tmp_path / "fun-gate.json"
    path.write_text(text, encoding="utf-8")
    code, out = run(path, "--json")
    return code, json.loads(out)


def gate_copy():
    return copy.deepcopy(EXAMPLE)


def problems_of(result):
    return "\n".join(result["data"]["problems"])


def test_example_passes(tmp_path):
    code, result = check(tmp_path, gate_copy())
    assert code == 0, result
    assert result["ok"] is True
    assert result["data"]["verdict"] == "passed"
    assert result["data"]["rounds"] == 3
    assert result["data"]["min_testers"] == 5


def test_example_passes_with_bom_and_plain_output(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8-sig")
    code, out = run(path)
    assert code == 0
    assert out.startswith("Fun gate checks pass")


def test_default_path(tmp_path):
    (tmp_path / ".forjia").mkdir()
    (tmp_path / ".forjia/fun-gate.json").write_text(json.dumps(EXAMPLE), encoding="utf-8")
    code, _ = run("--require-passed", cwd=tmp_path)
    assert code == 0


def test_require_passed(tmp_path):
    assert check(tmp_path, gate_copy(), "--require-passed")[0] == 0
    gate = gate_copy()
    gate["owner_confirmed"] = False
    code, result = check(tmp_path, gate)
    assert code == 0
    assert any("not confirmed" in w for w in result["warnings"])
    code, result = check(tmp_path, gate, "--require-passed")
    assert code == 1
    assert "gate not passed" in problems_of(result)
    gate = gate_copy()
    gate["verdict"] = "open"
    code, result = check(tmp_path, gate, "--require-passed")
    assert code == 1
    assert "verdict 'open'" in problems_of(result)


def test_open_gate_with_no_rounds_passes_plain_check(tmp_path):
    gate = gate_copy()
    gate["rounds"] = []
    gate["verdict"] = "open"
    gate["owner_confirmed"] = False
    assert check(tmp_path, gate)[0] == 0
    assert check(tmp_path, gate, "--require-passed")[0] == 1


def test_hypothesis_must_be_tied_to_a_pillar(tmp_path):
    gate = gate_copy()
    gate["hypotheses"][0]["pillars"] = []
    code, result = check(tmp_path, gate)
    assert code == 1
    assert "none is tied to a pillar" in problems_of(result)
    gate["hypotheses"] = []
    code, result = check(tmp_path, gate)
    assert "none written" in problems_of(result)


def test_hypothesis_pillar_must_be_known_and_sentence_present(tmp_path):
    gate = gate_copy()
    gate["hypotheses"][0]["pillars"] = ["P9-unknown"]
    gate["hypotheses"][0]["sentence"] = " "
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "pillar 'P9-unknown' is not in 'pillars'" in text
    assert "needs a 'sentence'" in text


def test_pillars_must_be_a_list(tmp_path):
    gate = gate_copy()
    gate["pillars"] = "P1-light-is-life"
    code, result = check(tmp_path, gate)
    assert code == 1
    assert "pillars: must be a list" in problems_of(result)


def test_rounds_numbered_in_order(tmp_path):
    gate = gate_copy()
    gate["rounds"][1]["round"] = 3
    gate["rounds"][2]["round"] = 2
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "round 2: 'round' must be 2" in text
    assert "round 3: 'round' must be 3" in text


def test_dates_valid_and_not_backwards(tmp_path):
    gate = gate_copy()
    gate["rounds"][0]["date"] = "2026-13-40"
    gate["rounds"][2]["date"] = "2026-11-01"
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "round 1: 'date' must be a date" in text
    assert "round 3: date 2026-11-01 is before round 2" in text


def test_testers_minimum_per_scope(tmp_path):
    gate = gate_copy()
    gate["rounds"][0]["testers"] = 4
    gate["rounds"][0]["first_time_testers"] = 4
    gate["rounds"][0]["measures"]["explained_goal"] = 3
    code, result = check(tmp_path, gate)
    assert code == 1
    assert "round 1: 4 tester(s); this scope needs at least 5" in problems_of(result)
    gate["scope"] = "jam"
    assert check(tmp_path, gate)[0] == 0
    gate["scope"] = "aaa"
    code, result = check(tmp_path, gate)
    assert "needs at least 12" in problems_of(result)


def test_first_time_tester_required(tmp_path):
    gate = gate_copy()
    gate["rounds"][1]["first_time_testers"] = 0
    gate["rounds"][2]["first_time_testers"] = 9
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "round 2: no first-time tester" in text
    assert "round 3: first_time_testers (9) is more than testers (6)" in text


def test_change_round_describes_exactly_one_change(tmp_path):
    gate = gate_copy()
    del gate["rounds"][0]["change"]
    gate["rounds"][1]["change"] = ["More oil", "Bigger rooms"]
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "round 1: decision 'change' needs a 'change'" in text
    assert "round 2: a change round changes exactly one thing" in text
    gate["rounds"][0]["change"] = "More oil; bigger rooms"
    gate["rounds"][1]["change"] = ["More oil"]
    code, result = check(tmp_path, gate)
    assert "round 1: 'change' looks like several changes" in problems_of(result)
    assert "round 2" not in problems_of(result)


def test_change_with_and_warns(tmp_path):
    gate = gate_copy()
    gate["rounds"][0]["change"] = "Double the oil and halve the rooms"
    code, result = check(tmp_path, gate)
    assert code == 0
    assert any("contains \"and\"" in w for w in result["warnings"])


def test_decision_and_reason_required(tmp_path):
    gate = gate_copy()
    gate["rounds"][0]["decision"] = "maybe"
    del gate["rounds"][1]["reason"]
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "round 1: 'decision' must be keep, change or kill" in text
    assert "round 2: needs a 'reason'" in text


def test_passed_needs_last_keep_and_measures(tmp_path):
    gate = gate_copy()
    gate["rounds"][2]["decision"] = "change"
    gate["rounds"][2]["change"] = "Shorter floors"
    del gate["rounds"][2]["measures"]["explained_goal"]
    del gate["rounds"][2]["measures"]["voluntary_replay_rate"]
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "needs the last round's decision 'keep'" in text
    assert "measures in the last round: voluntary_replay_rate, explained_goal" in text


def test_killed_needs_reason_and_last_kill(tmp_path):
    gate = gate_copy()
    gate["verdict"] = "killed"
    del gate["verdict_reason"]
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "verdict 'killed' needs the last round's decision 'kill'" in text
    assert "needs a 'verdict_reason'" in text
    gate["rounds"][2]["decision"] = "kill"
    gate["verdict_reason"] = "Players never weighed the detour"
    assert check(tmp_path, gate)[0] == 0


def test_rates_and_minutes_in_range(tmp_path):
    gate = gate_copy()
    measures = gate["rounds"][2]["measures"]
    measures["voluntary_replay_rate"] = 1.5
    measures["return_next_day_rate"] = "high"
    measures["median_minutes_played"] = -3
    measures["minutes_to_first_fun"] = True
    measures["explained_goal"] = 7
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "voluntary_replay_rate must be a number from 0 to 1" in text
    assert "return_next_day_rate must be a number from 0 to 1" in text
    assert "median_minutes_played must be a number of minutes >= 0" in text
    assert "minutes_to_first_fun must be a number of minutes >= 0" in text
    assert "explained_goal (7) is more than the testers (6)" in text


def test_self_only_rounds_cannot_pass(tmp_path):
    gate = gate_copy()
    for rnd in gate["rounds"]:
        rnd["tester_sources"] = ["self"]
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "every round was tested only by the author" in text
    assert "tested only by the author but claims" in text


def test_round_limit_warns(tmp_path):
    gate = gate_copy()
    gate["scope"] = "jam"
    code, result = check(tmp_path, gate)
    assert code == 0
    assert any("above the 2 planned for jam" in w for w in result["warnings"])


def test_verdict_scope_and_owner_types(tmp_path):
    gate = gate_copy()
    gate["verdict"] = "great"
    gate["scope"] = ["indie"]
    gate["owner_confirmed"] = "yes"
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    assert "verdict: must be open, passed or killed" in text
    assert "scope: must be one of" in text
    assert "owner_confirmed: must be true or false" in text


def test_wrong_types_are_problems_not_crashes(tmp_path):
    gate = gate_copy()
    gate["hypotheses"].append("H2")
    gate["hypotheses"].append({"id": ["H3"], "pillars": "P1", "sentence": 5})
    gate["rounds"][0]["measures"] = [0.2]
    gate["rounds"][0]["tester_sources"] = "friends"
    gate["rounds"][0]["observations"] = "fine"
    gate["rounds"][1]["testers"] = 10 ** 400
    gate["rounds"][1]["build"] = {"kind": "paper"}
    gate["rounds"].insert(0, "round zero")
    gate["pillars"] = "P1"
    code, result = check(tmp_path, gate)
    text = problems_of(result)
    assert code == 1
    for expected in ("hypotheses[1] must be an object", "hypotheses[2]: needs a string 'id'",
                     "round 1: must be an object", "round 2: 'measures' must be an object",
                     "round 2: 'tester_sources' must list", "'observations' must be a list",
                     "round 3: 'testers' must be a whole number", "round 3: 'build' must be"):
        assert expected in text


def test_nan_is_a_problem_not_a_crash(tmp_path):
    text = json.dumps(EXAMPLE).replace('"voluntary_replay_rate": 0.67',
                                       '"voluntary_replay_rate": NaN')
    code, result = check_text(tmp_path, text)
    assert code == 1
    assert "voluntary_replay_rate must be a number from 0 to 1" in problems_of(result)


@pytest.mark.parametrize("text", [
    "not json",
    "[]",
    "{}",
    '{"hypotheses": []}',
    '{"hypotheses": {}, "rounds": []}',
    '{"hypotheses": [], "rounds": "none"}',
    "[" * 100000 + "]" * 100000,
    '{"hypotheses": [], "rounds": [], "x": ' + "9" * 5000 + "}",
])
def test_bad_input_exits_2(tmp_path, text):
    code, result = check_text(tmp_path, text)
    assert code == 2
    assert result["ok"] is False


def test_oversized_file_exits_2(tmp_path, capsys):
    path = tmp_path / "big.json"
    path.write_text('{"notes": "' + "x" * 2_000 + '"}', encoding="utf-8")
    code, out = run_script_with_limits(SCRIPT, [path, "--json"], capsys, MAX_BYTES=1_000)
    assert code == 2
    assert "larger than" in json.loads(out)["summary"]


def test_missing_file_exits_2(tmp_path):
    code, out = run(tmp_path / "missing.json")
    assert code == 2
    assert "File not found" in out
