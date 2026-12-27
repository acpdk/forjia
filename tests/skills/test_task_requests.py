"""Work outside the paths a task owns, and work that starts before what it was built on is done."""

import json
import subprocess

import plan_schedule
import pytest
import task_report
from gate_runs import SCOPE, accept, add, good_report, plan_of, project, verdict, write
from plan_runs import brief_of, put, run, task


@pytest.fixture
def game(tmp_path):
    """A project whose plan was made by `init`, so its checks are enforced."""
    return project(tmp_path, {**brief_of(SCOPE), "scope": "indie"})


def test_two_running_tasks_never_share_a_path(game):
    add(game)
    row = {"id": "other", "phase": "design", "role": "audio", "title": "Other",
           "owns": ["extra/sub/"], "accept": ["a capture"]}
    assert run("add", plan_of(game), "--task", json.dumps(row))[0] == 0
    code, out = run("set", plan_of(game), "other", "doing")
    assert code == 2 and "extra is in doing" in out["summary"]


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
