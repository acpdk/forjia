"""Tests for the work order and the task gate of game-orchestrator, through orchestrate.py."""

import json
import re
import subprocess
import sys
from pathlib import Path

import judge_proof
import plan_build
import plan_files
import plan_schedule
import pytest
import task_accept
import task_report
import work_order
from run_models import guide_of
from test_code_gate import put, task
from test_game_orchestrator import BRIEFS, SCRIPT, brief_of, load, run

SCOPE = "jam-3d-web"


@pytest.fixture
def game(tmp_path):
    """A project whose plan was made by `init`, so its checks are enforced."""
    return project(tmp_path, {**brief_of(SCOPE), "scope": "indie"})


@pytest.fixture
def small(tmp_path):
    """The same at jam scope: joined tasks and one judge."""
    return project(tmp_path, brief_of(SCOPE))


def project(tmp_path, brief):
    state = tmp_path / ".forjia"
    state.mkdir()
    (state / "brief.json").write_text(json.dumps(brief), encoding="utf-8")
    code, out = run("init", "--brief", state / "brief.json", "--out", state / "plan.json")
    assert code == 0, out
    return tmp_path


def plan_of(root):
    return root / ".forjia/plan.json"


def add(root, **fields):
    """A small task with one check the plan runs and one the worker proves."""
    row = {"id": "extra", "phase": "design", "role": "audio", "title": "Extra", "owns": ["extra/"],
           "accept": ["python <skills>/gamedev-method/scripts/check_debt.py extra/debt.md exits 0",
                      "a capture of the extra part"], **fields}
    code, out = run("add", plan_of(root), "--task", json.dumps(row))
    assert code == 0, out
    put(plan_of(root), row["id"], "doing")


def write(root, path, text="x"):
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text if isinstance(text, str) else json.dumps(text), encoding="utf-8")


DEBT = ("| ID | What | Reason | Severity | Phase |\n|---|---|---|---|---|\n"
        "| D1 | No fade on the loop | It needs a new take | low | beta |\n")


def good_report(root, tid="extra", **changes):
    write(root, "extra/debt.md", DEBT)
    write(root, f".forjia/evidence/{tid}/shot.png")
    report = {"task": tid, "result": "ready_for_review", "changed": ["extra/debt.md"],
              "evidence": [{"accept": 2, "artifact": f".forjia/evidence/{tid}/shot.png",
                            "passed": True}],
              "decisions": [{"skill": "audio-mix", "question": "How loud?", "choice": "Quiet",
                             "reason": "a calm game"}],
              "requests": [{"path": "src/main.js", "change": "load extra"}], "problems": []}
    write(root, f".forjia/reports/{tid}.json", {**report, **changes})


def verdict(root, judge, answer, tid="extra"):
    done = subprocess.run([sys.executable, str(SCRIPT), "--json", "verdict", str(plan_of(root)),
                           tid, "--by", judge], input=json.dumps(answer), capture_output=True,
                          text=True, encoding="utf-8")
    return done.returncode, json.loads(done.stdout)


def blocker(fix, kind="request", **more):
    return {"blocker": kind, "fix": fix, **more}


def accept(tid="extra"):
    return {"task": tid, "verdict": "accept", "evidence": ["opened the capture"], "fixes": []}


# ---------------------------------------------------------------- review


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
    assert task_accept.manual({"accept": [ready, ready + "", "a capture",
                                   ready.split(":")[0] + ", and no score is lower"]}) == [3, 4]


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


# ---------------------------------------------------------------- done


def in_review(root, **fields):
    add(root, **fields)
    good_report(root)
    assert run("set", plan_of(root), "extra", "review")[0] == 0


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


# ---------------------------------------------------------------- the guide


