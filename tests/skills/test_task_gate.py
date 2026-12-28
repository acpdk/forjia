"""The task gate of game-orchestrator, through orchestrate.py: reports, checks and verdicts."""

import json

import plan_build
import plan_files
import pytest
import task_accept
from gate_runs import (
    SCOPE,
    accept,
    add,
    blocker,
    good_report,
    in_review,
    plan_of,
    project,
    verdict,
    write,
)
from plan_runs import BRIEFS, brief_of, load, put, run, task


@pytest.fixture
def game(tmp_path):
    """A project whose plan was made by `init`, so its checks are enforced."""
    return project(tmp_path, {**brief_of(SCOPE), "scope": "indie"})


def test_a_task_reaches_review_only_with_a_true_report(game):
    add(game)
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 1 and "extra.json is missing" in out["data"]["problems"][0]
    good_report(game)
    code, out = run("verify", plan_of(game), "extra")
    assert code == 0, out
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 0, out
    assert out["data"]["requests"] == [{"path": "src/main.js", "change": "load extra"}]
    assert out["data"]["requests_given"] == {"core-loop": 1}  # it owns src/main.js
    log = json.loads((game / ".forjia/decisions.json").read_text(encoding="utf-8"))
    assert log[0]["auto"] is True and log[0]["date"] and log[0]["choice"] == "Quiet"


@pytest.mark.parametrize("changes, said", [
    ({"task": "other"}, "'task' must be"),
    ({"result": "blocked"}, "not ready_for_review"),
    ({"changed": ["extra/ghost.js"]}, "does not exist"),
    ({"changed": ["game.yaml"]}, "not under the task's owned paths"),
    ({"changed": ["../outside.txt"]}, "not a path inside the project"),
    ({"changed": "extra/"}, "must be a list"),
    ({"evidence": []}, "no evidence for accept 2: a capture"),
    ({"evidence": [{"accept": 2, "artifact": "ghost.png", "passed": True}]}, "is not a file"),
    ({"evidence": [{"accept": 2, "artifact": "extra/debt.md", "passed": False}]}, "did not pass"),
    ({"decisions": ["quiet"]}, "list of objects"),
    ({"decisions": [{"skill": "vfx", "question": "Glow?", "choice": "x"}]}, "needs its 'reason'"),
])
def test_a_false_or_incomplete_report_is_refused(game, changes, said):
    add(game)
    write(game, "game.yaml")
    good_report(game, **changes)
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 1 and any(said in p for p in out["data"]["problems"]), out
    assert task(plan_of(game), "extra")["status"] == "doing"


def test_the_plan_runs_the_accept_commands_itself(game):
    add(game)
    good_report(game)
    write(game, "extra/debt.md", "no table here")
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 1 and any("check_debt.py extra/debt.md exits" in p
                             for p in out["data"]["problems"]), out


def test_a_request_reaches_the_notes_of_every_task_it_names(game):
    add(game)
    for tid, role in (("owner", "ui"), ("menu", "ui"), ("score", "audio")):
        run("add", plan_of(game), "--task", json.dumps({
            "id": tid, "phase": "design", "role": role, "title": tid, "owns": [f"{tid}/"],
            "accept": ["a capture"]}))
    good_report(game, requests=[
        {"task": "owner", "path": "owner/a.js", "change": "move the button"},
        {"path": "owner/b.js", "change": "wider"},
        {"task": "owner, score and nobody", "change": "one name each"},
        {"task": ["menu", "score"], "change": "a list"},
        {"task": "ui", "change": "a role is all its tasks"}, "just words"])
    code, out = run("set", plan_of(game), "extra", "review")
    given = out["data"]["requests_given"]
    assert code == 0 and (given["owner"], given["score"], given["menu"]) == (4, 2, 2)
    assert given["hud"] == given["menus"] == 1 and "sfx" not in given  # every ui task that waits
    assert task(plan_of(game), "owner")["notes"] == [
        "request from extra: owner/a.js: move the button",
        "request from extra: owner/b.js: wider", "request from extra: one name each",
        "request from extra: a role is all its tasks"]
    lost = [w for w in out["warnings"] if w.startswith("request reached no task")]
    assert "no task 'nobody'" in lost[0] and "just words" in lost[1] and len(lost) == 2
    order = run("order", plan_of(game), "owner", "--tier", "fast")[1]["data"]["order"]
    assert "request from extra: owner/a.js" in order
    # The second round asks the same: nothing is copied twice, and a running task is named.
    for status in ("todo", "doing"):
        put(plan_of(game), "extra", "doing")
        put(plan_of(game), "owner", status)
        out = run("set", plan_of(game), "extra", "review")[1]
        assert len(task(plan_of(game), "owner")["notes"]) == 4
    assert "(owner is doing)" in " ".join(out["warnings"])


