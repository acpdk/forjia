"""Tests for skills/game-orchestrator/scripts/orchestrate.py and the one-shot eval briefs."""

import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest
from delivery_project import make_project

ROOT = Path(__file__).resolve().parents[2]
SKILL = ROOT / "skills/game-orchestrator"
SCRIPT = SKILL / "scripts/orchestrate.py"
BRIEFS = sorted((ROOT / "evals/one-shot").glob("*.json"))
PHASES = ["setup", "design", "prototype", "fun-gate", "production", "systems", "polish",
          "release"]
SKILL_NAMES = {p.name for p in (ROOT / "skills").iterdir() if (p / "SKILL.md").is_file()}


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), "--json", *map(str, args)],
                            capture_output=True, text=True, encoding="utf-8")
    return result.returncode, json.loads(result.stdout)


def brief_of(name="indie-3d-godot"):
    return json.loads((ROOT / f"evals/one-shot/{name}.json").read_text(encoding="utf-8"))


def init(tmp_path, brief):
    tmp_path.mkdir(parents=True, exist_ok=True)
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    plan = tmp_path / "plan.json"
    code, out = run("init", "--brief", path, "--out", plan)
    assert code == 0, out
    data = load(plan)  # no game is built here, so the task gate has its own tests: test_task_gate
    assert data.pop("checks") == "enforced"
    plan.write_text(json.dumps(data), encoding="utf-8")
    return path, plan


def load(plan):
    return json.loads(plan.read_text(encoding="utf-8"))


def by_part(plan):
    """Every task by its id and by the ids of the parts it joins; `depends` names the parts of what
    it waits for, and its own, which it does in order."""
    tasks = load(plan)["tasks"]
    names = {t["id"]: {t["id"], *(p["id"] for p in t.get("parts", []))} for t in tasks}
    found = {}
    for task in tasks:
        wide = set().union(*(names[d] for d in task["depends"]), names[task["id"]])
        found |= {name: {**task, "depends": sorted(wide)} for name in names[task["id"]]}
    return found


def finish(plan, task):
    """Drive one task through the whole state machine, as the orchestrator does."""
    root = plan.parent.parent if plan.parent.name == ".forjia" else plan.parent
    if task.get("gate") == "delivery" and not (root / "CREDITS.md").exists():
        make_project(root)  # the game the workers built passes the delivery gate
    if task["human"]:
        assert run("set", plan, task["id"], "handoff", "--note", "upload is the person's")[0] == 0
        return
    if task["role"] == "orchestrator":  # a phase stop: the orchestrator asks, no review
        assert run("set", plan, task["id"], "doing")[0] == 0
        code, out = run("set", plan, task["id"], "done", "--note", "keep going as it is")
        assert code == 0, out
        return
    for status, note in (("doing", None), ("review", None), ("done", "evidence: log")):
        args = ["set", plan, task["id"], status] + (["--note", note] if note else [])
        code, out = run(*args)
        assert code == 0, out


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


