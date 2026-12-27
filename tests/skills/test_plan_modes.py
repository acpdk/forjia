"""One-shot, phased and trial plans of orchestrate.py, and the rounds after a delivery."""

import json

import pytest
from plan_runs import brief_of, drive, finish, init, load, run


def test_one_shot_plans_have_no_phase_stops(tmp_path):
    _, plan = init(tmp_path, brief_of("indie-2d-godot"))
    assert not [t for t in load(plan)["tasks"] if t["role"] == "orchestrator"]


def test_phased_run_stops_after_key_phases_and_waits_for_the_answers(tmp_path):
    brief = dict(brief_of("indie-2d-godot"), mode="phased", polish="now")
    _, plan = init(tmp_path, brief)
    data = load(plan)
    tasks = {t["id"]: t for t in data["tasks"]}
    stops = [t for t in data["tasks"] if t["role"] == "orchestrator"]
    assert [t["id"] for t in stops] == ["ask-design", "ask-fun-gate", "ask-production",
                                        "ask-polish"]
    assert all(t["ask"] and not t["owns"] and len(t["ask"]) <= 3 for t in stops)
    # every task of a later phase waits for the answers
    assert "ask-design" in tasks["core-loop"]["depends"]
    assert "ask-fun-gate" in tasks["level-progression"]["depends"]
    assert "ask-production" in tasks["polish-01"]["depends"]
    assert "ask-polish" in tasks["release-build"]["depends"]
    assert "ask-design" not in tasks["playtest-harness"]["depends"]
    # a stop runs alone: nothing else builds while the person answers
    started, stop_seen = [], False
    for _ in range(500):
        out = run("next", plan, "--max", "4")[1]
        batch = out["data"]["batch"]
        if not batch:
            break
        if batch[0]["role"] == "orchestrator":
            stop_seen = True
            assert len(batch) == 1 and not out["data"]["running"]
            assert "Phase stop" in out["summary"]
            code, out = run("set", plan, batch[0]["id"], "review")
            assert code == 2 and "no review" in out["summary"]
            assert run("set", plan, batch[0]["id"], "doing")[0] == 0
            code, out = run("set", plan, batch[0]["id"], "done")
            assert code == 2 and "answers" in out["summary"]
            assert run("set", plan, batch[0]["id"], "done", "--note", "keep it")[0] == 0
            started.append(batch[0]["id"])
            continue
        for task in batch:
            started.append(task["id"])
            finish(plan, task)
    assert stop_seen
    order = {tid: i for i, tid in enumerate(started)}
    assert order["ask-design"] > max(order[t["id"]] for t in data["tasks"]
                                     if t["phase"] == "design" and t["role"] != "orchestrator")
    assert order["ask-design"] < order["core-loop"]
    assert order["ask-polish"] < order["release-build"]


def test_stop_without_questions_breaks_the_plan(tmp_path):
    _, plan = init(tmp_path, dict(brief_of("indie-2d-godot"), mode="phased"))
    data = load(plan)
    next(t for t in data["tasks"] if t["id"] == "ask-design")["ask"] = []
    plan.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("check", plan)
    assert code == 1 and any("phase stop needs 'ask'" in p for p in out["data"]["problems"])


@pytest.mark.parametrize("reach, built", [("one-level", 1), ("few-levels", 3)])
def test_trial_designs_the_whole_game_but_builds_a_few_levels(tmp_path, reach, built):
    brief = brief_of("indie-2d-godot")
    assert brief["content"]["publish"]
    _, plan = init(tmp_path, dict(brief, reach=reach))
    data = load(plan)
    levels = [t["id"] for t in data["tasks"] if t["id"].startswith("level-")
              and t["id"] != "level-progression"]
    assert len(levels) == built and levels[0] == "level-01"
    assert data["levels_total"] == brief["content"]["levels"] and data["reach"] == reach
    ids = {t["id"] for t in data["tasks"]}
    assert {"level-progression", "music", "integration", "release-build", "final-review"} <= ids
    assert "store-page" not in ids  # a trial is not published
    assert run("check", plan)[0] == 0


def test_extend_grows_a_finished_trial_without_redoing_it(tmp_path):
    brief = dict(brief_of("indie-2d-godot"), reach="one-level", mode="phased",
                 polish="now")
    brief_path, plan = init(tmp_path, brief)
    drive(plan)
    code, out = run("report", plan, "--brief", brief_path, "--out", tmp_path / "report.md")
    assert code == 0, out
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "This is a trial: 1 of 6 levels" in report and "extend to the full game" in report
    assert "keep going as it is" in report  # the answers at each phase stop
    before = {t["id"]: t["status"] for t in load(plan)["tasks"]}
    code, out = run("extend", plan, "--brief", brief_path, "--dry-run")
    assert code == 0 and out["data"]["dry_run"]
    assert {t["id"]: t["status"] for t in load(plan)["tasks"]} == before
    code, out = run("extend", plan, "--brief", brief_path)
    assert code == 0, out
    added, reopened = set(out["data"]["added"]), set(out["data"]["reopened"])
    assert {"level-02", "level-06", "store-page", "polish-17", "polish-32"} <= added
    assert "polish-33" not in added
    assert {"integration", "soul-review", "release-build", "final-review",
            "ask-production", "ask-polish"} <= reopened
    data = load(plan)
    tasks = {t["id"]: t for t in data["tasks"]}
    # the trial's work stays finished
    for kept in ("level-01", "level-progression", "soul-bible", "music", "ask-design",
                 "fun-gate", "polish-01", "polish-16"):
        assert tasks[kept]["status"] == "done", kept
    assert {"level-02", "level-06"} <= set(tasks["integration"]["depends"])
    assert "integration" in tasks["polish-17"]["depends"]
    assert "polish-16" in tasks["polish-17"]["depends"]
    assert "polish-32" in tasks["soul-review"]["depends"]
    assert "ask-production" in tasks["polish-17"]["depends"]  # the person sees the new levels
    assert "environment-art" in reopened and "level-06" in tasks["environment-art"]["depends"]
    assert data["reach"] == "full"
    assert run("check", plan)[0] == 0
    started = drive(plan)
    assert "level-01" not in started and "soul-bible" not in started
    assert started.index("integration") > started.index("level-06")
    assert started.index("ask-production") < started.index("polish-17")
    code, out = run("report", plan, "--brief", brief_path, "--out", tmp_path / "full.md")
    full = (tmp_path / "full.md").read_text(encoding="utf-8")
    assert code == 0 and "phased report" in full and "This is a trial" not in full
    code, out = run("extend", plan, "--brief", brief_path)
    assert code == 2 and "already builds the full game" in out["summary"]


