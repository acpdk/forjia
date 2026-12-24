"""Tests for skills/settings-and-options/scripts/check_settings.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skills/settings-and-options"
SCRIPT = SKILL / "scripts/check_settings.py"
EXAMPLE = SKILL / "assets/settings-spec.example.json"


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def setting(spec, sid):
    return next(s for s in spec["settings"] if s["id"] == sid)


def problems_for(tmp_path, spec):
    path = tmp_path / "settings.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, out = run(path, "--json")
    return code, "\n".join(json.loads(out)["data"].get("problems", []))


def test_example_passes():
    code, out = run(EXAMPLE, "--json")
    assert code == 0, out
    data = json.loads(out)["data"]
    assert "custom" in data["presets"]
    assert data["problems"] == []


def test_bom_is_accepted(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8-sig")
    assert run(path)[0] == 0


def _missing_id(s):
    setting(s, "vsync").pop("id")


def _bad_tab(s):
    setting(s, "vsync")["tab"] = "video"


def _bad_type(s):
    setting(s, "vsync")["type"] = "checkbox"


def _slider_default(s):
    setting(s, "master_volume")["default"] = 150


def _choice_default(s):
    setting(s, "frame_cap")["default"] = "144"


def _toggle_default(s):
    setting(s, "vsync")["default"] = "yes"


def _duplicate_key(s):
    setting(s, "music_volume")["key"] = "audio.master"


def _duplicate_id(s):
    setting(s, "music_volume")["id"] = "master_volume"


def _bad_apply(s):
    setting(s, "vsync")["apply"] = "later"


def _no_revert(s):
    setting(s, "resolution").pop("revert_seconds")


def _display_live(s):
    setting(s, "monitor")["apply"] = "live"


def _preset_unknown(s):
    s["presets"][0]["values"]["bloom"] = True


def _preset_bad_value(s):
    s["presets"][0]["values"]["shadow_quality"] = "potato"


def _no_custom(s):
    s["presets"] = [p for p in s["presets"] if not p.get("custom")]


def _no_reset(s):
    s["tabs"][2]["reset"] = False


def _no_master(s):
    setting(s, "master_volume")["bus"] = "main"


def _shake_not_off(s):
    setting(s, "camera_shake")["min"] = 20


def _blur_missing(s):
    s["settings"] = [x for x in s["settings"] if x["id"] != "motion_blur"]


def _no_version(s):
    s.pop("schema_version")


def _list_as_tab(s):
    setting(s, "vsync")["tab"] = ["display"]


def _duplicate_tab(s):
    s["tabs"].append(dict(s["tabs"][0]))


def _duplicate_preset(s):
    s["presets"].append(copy.deepcopy(s["presets"][0]))


CASES = [
    (_missing_id, "'id' must be a non-empty string"),
    (_bad_tab, "is not declared in 'tabs'"),
    (_bad_type, "is not one of toggle"),
    (_slider_default, "must be a number from 0 to 100"),
    (_choice_default, "must be one of"),
    (_toggle_default, "must be true or false"),
    (_duplicate_key, "persistence key 'audio.master' is also used"),
    (_duplicate_id, "duplicate id"),
    (_bad_apply, "apply 'later'"),
    (_no_revert, "display setting needs apply 'on-confirm'"),
    (_display_live, "display setting needs apply 'on-confirm'"),
    (_preset_unknown, "unknown setting 'bloom'"),
    (_preset_bad_value, "'shadow_quality' = 'potato'"),
    (_no_custom, "none has 'custom': true"),
    (_no_reset, "tab 'audio': no reset to defaults"),
    (_no_master, "no audio slider on the master bus"),
    (_shake_not_off, "'camera_shake' cannot be turned off"),
    (_blur_missing, "'motion_blur' has no setting"),
    (_no_version, "'schema_version' must be an integer"),
    (_list_as_tab, "tab ['display'] is not declared"),
    (_duplicate_tab, "duplicate id"),
    (_duplicate_preset, "duplicate id"),
]


@pytest.mark.parametrize(("mutate", "expected"), CASES, ids=[c[0].__name__ for c in CASES])
def test_each_rule_fails(tmp_path, mutate, expected):
    spec = copy.deepcopy(example())
    mutate(spec)
    code, problems = problems_for(tmp_path, spec)
    assert code == 1
    assert expected in problems


@pytest.mark.parametrize("content", ["{not json", "[]", '{"tabs": [{"id": "a"}]}',
                                     '{"settings": [{"id": "x"}]}'])
def test_bad_input(tmp_path, content):
    path = tmp_path / "bad.json"
    path.write_text(content, encoding="utf-8")
    code, out = run(path, "--json")
    assert code == 2
    assert json.loads(out)["ok"] is False


def test_missing_file(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2


def test_a_menu_of_few_settings_has_one_reset_and_a_sound_toggle(tmp_path):
    spec = example()
    spec["settings"] = [{"id": "sound", "tab": "all", "type": "toggle", "default": True,
                         "key": "audio/on", "apply": "live", "bus": "master"}]
    spec.update(tabs=[{"id": "all", "label": "all"}], reset=True, presets=[], motion_effects=[])
    assert problems_for(tmp_path, spec) == (0, "")
    spec["settings"] += [{**spec["settings"][0], "id": f"s{n}", "key": f"k{n}", "bus": "x"}
                         for n in range(6)]
    code, problems = problems_for(tmp_path, spec)
    assert code == 1 and "no reset" in problems and "no audio slider" in problems
