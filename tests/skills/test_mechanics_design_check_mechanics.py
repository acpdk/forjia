"""Tests for skills/mechanics-design/scripts/check_mechanics.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import run_script_with_limits

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
SKILL = Path(__file__).resolve().parents[2] / "skills/mechanics-design"
SCRIPT = SKILL / "scripts/check_mechanics.py"
EXAMPLE = json.loads((DESIGN / "mechanics-sheet.json").read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def check_text(tmp_path, text):
    path = tmp_path / "mechanics.json"
    path.write_text(text, encoding="utf-8")
    code, out = run(path, "--json")
    return code, json.loads(out)


def check(tmp_path, sheet):
    return check_text(tmp_path, json.dumps(sheet))


def sheet_copy():
    return copy.deepcopy(EXAMPLE)


def mechanic(sheet, mid):
    return next(m for m in sheet["mechanics"] if m["id"] == mid)


def problems_of(result):
    return "\n".join(result["data"]["problems"])


def test_example_passes(tmp_path):
    code, result = check(tmp_path, sheet_copy())
    assert code == 0, result
    assert result["ok"] is True
    assert result["data"]["core_verbs"] == 2
    assert result["data"]["core_mechanics"] == ["flare_lure", "lantern_radius"]
    assert result["warnings"] == []


def test_example_passes_with_bom_and_plain_output(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8-sig")
    code, out = run(path)
    assert code == 0
    assert out.startswith("Mechanics sheet passes")


def test_pillars_required(tmp_path):
    sheet = sheet_copy()
    sheet["pillars"] = []
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    assert "pillars: none listed" in text
    assert "pillar 'light_is_life' does not exist" in text


def test_core_verb_count(tmp_path):
    sheet = sheet_copy()
    for verb in sheet["verbs"]:
        verb["core"] = False
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "verbs: 0 marked core" in problems_of(result)
    for verb in sheet["verbs"]:
        verb["core"] = True
    sheet["verbs"].append({"verb": "hide", "core": True})
    code, result = check(tmp_path, sheet)
    assert "verbs: 5 marked core" in problems_of(result)


def test_verb_cap_by_scope(tmp_path):
    sheet = sheet_copy()
    sheet["verbs"] += [{"verb": v} for v in ("hide", "climb", "swim", "talk")]
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "verbs: 8 verbs for scope 'indie' (cap 7" in problems_of(result)
    assert any("verb 'swim' has no mechanic" in w for w in result["warnings"])
    sheet["scope"] = "aa"
    assert check(tmp_path, sheet)[0] == 0


def test_mechanic_fields_required(tmp_path):
    sheet = sheet_copy()
    mech = mechanic(sheet, "oil_refuel")
    del mech["rule"]
    mech["feedback"] = "  "
    mech["verb"] = "teleport"
    mech["test"] = "done"
    mechanic(sheet, "walk_noise")["pillars"] = []
    sheet["mechanics"].append({"id": "flare_lure", "verb": "walk", "rule": "r",
                               "feedback": "f", "pillars": ["light_is_life"],
                               "test": "paper"})
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    for expected in ("mechanic 'oil_refuel': needs a 'rule'",
                     "mechanic 'oil_refuel': needs a 'feedback'",
                     "verb 'teleport' is not in the verbs list",
                     "'test' must be one of",
                     "mechanic 'walk_noise': needs a non-empty 'pillars' list",
                     "mechanic 'flare_lure': id is used twice"):
        assert expected in text


def test_core_mechanic_must_be_marked(tmp_path):
    sheet = sheet_copy()
    for mech in sheet["mechanics"]:
        mech.pop("core", None)
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "no mechanic is marked \"core\": true" in problems_of(result)


def test_untested_core_blocks_production(tmp_path):
    sheet = sheet_copy()
    sheet["status"] = "production"
    assert check(tmp_path, sheet)[0] == 0
    mechanic(sheet, "flare_lure")["test"] = "untested"
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "'flare_lure' is core but untested and status is 'production'" in problems_of(result)
    sheet["status"] = "prototype"
    assert check(tmp_path, sheet)[0] == 0


def test_interactions_reference_mechanics(tmp_path):
    sheet = sheet_copy()
    sheet["interactions"][0]["b"] = "grapple"
    del sheet["interactions"][1]["result"]
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    assert "interactions[0]: 'b' 'grapple' is not a mechanic id" in text
    assert "interactions[1]: needs a 'result'" in text
    sheet["interactions"] = []
    code, result = check(tmp_path, sheet)
    assert code == 0
    assert any("no interactions table" in w for w in result["warnings"])


def test_strict_dominance_detected(tmp_path):
    sheet = sheet_copy()
    choices = sheet["options"][0]["choices"]
    # beeswax: wider, burns no faster, costs no more than cotton -> dominates cotton
    choices[1]["values"] = {"radius_m": 6, "burn_rate": 1.0, "price": 0}
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert ("options table 'lantern_wicks': choice 'beeswax' strictly dominates "
            "choice 'cotton'") in problems_of(result)


def test_lower_is_better_direction_is_respected(tmp_path):
    sheet = sheet_copy()
    sheet["options"] = [{
        "id": "boots",
        "stats": {"speed": "higher", "price": "lower"},
        "choices": [
            {"id": "cheap", "values": {"speed": 5, "price": 10}, "trade_off": "plain"},
            {"id": "dear", "values": {"speed": 5, "price": 20}, "trade_off": "shiny"},
        ],
    }]
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "choice 'cheap' strictly dominates choice 'dear'" in problems_of(result)
    sheet["options"][0]["stats"]["price"] = "higher"
    code, result = check(tmp_path, sheet)
    assert "choice 'dear' strictly dominates choice 'cheap'" in problems_of(result)


def test_identical_options_warn(tmp_path):
    sheet = sheet_copy()
    choices = sheet["options"][0]["choices"]
    choices[2]["values"] = dict(choices[1]["values"])
    code, result = check(tmp_path, sheet)
    assert code == 0
    assert any("identical stats" in w for w in result["warnings"])


def test_option_trade_off_and_values_required(tmp_path):
    sheet = sheet_copy()
    table = sheet["options"][0]
    del table["choices"][0]["trade_off"]
    table["choices"][1]["values"]["price"] = "cheap"
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    assert "choice 'cotton' has no 'trade_off'" in text
    assert "choice 'beeswax' needs a finite number for price" in text
    table["stats"] = {"radius_m": "bigger"}
    table["choices"] = table["choices"][:1]
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert "'stats' must map each stat" in text
    assert "needs at least two 'choices'" in text


def test_option_table_size_is_capped(tmp_path):
    sheet = sheet_copy()
    template = sheet["options"][0]["choices"][0]
    sheet["options"][0]["choices"] = [dict(template, id=f"c{i}") for i in range(101)]
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "101 choices; split it" in problems_of(result)


def test_randomness_kind_and_mitigation(tmp_path):
    sheet = sheet_copy()
    del sheet["randomness"][1]["mitigation"]
    sheet["randomness"].append({"id": "weather", "kind": "sometimes"})
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    assert "randomness 'flare_dud': output randomness needs a 'mitigation'" in text
    assert "randomness 'weather': 'kind' must be \"input\"" in text


def test_progression_kind(tmp_path):
    sheet = sheet_copy()
    sheet["progression"][0]["kind"] = "xp"
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "progression 'new_rooms': 'kind' must be \"skill\"" in problems_of(result)
    assert any("power only" in w for w in result["warnings"])


def test_rewards_ethics(tmp_path):
    sheet = sheet_copy()
    sheet["rewards"] += [
        {"id": "mystery_chest", "monetised": True, "random": True},
        {"id": "gold_sword", "monetised": True, "random": False, "pay_to_win": True},
        {"id": "flash_sale", "monetised": True, "fake_urgency": True},
    ]
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    assert "reward 'mystery_chest': a paid random reward (loot box)" in text
    assert "reward 'gold_sword': pay_to_win is true" in text
    assert "reward 'flash_sale': fake_urgency is true" in text


def test_loot_box_allowed_by_owner_but_never_pay_to_win(tmp_path):
    sheet = sheet_copy()
    sheet["rewards"].append({"id": "cosmetic_crate", "monetised": True, "random": True,
                             "allowed_by_owner": "owner, 2026-12-01, odds shown"})
    assert check(tmp_path, sheet)[0] == 0
    sheet["rewards"][-1]["pay_to_win"] = True
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "pay_to_win is true" in problems_of(result)


def test_difficulty_needs_assist_at_indie(tmp_path):
    sheet = sheet_copy()
    sheet["difficulty"] = {"modes": ["normal"]}
    code, result = check(tmp_path, sheet)
    assert code == 1
    assert "difficulty: scope 'indie' needs at least one assist" in problems_of(result)
    sheet["scope"] = "jam"
    assert check(tmp_path, sheet)[0] == 0


def test_scope_and_status_must_be_known(tmp_path):
    sheet = sheet_copy()
    sheet["scope"] = "huge"
    sheet["status"] = ["production"]
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    assert "scope must be one of" in text
    assert "status must be one of" in text


def test_wrong_types_are_problems_not_crashes(tmp_path):
    sheet = sheet_copy()
    sheet["pillars"].append("loose")
    sheet["verbs"].append({"verb": ["jump"]})
    mech = mechanic(sheet, "walk_noise")
    mech["id"] = {"x": 1}
    mech["verb"] = ["walk"]
    mech["pillars"] = [["read_the_dark"]]
    sheet["interactions"].append({"a": ["x"], "b": 3, "result": "r"})
    sheet["options"][0]["choices"][0]["values"] = [4, 1, 0]
    sheet["randomness"].append({"id": "r", "kind": ["output"]})
    sheet["progression"].append("power")
    sheet["rewards"].append(7)
    sheet["difficulty"]["assists"] = "slow mode"
    code, result = check(tmp_path, sheet)
    text = problems_of(result)
    assert code == 1
    for expected in ("pillars[3] needs a string 'id'", "verbs[4] needs a string 'verb'",
                     "mechanic[3]: needs a string 'id'", "interactions[2]: 'a'",
                     "choice 'cotton' needs 'values'", "randomness 'r': 'kind' must be",
                     "progression[2] must be an object", "reward[2] must be an object",
                     "difficulty: 'assists' must be a list"):
        assert expected in text


def test_nan_and_huge_numbers_are_problems_not_crashes(tmp_path):
    sheet = sheet_copy()
    sheet["options"][0]["choices"][1]["values"]["radius_m"] = 10 ** 400
    text = json.dumps(sheet).replace('"burn_rate": 0.7', '"burn_rate": NaN')
    code, result = check_text(tmp_path, text)
    problems = problems_of(result)
    assert code == 1
    assert "choice 'beeswax' needs a finite number for radius_m" in problems
    assert "choice 'whale_oil' needs a finite number for burn_rate" in problems


@pytest.mark.parametrize("text", [
    "not json",
    "[]",
    "{}",
    '{"mechanics": []}',
    '{"mechanics": {"a": 1}}',
    '{"mechanics": ["jump"]}',
    '{"mechanics": [{"id": "a"}], "pillars": {"p": 1}}',
    '{"mechanics": [{"id": "a"}], "difficulty": ["easy"]}',
    "[" * 100000 + "]" * 100000,
    '{"mechanics": [{"id": "a", "n": ' + "9" * 5000 + "}]}",
])
def test_bad_input_exits_2(tmp_path, text):
    code, result = check_text(tmp_path, text)
    assert code == 2
    assert result["ok"] is False


def test_too_large_file_exits_2(tmp_path, capsys):
    path = tmp_path / "big.json"
    path.write_text('{"mechanics": [], "notes": "' + "x" * 2_000 + '"}', encoding="utf-8")
    code, out = run_script_with_limits(SCRIPT, [path, "--json"], capsys, MAX_BYTES=1_000)
    assert code == 2
    assert "larger than" in json.loads(out)["summary"]


def test_not_utf8_exits_2(tmp_path):
    path = tmp_path / "latin1.json"
    path.write_bytes(b'{"mechanics": [{"id": "caf\xe9"}]}')
    code, _ = run(path, "--json")
    assert code == 2


def test_missing_file_exits_2(tmp_path):
    code, out = run(tmp_path / "missing.json")
    assert code == 2
    assert "File not found" in out


def test_every_change_of_the_platform_plan_has_its_values(tmp_path):
    plan = tmp_path / "platform.json"
    plan.write_text((DESIGN / "platform.json").read_text(encoding="utf-8"), encoding="utf-8")
    sheet = sheet_copy()
    path = tmp_path / "mechanics.json"

    def problems(**row):
        sheet["per_device"] = [
            {"device": "mobile", "change": "aim is automatic", "values": "within 4 m, 60 degrees"},
            {"device": "mobile", "values": "rooms of 2 to 4 min",
             "change": "each level is split into rooms with a save between them", **row}]
        path.write_text(json.dumps(sheet), encoding="utf-8")
        code, out = run(path, "--platform", plan, "--json")
        found = json.loads(out)["data"]["problems"]
        assert code == (1 if found else 0)
        return " ".join(found)
    assert problems() == ""
    assert "no entry gives the values of the mobile change 'each level" in problems(change="other")
    assert "needs 'values'" in problems(values="")
    assert "is not a mechanic id" in problems(mechanic="nothing")
    assert "must be pc or mobile" in problems(device="watch")
    assert run(path, "--platform", path)[0] == 2