def test_the_guide_follows_the_tier_and_an_unknown_model_gets_the_standard_one():
    job = {"role": "programmer", "attempts": 0}
    plan = {"budget": "balanced", "max_attempts": 3}
    assert guide_of(plan, job)[0] == "standard"
    assert [guide_of(plan, job, tier=t)[0] for t in ("strongest", "strong", "fast", "cheap")] == [
        "open", "open", "standard", "closed"]
    for host in ("claude-code", "codex", "gemini-cli"):
        assert guide_of(plan, job, host)[0] == "open"
        assert guide_of({**plan, "budget": "min"}, {**job, "role": "qa"}, host)[0] == "closed"
    sent_back = {**job, "attempts": 1}
    assert [guide_of(plan, sent_back, tier=t)[0] for t in ("strong", "fast", "cheap")] == [
        "standard", "closed", "closed"]
    assert guide_of(plan, sent_back)[0] == "standard"  # still unknown: nothing changes
    assert guide_of({**plan, "guidance": "closed"}, job, tier="strongest")[0] == "closed"


def test_every_guide_gives_the_same_task_checks_and_report(game):
    texts = {}
    for tier in ("strong", "fast", "cheap"):
        code, out = run("order", plan_of(game), "core-loop", "--tier", tier)
        assert code == 0, out
        texts[out["data"]["guide"]] = out["data"]["order"]
    assert set(texts) == {"open", "standard", "closed"}
    job = task(plan_of(game), "core-loop")
    for text in texts.values():
        for needed in (*job["owns"], *job["skills"], ".forjia/reports/core-loop",
                       "orchestrate.py verify", *(a.replace(
                           "<skills>", task_accept.SKILLS.as_posix()) for a in job["accept"])):
            assert needed in text
        said = text.replace(task_accept.SKILLS.as_posix(), "").lower()
        assert "claude" not in said and "gpt" not in said
    steps = texts["closed"].split("## Steps")[1]
    places = [steps.index(f"Load the skill `{s}`") for s in job["skills"]]
    assert places == sorted(places)
    assert "## Steps" not in texts["open"] and "## Steps" not in texts["standard"]


@pytest.mark.parametrize("tier", ["strong", "fast", "cheap"])
def test_a_fix_round_loads_only_the_skills_its_fixes_need(game, tier):
    put(plan_of(game), "core-loop", "todo", attempts=1, notes=["reviewer: the jump is late"])
    text = run("order", plan_of(game), "core-loop", "--tier", tier)[1]["data"]["order"]
    assert "Load a skill only when a fix needs it" in text and "the jump is late" in text
    assert "Load the skill `" not in text and "Load the skills in order" not in text
    assert '"cause"' in text and "## Accept" in text


def test_a_work_order_names_scripts_by_a_path_that_can_be_pasted():
    line = "run python <skills>/a/scripts/b.py x.json exits 0."
    full = work_order.real_paths
    assert "python /opt/skills/a/scripts/b.py x.json" in full(line, Path("/opt/skills"))
    assert '"/my games/a/scripts/b.py" x.json' in full(line, Path("/my games"))


def test_a_brief_with_an_unknown_guidance_is_refused(tmp_path):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief_of(SCOPE) | {"guidance": "strict"}), encoding="utf-8")
    code, out = run("check-brief", path)
    assert code == 1 and any("'guidance' must be" in p for p in out["data"]["problems"])


# ---------------------------------------------------------------- dispatch


def test_every_step_of_a_task_names_the_subagent_that_does_it(game):
    code, out = run("next", plan_of(game), "--max", "4")
    assert code == 0 and out["data"]["batch"]
    for item in out["data"]["batch"]:
        assert f"{item['id']} -> game-{item['role']}" in out["next"]
    assert "all in one message" in out["next"]
    first = out["data"]["batch"][0]
    code, out = run("set", plan_of(game), first["id"], "doing")
    assert code == 0 and f"game-{first['role']}" in out["next"]
    code, out = run("order", plan_of(game), first["id"])
    assert code == 0 and f"For the subagent `game-{first['role']}`" in out["data"]["order"]
    plain = subprocess.run([sys.executable, str(SCRIPT), "next", str(plan_of(game))],
                           capture_output=True, text=True, encoding="utf-8")
    assert "next: start one subagent per task" in plain.stdout  # also without --json


def test_a_phase_stop_is_never_given_to_a_subagent():
    assert work_order.dispatch([{"id": "ask-design", "role": "orchestrator"}]) is None
    assert work_order.dispatch([]) is None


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


