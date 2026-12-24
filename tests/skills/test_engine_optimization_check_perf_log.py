"""Tests for skills/engine-optimization/scripts/check_perf_log.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/engine-optimization"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts/check_perf_log.py"
EXAMPLE = json.loads((FIXTURES / "perf-log.json").read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def check(tmp_path, log):
    path = tmp_path / "perf-log.json"
    path.write_text(json.dumps(log), encoding="utf-8")
    code, out = run(path, "--json")
    return code, json.loads(out)


def check_text(tmp_path, text):
    path = tmp_path / "perf-log.json"
    path.write_text(text, encoding="utf-8")
    code, out = run(path, "--json")
    return code, json.loads(out)


def log_copy():
    return copy.deepcopy(EXAMPLE)


def entry(log, eid):
    return next(e for e in log["entries"] if e["id"] == eid)


def problems_of(result):
    return "\n".join(result["data"]["problems"])


def test_example_passes(tmp_path):
    code, result = check(tmp_path, log_copy())
    assert code == 0, result
    assert result["ok"] is True
    assert result["data"]["kept"] == 2
    assert result["data"]["reverted"] == 1
    assert result["data"]["by_bottleneck"] == {"gpu": 2, "cpu_game": 1}
    assert result["data"]["soak_growth_pct"] == pytest.approx(1.86, abs=0.01)


def test_example_passes_with_bom_and_plain_output(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8-sig")
    code, out = run(path)
    assert code == 0
    assert out.startswith("Optimisation log passes")


def test_keep_when_after_is_worse(tmp_path):
    log = log_copy()
    entry(log, "opt-001")["after"]["worst_1pct_ms"] = 49.0
    code, result = check(tmp_path, log)
    assert code == 1
    assert "entry 'opt-001': verdict is keep but the worst 1 % got worse" in problems_of(result)


def test_keep_when_median_is_worse(tmp_path):
    log = log_copy()
    entry(log, "opt-003")["after"]["median_ms"] = 35.0
    entry(log, "opt-003")["after"]["worst_1pct_ms"] = 36.0
    code, result = check(tmp_path, log)
    assert code == 1
    assert "entry 'opt-003': verdict is keep but the median got worse" in problems_of(result)


def test_more_than_one_change(tmp_path):
    log = log_copy()
    entry(log, "opt-003")["changes"].append("Pool gull nodes")
    code, result = check(tmp_path, log)
    assert code == 1
    assert "entry 'opt-003': 2 changes in one entry" in problems_of(result)


def test_too_few_runs(tmp_path):
    log = log_copy()
    entry(log, "opt-001")["before"]["runs"] = 3
    entry(log, "opt-002")["after"]["runs"] = 9.5
    code, result = check(tmp_path, log)
    text = problems_of(result)
    assert code == 1
    assert "entry 'opt-001': before.runs must be a whole number ≥ 10" in text
    assert "entry 'opt-002': after.runs must be a whole number ≥ 10" in text


@pytest.mark.parametrize("build", ["debug", "Editor"])
def test_debug_or_editor_build(tmp_path, build):
    log = log_copy()
    entry(log, "opt-001")["before"]["build"] = build
    entry(log, "opt-001")["after"]["build"] = build
    code, result = check(tmp_path, log)
    assert code == 1
    assert f"before.build is '{build}'" in problems_of(result)


def test_unknown_build_and_mismatched_route_and_build(tmp_path):
    log = log_copy()
    entry(log, "opt-001")["before"]["build"] = "fast"
    entry(log, "opt-002")["after"]["route"] = "harbour-day"
    entry(log, "opt-003")["after"]["build"] = "development"
    code, result = check(tmp_path, log)
    text = problems_of(result)
    assert code == 1
    assert "entry 'opt-001': before.build must be one of" in text
    assert "entry 'opt-002': before and after use different routes" in text
    assert "entry 'opt-003': before and after use different build types" in text


def test_bottleneck_must_be_from_list(tmp_path):
    log = log_copy()
    entry(log, "opt-001")["bottleneck"] = "shaders"
    entry(log, "opt-002")["bottleneck"] = ["gpu"]
    code, result = check(tmp_path, log)
    text = problems_of(result)
    assert code == 1
    assert "entry 'opt-001': 'bottleneck' must be one of" in text
    assert "entry 'opt-002': 'bottleneck' must be one of" in text


def test_required_fields(tmp_path):
    log = log_copy()
    e = entry(log, "opt-001")
    for key in ("platform", "tool", "change", "verdict"):
        del e[key]
    e["date"] = "2026-13-40"
    entry(log, "opt-002")["id"] = "opt-001"
    code, result = check(tmp_path, log)
    text = problems_of(result)
    assert code == 1
    for message in ("'platform' must be a non-empty string", "'tool' must be a non-empty string",
                    "'change' must describe the one thing", "'verdict' must be \"keep\"",
                    "'date' must be YYYY-MM-DD", "entry 'opt-001': id is used twice"):
        assert message in text


def test_measurement_values(tmp_path):
    log = log_copy()
    entry(log, "opt-001")["before"] = "fast"
    entry(log, "opt-002")["after"]["median_ms"] = -1
    entry(log, "opt-003")["after"]["worst_1pct_ms"] = 20.0
    code, result = check(tmp_path, log)
    text = problems_of(result)
    assert code == 1
    assert "entry 'opt-001': 'before' must be an object" in text
    assert "entry 'opt-002': after.median_ms must be a number > 0" in text
    assert "entry 'opt-003': after.worst_1pct_ms (20) is below median_ms" in text


def test_reverted_improvement_without_notes_warns(tmp_path):
    log = log_copy()
    del entry(log, "opt-002")["notes"]
    code, result = check(tmp_path, log)
    assert code == 0
    assert any("opt-002" in w and "reverted" in w for w in result["warnings"])


def test_soak_growth_above_limit(tmp_path):
    log = log_copy()
    log["soak"]["memory_end_mb"] = 2400
    code, result = check(tmp_path, log)
    assert code == 1
    assert "soak: memory grew 11.6 %" in problems_of(result)


def test_soak_fields_and_short_soak(tmp_path):
    log = log_copy()
    log["soak"] = {"duration_minutes": 5, "memory_start_mb": 0, "memory_end_mb": "big",
                   "allowed_growth_pct": None}
    code, result = check(tmp_path, log)
    text = problems_of(result)
    assert code == 1
    assert "soak: memory_start_mb must be a number > 0" in text
    assert "soak: memory_end_mb must be a number ≥ 0" in text
    assert "soak: allowed_growth_pct must be a number ≥ 0" in text
    assert any("5 minutes is short" in w for w in result["warnings"])


def test_soak_is_optional(tmp_path):
    log = log_copy()
    del log["soak"]
    code, result = check(tmp_path, log)
    assert code == 0
    assert result["data"]["soak_growth_pct"] is None


def test_wrong_types_and_huge_numbers_are_problems_not_crashes(tmp_path):
    log = log_copy()
    entry(log, "opt-001")["after"]["median_ms"] = 10 ** 400
    entry(log, "opt-002")["before"]["runs"] = True
    third = entry(log, "opt-003")
    third["changes"] = "one change"
    third["id"] = {"nested": 1}
    log["entries"].append("not an object")
    code, result = check(tmp_path, log)
    text = problems_of(result)
    assert code == 1
    assert "entry 'opt-001': after.median_ms must be a number > 0" in text
    assert "entry 'opt-002': before.runs must be a whole number" in text
    assert "entries[2]: needs a string 'id'" in text
    assert "'changes' must be a list of descriptions" in text
    assert "entries[3] must be an object" in text


def test_nan_is_a_problem(tmp_path):
    text = json.dumps(EXAMPLE).replace('"median_ms": 38.2', '"median_ms": NaN')
    code, result = check_text(tmp_path, text)
    assert code == 1
    assert "before.median_ms must be a number > 0" in problems_of(result)


@pytest.mark.parametrize("text", [
    "{not json",
    "[]",
    '{"entries": []}',
    '{"entries": {}}',
    '{"entries": [{}], "soak": []}',
    "[" * 100000 + "]" * 100000,
])
def test_bad_input_exits_2(tmp_path, text):
    code, result = check_text(tmp_path, text)
    assert code == 2
    assert result["ok"] is False


def test_huge_integer_literal_does_not_crash(tmp_path):
    text = json.dumps(EXAMPLE).replace('"runs": 12', '"runs": ' + "9" * 5000, 1)
    code, result = check_text(tmp_path, text)
    assert code in (0, 2)  # 2 where Python limits int digits, else a valid run count
    assert "ok" in result


def test_not_utf8_exits_2(tmp_path):
    path = tmp_path / "latin1.json"
    path.write_bytes('{"entries": ["café"]}'.encode("latin-1"))
    code, out = run(path, "--json")
    assert code == 2
    assert "UTF-8" in json.loads(out)["summary"]


def test_missing_file_exits_2(tmp_path):
    code, out = run(tmp_path / "missing.json", "--json")
    assert code == 2
    assert "File not found" in json.loads(out)["summary"]


def test_change_and_changes_together_are_two_changes(tmp_path):
    log = log_copy()
    entry(log, "opt-001")["changes"] = ["Shadow atlas 4096 -> 2048"]
    code, result = check(tmp_path, log)
    assert code == 1
    assert "entry 'opt-001': 2 changes in one entry" in problems_of(result)
