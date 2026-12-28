"""The plan of a small game: fewer tasks, one judge each, and not one check less."""

import json

import plan_brief
import plan_build
import plan_check
import plan_files
import plan_join
import plan_rounds
import plan_schedule
import pytest
import task_accept
import task_gate
import work_order
from gate_runs import SCOPE, accept, add, blocker, good_report, plan_of, project, verdict
from plan_runs import BRIEFS, brief_of, by_part, drive, init, load, run
from test_plan_fits_together import TEMPLATE, before, rich, tasks_of

JOINS = TEMPLATE["joins"]["tasks"]
schedule = plan_schedule.batch


@pytest.fixture
def small(tmp_path):
    """A project whose plan was made by `init` at jam scope: joined tasks and one judge."""
    return project(tmp_path, brief_of(SCOPE))


def jam_briefs():
    """Every eval brief at jam scope, and one with everything a jam game may hold, in 2D and 3D."""
    for path in BRIEFS:
        yield {**json.loads(path.read_text(encoding="utf-8")), "scope": "jam"}
    for dims in ("2d", "3d"):
        for polish in ("later", "now"):
            yield rich(scope="jam", dims=dims, polish=polish)


def test_every_part_of_a_join_is_a_task_of_the_template_and_has_one_place():
    parts = [p for row in JOINS for p in row["parts"]]
    assert len(parts) == len(set(parts))
    assert set(parts) <= {t["id"] for t in TEMPLATE["tasks"]}


def test_joining_keeps_every_check_path_and_skill_of_the_full_plan():
    for brief in jam_briefs():
        full = plan_build.build_plan(brief, TEMPLATE, joined=False)["tasks"]
        short = plan_build.build_plan(brief, TEMPLATE)
        assert plan_check.plan_problems(short) == ([], [])
        kept = {name: t for t in short["tasks"]
                for name in (t["id"], *(p["id"] for p in t.get("parts", [])))}
        for task in full:
            mine = kept[task["id"]]
            lines = [a.partition("; the evidence covers every joined part")[0]
                     for a in mine["accept"]]
            assert {a.rstrip(".") for a in task["accept"]} <= {a.rstrip(".") for a in lines}
            assert set(task["skills"]) <= set(mine["skills"]), task["id"]
            assert all(plan_schedule.covers(mine["owns"], p) for p in task["owns"]), task["id"]
            assert mine["essential"] or not task["essential"], task["id"]
            assert mine.get("gate") == task.get("gate") or not task.get("gate")


def test_the_parts_of_a_join_come_in_the_order_the_full_plan_needs():
    for brief in jam_briefs():
        full = {t["id"]: t for t in plan_build.build_plan(brief, TEMPLATE, joined=False)["tasks"]}
        for task in plan_build.build_plan(brief, TEMPLATE)["tasks"]:
            names = [p["id"] for p in task.get("parts", [])]
            for place, name in enumerate(names):
                assert not before(full, name) & set(names[place + 1:]), (task["id"], names)


def test_a_check_that_several_parts_share_says_that_it_is_about_all_of_them():
    screens = tasks_of(brief_of("jam-2d-web"))["screens"]
    shared = [a for a in screens["accept"] if "every joined part: hud, menus" in a]
    assert len(shared) == 1 and "check_code_size.py" in shared[0]
    parts = [{"id": name, "accept": ["a capture.", "check_x.py exits 0", f"only {name}"]}
             for name in ("one", "two")]
    said = "; the evidence covers every joined part: one, two"
    assert plan_join._accept(parts) == [
        f"a capture{said}", f"check_x.py exits 0{said}", "only one", "only two"]
    line = f"python <skills>/x/scripts/y.py docs/a.json exits 0{said}"
    assert task_accept.commands(line) and task_accept.proves_all(line)  # the plan still runs it


def test_a_part_that_may_change_every_scene_does_not_leave_the_task_without_paths():
    owns = tasks_of(brief_of("jam-3d-web"))["integration"]["owns"]
    for path in ("src/main/", "src/save/", "src/core/", "src/levels/level-01/", "src/characters/"):
        assert plan_schedule.covers(owns, path), path
    assert not plan_schedule.covers(owns, "docs/mechanics.json")