def test_two_running_tasks_never_share_a_path(game):
    add(game)
    row = {"id": "other", "phase": "design", "role": "audio", "title": "Other",
           "owns": ["extra/sub/"], "accept": ["a capture"]}
    assert run("add", plan_of(game), "--task", json.dumps(row))[0] == 0
    code, out = run("set", plan_of(game), "other", "doing")
    assert code == 2 and "extra is in doing" in out["summary"]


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


def test_a_new_folder_of_the_task_is_not_a_strangers_file(game):
    subprocess.run(["git", "init", "-q"], cwd=game, check=True)
    write(game, "src/audio/loop.js")
    write(game, "src/other/x.js")
    row = {"owns": ["src/audio/"], "status": "doing"}
    assert task_report.strangers({"tasks": [row]}, row, game)[0].endswith(": src/other/x.js")


def test_the_files_of_a_running_task_and_the_installed_skills_are_no_strangers(game):
    subprocess.run(["git", "init", "-q"], cwd=game, check=True)
    for path in ("src/audio/a.js", "src/ui/b.js", "src/vfx/c.js", ".claude/skills/verify/SKILL.md"):
        write(game, path)
    row, ui, vfx = ({"owns": [f"src/{name}/"], "status": status} for name, status in
                    (("audio", "doing"), ("ui", "review"), ("vfx", "done")))
    found = task_report.strangers({"tasks": [row, ui, vfx]}, row, game)
    assert found[0].endswith(": src/vfx/c.js")


# ---------------------------------------------------------------- work outside the owned paths


def test_a_granted_path_passes_the_report_and_its_reason_is_kept(game):
    add(game)
    write(game, "shared/helper.js")
    good_report(game, changed=["shared/helper.js"])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 1 and "`grant PLAN extra shared/helper.js" in " ".join(out["data"]["problems"])
    code, out = run("grant", plan_of(game), "extra", "shared/helper.js", "--note", "one caller")
    assert code == 0, out
    row = task(plan_of(game), "extra")
    assert row["owns"] == ["extra/", "shared/helper.js"]
    assert row["granted"] == [{"path": "shared/helper.js", "why": "one caller"}]
    assert row["notes"] == ["granted shared/helper.js: one caller"]
    assert run("verify", plan_of(game), "extra")[0] == 0
    before = plan_of(game).read_text(encoding="utf-8")
    assert run("grant", plan_of(game), "extra", "extra/a.js", "--note", "again")[0] == 0
    assert plan_of(game).read_text(encoding="utf-8") == before  # it owned that already


@pytest.mark.parametrize("path, note, said", [
    ("../out.js", "why", "relative path inside"),
    (".git/config", "why", "never granted"),
    ("sub/.Git./hooks/pre-commit", "why", "never granted"),
    (".forjia/plan.json", "why", "never granted"),
    ("shared/helper.js", " ", "needs its reason"),
    ("neighbour/a.js", "why", "neighbour is in doing and owns"),
])
def test_a_grant_is_refused_without_reason_or_over_running_work(game, path, note, said):
    add(game)
    add(game, id="neighbour", owns=["neighbour/"])
    code, out = run("grant", plan_of(game), "extra", path, "--note", note)
    assert code == 2 and said in json.dumps(out), out
    assert task(plan_of(game), "extra")["owns"] == ["extra/"]


def test_a_request_never_opens_the_repository_or_the_evidence(game):
    add(game)
    run("add", plan_of(game), "--task", json.dumps({
        "id": "sheet", "phase": "design", "role": "ui", "title": "sheet", "accept": ["a capture"],
        "owns": [".forjia/sheet/"]}))
    for path in (".git/config", ".forjia/sheet/a.json"):
        write(game, path)
    good_report(game, requests=[
        {"task": "core-loop", "path": ".git/config", "change": "another remote"},
        {"task": "core-loop", "path": ".forjia/plan.json", "change": "mark it done"},
        {"path": ".git/config", "change": "to nobody"},
        {"task": "sheet", "path": ".forjia/sheet/a.json", "change": "wider"}])
    before = task(plan_of(game), "core-loop")
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 0 and out["data"]["requests_given"] == {"sheet": 1}, out
    assert " ".join(out["warnings"]).count("no request may change .") == 3
    assert task(plan_of(game), "core-loop") == before
    assert "granted" not in task(plan_of(game), "sheet")


