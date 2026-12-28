"""Who judged: a verdict counts when a judge gave it."""

import json

import judge_proof
import pytest
import work_order
from gate_runs import (
    ANSWERS,
    SCOPE,
    accept,
    add,
    blocker,
    host,
    in_review,
    plan_of,
    project,
    verdict,
    write,
)
from plan_runs import brief_of, load, run, task


@pytest.fixture
def game(tmp_path):
    """A project whose plan was made by `init`, so its checks are enforced."""
    return project(tmp_path, {**brief_of(SCOPE), "scope": "indie"})


FUN_LINE = ("python <skills>/fun-review/scripts/fun_review.py verdict .forjia/fun/review.json "
            "exits 0")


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