def test_a_small_game_gets_a_short_plan_with_something_playable_early():
    for name in ("jam-2d-web", "jam-3d-web"):
        tasks = tasks_of(brief_of(name))
        assert 15 <= len(tasks) <= 18, (name, len(tasks))
        assert before(tasks, "core-loop") == {"setup-project", "direction", "game-design"}
        assert len(plan_schedule.critical_path({"tasks": list(tasks.values())})) <= 10
        more = tasks_of({**brief_of(name), "content": {**brief_of(name)["content"], "levels": 3}})
        assert len(more) == len(tasks) + 2  # one per extra level, nothing else grows
    for dims in ("2d", "3d"):  # everything at once: every technology, story, voice, online play
        assert len(tasks_of(rich(scope="jam", dims=dims, content={
            **rich()["content"], "levels": 1}))) <= 24


def test_a_larger_game_and_a_small_request_keep_their_own_tasks():
    for brief in ({**brief_of("jam-2d-web"), "scope": "indie"}, brief_of("aaa-3d-unreal"),
                  {**brief_of("jam-2d-web"), "deliverable": "prototype",
                   "deliverable_asked": "a prototype"}):
        plan = plan_build.build_plan(brief, TEMPLATE)
        assert not plan["joined"] and not any(t.get("parts") for t in plan["tasks"])


def test_a_short_plan_is_extended_and_polished_in_its_own_form(tmp_path):
    brief = {**brief_of("jam-2d-web"), "reach": "one-level"}
    brief["content"]["levels"] = 3
    path, plan = init(tmp_path, brief)
    drive(plan)
    code, out = run("extend", plan, "--brief", path)
    assert code == 0, out
    added = set(out["data"]["added"])
    assert added == {"level-02", "level-03", "store-page", "completion-contract-full"}
    assert "art" in out["data"]["reopened"] and "game-design" not in out["data"]["reopened"]
    drive(plan)
    data = load(plan)
    data["polish_list"] = [{"task": "art", "note": "the far hill is flat"}]
    plan.write_text(json.dumps(data), encoding="utf-8")
    code, out = run("polish", plan, "--brief", path)
    assert code == 0, out
    assert set(out["data"]["added"]) == {"polish-01", "polish-02", "polish-03"}
    review = by_part(plan)["full-playtest"]
    assert review["id"] == "game-review" and "docs/playtests/" in review["owns"]
    first = by_part(plan)["polish-01"]
    assert "polish list, art: the far hill is flat" in first["notes"]
    drive(plan)


def test_a_plan_made_before_the_joins_grows_without_them():
    brief = {**brief_of("jam-2d-web"), "reach": "one-level"}
    brief["content"]["levels"] = 2
    plan = plan_build.build_plan(brief, TEMPLATE, joined=False)
    del plan["joined"]
    for task in plan["tasks"]:
        task["status"] = "done"
    assert "art" not in plan_rounds.extend_plan(plan, brief, TEMPLATE)["added"]
    for task in plan["tasks"]:
        task["status"] = "done"
    assert "game-review" not in plan_rounds.polish_plan(plan, brief, TEMPLATE, "quick")["added"]


# ---------------------------------------------------------------- one judge, blockers and notes


def test_each_task_of_a_short_plan_has_one_judge_who_does_both_checks():
    plan = plan_build.build_plan(brief_of("jam-3d-web"), TEMPLATE)
    judges = {t["id"]: task_gate.judges_of(plan, t) for t in plan["tasks"]}
    assert all(len(j) == 1 for j in judges.values())
    # what a guardian saw in the full plan is still judged by one
    assert judges["art-direction"] == judges["integration"] == judges["game-review"] == (
        "guardian",)
    assert judges["core-loop"] == judges["release-build"] == ("reviewer",)
    task = next(t for t in plan["tasks"] if t["id"] == "game-design")
    text = work_order.judge_order(plan, task, "guardian", "plan.json")
    assert "only judge" in text and "section `reviewer`" in text and "blind.md` first" in text
    assert all(line.split("<skills>")[0] in text for line in task["accept"])
    big = plan_build.build_plan({**brief_of("jam-3d-web"), "scope": "indie"}, TEMPLATE)
    hud = next(t for t in big["tasks"] if t["id"] == "hud")
    assert task_gate.judges_of(big, hud) == ("reviewer", "guardian")


def in_review(root):
    add(root)
    good_report(root)
    code, out = run("set", plan_of(root), "extra", "review")
    assert code == 0, out


