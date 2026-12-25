"""Tests for skills/feature-qa/scripts/qa_cases.py: the plan covers every mechanic, screen,
item and flow, a vacuous route is refused, and only a winning run of the current route counts."""

import json
import subprocess
import sys
from pathlib import Path

DESIGN = Path(__file__).resolve().parents[1] / "fixtures/design"
ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/feature-qa/scripts/qa_cases.py"
MECHANICS = DESIGN / "mechanics-sheet.json"
MENUS = DESIGN / "menu-flow.json"
EXAMPLE = json.loads((ROOT / "skills/feature-qa/assets/case-route.json").read_text("utf-8"))


def run(cwd, *args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"], cwd=cwd,
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout)


def make_plan(tmp_path, menus=MENUS, mechanics=MECHANICS):
    code, out = run(tmp_path, "plan", "--mechanics", mechanics, "--menus", menus)
    assert code == 0, out
    return json.loads((tmp_path / "docs/qa/test-plan.json").read_text("utf-8"))


def write_route(tmp_path, case_id, route):
    path = tmp_path / "docs/qa/cases" / f"{case_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(route), encoding="utf-8")


def write_run(tmp_path, name, route, **result):
    folder = tmp_path / ".forjia/bot-runs/feature-qa" / name
    folder.mkdir(parents=True)
    (folder / "route.json").write_text(json.dumps(route), encoding="utf-8")
    base = {"level": route["level"], "outcome": "win", "passed": True, "cheats": False,
            "log_errors": [], "policy": "scripted"}
    (folder / "result.json").write_text(json.dumps({**base, **result}), encoding="utf-8")


def single_case_plan(tmp_path, case):
    plan = {"sources": {}, "cases": [{**case, "route": f"docs/qa/cases/{case['id']}.json"}]}
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), encoding="utf-8")
    return path


SETTINGS_CASE = {"id": "item.main_menu.settings", "kind": "item", "screen": "main_menu",
                 "opens": ["settings"], "check": "Settings opens settings."}


def test_plan_has_a_case_for_every_mechanic_screen_item_and_flow(tmp_path):
    plan = make_plan(tmp_path)
    ids = {c["id"] for c in plan["cases"]}
    sheet = json.loads(MECHANICS.read_text("utf-8"))
    flow = json.loads(MENUS.read_text("utf-8"))
    for mech in sheet["mechanics"]:
        assert f"mech.{mech['id']}" in ids
        assert (f"limit.{mech['id']}" in ids) == bool(mech.get("core"))
    for screen in flow["screens"]:
        if screen["kind"] != "gameplay" and screen["id"] != "main_menu":  # two focuses, two cases
            assert f"screen.{screen['id']}" in ids
        for item in screen.get("items", []):
            assert f"item.{screen['id']}.{item['id']}" in ids
    assert {"undo.main_menu.quit", "flow.pause", "flow.game-over-retry",
            "flow.settings-persist", "flow.save-continue", "flow.rapid-input"} <= ids
    retry = next(c for c in plan["cases"] if c["id"] == "item.game_over.retry")
    assert retry["opens"] == ["loading", "gameplay"], "a loading screen may pass within a tick"


def test_regenerating_keeps_routes_and_extras_and_check_finds_a_stale_plan(tmp_path):
    plan = make_plan(tmp_path)
    plan["cases"][0]["notes"] = "slow on purpose"
    plan["cases"].append({"id": "bug.double-jump", "kind": "extra", "check": "No triple jump."})
    (tmp_path / "docs/qa/test-plan.json").write_text(json.dumps(plan), encoding="utf-8")
    flow = json.loads(MENUS.read_text("utf-8"))
    flow["screens"][4]["items"].append({"id": "gallery", "label": "Gallery", "to": "extras"})
    menus = tmp_path / "menu-flow.json"
    menus.write_text(json.dumps(flow), encoding="utf-8")
    code, out = run(tmp_path, "plan", "--mechanics", MECHANICS, "--menus", menus, "--check")
    assert code == 1 and "case to add: item.main_menu.gallery" in out["data"]["problems"]
    again = make_plan(tmp_path, menus=menus)
    assert again["cases"][0]["notes"] == "slow on purpose"
    assert any(c["id"] == "bug.double-jump" for c in again["cases"])
    code, out = run(tmp_path, "plan", "--mechanics", MECHANICS, "--menus", menus, "--check")
    assert code == 0, out