def test_an_old_report_never_passes_a_new_round(game):
    add(game)
    good_report(game)
    assert run("set", plan_of(game), "extra", "review")[0] == 0
    assert run("set", plan_of(game), "extra", "todo", "--note", "too loud")[0] == 0
    assert run("set", plan_of(game), "extra", "doing")[0] == 0
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 1 and "is missing" in out["data"]["problems"][0]


def test_a_command_with_missing_parts_is_left_to_the_worker():
    ready = "forjia run a/b.py plan docs/x.json --roles p,q exits 0: every row"
    assert task_accept.commands(ready) == [["a/b.py", "plan", "docs/x.json", "--roles", "p,q"]]
    # as a plan of an older ForjIA wrote it
    older = ready.replace("forjia run a/b.py", "python <skills>/a/scripts/b.py")
    assert task_accept.commands(older) == task_accept.commands(ready)
    for line in ("forjia run a/b.py exits 0 on each file of docs/x/",
                 "forjia run a/b.py docs/<platform>.json exits 0",
                 "forjia run a/b.py play on the last run's logs exits 0",
                 "forjia run a/b.py x exits 0 with --lines y",
                 "forjia run a/b.py x exits 0, when anything is shot",
                 "python ../b.py exits 0", "forjia play run r.json exits 0", "rm -rf / exits 0"):
        assert task_accept.commands(line) == [], line
    assert task_accept.manual({"accept": [
        ready, ready + "", "a capture", ready.split(":")[0] + ", and no score is lower"]}) == [3, 4]


def test_the_worker_of_the_bible_never_waits_for_its_judge(game):
    accept = task(plan_of(game), "soul-bible")["accept"]
    obvious = [c for line in accept for c in task_accept.commands(line) if "obvious" in c]
    assert [task_accept.is_judged(c) for c in obvious] == [False, True]


@pytest.mark.parametrize("brief", BRIEFS, ids=lambda p: p.stem)
def test_every_command_the_plan_runs_exists(brief):
    plan = plan_build.build_plan(json.loads(brief.read_text(encoding="utf-8")),
                                  plan_files.read_json(plan_files.TEMPLATE, "template"))
    found = [c for t in plan["tasks"] for line in t["accept"] for c in task_accept.commands(line)]
    assert len(found) > 30
    for command in found:
        if command[0] != "forjia":
            skill, name = command[0].split("/")
            script = task_accept.SKILLS / skill / "scripts" / name
            assert script.is_file(), command
            assert not any(c in " ".join(command[1:]) for c in "<>{}"), command


def test_done_needs_every_judge_of_this_round(game):
    in_review(game)
    code, out = run("set", plan_of(game), "extra", "done", "--note", "looks good")
    assert code == 1 and [p.split(" has")[0] for p in out["data"]["problems"]] == [
        "the reviewer", "the guardian"]
    assert verdict(game, "reviewer", accept())[1]["data"]["missing"] == ["guardian"]
    fix = {**accept(), "verdict": "fix", "fixes": [blocker("use the motif of the bible")]}
    code, out = verdict(game, "guardian", fix)
    assert code == 0 and out["next"] == "set extra todo"
    assert run("set", plan_of(game), "extra", "done")[0] == 1
    assert run("set", plan_of(game), "extra", "todo")[0] == 0
    note = task(plan_of(game), "extra")["notes"][-1]
    assert "guardian: [request] use the motif of the bible" in note
    assert run("set", plan_of(game), "extra", "doing")[0] == 0
    good_report(game)
    assert run("set", plan_of(game), "extra", "review")[0] == 0
    assert run("set", plan_of(game), "extra", "done")[0] == 1  # last round's accept is gone
    assert verdict(game, "reviewer", accept())[0] == 2  # it had no blocker
    assert verdict(game, "guardian", accept())[0] == 0
    code, out = run("set", plan_of(game), "extra", "done")
    assert code == 0, out
    assert "opened the capture" in out["data"]["task"]["notes"][-1]


def test_a_check_that_broke_after_review_blocks_done(game):
    in_review(game, role="qa")
    assert verdict(game, "guardian", accept())[0] == 2  # a qa task has no guardian
    assert verdict(game, "reviewer", accept())[0] == 0
    write(game, "extra/debt.md", "broken")
    assert run("set", plan_of(game), "extra", "done")[0] == 1


@pytest.mark.parametrize("change", [{"verdict": "ok"}, {"evidence": []}, {"task": "other"},
                                    {"verdict": "fix"}, {"fixes": [blocker("but change this")]},
                                    {"verdict": "fix", "fixes": ["a detail"]},
                                    {"verdict": "fix", "fixes": [blocker("x", "style")]},
                                    {"verdict": "fix", "fixes": [blocker("x", "accept")]},
                                    {"verdict": "fix", "fixes": [blocker("x", "accept", accept=9)]},
                                    {"notes": "one text"}])
