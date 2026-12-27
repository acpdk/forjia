"""A task that writes what characters say reaches its judges only after a reader who saw nothing but
the text understood it: the plan, the gate and the orders of game-orchestrator."""

import json
import subprocess
import sys

import cold_gate
import pytest
import run_models
import task_accept
import work_order
from gate_runs import SCOPE, plan_of, project, verdict, write
from plan_runs import SCRIPT, brief_of, put, run
from story_reviews import answer, scored, written
from test_plan_fits_together import EVALS, tasks_of

NARRATIVE = "python <skills>/narrative-review/scripts/narrative_review.py"
EXPORT = f"{NARRATIVE} export talk/ --writer game-designer exits 0: every line has its meaning"
VERDICT = f"{NARRATIVE} verdict .forjia/narrative/review.json exits 0"
PAGE = ".forjia/narrative/cold-read.md"
ROWS = ["a.1,bo,One line.,MEANT-ONE", "a.2,di,Another line.,MEANT-TWO"]
SCENES = ["a,1,Bo and Di at a door.,KNOWN-BEFORE,PURPOSE-HERE"]


@pytest.fixture
def game(tmp_path):
    """A project whose plan was made by `init`, so its checks are enforced."""
    return project(tmp_path, {**brief_of(SCOPE), "scope": "indie"})


@pytest.fixture
def small(tmp_path):
    """The same at jam scope: joined tasks and one judge."""
    return project(tmp_path, brief_of(SCOPE))


def order(root, tid="talk", who="reader"):
    return run("order", plan_of(root), tid, "--for", who)


def read_by(root, given, tid="talk"):
    return verdict(root, "reader", given, tid)


def talking(root, accept=(EXPORT, VERDICT), role="programmer"):
    """A task in `doing` whose worker wrote a conversation and its report."""
    row = {"id": "talk", "phase": "design", "role": role, "title": "Talk", "owns": ["talk/"],
           "skills": ["dialogue-writing"], "accept": list(accept)}
    assert run("add", plan_of(root), "--task", json.dumps(row))[0] == 0
    put(plan_of(root), "talk", "doing")
    written(root, ROWS, SCENES).rename(root / "talk")
    write(root, ".forjia/reports/talk.json",
          {"task": "talk", "result": "ready_for_review", "changed": ["talk/lines.csv"],
           "evidence": [], "decisions": [], "requests": [], "problems": []})


def test_a_conversation_reaches_no_judge_before_somebody_read_it_cold(game):
    talking(game)
    code, out = run("set", plan_of(game), "talk", "review")
    assert code == 1 and out["summary"].startswith("talk stays doing")
    assert "nobody has read" in out["data"]["problems"][0]
    assert "--for reader" in out["next"] and "strong tier" in out["next"]
    code, out = order(game)
    page = out["data"]["order"]
    assert code == 0 and page == (game / PAGE).read_text(encoding="utf-8")
    assert "One line." in page
    for hidden in ("MEANT", "KNOWN", "PURPOSE", "talk", "a.1", ".forjia"):
        assert hidden not in page, hidden

    given = answer(game / PAGE, l1_2={"says": "unclear: another of what"})
    code, out = read_by(game, given)
    assert code == 1 and out["data"]["problems"] == ["a.2: says unclear: another of what"]
    assert "same worker" in out["next"]
    code, out = run("verify", plan_of(game), "talk")  # the worker sees it too
    assert code == 1 and "a.2: says unclear" in out["data"]["problems"][0]
    assert run("set", plan_of(game), "talk", "review")[0] == 1

    lines = game / "talk/lines.csv"
    lines.write_text(lines.read_text(encoding="utf-8").replace("Another line", "Two"),
                     encoding="utf-8")
    assert run("verify", plan_of(game), "talk")[0] == 0  # new words: a new reader answers for them
    assert "nobody has read" in run("set", plan_of(game), "talk",
                                    "review")[1]["data"]["problems"][0]
    code, out = read_by(game, answer(game / PAGE))
    assert code == 0 and out["next"] == "set talk review"
    code, out = run("set", plan_of(game), "talk", "review")
    assert code == 0 and out["data"]["task"]["attempts"] == 0  # reading costs no review round


def test_the_writer_never_answers_for_the_reader(game):
    talking(game)
    run("verify", plan_of(game), "talk")
    code, out = read_by(game, answer(game / PAGE, "game-designer"))
    assert code == 1 and "wrote the text" in out["data"]["problems"][0]
    assert "not kept" in out["next"]


def test_after_three_readers_the_scene_goes_back_to_its_plain_draft(game):
    talking(game)
    run("verify", plan_of(game), "talk")
    given = answer(game / PAGE, l1_1={"follows": False})
    said = [read_by(game, given)[1]["next"] for _ in range(3)]
    assert all("rewrites those lines" in s for s in said[:2])
    assert "3 readers did not follow this" in said[2] and "no voice on top" in said[2]


