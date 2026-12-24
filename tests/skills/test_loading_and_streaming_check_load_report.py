"""Tests for skills/loading-and-streaming/scripts/check_load_report.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/loading-and-streaming"
FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "craft"
SCRIPT = SKILL / "scripts/check_load_report.py"
EXAMPLE = json.loads((FIXTURES / "load-report.json").read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def check(tmp_path, report, *extra):
    path = tmp_path / "load-report.json"
    path.write_text(json.dumps(report), encoding="utf-8")
    code, out = run(path, "--json", *extra)
    return code, json.loads(out)


def check_text(tmp_path, text):
    path = tmp_path / "load-report.json"
    path.write_text(text, encoding="utf-8")
    code, out = run(path, "--json")
    return code, json.loads(out)


def report_copy():
    return copy.deepcopy(EXAMPLE)


def platform(report, pid):
    return next(p for p in report["platforms"] if p["id"] == pid)


def problems_of(result):
    return "\n".join(result["data"]["problems"])


def frames_file(tmp_path, text, name="frames.csv"):
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def test_example_passes(tmp_path):
    code, result = check(tmp_path, report_copy())
    assert code == 0, result
    assert result["ok"] is True
    pc = result["data"]["platforms"]["pc-min-spec"]
    assert pc["storage"] == "hdd"
    assert pc["cold"]["time_to_menu_s"] == 12.2
    assert pc["warm"]["time_to_gameplay_s"] == 11.8


def test_example_passes_with_bom_and_plain_output(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8-sig")
    code, out = run(path)
    assert code == 0
    assert out.startswith("Load report passes")


def test_budgets_must_be_positive_numbers(tmp_path):
    report = report_copy()
    report["budgets"]["time_to_menu_s"] = 0
    report["budgets"]["max_hitch_ms"] = "fast"
    del report["budgets"]["time_to_gameplay_s"]
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    for key in ("time_to_menu_s", "time_to_gameplay_s", "max_hitch_ms"):
        assert f"budgets: '{key}' must be a number > 0" in text


def test_median_over_budget_fails(tmp_path):
    report = report_copy()
    report["budgets"]["time_to_menu_s"] = 10
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    assert "platform 'pc-min-spec': cold median time_to_menu_s 12.2 s is over the budget 10 s" \
        in text
    assert "warm median time_to_menu_s" not in text


def test_too_few_runs_fails(tmp_path):
    report = report_copy()
    runs = platform(report, "steam-deck")["runs"]
    platform(report, "steam-deck")["runs"] = [r for r in runs if r["start"] == "cold"] + runs[3:4]
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    assert "platform 'steam-deck': 1 warm run(s) with 'time_to_menu_s'; measure at least 3" \
        in text


def test_run_fields_are_checked(tmp_path):
    report = report_copy()
    runs = platform(report, "pc-min-spec")["runs"]
    runs[1]["start"] = "hot"
    runs[2]["time_to_gameplay_s"] = -1
    runs.append("fast")
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    assert "runs[1]: 'start' must be \"cold\" or \"warm\"" in text
    assert "runs[2]: 'time_to_gameplay_s' must be a number > 0" in text
    assert "runs[6]: must be an object" in text


def test_shader_cache_cleared_cold_run_required(tmp_path):
    report = report_copy()
    for run_ in platform(report, "pc-min-spec")["runs"]:
        run_.pop("shader_cache_cleared", None)
    # A warm run marked cleared does not count.
    platform(report, "pc-min-spec")["runs"][3]["shader_cache_cleared"] = True
    code, result = check(tmp_path, report)
    assert code == 1
    assert "platform 'pc-min-spec': no cold run with \"shader_cache_cleared\": true" \
        in problems_of(result)


def test_storage_must_be_declared(tmp_path):
    report = report_copy()
    del platform(report, "pc-min-spec")["storage"]
    platform(report, "steam-deck")["storage"] = "floppy"
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    assert "platform 'pc-min-spec': 'storage' must be one of" in text
    assert "got 'floppy'" in text


def test_hitch_over_budget_fails_unless_loading_screen(tmp_path):
    report = report_copy()
    hitches = platform(report, "pc-min-spec")["hitches"]
    hitches[2]["ms"] = 180
    hitches[0]["loading_screen"] = True  # still behind the preparing screen: allowed
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    assert "streaming hitch of 180 ms at 96.5 s is over max_hitch_ms 67" in text
    assert "shader hitch" not in text


def test_hitch_fields_are_checked(tmp_path):
    report = report_copy()
    platform(report, "steam-deck")["hitches"] = [
        {"at_s": -2, "ms": 50, "cause": "io"},
        {"at_s": 1, "ms": True, "cause": "io"},
        {"at_s": 1, "ms": 50, "cause": "aliens"},
        {"at_s": 1, "ms": 50, "cause": "io", "loading_screen": "yes"},
        [1, 2],
    ]
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    assert "hitches[0]: 'at_s' must be a number ≥ 0" in text
    assert "hitches[1]: 'ms' must be a number > 0" in text
    assert "hitches[2]: unknown cause 'aliens'" in text
    assert "hitches[3]: 'loading_screen' must be true or false" in text
    assert "hitches[4]: must be an object" in text


def test_hitch_list_required_and_unknown_cause_warns(tmp_path):
    report = report_copy()
    del platform(report, "steam-deck")["hitches"]
    platform(report, "pc-min-spec")["hitches"].append({"at_s": 5, "ms": 40, "cause": "unknown"})
    code, result = check(tmp_path, report)
    assert code == 1
    assert "platform 'steam-deck': 'hitches' must be a list" in problems_of(result)
    assert any("cause 'unknown'" in w for w in result["warnings"])


def test_noisy_runs_warn(tmp_path):
    report = report_copy()
    platform(report, "steam-deck")["runs"][5]["time_to_gameplay_s"] = 30
    platform(report, "steam-deck")["runs"][4]["time_to_gameplay_s"] = 14.0
    code, result = check(tmp_path, report)
    assert code == 0
    assert any("slowest warm time_to_gameplay_s" in w for w in result["warnings"])


def test_frames_csv_plain_lines(tmp_path):
    frames = frames_file(tmp_path, "16.7\n16.6\n" + "16.7\n" * 100 + "150\n16.7\n")
    code, result = check(tmp_path, report_copy(), "--frames", frames)
    assert code == 1
    info = result["data"]["frames"]
    assert info["platform"] == "pc-min-spec"
    assert info["frames"] == 104
    assert info["over_threshold"] == 1
    assert info["unlisted"] == 1
    assert "frame of 150 ms at 1.703 s (from --frames)" in problems_of(result)


def test_frames_csv_column_matches_listed_hitch(tmp_path):
    # 600 frames of 16.6 ms = 9.96 s; the long frame sits next to a listed hitch at 10.0 s.
    rows = "frame,frame_ms\n" + "".join(f"{i},16.6\n" for i in range(600)) + "600,130\n"
    frames = frames_file(tmp_path, rows)
    report = report_copy()
    platform(report, "steam-deck")["hitches"] = [
        {"at_s": 10.0, "ms": 130, "cause": "streaming", "loading_screen": True}]
    code, result = check(tmp_path, report, "--frames", frames, "--frames-platform", "steam-deck")
    assert code == 0, result
    assert result["data"]["frames"]["unlisted"] == 0
    assert result["data"]["frames"]["over_threshold"] == 1


def test_frames_with_bom_and_comments(tmp_path):
    path = tmp_path / "bom.csv"
    path.write_text("# capture of the harbor route\n16.6\n\n16.7\n", encoding="utf-8-sig")
    code, result = check(tmp_path, report_copy(), "--frames", path)
    assert code == 0, result
    assert result["data"]["frames"]["frames"] == 2


@pytest.mark.parametrize("text", ["16.6\nabc\n", "a,b\n1,2\n", "", "16.6\n-3\n", "nan\n",
                                  "frame_ms\n1e999\n"])
def test_bad_frames_exit_2(tmp_path, text):
    frames = frames_file(tmp_path, text)
    code, result = check(tmp_path, report_copy(), "--frames", frames)
    assert code == 2
    assert result["ok"] is False


def test_frames_platform_must_exist(tmp_path):
    frames = frames_file(tmp_path, "16.6\n")
    code, result = check(tmp_path, report_copy(), "--frames", frames,
                         "--frames-platform", "switch")
    assert code == 2
    assert "--frames-platform 'switch'" in result["summary"]


def test_frames_need_hitch_budget(tmp_path):
    report = report_copy()
    report["budgets"]["max_hitch_ms"] = None
    frames = frames_file(tmp_path, "16.6\n")
    code, result = check(tmp_path, report, "--frames", frames)
    assert "max_hitch_ms" in result["summary"]
    assert code == 2


def test_missing_frames_file_exit_2(tmp_path):
    code, result = check(tmp_path, report_copy(), "--frames", tmp_path / "none.csv")
    assert "File not found" in result["summary"]
    assert code == 2


@pytest.mark.parametrize("text", [
    "not json",
    "[]",
    '{"platforms": []}',
    '{"budgets": [], "platforms": [{"id": "pc"}]}',
    '{"budgets": {}, "platforms": []}',
    '{"budgets": {}, "platforms": [{"name": "pc"}]}',
    '{"budgets": {}, "platforms": [{"id": "pc"}, {"id": "pc"}]}',
    '{"budgets": {}, "platforms": "pc"}',
])
def test_bad_input_exit_2(tmp_path, text):
    code, result = check_text(tmp_path, text)
    assert code == 2
    assert result["ok"] is False


def test_missing_file_exit_2(tmp_path):
    code, out = run(tmp_path / "missing.json", "--json")
    assert code == 2
    assert "File not found" in json.loads(out)["summary"]


def test_deep_json_does_not_crash(tmp_path):
    code, result = check_text(tmp_path, "[" * 100000 + "]" * 100000)
    assert result["ok"] is False
    assert code == 2


def test_huge_numbers_do_not_crash(tmp_path):
    report = report_copy()
    report["budgets"]["time_to_menu_s"] = 10 ** 400
    platform(report, "steam-deck")["runs"][0]["time_to_menu_s"] = 10 ** 400
    code, result = check(tmp_path, report)
    assert code == 1
    assert "budgets: 'time_to_menu_s' must be a number > 0" in problems_of(result)
    code, result = check_text(tmp_path, '{"budgets": {"max_hitch_ms": 1' + "0" * 5000 + "}}")
    assert code == 2


def test_wrong_types_inside_platforms_do_not_crash(tmp_path):
    report = report_copy()
    platform(report, "pc-min-spec")["runs"] = {"start": "cold"}
    platform(report, "steam-deck")["hitches"] = "none"
    platform(report, "steam-deck")["storage"] = ["ssd"]
    code, result = check(tmp_path, report)
    text = problems_of(result)
    assert code == 1
    assert "platform 'pc-min-spec': 'runs' must be a non-empty list" in text
    assert "platform 'steam-deck': 'hitches' must be a list" in text


def test_frames_understated_by_hitch_list_fail(tmp_path):
    # The list says 62 ms at 96.5 s with no loading screen; the capture shows 400 ms there.
    frames = [16.6] * int(96.5 * 1000 / 16.6) + [400] + [16.6] * 10
    path = frames_file(tmp_path, "\n".join(map(str, frames)), "frames.txt")
    code, result = check(tmp_path, report_copy(), "--frames", path)
    assert code == 1
    assert "but the hitch list says 62 ms there" in problems_of(result)
    assert result["data"]["frames"]["unlisted"] == 0


def test_listed_hitch_inside_a_long_frame_matches(tmp_path):
    # The frame starts at 1.0 s and lasts 0.8 s; the hitch was noted at its end, 1.8 s.
    path = frames_file(tmp_path, "16.6\n" * 60 + "4\n800\n16.6\n", "frames.txt")
    report = report_copy()
    platform(report, "pc-min-spec")["hitches"] = [
        {"at_s": 1.8, "ms": 800, "cause": "shader", "loading_screen": True}]
    code, result = check(tmp_path, report, "--frames", path)
    assert code == 0, result
    assert result["data"]["frames"]["over_threshold"] == 1


def test_frames_use_the_frame_stats_columns(tmp_path):
    # Unreal's CSV profiler writes FrameTime; frame_stats.py and this checker read the same files.
    path = frames_file(tmp_path, "FrameTime,GameThreadTime\n16.6,9\n180,9\n")
    code, result = check(tmp_path, report_copy(), "--frames", path)
    assert code == 1
    assert "frame of 180 ms at 0.017 s (from --frames)" in problems_of(result)
    other = frames_file(tmp_path, "MsBetweenPresents\n16.6\n", "presentmon.csv")
    code, result = check(tmp_path, report_copy(), "--frames", other, "--column",
                         "MsBetweenPresents")
    assert code == 0, result
