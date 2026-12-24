"""Tests for skills/menu-system/scripts/check_menu_flow.py."""

import copy
import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/menu-system"
SCRIPT = SKILL / "scripts/check_menu_flow.py"
EXAMPLE = json.loads((Path(__file__).resolve().parents[1] / "fixtures/design/menu-flow.json")
                     .read_text(encoding="utf-8"))


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, result.stdout


def check(tmp_path, spec, *extra):
    path = tmp_path / "menu-flow.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, out = run(path, "--json", *extra)
    return code, json.loads(out)


def screen(spec, sid):
    return next(s for s in spec["screens"] if s["id"] == sid)


def spec_copy():
    return copy.deepcopy(EXAMPLE)


def problems_of(result):
    return "\n".join(result["data"]["problems"])


def test_example_passes_and_reports_presses(tmp_path):
    code, result = check(tmp_path, spec_copy())
    assert code == 0, result
    assert result["data"]["presses_to_gameplay"] == 2
    assert result["data"]["path_to_gameplay"][-1] == "gameplay"


def test_example_file_passes_with_bom(tmp_path):
    path = tmp_path / "bom.json"
    path.write_text(json.dumps(EXAMPLE), encoding="utf-8-sig")
    assert run(path)[0] == 0


def test_unreachable_screen(tmp_path):
    spec = spec_copy()
    spec["screens"].append({"id": "secret", "kind": "other", "back": "main_menu"})
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "'secret' is not reachable" in problems_of(result)


def test_missing_back_target(tmp_path):
    spec = spec_copy()
    del screen(spec, "load")["back"]
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "'load' (load) has no back target" in problems_of(result)


def test_dead_end_and_trapped(tmp_path):
    spec = spec_copy()
    credits = screen(spec, "credits")
    del credits["back"]
    credits["kind"] = "other"
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'credits' is a dead end" in text
    assert "'credits' cannot lead back to the main menu" in text


def test_default_focus_missing_and_unknown(tmp_path):
    spec = spec_copy()
    del screen(spec, "pause")["default_focus"]
    screen(spec, "extras")["default_focus"] = "gallery"
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'pause' has items but no default_focus" in text
    assert "default_focus 'gallery' is not one of its items" in text


def test_an_item_shown_only_in_some_states_never_leaves_the_screen_without_focus(tmp_path):
    spec = spec_copy()
    menu = screen(spec, "main_menu")
    assert menu["items"][0]["when"] == {"save.exists": True}
    menu["default_focus"] = "continue"
    code, result = check(tmp_path, spec)
    assert code == 1 and 'with {"save.exists": false} no item' in problems_of(result)
    menu["items"][1]["when"] = {"save.exists": False}  # one or the other: always one is shown
    menu["default_focus"] = ["continue", "new_game"]
    assert check(tmp_path, spec)[0] == 0
    # A loading screen shows its button only when the load failed: no focus is owed before.
    screen(spec, "loading").update(default_focus="retry", items=[
        {"id": "retry", "label": "Try again", "to": "loading", "when": {"load.failed": True}}])
    assert check(tmp_path, spec)[0] == 0
    for wrong in ("a save", {}, {"save.exists": "yes"}, None):
        menu["items"][0]["when"] = wrong
        path = tmp_path / "bad.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        assert run(path)[0] == 2, wrong


def test_a_state_that_never_happens_owes_no_focus_and_shows_no_item(tmp_path):
    spec = spec_copy()
    menu = screen(spec, "main_menu")
    for item in menu["items"]:
        item["when"] = {"state.c": True}
    menu["items"][0]["when"] = {"state.a": True}
    menu["items"][1]["when"] = {"state.b": True}
    menu["default_focus"] = [i["id"] for i in menu["items"][:2]]
    code, result = check(tmp_path, spec)
    assert code == 1 and "no item of default_focus is shown" in problems_of(result)
    spec["never"] = [{"state.a": False, "state.b": False}]
    assert check(tmp_path, spec)[0] == 0
    menu["items"][1]["when"] = {"state.a": False, "state.b": False}
    code, result = check(tmp_path, spec)
    assert code == 1 and "is never shown" in problems_of(result)
    for wrong in ({"state.a": True}, [{}], [{"state.a": "yes"}], None):
        spec["never"] = wrong
        path = tmp_path / "bad.json"
        path.write_text(json.dumps(spec), encoding="utf-8")
        assert run(path)[0] == 2, wrong