def test_a_finished_task_is_never_granted_more(game):
    add(game)
    put(plan_of(game), "extra", "done")
    code, out = run("grant", plan_of(game), "extra", "shared/a.js", "--note", "why")
    assert code == 2 and "add a task" in json.dumps(out)


def test_a_request_about_finished_work_goes_to_the_task_that_joins_the_game(game):
    """A finished asset asks for a line in a file whose owner is done: nobody else would do it."""
    add(game)
    add(game, id="owner", owns=["owner/"])
    put(plan_of(game), "owner", "done")
    write(game, "owner/loader.js")
    good_report(game, requests=[{"path": "owner/loader.js", "change": "load the new files"},
                                {"path": "owner/ghost.js", "change": "a file nobody made"}])
    code, out = run("set", plan_of(game), "extra", "review")
    assert code == 0 and out["data"]["requests_given"] == {"integration": 1}, out
    joins = task(plan_of(game), "integration")
    assert "owner/loader.js" in joins["owns"] and "owner/ghost.js" not in joins["owns"]
    assert any("owner/ghost.js" in w for w in out["warnings"])


def test_the_integration_shows_every_finished_asset(game):
    lines = " ".join(task(plan_of(game), "integration")["accept"])
    assert "docs/assets.csv" in lines and "placeholder" in lines


# ---------------------------------------------------------------- what each judge reads


def test_a_line_left_to_the_reviewer_is_accepted_only_when_the_reviewer_proves_it(game):
    add(game)
    good_report(game, evidence=[{"accept": 2, "for": "reviewer", "why": "only fresh eyes can"}])
    assert run("set", plan_of(game), "extra", "review")[0] == 0
    order = run("order", plan_of(game), "extra", "--for", "reviewer")[1]["data"]["order"]
    assert "left accept 2 to you: only fresh eyes can" in order
    code, out = verdict(game, "reviewer", accept())
    assert code == 2 and "left accept 2 to you" in json.dumps(out)
    assert verdict(game, "guardian", accept())[0] == 0  # it is not the guardian's line
    answer = {**accept(), "evidence": ["Accept 2: opened the capture, it shows the part"]}
    assert verdict(game, "reviewer", answer)[0] == 0


@pytest.mark.parametrize("row, said", [
    ({"accept": 2, "for": "reviewer"}, "say 'why'"),
    ({"accept": 1, "for": "reviewer", "why": "x"}, "not a line the worker proves"),
])
def test_a_line_is_left_open_only_with_a_reason_and_never_a_command(game, row, said):
    add(game)
    good_report(game, evidence=[row])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 1 and said in " ".join(out["data"]["problems"])


def test_the_first_order_of_the_guardian_carries_no_note_of_the_worker(game):
    add(game, notes=["the idea of the worker"])
    good_report(game)

    def order(judge):
        return run("order", plan_of(game), "extra", "--for", judge)[1]["data"]["order"]

    first = order("guardian")
    assert "the idea of the worker" not in first and "blind.md" in first
    assert "the idea of the worker" in order("reviewer")
    plan = load(plan_of(game))
    next(t for t in plan["tasks"] if t["id"] == "extra")["attempts"] = 1
    plan_of(game).write_text(json.dumps(plan), encoding="utf-8")
    assert "the idea of the worker" in order("guardian")


# ---------------------------------------------------------------- the lines of the plan


def test_every_review_gate_the_plan_asks_for_exists():
    template = json.loads(plan_files.TEMPLATE.read_text(encoding="utf-8"))
    skills = SCRIPT.parents[2]
    for row in template["tasks"]:
        for line in row["accept"]:
            text = line if isinstance(line, str) else line["text"]
            named = re.match(r"([a-z0-9-]+) review gate passes", text)
            if named:
                page = (skills / named[1] / "SKILL.md").read_text(encoding="utf-8")
                assert "\n## Review gate" in page, (row["id"], named[1])