def test_a_route_that_proves_nothing_is_refused(tmp_path):
    plan = single_case_plan(tmp_path, SETTINGS_CASE)
    route = {**EXAMPLE, "level": "qa.item.main_menu.settings"}
    write_route(tmp_path, SETTINGS_CASE["id"], route)
    assert run(tmp_path, "check", plan, "--routes-only")[0] == 0
    broken = {
        "before the first input": {**route, "steps": route["steps"][2:]},
        "after the last input": {**route, "steps": route["steps"][:7]},
        "goal_at": {k: v for k, v in route.items() if k != "goal_at"},
        "level must be": {**route, "level": "qa.other"},
        "tests nothing": {**route, "steps": [{"expect": {"ui.screen": "main_menu"}}]},
        "becomes settings": {**route, "steps": [
            {"expect": {"ui.focus": "continue"}}, {"press": "ui_down"},
            {"expect": {"ui.focus": "new_game"}}]},
        "does not prove the input": {**route, "goal": {"ui.screen": "main_menu"}, "steps": [
            {"expect": {"ui.screen": "main_menu"}}, {"press": "ui_accept"},
            {"expect": {"ui.screen": "main_menu"}}]},
    }
    for expected, bad in broken.items():
        write_route(tmp_path, SETTINGS_CASE["id"], bad)
        code, out = run(tmp_path, "check", plan, "--routes-only")
        assert code == 1, expected
        assert expected in out["data"]["problems"][0], (expected, out["data"]["problems"])


def test_a_mechanic_case_must_check_game_state(tmp_path):
    case = {"id": "mech.flare", "kind": "mechanic", "check": "A flare lights 8 s."}
    plan = single_case_plan(tmp_path, case)
    route = {"level": "qa.mech.flare", "start": "res://t.tscn", "goal_at": "end",
             "controls": {"fire": "throw"}, "goal": {"ui.screen": "gameplay"},
             "steps": [{"expect": {"ui.focus": ""}}, {"press": "throw"},
                       {"expect": {"ui.focus": "x"}}]}
    write_route(tmp_path, case["id"], route)
    code, out = run(tmp_path, "check", plan, "--routes-only")
    assert code == 1 and "checks only ui.*" in out["data"]["problems"][0]


def test_a_steady_case_may_first_play_until_its_state_exists(tmp_path):
    case = {"id": "undo.pause.quit", "kind": "undo", "screen": "pause", "steady": True,
            "opens": [], "check": "Cancel and Back leave everything as it was."}
    plan = single_case_plan(tmp_path, case)
    route = {**EXAMPLE, "level": "qa.undo.pause.quit", "goal": {"level.time": 4}, "steps": [
        {"wait": {"ui.screen": "main_menu"}}, {"press": "ui_accept"},
        {"wait": {"ui.screen": "pause", "level.time": 4}}, {"press": "ui_accept"},
        {"press": "ui_cancel"}, {"wait": {"ui.screen": "pause", "level.time": 4}}]}
    write_route(tmp_path, case["id"], route)
    code, out = run(tmp_path, "check", plan, "--routes-only")
    assert code == 0, out
    route["steps"][-1] = {"wait": {"ui.screen": "title", "level.time": 5}}
    route["goal"] = {"level.time": 5}
    write_route(tmp_path, case["id"], route)
    code, out = run(tmp_path, "check", plan, "--routes-only")
    assert code == 1 and "steady" in json.dumps(out)


def test_only_a_winning_run_of_the_current_route_counts(tmp_path):
    plan = single_case_plan(tmp_path, SETTINGS_CASE)
    route = {**EXAMPLE, "level": "qa.item.main_menu.settings"}
    write_route(tmp_path, SETTINGS_CASE["id"], route)
    code, out = run(tmp_path, "check", plan, "--runs", ".")
    assert code == 1 and "never run" in out["data"]["problems"][0]
    write_run(tmp_path, "a", route, outcome="stuck", passed=False, reason="expected settings",
              failed_step={"index": 8, "op": "wait", "arg": {"ui.screen": "settings"}})
    code, out = run(tmp_path, "check", plan, "--runs", ".forjia/bot-runs")
    assert code == 1 and "stuck at step 8" in out["data"]["problems"][0]
    older = {**route, "steps": route["steps"][:-1]}
    write_run(tmp_path, "b", older)
    code, out = run(tmp_path, "check", plan, "--runs", ".forjia/bot-runs")
    assert code == 1 and "older version" in out["data"]["problems"][0]
    write_run(tmp_path, "c", route, log_errors=["1x SCRIPT ERROR"])
    code, out = run(tmp_path, "check", plan, "--runs", ".forjia/bot-runs")
    assert code == 1 and "engine errors" in out["data"]["problems"][0]
    write_run(tmp_path, "d", route)
    code, out = run(tmp_path, "check", plan, "--runs", ".forjia/bot-runs",
                    "--report", "docs/qa/coverage.md")
    assert code == 0, out
    assert "| item.main_menu.settings | item | pass |" in \
        (tmp_path / "docs/qa/coverage.md").read_text("utf-8")