def test_the_sole_judge_is_named_and_owes_the_lines_left_to_the_reviewer(small):
    add(small)
    good_report(small, evidence=[{"accept": 2, "for": "reviewer", "why": "only fresh eyes can"}])
    code, out = run("set", plan_of(small), "extra", "review")
    assert code == 0 and out["data"]["judges"] == ["guardian"] and "game-guardian" in out["next"]
    # the worker's reason waits until the judge has written its own list
    order = run("order", plan_of(small), "extra", "--for", "guardian")[1]["data"]["order"]
    assert "left accept 2 to you" in order and "only fresh eyes can" not in order
    assert verdict(small, "reviewer", accept())[0] == 2
    assert verdict(small, "guardian", accept())[0] == 2
    proved = {**accept(), "evidence": ["accept 2: opened the capture"]}
    assert verdict(small, "guardian", proved)[1]["data"]["missing"] == []
    assert run("set", plan_of(small), "extra", "done")[0] == 0


def test_a_note_sends_nothing_back_and_is_kept_for_the_polish_round(small, tmp_path):
    in_review(small)
    answer = {**accept(), "notes": ["the loop could fade out", "the loop could fade out"]}
    code, out = verdict(small, "guardian", answer)
    assert code == 0 and out["next"] == "set extra done"
    kept = [{"task": "extra", "note": "the loop could fade out"}]
    assert load(plan_of(small))["polish_list"] == kept
    assert run("status", plan_of(small))[1]["data"]["polish_list"] == kept
    run("report", plan_of(small), "--brief", small / ".forjia/brief.json", "--out",
        tmp_path / "report.md")
    assert "- extra: the loop could fade out" in (tmp_path / "report.md").read_text(
        encoding="utf-8")


def test_a_second_round_is_judged_only_on_the_blockers(small):
    in_review(small)
    fix = {**accept(), "verdict": "fix", "fixes": [blocker("no sound on the title", "broken"),
                                                   blocker("too short", "accept", accept=2)]}
    assert verdict(small, "guardian", fix)[0] == 0
    assert run("set", plan_of(small), "extra", "todo")[0] == 0
    assert run("set", plan_of(small), "extra", "doing")[0] == 0
    good_report(small)
    assert run("set", plan_of(small), "extra", "review")[0] == 0
    order = run("order", plan_of(small), "extra", "--for", "guardian")[1]["data"]["order"]
    assert "Round 2: only these blockers" in order
    assert "1. guardian: [broken] no sound" in order and "2. guardian: [accept 2] too" in order
    for refused in (blocker("a new idea"), blocker("again", "broken", was=3)):
        code, out = verdict(small, "guardian", {**fix, "fixes": [refused]})
        assert code == 2 and "only on the blockers" in out["summary"]
    for taken in (blocker("still silent", "broken", was=1), blocker("now it hums", "regression")):
        assert verdict(small, "guardian", {**fix, "fixes": [taken]})[0] == 0
    assert verdict(small, "guardian", accept())[0] == 0


# ---------------------------------------------------------------- batches and searches


def test_a_host_that_waits_for_the_batch_gets_tasks_of_one_length():
    def row(tid, long, needs=()):
        return {"id": tid, "owns": [f"{tid}/"], "status": "todo", "depends": list(needs),
                **({"long": True} if long else {})}
    plan = {"tasks": [row("search", True), row("quick", False), row("models", True),
                      row("after", False, ["search"])]}
    assert [t["id"] for t in schedule(plan, 4)] == ["search", "quick", "models"]
    assert [t["id"] for t in schedule(plan, 4, together=True)] == ["search", "models"]
    plan["tasks"][0]["status"] = plan["tasks"][2]["status"] = "done"
    assert [t["id"] for t in schedule(plan, 4, together=True)] == ["quick", "after"]


@pytest.mark.parametrize("scope", plan_brief.SCOPES)
def test_a_search_for_numbers_has_a_budget_the_order_states(scope):
    plan = plan_build.build_plan({**brief_of("jam-2d-web"), "scope": scope}, TEMPLATE)
    limit = plan["search_budget"]
    skill = (plan_files.TEMPLATE.parents[1] / "SKILL.md").read_text(encoding="utf-8")
    assert f"{scope} {limit['runs']:,}" in skill
    task = next(t for t in plan["tasks"] if t["id"] == "core-loop")
    text = work_order.order(task, "open", "", "plan.json", limit)
    assert f"{limit['runs']} runs and {limit['minutes']} minutes" in text


def test_the_order_of_a_joined_task_says_its_parts_and_their_roles():
    task = tasks_of(brief_of("jam-2d-web"))["audio"]
    text = work_order.order(task, "standard", "", "plan.json")
    assert "## Parts" in text and "`programmer` of" in text
    assert text.index("1. `sfx`") < text.index("2. `music`") < text.index("3. `audio-system`")