def test_a_screen_task_is_judged_on_its_own_screens_and_dialogue_before_the_wiring(game):
    template = json.loads(plan_files.TEMPLATE.read_text(encoding="utf-8"))
    rows = {t["id"]: json.dumps(t["accept"]) for t in template["tasks"]}
    for tid in ("hud", "menus", "touch-controls"):
        assert "check_platform.py" in rows[tid] and "--screens" in rows[tid], tid
    assert "test scene of its own" in rows["dialogue"]


def test_the_order_says_how_to_report_what_is_not_plain_work(game):
    """A removed file, a line only a judge can score and a path the plan has not granted yet."""
    add(game, accept=["a capture of the extra part", "forjia review visual-verdict "
                      ".forjia/visual/extra/review.json exits 0: judged against the concept art"])
    text = run("order", plan_of(game), "extra")[1]["data"]["order"]
    assert '"deleted": []' in text and "until the plan holds its `grant`" in text
    assert "2. forjia review visual-verdict" in text and "a judge scores it after your work" in text
    write(game, "other/old.txt")
    code, out = run("grant", plan_of(game), "extra", "other/old.txt", "--note", "it is replaced")
    assert code == 0, out
    (game / "other/old.txt").unlink()
    evidence = [{"accept": 1, "artifact": "extra/debt.md", "passed": True}]
    good_report(game, evidence=evidence, changed=["other/old.txt"])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 1 and "goes in 'deleted'" in out["data"]["problems"][0], out
    good_report(game, evidence=evidence, deleted=["other/old.txt"])
    code, out = run("verify", plan_of(game), "extra")
    assert code == 0, out


def test_paths_the_notes_name_are_asked_for_before_the_work_not_after_it(game):
    ask = "request from other: old/part.js: delete it. See docs/style.md, not extra/a.js"
    add(game, notes=[ask, "see https://example.com/pages/a.html and .forjia/evidence/other/b.png"])
    put(plan_of(game), "extra", "todo")
    code, out = run("set", plan_of(game), "extra", "doing")
    said = " ".join(out["warnings"])
    assert code == 0 and "old/part.js, docs/style.md. When" in said and "grant PLAN extra" in said
    text = run("order", plan_of(game), "extra")[1]["data"]["order"]
    assert "paths you do not own: `old/part.js`, `docs/style.md`." in text
    assert run("grant", plan_of(game), "extra", "old/part.js", "--note", "replaced")[0] == 0
    text = run("order", plan_of(game), "extra")[1]["data"]["order"]
    assert "paths you do not own: `docs/style.md`." in text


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


# ---------------------------------------------------------------- an early start


def joining(game):
    """A task that joins the work of `extra`, which is in review."""
    add(game)
    row = {"id": "joined", "phase": "design", "role": "programmer", "title": "Joined",
           "owns": ["joined/"], "accept": ["a capture"], "depends": ["extra"]}
    assert run("add", plan_of(game), "--task", json.dumps(row))[0] == 0
    return plan_of(game)


def test_a_task_starts_early_only_on_work_that_is_with_its_judges(game):
    plan = joining(game)
    assert "joined" not in run("next", plan)[1]["data"]["early"]
    assert run("set", plan, "joined", "doing", "--early")[0] == 2  # extra is still being built
    good_report(game)
    assert run("set", plan, "extra", "review")[0] == 0
    assert "joined" in run("next", plan)[1]["data"]["early"]
    code, out = run("set", plan, "joined", "doing")
    assert code == 2 and "--early" in out["summary"]
    assert run("set", plan, "joined", "todo", "--early")[0] == 2
    assert run("set", plan, "joined", "doing", "--early")[0] == 0
    assert task(plan, "joined")["early"] == ["extra"]


