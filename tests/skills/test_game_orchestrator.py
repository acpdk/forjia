"""Tests for skills/game-orchestrator/scripts/orchestrate.py and the one-shot eval briefs."""

import copy
import json

import pytest
from delivery_project import make_project
from plan_runs import BRIEFS, SKILL_NAMES, brief_of, by_part, finish, init, load, run

PHASES = ["setup", "design", "prototype", "fun-gate", "production", "systems", "polish",
          "release"]


def test_eval_briefs_exist():
    names = {b.stem for b in BRIEFS}
    assert {"jam-2d-web", "indie-2d-godot", "indie-3d-godot", "aaa-3d-unreal",
            "indie-2d-mobile"} <= names


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_brief_plans_every_phase_with_real_skills(tmp_path, brief):
    code, out = run("check-brief", brief)
    assert code == 0, out
    _, plan_path = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    plan = load(plan_path)
    assert {t["phase"] for t in plan["tasks"]} == set(PHASES)
    named = {s for t in plan["tasks"] for s in t["skills"]}
    assert named <= SKILL_NAMES, named - SKILL_NAMES
    assert all(t["accept"] for t in plan["tasks"])
    assert any(t["id"] == "final-review" for t in plan["tasks"])
    code, out = run("check", plan_path)
    assert code == 0, out


def test_scope_grows_tasks_not_stops(tmp_path):
    sizes = {}
    for name in ("jam-2d-web", "indie-3d-godot", "aaa-3d-unreal"):
        _, plan = init(tmp_path / name, brief_of(name))
        tasks = load(plan)["tasks"]
        sizes[name] = len(tasks)
        assert {t["phase"] for t in tasks} == set(PHASES)
    assert sizes["jam-2d-web"] < sizes["indie-3d-godot"] < sizes["aaa-3d-unreal"]


@pytest.mark.parametrize("name", ["jam-2d-web", "aaa-3d-unreal", "indie-2d-mobile"])
def test_a_whole_run_reaches_release_without_a_stop(tmp_path, name):
    brief, plan = init(tmp_path, brief_of(name))
    milestones = []
    for _ in range(500):
        code, out = run("next", plan, "--max", "4")
        assert code == 0, out
        batch = out["data"]["batch"]
        if not batch:
            assert out["data"]["complete"], out
            break
        owned = [p for t in batch for p in t["owns"]]
        assert len(owned) == len(set(owned))
        for task in batch:
            finish(plan, task)
        code, out = run("status", plan, "--progress", tmp_path / "progress.md")
        if out["data"]["milestone_reached"] not in milestones:
            milestones.append(out["data"]["milestone_reached"])
    else:
        raise AssertionError("the run did not finish")
    order = ["concept", "prototype", "vertical-slice", "alpha", "beta", "release"]
    reached = [m for m in milestones if m]
    assert reached[-1] == "release"
    assert reached == sorted(reached, key=order.index)
    assert "Resume" in (tmp_path / "progress.md").read_text(encoding="utf-8")
    decisions = tmp_path / "decisions.json"
    decisions.write_text(json.dumps([{"date": "2026-12-18", "skill": "vfx", "question": "Glow?",
                                      "choice": "Soft glow", "auto": True}]), encoding="utf-8")
    code, out = run("report", plan, "--brief", brief, "--decisions", decisions,
                    "--out", tmp_path / "report.md")
    assert code == 0, out
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "Glow? **Soft glow**" in report
    assert "not by people" in report


def test_batches_never_share_owned_paths(tmp_path):
    _, plan = init(tmp_path, brief_of("aaa-3d-unreal"))
    data = load(plan)
    for task in data["tasks"]:
        if task["phase"] in ("setup", "design", "prototype", "fun-gate"):
            task["status"] = "done"
    data["tasks"].append({"id": "level-01-extra", "phase": "production", "role": "designer",
                          "title": "Overlaps level 01", "skills": [], "owns": ["levels/"],
                          "depends": [], "accept": ["x"], "human": False, "status": "todo",
                          "attempts": 0, "notes": []})
    plan.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("next", plan, "--max", "40")
    assert code == 0
    owned = [p for t in out["data"]["batch"] for p in t["owns"]]
    for i, first in enumerate(owned):
        for second in owned[i + 1:]:
            a, b = first.rstrip("/"), second.rstrip("/")
            assert not (a == b or a.startswith(b + "/") or b.startswith(a + "/")), (a, b)


def test_ownerless_task_runs_alone(tmp_path):
    _, plan = init(tmp_path, dict(brief_of("jam-2d-web"), polish="now"))
    data = load(plan)
    for task in data["tasks"]:
        if task["phase"] not in ("polish", "release"):
            task["status"] = "done"
    plan.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("next", plan, "--max", "4")
    assert code == 0
    assert [t["id"] for t in out["data"]["batch"]] == ["polish-01"]