def test_engine_content_folder_prefixes_game_content(tmp_path):
    _, plan = init(tmp_path, brief_of("aaa-3d-unreal"))
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    assert load(plan)["content_root"] == "Content/IronMeridian/"
    assert tasks["level-01"]["owns"] == ["Content/IronMeridian/levels/level-01/",
                                         "docs/levels/level-01.json",
                                         "docs/levels/routes/level-01.json"]
    assert tasks["pillars"]["owns"] == ["docs/design.md", "docs/signature-rule.json"]
    assert tasks["playtest-harness"]["owns"] == ["tests/", "tools/bot/"]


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


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_designs_for_each_device_and_proves_every_screen(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan_path = init(tmp_path, data)
    tasks = by_part(plan_path)
    mobile = any(p["device"] == "mobile" for p in data["platform"]["profiles"])
    assert tasks["platform-plan"]["phase"] == "design" and tasks["platform-plan"]["essential"]
    assert "platform-plan" in tasks["mechanics"]["depends"]
    assert "platform-plan" in tasks["hud"]["depends"]
    assert tasks["platform-review"]["essential"]
    assert "platform-review" in tasks["final-review"]["depends"]
    for task_id in ("platform-plan", "mechanics", "core-loop", "level-progression", "hud",
                    "menus", "onboarding", "performance", "platform-review"):
        assert "platform-profile" in tasks[task_id]["skills"], task_id
    accepts = " ".join(tasks["platform-review"]["accept"])
    assert "check_platform.py ui" in accepts and "check_platform.py captures" in accepts
    assert ("touch-controls" in tasks) == mobile
    assert ("mobile-lifecycle" in tasks) == mobile
    if mobile:
        assert {"touch-controls", "mobile-lifecycle"} <= set(tasks["integration"]["depends"])
        assert tasks["touch-controls"]["essential"]


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_guards_the_soul(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan_path = init(tmp_path, data)
    tasks = by_part(plan_path)
    assert tasks["soul-bible"]["phase"] == "design"
    assert "soul-bible" in tasks["pillars"]["depends"]
    assert tasks["soul-review"]["phase"] == "polish"
    assert "soul-review" in tasks["final-review"]["depends"]
    for task_id in ("soul-bible", "pillars", "mechanics", "art-direction", "audio-direction",
                    "characters", "soul-review"):
        assert "game-soul" in tasks[task_id]["skills"], task_id


def test_report_opens_with_the_soul(tmp_path):
    brief = copy.deepcopy(brief_of("jam-2d-web"))
    brief["soul"]["seed_source"] = "agent"
    brief_path, plan = init(tmp_path, brief)
    while batch := run("next", plan, "--max", "4")[1]["data"]["batch"]:
        for task in batch:
            finish(plan, task)
    out_md = tmp_path / "report.md"
    code, out = run("report", plan, "--brief", brief_path, "--decisions", tmp_path / "none.json",
                    "--out", out_md)
    assert code == 0, out
    report = out_md.read_text(encoding="utf-8")
    assert report.index("## The soul of the game") < report.index("## Acceptance criteria")
    assert brief["soul"]["odd_rule"] in report
    assert "You did not give a seed" in report


def test_soul_checks_follow_the_engine_content_folder(tmp_path):
    brief = copy.deepcopy(brief_of())
    brief["engine"] = "unity"
    _, plan = init(tmp_path, brief)
    dialogue = next(t for t in load(plan)["tasks"] if t["id"] == "dialogue")
    assert "Assets/_Game/dialogue/" in dialogue["owns"]
    assert any("Assets/_Game/dialogue/ Assets/_Game/quests/" in a for a in dialogue["accept"])
    assert not any("{content}" in a for t in load(plan)["tasks"] for a in t["accept"])


def test_designs_live_where_their_skills_write_them(tmp_path):
    """The mechanics sheet and level specs are owned at the paths the skills write, levels wait
    for a game-wide progression, and the fun gate may change the core code (it runs alone)."""
    _, plan = init(tmp_path, brief_of("indie-2d-godot"))
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    assert "docs/mechanics.json" in tasks["mechanics"]["owns"]
    assert any("lessons.py review" in a for a in tasks["mechanics"]["accept"])
    assert tasks["fun-gate"]["owns"] == []
    progression = tasks["level-progression"]
    assert "docs/levels/progression.json" in progression["owns"]
    assert "fun-gate" in progression["depends"]
    levels = [t for t in tasks.values() if t["id"].startswith("level-0")]
    assert levels
    for level in levels:
        assert level["depends"] == ["level-progression"]
        assert f"docs/levels/{level['id']}.json" in level["owns"]
        assert any("--bot-log" in a for a in level["accept"])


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


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_tests_every_mechanic_and_menu_before_release(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    for task_id in ("test-plan", "feature-qa"):
        assert tasks[task_id]["essential"] and tasks[task_id]["role"] == "qa", task_id
        assert "feature-qa" in tasks[task_id]["skills"]
    assert {"menus", "fun-gate"} <= set(tasks["test-plan"]["depends"])
    joined = load(plan)["joined"]  # then the cases are written and played by one task
    assert joined or "test-plan" in tasks["integration"]["depends"]
    assert "feature-qa" in tasks["release-build"]["depends"]
    assert "feature-qa" in tasks["final-review"]["depends"]
    for task_id in ("test-plan", "feature-qa"):
        assert any("qa_cases.py check" in a for a in tasks[task_id]["accept"]), task_id
    # the whole plan is played once per delivery, not again in every task
    played = [t["id"] for t in load(plan)["tasks"] if any(
        "qa_cases.py check" in a and "--routes-only" not in a for a in t["accept"])]
    assert played == [tasks["feature-qa"]["id"]]
    assert any("--check" in a for a in tasks["feature-qa"]["accept"])


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_makes_music_and_sound_and_proves_them_in_game(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    for task_id in ("soul-bible", "art-direction", "audio-direction", "music", "sfx",
                    "audio-system", "integration", "soul-review", "final-review"):
        assert tasks[task_id]["essential"], task_id
    assert "docs/audio-map.json" in tasks["audio-direction"]["owns"]
    assert "level-progression" in tasks["music"]["depends"]
    assert any("check_audio_map.py files" in a and "--only music" in a
               for a in tasks["music"]["accept"])
    assert any("check_audio_map.py play" in a for a in tasks["integration"]["accept"])
    assert any("check_audio_map.py play" in a for a in tasks["final-review"]["accept"])
    assert all(any("check_audio_map.py play" in a for a in t["accept"])
               for t in tasks.values() if t["id"].startswith("polish-"))
    assert any("check_soul.py cohesion" in a for a in tasks["soul-review"]["accept"])
    assert "{content}" not in json.dumps(tasks["audio-direction"])


def test_essential_tasks_are_replaced_never_cut(tmp_path):
    brief, plan = init(tmp_path, brief_of("jam-2d-web"))
    code, out = run("set", plan, "audio", "skipped", "--note", "fluidsynth missing")
    assert code == 2
    assert "essential" in out["summary"] and "--replaces audio" in out["summary"]
    smaller = {"id": "music-one-loop", "phase": "production", "role": "audio",
               "title": "One looping cue for every state, built-in synth",
               "owns": ["audio/music/"], "depends": ["game-design"],
               "accept": ["check_audio_map.py files docs/audio-map.json --only music exits 0"]}
    code, out = run("add", plan, "--task", json.dumps(smaller), "--replaces", "audio")
    assert code == 0, out
    added = next(t for t in load(plan)["tasks"] if t["id"] == "music-one-loop")
    assert added["essential"] and added["replaces"] == "audio"
    assert run("set", plan, "audio", "skipped", "--note", "replaced by music-one-loop")[0] == 0
    code, out = run("set", plan, "music-one-loop", "skipped", "--note", "no time")
    assert code == 2
    assert run("set", plan, "store-page", "skipped", "--note", "not essential")[0] == 0
    while batch := run("next", plan, "--max", "4")[1]["data"]["batch"]:
        for task in batch:
            finish(plan, task)
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md")
    assert code == 0, out
    assert "replaced by music-one-loop" in (tmp_path / "report.md").read_text(encoding="utf-8")


def drive(plan, limit=500):
    """Run the plan to the end; return the ids in the order they started."""
    started = []
    for _ in range(limit):
        code, out = run("next", plan, "--max", "4")
        assert code == 0, out
        batch = out["data"]["batch"]
        if not batch:
            assert out["data"]["complete"], out
            return started
        for task in batch:
            started.append(task["id"])
            finish(plan, task)
    raise AssertionError("the run did not finish")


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


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_art_task_follows_the_style_profile(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    for tid in ("art-direction", "characters", "environment-art", "vfx", "hud"):
        assert "art-style-profiles" in tasks[tid]["skills"], tid
    accepts = " ".join(tasks["art-direction"]["accept"])
    assert "style_profile.py check" in accepts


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


def test_brief_without_budget_runs_balanced_and_a_bad_budget_is_refused(tmp_path):
    _, plan = init(tmp_path / "default", brief_of())
    assert load(plan)["budget"] == "balanced"
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(dict(brief_of(), budget="cheap")), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and "'budget' must be one of" in "\n".join(out["data"]["problems"])


@pytest.mark.parametrize(("genre", "skill"), [
    ("metroidvania", "metroidvania"), ("RTS", "strategy-rts"), ("fighting", "fighting-game"),
    ("Racing", "racing"), ("stealth", "stealth"), ("kart racing", "racing"),
    ("action roguelite", "roguelike"), ("roguelike deckbuilder", "card-game")])
def test_genre_names_reach_their_genre_skill(tmp_path, genre, skill):
    brief = brief_of()
    brief["genre"] = genre
    _, plan = init(tmp_path, brief)
    skills = {name for task in load(plan)["tasks"] for name in task["skills"]}
    assert skill in skills
    assert skill in SKILL_NAMES


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_3d_plans_refuse_engine_primitives_for_models(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan = init(tmp_path, data)
    tasks = by_part(plan)
    if data["dims"] == "2d":
        assert "model-map" not in tasks and "model-swap" not in tasks
        assert not any("check_model_map.py" in a for t in tasks.values() for a in t["accept"])
        return
    assert tasks["model-map"]["essential"] and tasks["model-swap"]["essential"]
    assert "docs/model-map.json" in tasks["model-map"]["owns"]
    assert "model-map" in tasks["characters"]["depends"]
    assert "model-sourcing" in tasks["characters"]["skills"]
    for task_id, wanted in (("characters", "--roles player,character,creature --final"),
                            ("environment-art", "--roles object --final"),
                            ("model-swap", "scenes docs/model-map.json"),
                            ("final-review", "scenes docs/model-map.json")):
        assert any("check_model_map.py" in a and wanted in a for a in tasks[task_id]["accept"])
    levels = [t for t in tasks if t.startswith("level-") and t != "level-progression"]
    assert set(levels) <= set(tasks["model-swap"]["depends"])
    assert "model-swap" in tasks["integration"]["depends"]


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


def test_aaa_target_is_scored_in_art_levels_and_final_review(tmp_path):
    brief = brief_of("aaa-3d-unreal")
    assert brief["visual_target"] == "aaa"
    _, plan = init(tmp_path / "aaa", brief)
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    for tid in ("art-direction", "environment-art", "final-review"):
        assert any("--target aaa" in a or "AAA target" in a for a in tasks[tid]["accept"]), tid
    without = {k: v for k, v in brief.items() if k != "visual_target"}
    _, plan = init(tmp_path / "plain", without)
    accepts = " ".join(a for t in load(plan)["tasks"] for a in t["accept"])
    assert "--target aaa" not in accepts


def test_every_run_is_scored_against_its_style_target(tmp_path):
    brief = {k: v for k, v in brief_of("indie-2d-godot").items() if k != "visual_target"}
    _, plan = init(tmp_path, brief)
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    for tid in ("art-direction", "environment-art", "final-review"):
        text = " ".join(str(a) for a in tasks[tid]["accept"])
        assert "style target" in text or "Style target" in text, tid
    assert "style-targets.md" in " ".join(str(a) for a in tasks["art-direction"]["accept"])


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_dresses_its_places_and_films_the_whole_game(tmp_path, brief):
    data = json.loads(brief.read_text(encoding="utf-8"))
    _, plan = init(tmp_path, data)
    tasks = by_part(plan)
    scenery = tasks["environment-art"]
    assert "set-dressing" in scenery["skills"] and "docs/dressing/" in scenery["owns"]
    assert "cinematography" in tasks["art-direction"]["skills"]
    if "cinematics" in tasks:
        assert "cinematography" in tasks["cinematics"]["skills"]
    checks = {tid: " ".join(t["accept"]) for tid, t in tasks.items()}
    in_3d = data["dims"] != "2d"
    assert ("dress_place.py check" in checks["environment-art"]) is in_3d
    assert ("lens_calc.py plan docs/lens-plan.csv" in checks["art-direction"]) is in_3d
    if in_3d:
        assert "explore row of docs/lens-plan.csv" in checks["model-swap"]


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


def small_brief(kind):
    brief = brief_of("jam-2d-web")
    brief.update(deliverable=kind, deliverable_asked=f"just a {kind}")
    for key in ("soul", "style_family"):
        brief.pop(key)
    return brief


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


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_plan_writes_the_contract_before_code_and_proves_the_ending(tmp_path, brief):
    _, plan = init(tmp_path, json.loads(brief.read_text(encoding="utf-8")))
    tasks = by_part(plan)
    assert tasks["completion-contract"]["essential"]
    assert "completion-contract" in tasks["core-loop"]["depends"]
    assert any("check_completion.py play" in a for a in tasks["integration"]["accept"])
    assert "showcase" not in tasks


@pytest.mark.parametrize("mode", ["oneshot", "phased"])
@pytest.mark.parametrize(("kind", "has", "lacks"), [
    ("tech-demo", "showcase", {"core-loop", "fun-gate", "music", "level-01", "menus", "story"}),
    ("prototype", "fun-gate", {"showcase", "music", "level-01", "menus", "story"})])
def test_a_small_request_gets_a_small_plan_that_finishes(tmp_path, kind, has, lacks, mode):
    brief, plan = init(tmp_path / ".forjia", {**small_brief(kind), "mode": mode})
    ids = {t["id"] for t in load(plan)["tasks"]}
    assert has in ids and not ids & lacks and len(ids) < 15
    assert {"completion-contract", "small-build", "final-review"} <= ids
    tasks = {t["id"]: t for t in load(plan)["tasks"]}
    # a tech demo is built only after someone else reviewed what it shows and sounds like
    review = ["look-and-sound"] if kind == "tech-demo" else []
    assert (review or [has])[0] in tasks["small-build"]["depends"]
    assert all(has in tasks[r]["depends"] and tasks[r]["role"] == "qa" for r in review)
    make_project(tmp_path)
    contract = {"deliverable": kind, "question": "Is hopping fun?",
                "shows": [{"id": "hop", "what": "the hop", "pass": "seen in the capture"}]}
    (tmp_path / "docs/completion.json").write_text(json.dumps(contract), encoding="utf-8")
    log = tmp_path / ".forjia/bot-runs/final-review/game/events.jsonl"
    log.write_text(json.dumps({"t": 1, "event": "shown", "id": "hop"}), encoding="utf-8")
    drive(plan)
    code, out = run("report", plan, "--brief", brief, "--out", tmp_path / "report.md",
                    "--root", tmp_path)
    assert code == 0, out
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert f"This is a {kind}, as you asked" in report and "The soul of the game" not in report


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