def test_an_early_task_is_done_only_after_what_it_was_built_on(game):
    plan = joining(game)
    good_report(game)
    assert run("set", plan, "extra", "review")[0] == 0
    assert run("set", plan, "joined", "doing", "--early")[0] == 0
    put(plan, "joined", "review")
    assert verdict(game, "reviewer", {**accept("joined"), "evidence": ["ran it"]}, "joined")[0] == 0
    code, out = run("set", plan, "joined", "done")
    assert code == 1 and "until extra finished" in " ".join(out["data"]["problems"])
    # what it was built on goes back: it is told, and its judges look again
    assert run("set", plan, "extra", "todo", "--note", "too loud")[0] == 0
    row = task(plan, "joined")
    assert "verdicts" not in row and "went back to its worker" in row["notes"][-1]
    put(plan, "extra", "done")
    assert "has not judged" in json.dumps(run("set", plan, "joined", "done")[1])
    assert verdict(game, "reviewer", {**accept("joined"), "evidence": ["ran it"]}, "joined")[0] == 0
    assert run("set", plan, "joined", "done")[0] == 0


def test_nothing_starts_early_past_the_fun_gate_or_for_a_phase_stop():
    def row(tid, phase, role, status, depends=()):
        return {"id": tid, "phase": phase, "role": role, "status": status, "owns": [tid + "/"],
                "depends": list(depends)}
    gate_row = row("fun", "fun-gate", "qa", "review")
    built = row("built", "design", "artist", "review")
    later = row("later", "production", "artist", "todo", ["fun"])
    stop = row("ask", "design", "orchestrator", "todo", ["built"])
    fine = row("fine", "design", "artist", "todo", ["built"])
    assert plan_schedule.early({"tasks": [gate_row, built, later, stop, fine]}) == ["fine"]


# ---------------------------------------------------------------- who judged


ANSWERS = ".forjia/judge-answers.jsonl"
FUN_LINE = ("python <skills>/fun-review/scripts/fun_review.py verdict .forjia/fun/review.json "
            "exits 0")


def host(root, *rows):
    """What `forjia flow hook` keeps in a program that shows its subagents' answers."""
    now = plan_files.now()
    lines = [json.dumps({"at": now, "agent": "claude-code", **row}) for row in rows]
    write(root, ANSWERS, "\n".join([*lines, json.dumps({"kind": "asked", "at": now,
                                                       "agent": "claude-code"})]) + "\n")


def judged(answer, judge="reviewer", **more):
    return {"kind": "answer", "id": "a1", "judge": judge, "answer": answer, **more}


def test_a_verdict_nobody_gave_is_refused_where_the_program_shows_the_judges(game):
    in_review(game, role="qa")
    host(game)
    code, out = verdict(game, "reviewer", accept())
    assert code == 2 and "no `game-reviewer` subagent answered about extra" in out["summary"]
    for other in (judged(accept("menus")), judged(accept(), "guardian"),
                  judged(accept(), at="2020-01-01T00:00:00Z")):  # an answer about another round
        host(game, other)
        assert verdict(game, "reviewer", accept())[0] == 2
    assert "verdicts" not in task(plan_of(game), "extra")


def test_the_judges_own_answer_is_recorded_whatever_text_is_given(game):
    in_review(game, role="qa")
    fix = {**accept(), "verdict": "fix", "fixes": [blocker("the capture shows nothing")]}
    host(game, judged(fix))
    code, out = verdict(game, "reviewer", accept())
    assert code == 0 and out["data"]["verdicts"]["reviewer"]["verdict"] == "fix"
    assert out["warnings"] == []
    assert task(plan_of(game), "extra")["verdicts"]["reviewer"]["proof"]["id"] == "a1"


def test_where_no_program_shows_the_judges_the_verdict_says_it_is_unproven(game):
    in_review(game, role="qa")
    code, out = verdict(game, "reviewer", accept())
    assert code == 0 and "no proof" in out["warnings"][0]
    plan = load(plan_of(game))
    row = task(plan_of(game), "extra")
    broken, warned = judge_proof.problems(game, plan, [row])
    assert broken == [] and "extra (reviewer)" in warned[0]


def test_a_judge_whose_answer_could_not_be_read_leaves_the_verdict_unproven(game):
    in_review(game, role="qa")
    host(game, {"kind": "unread", "id": "a1", "judge": "guardian"})
    assert verdict(game, "reviewer", accept())[0] == 2  # that was the other judge
    host(game, {"kind": "unread", "id": "a1", "judge": "reviewer"})
    code, out = verdict(game, "reviewer", accept())
    assert code == 0 and "no proof" in out["warnings"][0]