def test_only_flow_cases_may_be_not_applicable(tmp_path):
    plan = single_case_plan(tmp_path, {**SETTINGS_CASE, "not_applicable": "no settings"})
    code, out = run(tmp_path, "check", plan, "--routes-only")
    assert code == 1 and "only a flow case" in out["data"]["problems"][0]
    plan = single_case_plan(tmp_path, {"id": "flow.save-continue", "kind": "flow",
                                       "check": "x", "not_applicable": "no save: arcade game"})
    code, out = run(tmp_path, "check", plan, "--routes-only")
    assert code == 0 and out["warnings"]


def test_bad_input_is_exit_2(tmp_path):
    assert run(tmp_path, "plan")[0] == 2
    assert run(tmp_path, "check", tmp_path / "missing.json")[0] == 2
    plan = single_case_plan(tmp_path, SETTINGS_CASE)
    assert run(tmp_path, "check", plan, "--only", "buttons")[0] == 2


def test_the_example_case_is_a_valid_bot_route():
    from forjia.play import route as routes

    assert routes.problems(EXAMPLE) == []


def test_a_playable_delivery_leaves_only_the_finer_cases_for_later(tmp_path):
    make_plan(tmp_path)
    (tmp_path / ".forjia/bot-runs").mkdir(parents=True)
    code, out = run(tmp_path, "check", "docs/qa/test-plan.json", "--delivery", "playable",
                    "--report", "docs/qa/coverage.md")
    assert code == 1
    later = set(out["data"]["later"])
    plan = json.loads((tmp_path / "docs/qa/test-plan.json").read_text("utf-8"))
    finer = {c["id"] for c in plan["cases"] if c["kind"] in ("limit", "interaction")}
    assert finer and later == finer | {"flow.rapid-input"}
    # every mechanic, screen, button, cancel and other flow still fails while it is not proven
    assert len(out["data"]["problems"]) == len(plan["cases"]) - len(later)
    assert "| later |" in (tmp_path / "docs/qa/coverage.md").read_text("utf-8")
    code, out = run(tmp_path, "check", "docs/qa/test-plan.json")
    assert code == 1 and out["data"]["later"] == []
    assert len(out["data"]["problems"]) == len(plan["cases"])


def test_items_shown_in_some_states_get_their_case_in_that_state(tmp_path):
    flow = json.loads(MENUS.read_text("utf-8"))
    loading = next(s for s in flow["screens"] if s["id"] == "loading")
    loading.update(default_focus="retry", items=[
        {"id": "retry", "label": "Try again", "to": "loading", "when": {"load.failed": True}}])
    menus = tmp_path / "menu-flow.json"
    menus.write_text(json.dumps(flow), encoding="utf-8")
    cases = {c["id"]: c for c in make_plan(tmp_path, menus=menus)["cases"]}
    menu = next(s for s in flow["screens"] if s["id"] == "main_menu")
    menu["items"][3]["when"] = {"save.exists": True}
    menus.write_text(json.dumps(flow), encoding="utf-8")
    code, out = run(tmp_path, "plan", "--mechanics", MECHANICS, "--menus", menus, "--check")
    assert code == 1 and out["data"]["changed"] == ["item.main_menu.settings"]
    saved, failed = {"save.exists": True}, {"load.failed": True}
    assert "screen.main_menu" not in cases
    for cid, state, focus in (
            ("screen.main_menu.continue", saved, "continue"),
            ("screen.main_menu.new_game", {"save.exists": False}, "new_game"),
            ("item.main_menu.continue", saved, None), ("item.main_menu.settings", None, None),
            ("screen.loading.retry", failed, "retry"), ("item.loading.retry", failed, None)):
        assert (cases[cid].get("state"), cases[cid].get("focus")) == (state, focus), cid
    assert "by itself" in cases["screen.loading"]["check"]
    assert cases["item.main_menu.continue"]["check"].startswith("With save.exists true: ")

    case = cases["screen.main_menu.continue"]
    plan = single_case_plan(tmp_path, case)
    steps = [{"expect": {"ui.screen": "gameplay"}}, {"press": "back"},
             {"wait": {"ui.screen": "main_menu", "ui.focus": "continue"}}]
    route = {"level": "qa." + case["id"], "start": "main", "goal_at": "end",
             "goal": {"ui.screen": "main_menu"}, "steps": steps}
    write_route(tmp_path, case["id"], route)
    code, out = run(tmp_path, "check", plan, "--routes-only")
    assert code == 1 and '"save.exists": true' in out["data"]["problems"][0]
    steps[2]["wait"]["save.exists"] = True
    write_route(tmp_path, case["id"], route)
    assert run(tmp_path, "check", plan, "--routes-only")[0] == 0