def test_extend_needs_a_trial(tmp_path):
    brief_path, plan = init(tmp_path, brief_of("indie-2d-godot"))
    code, out = run("extend", plan, "--brief", brief_path)
    assert code == 2 and "already builds the full game" in out["summary"]


def test_extend_keeps_a_replaced_level_and_a_cut_task(tmp_path):
    brief_path, plan = init(tmp_path, dict(brief_of("indie-2d-godot"), reach="few-levels"))
    smaller = {"id": "level-02-small", "phase": "production", "role": "designer",
               "title": "Level 02, one room", "owns": ["levels/level-02-small/"],
               "depends": ["level-progression"], "accept": ["bot finishes it"]}
    assert run("add", plan, "--task", json.dumps(smaller), "--replaces", "level-02")[0] == 0
    assert run("set", plan, "level-02", "skipped", "--note", "replaced by level-02-small")[0] == 0
    assert run("set", plan, "cinematics", "skipped", "--note", "not needed")[0] == 0
    drive(plan)
    code, out = run("extend", plan, "--brief", brief_path)
    assert code == 0, out
    assert {"level-04", "level-06"} <= set(out["data"]["added"])
    assert "level-02" not in out["data"]["added"] and "cinematics" not in out["data"]["reopened"]
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    assert tasks["level-02"]["status"] == "skipped" and tasks["cinematics"]["status"] == "skipped"
    assert tasks["level-02-small"]["status"] == "done"
    drive(plan)


def test_extending_a_trial_rewrites_its_contract(tmp_path):
    brief, plan = init(tmp_path, {**brief_of(), "reach": "one-level"})
    assert run("extend", plan, "--brief", brief)[0] == 0
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    assert "completion-contract-full" in tasks["integration"]["depends"]
    assert tasks["completion-contract-full"]["owns"] == ["docs/completion.json"]


def test_the_first_delivery_is_playable_and_leaves_polish_for_later(tmp_path):
    brief_path, plan = init(tmp_path, brief_of("indie-2d-godot"))
    data = load(plan)
    tasks = {t["id"]: t for t in data["tasks"]}
    assert data["delivery"] == "playable"
    assert not [i for i in tasks if i.startswith("polish-")] and "full-playtest" not in tasks
    for task_id in ("soul-review", "platform-review", "feature-qa", "performance"):
        assert tasks[task_id]["depends"] == ["integration"], task_id
    assert any("--delivery playable" in a for a in tasks["feature-qa"]["accept"])
    code, out = run("polish", plan, "--brief", brief_path)
    assert code == 2 and "deliver the playable game first" in out["summary"]
    # what a finished game needs is still essential in the first delivery
    assert {"music", "integration", "feature-qa", "soul-review", "final-review"} <= {
        i for i, t in tasks.items() if t["essential"]}


def test_a_polish_round_improves_a_delivered_game_and_repeats(tmp_path):
    brief_path, plan = init(tmp_path, brief_of("indie-2d-godot"))
    drive(plan)
    before = load(plan)
    code, out = run("polish", plan, "--brief", brief_path, "--dry-run")
    assert code == 0 and load(plan) == before
    code, out = run("polish", plan, "--brief", brief_path)
    assert code == 0, out
    assert set(out["data"]["added"]) == {"polish-01", "polish-02", "polish-03", "full-playtest"}
    assert {"feature-qa", "soul-review", "platform-review", "performance", "release-build",
            "final-review"} <= set(out["data"]["reopened"])
    data = load(plan)
    tasks = {t["id"]: t for t in data["tasks"]}
    assert data["delivery"] == "polished"
    assert tasks["integration"]["status"] == tasks["level-01"]["status"] == "done"
    assert any("--delivery polished" in a for a in tasks["feature-qa"]["accept"])
    assert "full-playtest" in tasks["release-build"]["depends"]
    assert run("check", plan)[0] == 0
    started = drive(plan)
    assert started[:3] == ["polish-01", "polish-02", "polish-03"]
    assert started[-1] == "final-review" or "final-review" in started[-2:]
    code, out = run("polish", plan, "--brief", brief_path, "--effort", "arcade")
    assert code == 0, out
    assert out["data"]["added"][0] == "polish-04" and out["data"]["added"][-1] == "polish-11"
    assert "full-playtest" in out["data"]["reopened"]
    assert drive(plan)[0] == "polish-04"


def test_extending_a_playable_trial_adds_no_passes(tmp_path):
    brief_path, plan = init(tmp_path, dict(brief_of("indie-2d-godot"), reach="one-level"))
    drive(plan)
    code, out = run("extend", plan, "--brief", brief_path)
    assert code == 0, out
    assert not [i for i in out["data"]["added"] if i.startswith("polish-")]
    assert "feature-qa" in out["data"]["reopened"]
    drive(plan)