def test_a_verdict_changed_after_the_judge_gave_it_blocks_the_delivery(game):
    in_review(game, role="qa")
    fix = {**accept(), "verdict": "fix", "fixes": [blocker("the capture shows nothing")]}
    host(game, judged(fix))
    assert verdict(game, "reviewer", fix)[0] == 0
    plan, row = load(plan_of(game)), task(plan_of(game), "extra")
    assert judge_proof.problems(game, plan, [row]) == ([], [])
    row["verdicts"]["reviewer"]["verdict"] = "accept"
    assert "it said fix" in judge_proof.problems(game, plan, [row])[0][0]
    (game / ANSWERS).unlink()
    assert "judge it again" in judge_proof.problems(game, plan, [row])[0][0]


def test_the_fun_scores_are_the_ones_the_judge_gave(game):
    add(game, role="qa")
    plan = load(plan_of(game))
    row = next(t for t in plan["tasks"] if t["id"] == "extra")
    row.update(status="review", accept=[*row["accept"], FUN_LINE])
    (plan_of(game)).write_text(json.dumps(plan), encoding="utf-8")
    order = run("order", plan_of(game), "extra", "--for", "reviewer")[1]["data"]["order"]
    assert "add `fun`" in order
    review = {"scores": {"feel": {"score": 3}, "variety": {"score": "n/a"}}}
    write(game, ".forjia/fun/review.json", review)
    for fun in ({}, {"fun": {}}, {"fun": {"feel": 4, "variety": "n/a"}}):
        code, out = verdict(game, "reviewer", {**accept(), **fun})
        assert code == 2 and "'fun' must hold" in out["summary"]
    right = {**accept(), "fun": {"feel": 3, "variety": "n/a"}}
    assert verdict(game, "reviewer", right)[0] == 0
    plan, row = load(plan_of(game)), task(plan_of(game), "extra")
    assert judge_proof.problems(game, plan, [row])[0] == []
    review["scores"]["feel"]["score"] = 4  # raised after the judge left
    write(game, ".forjia/fun/review.json", review)
    assert "not the ones a judge gave" in judge_proof.problems(game, plan, [row])[0][0]


def test_the_orchestrator_hands_out_a_command_and_never_the_text_of_an_order(game):
    """An order read by the orchestrator is written again and stays in its context to the end."""
    order = work_order
    job = task(plan_of(game), "core-loop")
    said = order.dispatch([job], "p.json")
    assert "order p.json ID --host <host>" in said and "autonomy-contract.md" in said
    assert "Do not run `order` here" in said and job["accept"][0] not in said
    said = order.judging(job, ["reviewer", "guardian"], "p.json")
    for judge in ("reviewer", "guardian"):
        assert f"order p.json core-loop --for {judge}" in said
    text = run("order", plan_of(game), "core-loop")[1]["data"]["order"]
    assert "forjia project context --task core-loop" in text and "forjia skills read" in text


def test_the_guardian_reads_the_notes_without_opening_the_plan(game):
    add(game, notes=["the idea of the worker"])
    good_report(game)
    first = run("order", plan_of(game), "extra", "--for", "guardian")[1]["data"]["order"]
    assert f"orchestrate.py notes {plan_of(game)} extra" in first.replace('"', "")
    code, out = run("notes", plan_of(game), "extra")
    assert code == 0 and out["data"]["notes"] == ["the idea of the worker"]


def test_the_rules_only_the_orchestrator_acts_on_stay_in_its_own_file():
    pages = Path(task_accept.SKILLS) / "game-orchestrator/references"
    contract = (pages / "autonomy-contract.md").read_text(encoding="utf-8")
    rules = (pages / "run-rules.md").read_text(encoding="utf-8")
    for title in ("Tokens", "Blockers", "Milestones", "Scope", "The delivery gate",
                  "The enforced flow"):
        assert f"## {title}\n" in rules and f"## {title}\n" not in contract
    assert "Never write your own check script" in contract
    skill = (Path(task_accept.SKILLS) / "game-orchestrator/SKILL.md").read_text(encoding="utf-8")
    assert "references/run-rules.md" in skill