def test_a_plan_made_before_the_export_line_still_owes_the_cold_read(game):
    talking(game, accept=[VERDICT])
    code, out = run("set", plan_of(game), "talk", "review")
    assert code == 1 and "export" in out["data"]["problems"][0]


def test_only_a_task_that_writes_conversations_has_a_reader(game):
    talking(game, accept=[f"{NARRATIVE} export talk/ --writer w exits 0"])
    code, out = order(game)
    assert code == 2 and "writes no conversation" in out["summary"]
    assert run("set", plan_of(game), "talk", "review")[0] == 0


def test_the_judge_reads_what_was_understood_before_the_story(game):
    talking(game)
    run("verify", plan_of(game), "talk")
    read_by(game, answer(game / PAGE))
    assert run("set", plan_of(game), "talk", "review")[0] == 0
    text = order(game, who="reviewer")[1]["data"]["order"]
    places = [text.index(w) for w in ("prepare talk/ --out .forjia/narrative/review.json",
                                      "comparison.md", "`sense` and `language`", "Report:")]
    assert places == sorted(places)

    good = {"task": "talk", "verdict": "accept", "evidence": ["read"], "fixes": [], "notes": []}
    assert verdict(game, "reviewer", good, "talk")[0] == 0
    code, out = run("set", plan_of(game), "talk", "done")
    assert code == 1 and "verdict" in out["data"]["problems"][0]  # nobody compared or scored
    tool = SCRIPT.parents[2] / "narrative-review/scripts/narrative_review.py"
    subprocess.run([sys.executable, tool, "prepare", "talk/"], cwd=game, check=True,
                   capture_output=True)
    scored(game / ".forjia/narrative/review.json")
    code, out = run("set", plan_of(game), "talk", "done")
    assert code == 0, out


def test_the_only_judge_of_a_small_game_reads_it_after_its_blind_list(small):
    talking(small, role="designer")
    text = order(small, who="guardian")[1]["data"]["order"]
    places = [text.index(w) for w in ("blind.md` first", "comparison.md",
                                      "`sense` and `language`")]
    assert places == sorted(places)
    assert "After `blind.md` and before the report" in text
    assert "and only after it open `.forjia/reports/talk.json`" in text


@pytest.mark.parametrize("path", EVALS, ids=lambda p: p.stem)
def test_every_task_that_writes_lines_owes_the_cold_read_and_the_verdict(path):
    brief = json.loads(path.read_text(encoding="utf-8"))
    brief["content"] = {**brief["content"], "narrative": True, "cinematics": "short"}
    tasks = [t for t in tasks_of(brief).values()
             if work_order.run_models.writes_text(t)]
    assert tasks
    cold = cold_gate
    for task in tasks:
        assert cold.page_of(task).as_posix() == PAGE, task["id"]
        assert cold.tables_of(task).endswith("cinematics/") and "dialogue/" in cold.tables_of(task)
        named = [c[2] for line in task["accept"] for c in task_accept.commands(line)
                 if c[0].endswith("narrative_review.py") and len(c) > 2]
        assert len(named) == len(set(named)), "a joined task asks for each command once"
        assert "narrative-review" not in task["skills"]  # the writer never judges its own lines


def test_the_model_that_writes_or_judges_text_is_never_a_weak_one():
    plan = {"budget": "min"}
    task = {"role": "artist", "attempts": 0, "skills": ["cutscene-script"]}
    assert "strong tier" in run_models.guide_of(plan, task, "claude-code")[1]
    assert "fast tier" in run_models.guide_of(plan, {**task, "skills": []}, "claude-code")[1]
    for budget in ("min", "balanced", "max"):
        roles = run_models.role_models({"budget": budget})["roles"]
        assert roles["reader"]["tier"] in ("strong", "strongest"), budget


def test_the_plan_says_who_writes_and_reads_the_text_when_it_starts(game):
    talking(game)
    put(plan_of(game), "talk", "todo")
    code, out = run("set", plan_of(game), "talk", "doing")
    assert code == 0 and "strong tier or better in every budget" in out["next"]
    assert "strong tier" not in run("next", plan_of(game))[1]["next"]


def test_a_game_whose_scenes_say_nothing_needs_no_reader(game):
    talking(game)
    (game / "talk/lines.csv").write_text("id,speaker,text,meaning\n", encoding="utf-8")
    code, out = run("set", plan_of(game), "talk", "review")
    assert code == 0, out
    good = {"task": "talk", "verdict": "accept", "evidence": ["read"], "fixes": [], "notes": []}
    verdict(game, "reviewer", good, "talk")
    assert run("set", plan_of(game), "talk", "done")[0] == 0
