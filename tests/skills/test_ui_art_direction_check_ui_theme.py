"""Tests for skills/ui-art-direction/scripts/check_ui_theme.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/ui-art-direction"
SCRIPT = SKILL / "scripts/check_ui_theme.py"
EXAMPLE = SKILL / "assets/ui-theme.example.json"


def base():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def check(tmp_path, spec, *extra):
    path = tmp_path / "theme.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, out = run(path, "--json", *extra)
    data = json.loads(out)
    return code, "\n".join(data["data"].get("problems", [])), data


def test_example_passes_and_writes_mockup(tmp_path):
    svg = tmp_path / "mock.svg"
    code, out = run(EXAMPLE, "--json", "--mockup", svg)
    data = json.loads(out)
    assert code == 0, out
    assert data["ok"] is True
    assert data["data"]["font_families"] == ["Noto Sans", "Noto Sans Display"]
    assert svg.read_text(encoding="utf-8").startswith("<svg")


def test_bom_input_is_read(tmp_path):
    path = tmp_path / "theme.json"
    path.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8-sig")
    assert run(path)[0] == 0


def test_invalid_hex(tmp_path):
    spec = base()
    spec["colors"]["accent"] = "orange"
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "'accent' is not a hex value" in problems


def test_low_text_contrast(tmp_path):
    spec = base()
    spec["colors"]["text_muted"] = "#3A4050"
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "text_muted on surface (body)" in problems


def test_large_text_uses_three_to_one(tmp_path):
    spec = base()
    # About 3.3:1 on the background: fails body text, passes large text.
    spec["pairs"] = [{"fg": "#5E6878", "bg": "background", "use": "large"}]
    assert check(tmp_path, spec)[0] == 0
    spec["pairs"] = [{"fg": "#5E6878", "bg": "background", "use": "body"}]
    code, problems, _ = check(tmp_path, spec)
    assert code == 1 and "needs 4.5:1" in problems


def test_missing_state(tmp_path):
    spec = base()
    del spec["components"]["slider"]["states"]["disabled"]
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "'slider' is missing state(s): disabled" in problems


def test_focus_not_visible(tmp_path):
    spec = base()
    spec["components"]["button"]["states"]["focus"] = {"bg": "surface_hover", "fg": "text"}
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "'button': focus is not visibly different" in problems


def test_focus_outline_counts_when_wide_and_contrasting(tmp_path):
    spec = base()
    spec["components"]["button"]["states"]["focus"] = {
        "bg": "surface", "fg": "text", "outline_color": "focus", "outline_width": 4}
    assert check(tmp_path, spec)[0] == 0
    spec["components"]["button"]["states"]["focus"]["outline_width"] = 3
    code, problems, _ = check(tmp_path, spec)
    assert code == 1 and "focus is not visibly different" in problems


def test_state_text_contrast(tmp_path):
    spec = base()
    spec["components"]["button"]["states"]["pressed"]["fg"] = "#C0802A"
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "'button' state 'pressed': text is" in problems


def test_too_many_families(tmp_path):
    spec = base()
    third = copy.deepcopy(spec["fonts"][1])
    third["family"] = "Inter"
    spec["fonts"].append(third)
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "3 font families" in problems


def test_font_without_licence(tmp_path):
    spec = base()
    del spec["fonts"][0]["licence"]
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "'Noto Sans Display' has no licence" in problems


def test_language_not_covered(tmp_path):
    spec = base()
    code, problems, _ = check(tmp_path, spec, "--languages", "en,ja,ko")
    assert code == 1
    assert "does not cover: ko" in problems


def test_type_scale_below_minimum(tmp_path):
    spec = base()
    assert check(tmp_path, spec, "--min-px", "18")[0] == 0
    code, problems, _ = check(tmp_path, spec, "--min-px", "26")
    assert code == 1
    assert "'caption' is 18 px; minimum is 26 px" in problems


def test_reference_height_scales_minimum(tmp_path):
    spec = base()
    spec["reference_height"] = 720
    spec["type_scale"] = {"caption": 12, "body": 16}
    assert check(tmp_path, spec)[0] == 0
    spec["type_scale"]["caption"] = 11
    code, problems, _ = check(tmp_path, spec)
    assert code == 1 and "'caption' is 11 px; minimum is 12 px at 720p" in problems


def test_duration_out_of_range(tmp_path):
    spec = base()
    spec["motion"]["normal"]["screen_enter"]["ms"] = 1500
    spec["motion"]["reduced"]["screen_enter"]["ms"] = 150
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "'screen_enter' is 1500 ms" in problems


def test_reduced_motion_missing_or_moving(tmp_path):
    spec = base()
    del spec["motion"]["reduced"]
    code, problems, _ = check(tmp_path, spec)
    assert code == 1 and "reduced-motion variant is required" in problems
    spec = base()
    spec["motion"]["reduced"]["dialog_open"]["type"] = "scale"
    del spec["motion"]["reduced"]["tooltip_show"]
    code, problems, _ = check(tmp_path, spec)
    assert "reduced motion 'dialog_open' still uses 'scale'" in problems
    assert "'tooltip_show' has no reduced-motion variant" in problems
    spec = base()
    spec["motion"]["reduced"] = {}
    code, problems, _ = check(tmp_path, spec)
    assert code == 1 and "'tooltip_show' has no reduced-motion variant" in problems


def test_mockup_only_writes_an_svg_that_is_not_the_spec(tmp_path):
    spec_path = tmp_path / "theme.json"
    spec_path.write_text(EXAMPLE.read_text(encoding="utf-8"), encoding="utf-8")
    before = spec_path.read_text(encoding="utf-8")
    assert run(spec_path, "--mockup", spec_path)[0] == 2
    assert run(spec_path, "--mockup", tmp_path / "notes.txt")[0] == 2
    assert run(spec_path, "--mockup", tmp_path / "missing" / "m.svg")[0] == 2
    assert spec_path.read_text(encoding="utf-8") == before
    assert not (tmp_path / "notes.txt").exists()


def test_odd_values_are_problems_not_crashes(tmp_path):
    spec = base()
    spec["colors"] = 5
    spec["pairs"].append({"fg": "text", "bg": "background", "use": ["body"]})
    spec["languages"] = "en"
    code, problems, _ = check(tmp_path, spec)
    assert code == 1
    assert "missing 'colors'" in problems
    assert "'languages' must be a list" in problems


def test_bad_input(tmp_path):
    assert run(tmp_path / "missing.json")[0] == 2
    broken = tmp_path / "broken.json"
    broken.write_text("{not json", encoding="utf-8")
    code, out = run(broken, "--json")
    assert code == 2 and json.loads(out)["ok"] is False
    listed = tmp_path / "list.json"
    listed.write_text("[]", encoding="utf-8")
    assert run(listed)[0] == 2