def test_review_rounds_end_in_failed_and_block_dependents(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-2d-web"))
    for _ in range(3):
        assert run("set", plan, "setup-project", "doing")[0] == 0
        assert run("set", plan, "setup-project", "review")[0] == 0
        code, out = run("set", plan, "setup-project", "todo", "--note", "fix the logs")
        assert code == 0
    assert out["data"]["task"]["status"] == "failed"
    assert out["next"] == "replan"
    code, out = run("status", plan)
    assert "setup-project" in out["data"]["failed"]
    assert "core-loop" in out["data"]["blocked_by_failed"]


def test_transitions_and_notes_are_enforced(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-2d-web"))
    assert run("set", plan, "direction", "done")[0] == 2  # todo cannot jump to done
    assert run("set", plan, "direction", "skipped")[0] == 2  # needs a note
    assert run("set", plan, "direction", "handoff", "--note", "x")[0] == 2  # not a human task
    assert run("set", plan, "direction", "doing")[0] == 0
    assert run("set", plan, "direction", "review")[0] == 0
    assert run("set", plan, "direction", "done")[0] == 2  # done needs evidence
    assert run("set", plan, "missing", "doing")[0] == 2
    code, out = run("set", plan, "pillars", "doing")
    assert code == 2 and "one part of 'direction'" in out["summary"]


def test_add_checks_the_whole_plan(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-2d-web"))
    good = {"id": "boss-room", "phase": "production", "role": "designer", "title": "Boss room",
            "owns": ["levels/boss/"], "depends": ["fun-gate"], "accept": ["bot beats it"]}
    assert run("add", plan, "--task", json.dumps(good))[0] == 0
    looped = dict(good, id="loop-a", depends=["loop-a"])
    assert run("add", plan, "--task", json.dumps(looped))[0] == 2
    unknown = dict(good, id="ghost", depends=["nothing-here"])
    assert run("add", plan, "--task", json.dumps(unknown))[0] == 2
    early = dict(good, id="too-early", phase="setup", depends=["fun-gate"])
    assert run("add", plan, "--task", json.dumps(early))[0] == 2
    assert run("add", plan, "--task", "[1, 2]")[0] == 2


def test_init_never_replaces_a_plan_in_progress(tmp_path):
    brief, plan = init(tmp_path, brief_of("jam-2d-web"))
    code, out = run("init", "--brief", brief, "--out", plan)
    assert code == 2
    assert "resumed" in out["summary"]


def test_broken_plan_files_are_bad_input(tmp_path):
    path = tmp_path / "plan.json"
    path.write_text("{not json", encoding="utf-8")
    assert run("next", path)[0] == 2
    path.write_text(json.dumps({"tasks": [{"id": "a"}]}), encoding="utf-8")
    code, out = run("check", path)
    assert code == 1
    assert "phases with no task" in "\n".join(out["data"]["problems"])


def test_report_flags_an_unfinished_plan(tmp_path):
    brief, plan = init(tmp_path, brief_of("jam-2d-web"))
    code, out = run("report", plan, "--brief", brief, "--decisions", tmp_path / "none.json",
                    "--out", tmp_path / "report.md")
    assert code == 1
    assert out["data"]["unfinished"]
    assert (tmp_path / "report.md").is_file()


def test_report_sums_tokens_per_phase_and_status_lists_finished_phases(tmp_path):
    brief, plan = init(tmp_path, brief_of("jam-2d-web"))
    (plan.parent / "tokens.jsonl").write_text(
        json.dumps({"task": "pillars", "phase": "design", "input": 1000, "output": 500,
                    "cache_read": 10000}) + "\nnot json\n", encoding="utf-8")
    run("report", plan, "--brief", brief, "--decisions", tmp_path / "none.json",
        "--out", tmp_path / "report.md")
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "## Tokens" in report and "- design: 2,500" in report
    data = load(plan)
    for task in data["tasks"]:
        if task["phase"] == "setup":
            task["status"] = "done"
    plan.write_text(json.dumps(data), encoding="utf-8")
    assert run("status", plan)[1]["data"]["finished_phases"] == ["setup"]


def test_human_task_is_handed_off_after_preparation(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-2d-web"))
    data = load(plan)
    store = next(t for t in data["tasks"] if t["id"] == "store-page")
    assert store["human"]
    store["status"] = "review"
    plan.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("set", plan, "store-page", "handoff", "--note", "upload with butler")
    assert code == 0, out


def test_replanned_failed_task_gets_its_review_rounds_back(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-2d-web"))
    for _ in range(3):
        run("set", plan, "direction", "doing")
        run("set", plan, "direction", "review")
        run("set", plan, "direction", "todo", "--note", "fix")
    assert run("set", plan, "direction", "todo", "--note", "simplified")[0] == 0
    task = next(t for t in load(plan)["tasks"] if t["id"] == "direction")
    assert (task["status"], task["attempts"]) == ("todo", 0)


def test_replacement_tasks_hold_back_the_dependents(tmp_path):
    _, plan = init(tmp_path, dict(brief_of("jam-2d-web"), polish="now"))
    split = {"id": "mechanics-core-only", "phase": "design", "role": "designer",
             "title": "Mechanics for the core verb only", "owns": ["docs/mechanics-core.md"],
             "depends": ["direction"], "accept": ["mechanics-design review gate passes"]}
    code, out = run("add", plan, "--task", json.dumps(split), "--replaces", "game-design")
    assert code == 0, out
    waiting = [t["id"] for t in load(plan)["tasks"] if "mechanics-core-only" in t["depends"]]
    assert "core-loop" in waiting
    extra = {"id": "polish-extra", "phase": "polish", "role": "programmer", "title": "One more",
             "depends": ["polish-08"], "accept": ["reviewer accepts"]}
    assert run("add", plan, "--task", json.dumps(extra), "--feeds", "full-playtest")[0] == 0
    playtest = by_part(plan)["full-playtest"]  # --feeds names a part of game-review
    assert "polish-extra" in playtest["depends"]
    assert run("add", plan, "--task", json.dumps(dict(extra, id="x-1")), "--feeds", "nope")[0] == 2
    assert run("add", plan, "--task", json.dumps(dict(extra, id="x-2")),
               "--replaces", "nope")[0] == 2


def test_effort_defaults_by_scope_and_dates_must_be_real(tmp_path):
    brief = copy.deepcopy(brief_of("jam-2d-web"))
    del brief["effort"]
    brief["polish"] = "now"
    _, plan = init(tmp_path / "a", brief)
    data = load(plan)
    assert data["effort"] == "arcade"
    assert sum(t["id"].startswith("polish-") for t in data["tasks"]) == 8
    brief["date"] = "2026-13-45"
    path = tmp_path / "b.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    assert run("check-brief", path)[0] == 1


def set_status(plan, ids, status):
    data = load(plan)
    for task in data["tasks"]:
        if task["id"] in ids:
            task["status"] = status
    plan.write_text(json.dumps(data), encoding="utf-8")


def test_reviews_free_their_slot_but_keep_their_paths(tmp_path):
    _, plan = init(tmp_path, brief_of("indie-2d-godot"))
    done = {t["id"] for t in load(plan)["tasks"]
            if t["phase"] in ("setup", "design", "prototype", "fun-gate")}
    set_status(plan, done, "done")
    code, out = run("next", plan, "--max", "2")
    first = [t["id"] for t in out["data"]["batch"]]
    assert code == 0 and len(first) == 2
    set_status(plan, first, "review")
    code, out = run("next", plan, "--max", "2")
    second = out["data"]["batch"]
    assert len(second) == 2, "tasks in review must not hold a worker slot"
    held = [p for t in load(plan)["tasks"] if t["id"] in first for p in t["owns"]]
    assert not set(held) & {p for t in second for p in t["owns"]}
    set_status(plan, [t["id"] for t in second], "doing")
    assert run("next", plan, "--max", "2")[1]["data"]["batch"] == []


def test_longest_chain_starts_first(tmp_path):
    _, plan = init(tmp_path, brief_of("jam-2d-web"))
    code, out = run("next", plan, "--max", "1")
    assert code == 0
    # direction -> game-design -> core-loop is longer than setup-project's chain.
    assert [t["id"] for t in out["data"]["batch"]] == ["direction"]
    code, out = run("status", plan)
    path = out["data"]["critical_path"]
    assert path[0] == "direction" and path[-1] in ("final-review", "store-page")
    depends = {t["id"]: t["depends"] for t in load(plan)["tasks"]}
    assert all(path[i] in depends[path[i + 1]] for i in range(len(path) - 1))


def test_check_reports_the_critical_path(tmp_path):
    _, plan = init(tmp_path, brief_of("indie-3d-godot"))
    code, out = run("check", plan)
    assert code == 0
    path = out["data"]["critical_path"]
    assert len(path) == len(set(path)) > 10
    assert "critical path" in out["summary"]
    set_status(plan, path[:3], "done")
    assert run("status", plan)[1]["data"]["critical_path"][0] not in path[:3]


def test_systems_build_alongside_production(tmp_path):
    """Systems wait only for the production tasks they use, not for the whole phase."""
    _, plan = init(tmp_path, brief_of("indie-2d-godot"))
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    done = {i for i, t in tasks.items() if t["phase"] in ("setup", "design", "prototype",
                                                           "fun-gate")}
    set_status(plan, done, "done")
    _, out = run("next", plan, "--max", "40")
    started = {t["id"] for t in out["data"]["batch"]}
    assert "save" in started and "level-progression" in started
    production = {i for i, t in tasks.items() if t["phase"] == "production"}
    assert production <= set(tasks["integration"]["depends"])
    _, plan = init(tmp_path / "now", dict(brief_of("indie-2d-godot"), polish="now"))
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    # Performance runs beside the full playtest; the release build waits for both.
    assert "full-playtest" not in tasks["performance"]["depends"]
    assert {"performance", "full-playtest"} <= set(tasks["release-build"]["depends"])


def test_token_budget_sets_models_rounds_and_escalation(tmp_path):
    seen = {}
    for budget in ("max", "balanced", "min"):
        brief = dict(copy.deepcopy(brief_of()), budget=budget)
        _, plan = init(tmp_path / budget, brief)
        assert load(plan)["budget"] == budget
        code, out = run("models", plan, "--host", "claude-code")
        assert code == 0, out
        seen[budget] = out["data"]
        if budget == "max":  # efforts the host's agents cannot take are capped or dropped
            assert run("models", plan, "--host", "codex")[1]["data"]["roles"]["programmer"][
                "effort"] == "xhigh"
            assert run("models", plan, "--host", "gemini-cli")[1]["data"]["roles"][
                "designer"]["effort"] == "default"
    assert [seen[b]["max_attempts"] for b in ("max", "balanced", "min")] == [4, 3, 2]
    assert seen["balanced"]["roles"]["programmer"] == {"tier": "strong", "effort": "xhigh",
                                                       "model": "opus"}
    assert seen["min"]["roles"]["qa"]["model"] == "haiku"
    assert seen["max"]["roles"]["designer"]["model"] == "fable"
    assert seen["min"]["last_round"] == {"tier": "strong", "effort": "high", "model": "opus"}


def test_final_review_is_done_only_when_the_delivery_gate_passes(tmp_path):
    brief, plan = init(tmp_path, brief_of("jam-2d-web"))
    final = next(t for t in load(plan)["tasks"] if t["id"] == "final-review")
    assert final["gate"] == "delivery"
    assert any("delivery_gate.py" in a for a in final["accept"])
    release = next(t for t in load(plan)["tasks"] if t["id"] == "release-build")
    assert "CREDITS.md" in release["owns"]
    data = load(plan)
    for task in data["tasks"]:  # every other task finished; final-review waits in review
        task["status"] = "review" if task["id"] == "final-review" else "done"
    plan.write_text(json.dumps(data), encoding="utf-8")
    write_qa_pass = tmp_path / ".forjia" / "qa.json"
    write_qa_pass.parent.mkdir()
    write_qa_pass.write_text('{"status": "passed"}', encoding="utf-8")
    code, out = run("set", plan, "final-review", "done", "--note", "my own check passed")
    assert code == 1 and "delivery gate fails" in out["summary"]
    assert any("test-plan.json is missing" in p for p in out["data"]["problems"])
    assert any("CREDITS" in p for p in out["data"]["problems"])
    assert next(t for t in load(plan)["tasks"] if t["id"] == "final-review")["status"] == "review"
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md")
    assert code == 1 and not out["data"]["delivery_gate"]["ok"]
    assert "## Delivery gate: blocked" in (tmp_path / "report.md").read_text(encoding="utf-8")
    make_project(tmp_path / "game")
    code, out = run("set", plan, "final-review", "done", "--note", "gate passed",
                    "--root", tmp_path / "game")
    assert code == 0, out
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md")
    assert code == 1 and "the delivery gate fails" in out["summary"]  # finished plan, bare root
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md",
                    "--root", tmp_path / "game")
    assert code == 0, out
    assert "## Delivery gate\n\nPassed" in (tmp_path / "report.md").read_text(encoding="utf-8")


def test_the_gate_reads_the_project_that_holds_the_plan(tmp_path):
    root = make_project(tmp_path / "game")
    # the fixture's contract is a roguelike's
    brief, plan = init(root / ".forjia", {**brief_of("jam-2d-web"), "genre": "roguelike"})
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md")
    assert code == 1 and out["data"]["unfinished"]  # the plan is new, the game is not
    assert ["not done" in p for p in out["data"]["delivery_gate"]["problems"]] == [True], out