def test_a_verdict_without_proof_or_with_a_contradiction_is_refused(game, change):
    in_review(game)
    assert verdict(game, "reviewer", {**accept(), **change})[0] == 2


def test_code_sent_back_takes_its_cause_from_the_report(game):
    in_review(game, role="programmer")
    assert run("set", plan_of(game), "extra", "todo", "--note", "it crashes")[0] == 0
    assert run("set", plan_of(game), "extra", "doing")[0] == 0
    good_report(game)
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 1 and any("'fixed' needs" in p for p in out["data"]["problems"])
    good_report(game, fixed=[{"bug": "crash", "cause": "null target"}])
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 0 and "cause: null target" in out["data"]["task"]["notes"], out


def test_a_plan_from_before_the_gate_keeps_its_rules(game):
    data = load(plan_of(game))
    for key in ("checks", "guidance", "soul"):
        del data[key]
    plan_of(game).write_text(json.dumps(data), encoding="utf-8")
    add(game)
    assert run("set", plan_of(game), "extra", "review")[0] == 0
    assert run("set", plan_of(game), "extra", "done", "--note", "evidence: log")[0] == 0


def test_a_verdict_copied_from_another_task_is_refused(game):
    for tid in ("extra", "other"):
        add(game, id=tid, owns=[f"{tid}/"])
        put(plan_of(game), tid, "review")
    assert verdict(game, "reviewer", accept())[0] == 0
    code, out = verdict(game, "reviewer", accept("other"), "other")
    assert code == 2 and "the same as in extra" in out["summary"]
    own = {**accept("other"), "evidence": ["opened other/shot.png"]}
    assert verdict(game, "reviewer", own, "other")[0] == 0


def test_a_task_cannot_start_before_what_it_needs(game):
    # The plan's order was only advice: a model could start the levels before the design.
    plan = plan_of(game)
    waiting = next(t for t in load(plan)["tasks"] if t["depends"] and t["role"] != "orchestrator")
    code, out = run("set", plan, waiting["id"], "doing")
    assert code == 2 and waiting["depends"][0] in out["summary"]
    assert task(plan, waiting["id"])["status"] == "todo"


@pytest.mark.parametrize("claim", [{"status": "done"}, {"attempts": 2}, {"verdicts": {"r": {}}}])
def test_a_task_is_never_added_already_done(game, claim):
    row = {"id": "extra", "phase": "design", "role": "audio", "title": "Extra",
           "owns": ["extra/"], "accept": ["a capture"], **claim}
    code, out = run("add", plan_of(game), "--task", json.dumps(row))
    assert code == 2 and "starts as 'todo'" in out["summary"]


def test_a_report_of_the_wrong_shape_is_a_problem_not_a_crash(game):
    add(game)
    good_report(game, evidence=[{"accept": [2], "artifact": "extra", "passed": True}],
                decisions=[{"skill": ["a"], "question": {}, "choice": "x", "reason": "y"}])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 1 and any("number of one check" in p for p in out["data"]["problems"])
    good_report(game, decisions=[{"skill": ["a"], "question": {}, "choice": "x", "reason": "y"}])
    assert run("set", plan_of(game), "extra", "review")[0] == 0


@pytest.mark.parametrize("row, said", [
    ({"accept": 2, "for": "reviewer"}, "say 'why'"),
    ({"accept": 1, "for": "reviewer", "why": "x"}, "not a line the worker proves"),
])
def test_a_line_is_left_open_only_with_a_reason_and_never_a_command(game, row, said):
    add(game)
    good_report(game, evidence=[row])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 1 and said in " ".join(out["data"]["problems"])


def test_work_finished_before_anyone_said_it_started_is_never_lost(game):
    add(game)
    good_report(game)
    put(plan_of(game), "extra", "todo")
    report, kept = (game / ".forjia/reports" / p for p in ("extra.json", "previous/extra.json"))
    written = report.read_bytes()
    code, out = run("set", plan_of(game), "extra", "doing")
    assert code == 0 and "no judge has read" in " ".join(out["warnings"]), out
    assert not report.exists() and kept.read_bytes() == written
    kept.replace(report)  # as the hint says
    assert run("set", plan_of(game), "extra", "review")[0] == 0
    # a report a judge has read is kept too, with nothing to say about it
    assert run("set", plan_of(game), "extra", "todo", "--note", "too loud")[0] == 0
    code, out = run("set", plan_of(game), "extra", "doing")
    assert code == 0 and out["warnings"] == [] and kept.read_bytes() == written
