"""Tests for skills/spatial-audio/scripts/check_spatial_audio.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/spatial-audio"
SCRIPT = SKILL / "scripts/check_spatial_audio.py"
EXAMPLE = json.loads((SKILL / "assets/spatial-audio.json").read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def check(tmp_path, spec):
    path = tmp_path / "spatial-audio.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, out = run(path, "--json")
    return code, json.loads(out)


def check_text(tmp_path, text):
    path = tmp_path / "spatial-audio.json"
    path.write_text(text, encoding="utf-8")
    code, out = run(path, "--json")
    return code, json.loads(out)


def spec_copy():
    return copy.deepcopy(EXAMPLE)


def category(spec, cid):
    return next(c for c in spec["categories"] if c["id"] == cid)


def problems_of(result):
    return "\n".join(result["data"]["problems"])


def test_example_passes(tmp_path):
    code, result = check(tmp_path, spec_copy())
    assert code == 0, result
    assert result["ok"] is True
    assert result["data"]["max_voices"] == 48
    assert "enemy_footsteps" in result["data"]["gameplay_critical"]


def test_example_passes_with_bom_and_plain_output(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8-sig")
    code, out = run(path)
    assert code == 0
    assert out.startswith("Spatial audio spec passes")


def test_category_without_space(tmp_path):
    spec = spec_copy()
    del category(spec, "ui")["space"]
    category(spec, "music")["space"] = "stereo"
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "category 'ui': 'space' must be" in text
    assert "category 'music': 'space' must be" in text


def test_distances_must_be_positive_and_ordered(tmp_path):
    spec = spec_copy()
    category(spec, "weapons")["min_distance"] = 90
    category(spec, "vehicles")["min_distance"] = 0
    category(spec, "ambience_spots")["max_distance"] = "far"
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'weapons': min_distance (90) must be less than max_distance (80)" in text
    assert "'vehicles': min_distance must be a number > 0" in text
    assert "'ambience_spots': max_distance must be a number > 0" in text


def test_unknown_curve_and_stereo_3d_source(tmp_path):
    spec = spec_copy()
    category(spec, "weapons")["curve"] = "exponential-ish"
    category(spec, "vehicles")["mono_source"] = False
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'weapons': unknown curve 'exponential-ish'" in text
    assert "'vehicles': 3D sounds need \"mono_source\": true" in text


def test_listener_placement_required(tmp_path):
    spec = spec_copy()
    spec["listener"] = {}
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "listener: 'placement' must be one of" in problems_of(result)


def test_camera_listener_in_third_person_warns(tmp_path):
    spec = spec_copy()
    spec["listener"]["placement"] = "camera"
    code, result = check(tmp_path, spec)
    assert code == 0
    assert any("third-person" in w for w in result["warnings"])


def test_reverb_duplicate_ids_and_no_default(tmp_path):
    spec = spec_copy()
    zones = spec["reverb"]["zones"]
    zones[0]["default"] = False
    zones[2]["id"] = "lighthouse_stairs"
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "zone id 'lighthouse_stairs' is used twice" in text
    assert "no zone has \"default\": true" in text


def test_reverb_two_defaults_and_empty_zones(tmp_path):
    spec = spec_copy()
    spec["reverb"]["zones"][1]["default"] = True
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "2 zones are marked default" in problems_of(result)
    spec["reverb"]["zones"] = []
    code, result = check(tmp_path, spec)
    assert "needs at least one zone" in problems_of(result)
    spec["reverb"]["mode"] = "none"
    assert check(tmp_path, spec)[0] == 0


def test_occlusion_out_of_range(tmp_path):
    spec = spec_copy()
    spec["occlusion"]["low_pass_hz"] = 30000
    spec["occlusion"]["volume_db"] = 6
    spec["occlusion"]["obstruction_low_pass_hz"] = 5
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "low_pass_hz must be a number from 20 to 20000 Hz" in text
    assert "volume_db must be a number from -96 to 0 dB" in text
    assert "obstruction_low_pass_hz must be" in text


def test_occlusion_missing_or_none(tmp_path):
    spec = spec_copy()
    del spec["occlusion"]
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "occlusion: not declared" in problems_of(result)
    spec["occlusion"] = {"mode": "none"}
    assert check(tmp_path, spec)[0] == 0


def test_voice_limits(tmp_path):
    spec = spec_copy()
    category(spec, "weapons")["max_voices"] = 64
    del category(spec, "ui")["max_voices"]
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'weapons': max_voices 64 exceeds the global limit 48" in text
    assert "'ui': max_voices must be a whole number" in text
    del spec["voices"]
    code, result = check(tmp_path, spec)
    assert "a global 'max_voices'" in problems_of(result)


def test_priority_required_and_steal_known(tmp_path):
    spec = spec_copy()
    del category(spec, "music")["priority"]
    category(spec, "ui")["priority"] = True
    category(spec, "weapons")["steal"] = "random"
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'music': needs a numeric 'priority'" in text
    assert "'ui': needs a numeric 'priority'" in text
    assert "'weapons': unknown steal rule 'random'" in text


def test_gameplay_critical_needs_indicator(tmp_path):
    spec = spec_copy()
    del category(spec, "enemy_footsteps")["visual_indicator"]
    category(spec, "dialogue")["accessibility_fallback"] = "  "
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'enemy_footsteps' is gameplay-critical" in text
    assert "'dialogue' is gameplay-critical" in text


def test_doppler_factor_range(tmp_path):
    spec = spec_copy()
    spec["doppler"]["factor"] = 12
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "doppler: factor must be a number from 0 to 5" in problems_of(result)
    del spec["doppler"]["factor"]
    code, result = check(tmp_path, spec)
    assert "doppler: enabled but no 'factor'" in problems_of(result)


def test_nan_and_huge_numbers_are_problems_not_crashes(tmp_path):
    spec = spec_copy()
    category(spec, "weapons")["max_distance"] = 10 ** 400
    text = json.dumps(spec).replace('"low_pass_hz": 1500', '"low_pass_hz": NaN')
    code, result = check_text(tmp_path, text)
    assert code == 1
    assert "low_pass_hz must be a number" in problems_of(result)
    assert "'weapons': max_distance must be a number > 0" in problems_of(result)


def test_reverb_must_be_declared(tmp_path):
    spec = spec_copy()
    del spec["reverb"]
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "reverb: not declared" in problems_of(result)
    spec["reverb"] = {"mode": "none"}
    assert check(tmp_path, spec)[0] == 0


def test_wrong_types_for_names_are_problems_not_crashes(tmp_path):
    spec = spec_copy()
    category(spec, "weapons")["space"] = ["3d"]
    category(spec, "vehicles")["curve"] = {"kind": "inverse"}
    category(spec, "ui")["steal"] = ["oldest"]
    spec["listener"]["placement"] = ["camera"]
    spec["occlusion"]["mode"] = {}
    spec["reverb"]["mode"] = []
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    for expected in ("'weapons': 'space' must be", "'vehicles': unknown curve",
                     "'ui': unknown steal rule", "listener: 'placement'", "occlusion: 'mode'",
                     "reverb: unknown mode"):
        assert expected in text


@pytest.mark.parametrize("text", [
    "not json",
    "[]",
    "{}",
    '{"categories": []}',
    '{"categories": [{"space": "3d"}]}',
    '{"categories": [{"id": "a"}, {"id": "a"}]}',
    '{"categories": [{"id": "a"}], "listener": "camera"}',
    '{"categories": [{"id": "a"}], "voices": [48]}',
    "[" * 100000 + "]" * 100000,
    '{"categories": [{"id": "a", "max_voices": ' + "9" * 5000 + "}]}",
])
def test_bad_input_exits_2(tmp_path, text):
    code, result = check_text(tmp_path, text)
    assert code == 2
    assert result["ok"] is False


def test_missing_file_exits_2(tmp_path):
    code, out = run(tmp_path / "missing.json")
    assert code == 2
    assert "File not found" in out
