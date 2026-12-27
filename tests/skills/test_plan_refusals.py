"""Briefs and tasks that orchestrate.py refuses, and what it says is wrong with them."""

import copy
import json

import pytest
from plan_runs import brief_of, init, load, run


@pytest.mark.parametrize("change, expected", [
    ({"scope": "huge"}, "'scope'"),
    ({"effort": "max"}, "'effort'"),
    ({"acceptance": []}, "'acceptance'"),
    ({"acceptance": [{"id": "A1", "criterion": "x"}]}, "'check'"),
    ({"game": "Bad Name"}, "'game'"),
    ({"date": "17/12/2026"}, "'date'"),
    ({"content": {"levels": 0}}, "content.levels"),
    ({"allowed": {"install_tools": "yes"}}, "'allowed'"),
])
def test_brief_problems_are_reported(tmp_path, change, expected):
    brief = copy.deepcopy(brief_of())
    brief.update(change)
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1
    assert expected in "\n".join(out["data"]["problems"])


def test_owned_paths_are_normalised_and_checked(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-2d-web"))
    base = {"phase": "production", "role": "designer", "title": "t", "depends": ["fun-gate"],
            "accept": ["x"]}
    for index, bad in enumerate([".", "", "C:/game", "../out", "/etc", "a/../../b"]):
        task = dict(base, id=f"bad-{index}", owns=[bad])
        assert run("add", plan, "--task", json.dumps(task))[0] == 2, bad
    data = load(plan)
    for task in data["tasks"]:
        if task["phase"] in ("setup", "design", "prototype", "fun-gate", "production"):
            task["status"] = "done"
    data["tasks"] += [dict(base, id="a", owns=["Levels\\Boss"], skills=[], human=False,
                           status="todo", attempts=0, notes=[]),
                      dict(base, id="b", owns=["./levels/boss/room/"], skills=[], human=False,
                           status="todo", attempts=0, notes=[])]
    plan.write_text(json.dumps(data), encoding="utf-8")
    ids = [t["id"] for t in run("next", plan, "--max", "8")[1]["data"]["batch"]]
    assert not ({"a", "b"} <= set(ids))


@pytest.mark.parametrize("change, expected", [
    ({"soul": None}, "'soul'"),
    ({"soul": {"seed": "A real kitchen.", "core_emotion": "Care."}}, "soul.odd_rule"),
    ({"soul": {"seed": " ", "core_emotion": "Care.", "odd_rule": "x"}}, "soul.seed"),
    ({"soul": {"seed": "s", "core_emotion": "c", "odd_rule": "r", "banned": "elves"}},
     "soul.banned"),
    ({"soul": {"seed": "s", "core_emotion": "c", "odd_rule": "", "seed_source": "agent"}},
     "soul.odd_rule"),
    ({"soul": {"seed": "s", "core_emotion": "c", "odd_rule": "r", "seed_source": "model"}},
     "soul.seed_source"),
])
def test_brief_without_a_soul_is_refused(tmp_path, change, expected):
    brief = copy.deepcopy(brief_of())
    brief.update(change)
    if brief["soul"] is None:
        del brief["soul"]
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1
    assert expected in "\n".join(out["data"]["problems"])


PC_1080 = {"profiles": [{"device": "pc", "orientation": "landscape",
                         "resolutions": ["1920x1080"]}]}


@pytest.mark.parametrize("change, expected", [
    ({"platform": None}, "'platform.profiles'"),
    ({"platform": {"profiles": []}}, "'platform.profiles'"),
    ({"targets": ["windows", "android"], "platform": PC_1080}, "no mobile profile"),
    ({"platform": {"profiles": [{"device": "mobile", "orientation": "portrait",
                                 "resolutions": ["1080x2400"]}]}}, "android, ios or web"),
    ({"platform": {"profiles": [{"device": "pc", "resolutions": ["1080p"]}]}}, "WIDTHxHEIGHT"),
    ({"platform": {"profiles": [{"device": "console", "resolutions": ["1920x1080"]}]}},
     "pc or mobile"),
])
def test_brief_without_a_device_design_is_refused(tmp_path, change, expected):
    brief = copy.deepcopy(brief_of())
    brief.update(change)
    if brief["platform"] is None:
        del brief["platform"]
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1
    assert expected in "\n".join(out["data"]["problems"])


@pytest.mark.parametrize("change, expected", [
    ({"mode": "guided"}, "'mode' must be one of oneshot, phased"),
    ({"reach": "demo"}, "'reach' must be one of full, one-level, few-levels"),
    ({"reach": "few-levels", "content": {"levels": 3}}, "use reach full"),
])
def test_mode_and_reach_are_checked(tmp_path, change, expected):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(dict(brief_of("jam-2d-web"), **change)), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and any(expected in p for p in out["data"]["problems"])


@pytest.mark.parametrize("change, expected", [
    ({"style_family": None}, "'style_family' must be one of"),
    ({"style_family": "anime"}, "'style_family' must be one of"),
    ({"style_family": "voxel", "dims": "2d"}, "suits 3d, not 2d"),
])
def test_brief_without_a_fitting_style_family_is_refused(tmp_path, change, expected):
    brief = copy.deepcopy(brief_of())
    brief.update(change)
    if brief["style_family"] is None:
        del brief["style_family"]
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1
    assert expected in "\n".join(out["data"]["problems"])


def test_brief_without_budget_runs_balanced_and_a_bad_budget_is_refused(tmp_path):
    _, plan = init(tmp_path / "default", brief_of())
    assert load(plan)["budget"] == "balanced"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(dict(brief_of(), budget="cheap")), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and "'budget' must be one of" in "\n".join(out["data"]["problems"])


@pytest.mark.parametrize("change, expected", [
    ({"visual_target": "photoreal"}, "'visual_target' must be one of aaa"),
    ({"visual_target": "aaa", "style_family": "low-poly"}, "needs dims 3d and style_family "
                                                           "realistic"),
])
def test_a_bad_visual_target_is_refused(tmp_path, change, expected):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(dict(brief_of("aaa-3d-unreal"), **change)), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and expected in "\n".join(out["data"]["problems"])


@pytest.mark.parametrize(("change", "expected"), [
    ({"deliverable": None}, "'deliverable' must say"),
    ({"deliverable": "teaser"}, "'deliverable' must say"),
    ({"deliverable": "demo"}, "'deliverable_asked' must quote"),
    ({"deliverable": "tech-demo", "deliverable_asked": "a tech demo", "reach": "one-level"},
     "uses full")])
def test_the_brief_says_what_was_asked_for(tmp_path, change, expected):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps({**brief_of(), **change}), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and any(expected in p for p in out["data"]["problems"]), out