def test_destructive_action_without_confirm(tmp_path):
    spec = spec_copy()
    screen(spec, "main_menu")["items"][-1].pop("to")
    screen(spec, "load")["items"][-1]["to"] = "load"
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "item 'quit' does 'quit' without a confirm screen" in text
    assert "item 'delete' does 'delete_save' without a confirm screen" in text


def test_confirm_focuses_destructive_item(tmp_path):
    spec = spec_copy()
    screen(spec, "overwrite_confirm")["default_focus"] = "overwrite"
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "focuses its destructive item 'overwrite'" in problems_of(result)


def test_too_many_presses_to_gameplay(tmp_path):
    code, result = check(tmp_path, spec_copy(), "--max-presses", "1")
    assert code == 1
    assert "gameplay takes 2 presses from boot (limit 1)" in problems_of(result)


def test_gameplay_unreachable(tmp_path):
    spec = spec_copy()
    screen(spec, "loading")["auto_next"] = "main_menu"
    for item in screen(spec, "game_over")["items"]:
        item["to"] = "main_menu"
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "gameplay 'gameplay' cannot be reached from boot" in problems_of(result)


def test_no_main_menu(tmp_path):
    spec = spec_copy()
    screen(spec, "main_menu")["kind"] = "other"
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "no main menu" in problems_of(result)


def test_unknown_target_and_missing_auto_next(tmp_path):
    spec = spec_copy()
    screen(spec, "extras")["items"][0]["to"] = "gallery"
    del screen(spec, "splash")["auto_next"]
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "points to unknown screen 'gallery'" in text
    assert "'splash' (splash) has no 'auto_next'" in text


def test_online_game_cannot_pause_world(tmp_path):
    spec = spec_copy()
    spec["online"] = True
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "pauses the world in an online game" in problems_of(result)
    screen(spec, "pause")["pauses_world"] = False
    assert check(tmp_path, spec)[0] == 0


def test_quit_on_ios_warns(tmp_path):
    spec = spec_copy()
    spec["platforms"] = ["ios"]
    code, result = check(tmp_path, spec)
    assert code == 0
    assert any("QA1561" in w for w in result["warnings"])


def test_missing_file(tmp_path):
    code, out = run(tmp_path / "missing.json", "--json")
    assert code == 2
    assert json.loads(out)["ok"] is False


def test_invalid_json(tmp_path):
    path = tmp_path / "broken.json"
    path.write_text("{\"screens\": [", encoding="utf-8")
    code, out = run(path)
    assert code == 2
    assert "Invalid JSON" in out


def test_bad_structure(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"screens": [{"id": "a"}, {"id": "a"}]}), encoding="utf-8")
    assert run(path)[0] == 2
    path.write_text(json.dumps([1, 2]), encoding="utf-8")
    assert run(path)[0] == 2


def test_duplicate_item_id(tmp_path):
    spec = spec_copy()
    screen(spec, "pause")["items"][1]["id"] = "resume"
    code, result = check(tmp_path, spec)
    assert code == 1
    assert "item id 'resume' is used twice" in problems_of(result)


def test_previous_is_a_reserved_id(tmp_path):
    spec = spec_copy()
    spec["screens"].append({"id": "previous", "kind": "other", "back": "main_menu"})
    path = tmp_path / "menu-flow.json"
    path.write_text(json.dumps(spec), encoding="utf-8")
    code, out = run(path, "--json")
    assert code == 2
    assert "reserved" in json.loads(out)["summary"]


def test_trap_found_in_a_loop(tmp_path):
    spec = spec_copy()
    spec["screens"] += [
        {"id": "loop_a", "kind": "other", "back": "loop_b", "default_focus": "next",
         "items": [{"id": "next", "to": "loop_b"}]},
        {"id": "loop_b", "kind": "other", "back": "loop_a", "default_focus": "next",
         "items": [{"id": "next", "to": "loop_a"}]},
    ]
    screen(spec, "extras")["items"].append({"id": "loop", "label": "Loop", "to": "loop_a"})
    code, result = check(tmp_path, spec)
    text = problems_of(result)
    assert code == 1
    assert "'loop_a' cannot lead back to the main menu" in text
    assert "'loop_b' cannot lead back to the main menu" in text
    assert "'extras' cannot lead back" not in text