def test_the_flow_cases_name_nothing_a_game_may_not_have(tmp_path):
    told = " ".join(c["check"].split("At its limits")[-1] for c in make_plan(tmp_path)["cases"]
                    if c["kind"] in ("flow", "limit")).lower()
    for word in ("death", "dead", "enem", "health", "level", "inventory", "quest", "score",
                 "dialogue", "pickup"):
        assert word not in told, word


FOCUS_CASE = {"id": "screen.options", "kind": "screen", "screen": "options", "focus": "volume",
              "check": "The options open."}
TOUCHED = {"level": "qa.screen.options", "start": "index.html", "goal_at": "end",
           "goal": {"ui.screen": "title"},
           "controls": {"open": "touch:options", "back": "phone:back"},
           "steps": [{"expect": {"ui.screen": "title"}}, {"press": "touch:options"},
                     {"wait": {"ui.screen": "options"}}, {"press": "phone:back"},
                     {"wait": {"ui.screen": "title", "options.seen": True}}]}
TOUCHED["steps"][0]["expect"]["options.seen"] = False


def test_a_screen_owes_its_focus_where_there_is_one_and_never_on_a_phone(tmp_path):
    plan = single_case_plan(tmp_path, FOCUS_CASE)

    def focus_owed(change, platform=None):
        file = tmp_path / "docs/platform.json"
        file.unlink(missing_ok=True)
        if platform:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(json.dumps({"profiles": [{"device": d} for d in platform]}),
                            encoding="utf-8")
        write_route(tmp_path, FOCUS_CASE["id"], {**TOUCHED, **change})
        code, out = run(tmp_path, "check", plan, "--routes-only")
        problems = " ".join(out["data"]["problems"])
        assert (code == 1) == bool(problems) and "ui.focus" in problems + "ui.focus" * (not code)
        return bool(code)

    keys = {"controls": {"open": "Enter", "back": "Escape", "tap": "touch:options",
                         "phone": "phone:back"}}
    assert not focus_owed({"profile": "mobile"}, ["pc", "mobile"])
    assert not focus_owed({}, ["mobile"])  # the game's first profile, as the bot plays it
    assert not focus_owed({})  # nothing says which device: only touches means a phone
    assert focus_owed(keys)
    assert focus_owed({}, ["pc", "mobile"])
    assert focus_owed({"profile": "pc"}, ["mobile"])


def test_a_case_about_a_failure_passes_with_its_own_error_and_says_so(tmp_path):
    plan = single_case_plan(tmp_path, SETTINGS_CASE)
    route = {**EXAMPLE, "level": "qa.item.main_menu.settings"}
    write_route(tmp_path, SETTINGS_CASE["id"], route)
    write_run(tmp_path, "a", route)
    assert run(tmp_path, "check", plan)[0] == 0
    named = {**route, "expected_errors": ["levels/missing.json"]}
    write_route(tmp_path, SETTINGS_CASE["id"], named)
    code, out = run(tmp_path, "check", plan)  # the run before it proves nothing of the new route
    assert code == 1 and "older version" in out["data"]["problems"][0]
    write_run(tmp_path, "b", named)
    code, out = run(tmp_path, "check", plan)
    assert code == 0 and "levels/missing.json" in out["warnings"][0]


def test_no_case_asks_for_a_state_that_never_happens(tmp_path):
    flow = {"screens": [{"id": "menu", "kind": "main_menu", "default_focus": ["one", "two"],
                         "items": [{"id": "one", "when": {"state.a": True}},
                                   {"id": "two", "when": {"state.b": True}}]}]}
    menus = tmp_path / "menu-flow.json"

    def plan():
        menus.write_text(json.dumps(flow), encoding="utf-8")
        return run(tmp_path, "plan", "--menus", menus)

    def states():
        assert plan()[0] == 0
        cases = json.loads((tmp_path / "docs/qa/test-plan.json").read_text("utf-8"))["cases"]
        return [c["state"] for c in cases if c["kind"] == "screen"]

    neither = {"state.a": False, "state.b": False}
    assert neither in states()
    flow["never"] = [neither]
    assert states() == [{"state.a": True}, {"state.a": False, "state.b": True}]
    flow["never"] = [{"state.b": True}]
    code, out = plan()
    assert code == 2 and "item two is never shown" in out["summary"]
    flow["never"] = [{}]
    assert plan()[0] == 2
