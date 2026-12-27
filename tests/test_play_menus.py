"""forjia play cases and forjia play screens: menu routes worked out from the design files."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from forjia.assets.png import read_header
from forjia.env.tools import locate
from forjia.envelope import BadInput
from forjia.play import menu_design, menus
from forjia.play import run as playing
from test_play import _global_playwright

FIXTURES = Path(__file__).parent / "fixtures"
QA_CASES = Path(__file__).parents[1] / "skills" / "feature-qa" / "scripts" / "qa_cases.py"
PLATFORM_CHECK = (Path(__file__).parents[1] / "skills" / "platform-profile" / "scripts"
                  / "check_platform.py")
needs_browser = pytest.mark.skipif(_global_playwright() is None,
                                   reason="node and Playwright not installed")
needs_godot = pytest.mark.skipif(locate("godot") is None,
                                 reason="Godot not found (set FORJIA_GODOT)")


def _script(path: Path, *args) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(path), *map(str, args)], capture_output=True,
                          text=True, encoding="utf-8", check=False)


def _project(tmp_path: Path, monkeypatch, fixture: str) -> Path:
    """The fixture game with its design files where a real project keeps them, and its plan."""
    root, source = tmp_path / "game", FIXTURES / fixture
    (root / "docs" / "qa").mkdir(parents=True)
    for name in ("menu-flow.json", "platform.json"):
        shutil.copy(source / name, root / "docs" / name)
    shutil.copy(source / "menu-input.json", root / "docs" / "qa" / "menu-input.json")
    monkeypatch.chdir(root)
    made = _script(QA_CASES, "plan", "--menus", "docs/menu-flow.json",
                   "--out", "docs/qa/test-plan.json")
    assert made.returncode == 0, made.stdout + made.stderr
    return root


@pytest.fixture
def web(tmp_path, monkeypatch) -> Path:
    root = _project(tmp_path, monkeypatch, "web_menus")
    (root / "dist").mkdir()
    shutil.copy(FIXTURES / "web_menus" / "index.html", root / "dist" / "index.html")
    if _global_playwright():
        (root / "node_modules").mkdir()
        (root / "node_modules" / "playwright").symlink_to(_global_playwright())
    return root


def _edit(path: str, change) -> None:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    change(data)
    Path(path).write_text(json.dumps(data), encoding="utf-8")


def _cases() -> list[Path]:
    return sorted(Path("docs/qa/cases").glob("*.json"))


@pytest.mark.parametrize("device", ["pc", "mobile"])
def test_the_menu_cases_get_a_valid_route_each(web, forjia, device):
    code, envelope = forjia("play", "cases", "--profile", device)
    assert code == 0, envelope
    planned = {c["id"]: c["kind"] for c in
               json.loads(Path("docs/qa/test-plan.json").read_text(encoding="utf-8"))["cases"]}
    menu_cases = {i for i, kind in planned.items() if kind in ("screen", "item", "undo")}
    assert set(envelope["data"]["written"]) == menu_cases == {p.stem for p in _cases()}
    assert {b["case"] for b in envelope["data"]["by_hand"]} == set(planned) - menu_cases
    assert forjia("play", "validate", *_cases())[0] == 0


def test_the_routes_prove_something_by_the_rules_of_the_qa_check(web, forjia):
    assert forjia("play", "cases")[0] == 0
    checked = _script(QA_CASES, "check", "docs/qa/test-plan.json", "--routes-only", "--json")
    missing = json.loads(checked.stdout)["data"]["problems"]
    # The flow cases stay by hand, so only they may be missing.
    assert missing and all(p.startswith("flow.") for p in missing), missing


def test_a_route_somebody_edited_is_never_written_again(web, forjia):
    assert forjia("play", "cases")[0] == 0
    mine, other = _cases()[:2]
    _edit(str(mine), lambda r: r.update(timeout_s=99))
    _edit("docs/qa/menu-input.json", lambda s: s["controls"]["pc"].update(accept="Space"))
    code, envelope = forjia("play", "cases")
    assert code == 0 and envelope["data"]["kept"] == [mine.stem]
    assert json.loads(mine.read_text(encoding="utf-8"))["timeout_s"] == 99
    assert other.stem in envelope["data"]["written"] + envelope["data"]["unchanged"]
    assert "Space" in "".join(p.read_text(encoding="utf-8") for p in _cases())
    assert not forjia("play", "cases")[1]["data"]["written"]


def test_dry_run_writes_no_route_and_no_capture(web, forjia):
    code, envelope = forjia("play", "cases", "--dry-run")
    assert code == 0 and envelope["data"]["written"] and not Path("docs/qa/cases").exists()
    code, envelope = forjia("play", "screens", "--engine", "web", "--project", web, "--dry-run")
    assert code == 0 and len(envelope["data"]["captures"]) == 20
    assert not Path(".forjia").exists()


def test_a_case_that_lacks_information_says_what_to_add(web, forjia):
    _edit("docs/qa/menu-input.json", lambda s: (s.pop("events"), s.pop("items")))
    code, envelope = forjia("play", "cases")
    why = {b["case"]: b["why"] for b in envelope["data"]["by_hand"]}
    assert code == 0
    assert "gameplay.pause" in why["screen.pause"] and "'events'" in why["screen.pause"]
    assert "'items'" in why["item.settings.volume"]


@pytest.mark.parametrize(("change", "says"), [
    (lambda s: s.pop("start"), "start is required"),
    (lambda s: s["controls"]["pc"].pop("back"), "back missing"),
    (lambda s: s.update(extra=1), "unknown key 'extra'"),
    (lambda s: s["events"].update({"title.nothing": {}}), "not an item of the menu flow"),
    (lambda s: s.update(states=[{"steps": []}]), "states must be a list"),
])
def test_a_wrong_menu_input_is_refused(web, forjia, change, says):
    _edit("docs/qa/menu-input.json", change)
    code, envelope = forjia("play", "cases")
    assert code == 2 and says in envelope["summary"]


def test_an_entry_with_its_own_start_waits_before_it_presses(web):
    flow, spec = menu_design.load()
    maker = menus.Routes(flow, spec)
    with pytest.raises(BadInput, match="must begin with a 'wait'"):
        maker.steps_of({"start": "index.html?lose", "steps": [{"press": "Enter"}]}, "it")


def test_a_path_never_goes_through_a_button_that_undoes_something(web):
    flow, spec = menu_design.load()
    spec["events"] = {}
    flow.screens["title"]["items"] = [{"id": "wipe", "to": "settings", "action": "delete_save"}]
    flow.screens["title"]["default_focus"] = "wipe"
    with pytest.raises(menu_design.ByHand):
        menus.Routes(flow, spec).reach("settings")


@needs_browser
@pytest.mark.parametrize("device", ["pc", "mobile"])
def test_the_written_routes_win_in_a_browser_game(web, forjia, device):
    assert forjia("play", "cases", "--profile", device)[0] == 0
    for path in _cases():
        _edit(str(path), lambda r: r.update(profile=device))
    code, envelope = forjia("play", "run", *_cases(), "--engine", "web", "--project", web,
                            "--out", web / "runs")
    assert code == 0, envelope


@needs_browser
def test_a_button_that_does_nothing_fails_its_case(web, forjia):
    _edit("docs/qa/menu-input.json", lambda s: s.update(start="index.html?broken=settings"))
    assert forjia("play", "cases")[0] == 0
    code, envelope = forjia("play", "run", "docs/qa/cases/item.title.settings.json",
                            "docs/qa/cases/item.title.play.json", "--engine", "web",
                            "--project", web, "--out", web / "runs")
    assert code == 1
    assert "item.title.settings" in json.dumps(envelope["data"]["problems"])
    assert "item.title.play" not in json.dumps(envelope["data"]["problems"])


@needs_browser
def test_every_screen_is_captured_at_every_resolution(web, forjia):
    code, envelope = forjia("play", "screens", "--engine", "web", "--project", web)
    assert code == 0, envelope
    assert len(envelope["data"]["captures"]) == 20
    phone = read_header(Path(".forjia/platform/captures/mobile-390x844-pause.png"))
    assert (phone["width"], phone["height"]) == (390, 844)
    checked = _script(PLATFORM_CHECK, "captures", ".forjia/platform/captures",
                      "--plan", "docs/platform.json")
    assert checked.returncode == 0, checked.stdout


@needs_browser
def test_a_screen_that_does_not_open_leaves_no_old_picture(web, forjia, monkeypatch):
    monkeypatch.setattr("forjia.play.screens.time.strftime", lambda form: "one-second-")
    old = Path(".forjia/platform/captures/pc-1280x720-settings.png")
    ask = ("play", "screens", "--engine", "web", "--project", web, "--profile", "pc",
           "--screens", "settings")
    assert forjia(*ask)[0] == 0 and old.is_file()
    _edit("docs/qa/menu-input.json", lambda s: s.update(start="index.html?broken=settings"))
    code, envelope = forjia(*ask)
    assert code == 1 and envelope["data"]["problems"] and not old.exists()


def test_a_screen_nobody_can_reach_is_a_problem(web, forjia):
    _edit("docs/platform.json", lambda p: p["screens"].append("credits"))
    code, envelope = forjia("play", "screens", "--engine", "web", "--project", web, "--dry-run")
    assert code == 0 and "'captures'" in envelope["data"]["missing"]["pc credits"]
    code, envelope = forjia("play", "screens", "--engine", "web", "--project", web,
                            "--screens", "nothing")
    assert code == 2 and "not in platform.json" in envelope["summary"]


def test_a_phone_without_menu_controls_needs_a_browser(web, forjia):
    code, envelope = forjia("play", "screens", "--engine", "godot", "--project", web, "--dry-run")
    assert code == 2 and "no finger in godot" in envelope["summary"]


@pytest.mark.parametrize(("command", "flags"), [
    (playing.unity_command, ["-screen-width", "1080", "-screen-height", "2400"]),
    (playing.unreal_command, ["-ResX=1080", "-ResY=2400", "-windowed"]),
])
def test_other_engines_open_a_window_of_the_asked_size(tmp_path, command, flags):
    build = tmp_path / "Game"
    build.touch()
    route = {"start": "Main", "fps": 60, "resolution": "1080x2400"}
    args = command(tmp_path, route, "127.0.0.1:1", True, None, str(build))
    assert [a for a in args if a in flags] == flags


@needs_godot
def test_godot_menus_are_played_and_captured(tmp_path, monkeypatch, forjia):
    root = _project(tmp_path, monkeypatch, "godot_menus")
    for name in ("project.godot", "main.tscn", "main.gd"):
        shutil.copy(FIXTURES / "godot_menus" / name, root / name)
    assert forjia("play", "cases")[0] == 0
    code, envelope = forjia("play", "run", *_cases(), "--engine", "godot", "--project", root,
                            "--out", tmp_path / "runs")
    assert code == 0, envelope
    code, envelope = forjia("play", "screens", "--engine", "godot", "--project", root,
                            "--screens", "title,settings,pause")
    assert code == 0, envelope
    assert len(envelope["data"]["captures"]) == 9
