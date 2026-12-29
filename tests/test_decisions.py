"""A decision is never lost: a change replaces the old choice, and the person's answer stands."""

import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

from forjia.flow import hooks
from forjia.project.decisions import in_force

ROOT = Path(__file__).resolve().parents[1]
CHECK = ROOT / "skills/decision-cards/scripts/check_decisions.py"
SCRIPTS = ROOT / "skills/game-orchestrator/scripts"
ONE, TWO = {"id": "level-01"}, {"id": "level-02"}


@pytest.fixture
def script(monkeypatch):
    monkeypatch.syspath_prepend(str(SCRIPTS))
    return importlib.import_module("decision_log")


def row(question="Q?", choice="A", **more):
    return {"date": "2026-01-01", "skill": "s", "question": question, "choice": choice,
            "reason": "r", **more}


def save(root, log):
    path = root / ".forjia/decisions.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(log), encoding="utf-8")
    return path


def load(root):
    return json.loads((root / ".forjia/decisions.json").read_text(encoding="utf-8"))


def test_a_later_choice_of_the_same_task_replaces_the_earlier_one(tmp_path, script):
    for choice, new in (("A", 1), ("A", 0), ("B", 1), ("A", 1)):
        assert script.record(tmp_path, ONE, {"decisions": [row(choice=choice)]}) == new
    log = load(tmp_path)
    assert [d["choice"] for d in log] == ["A", "B", "A"]
    assert [d.get("reopen", False) for d in log] == [False, True, True]
    assert script.current(log) == [log[2]]


def test_two_tasks_answer_the_same_question_each_for_itself(tmp_path, script):
    script.record(tmp_path, ONE, {"decisions": [row(choice="A")]})
    script.record(tmp_path, TWO, {"decisions": [row(choice="B")]})
    assert [(d["task"], d["choice"]) for d in script.current(load(tmp_path))] == [
        ("level-01", "A"), ("level-02", "B")]


def test_a_worker_cannot_decide_against_the_person(tmp_path, script):
    save(tmp_path, [row(choice="old", kickoff=True), row(choice="new", said=True, reopen=True)])
    other = {"decisions": [row(" q? ", "old", skill="another")]}
    found = script.against_the_person(tmp_path, ONE, other)
    assert len(found) == 1 and '"new"' in found[0]
    assert script.against_the_person(tmp_path, ONE, {"decisions": [row(choice="New")]}) == []
    assert script.record(tmp_path, ONE, {"decisions": [row(choice="new")]}) == 0


LOGS = [
    ([row(choice="A", kickoff=True), row(choice="B", said=True, reopen=True)], ["B"]),
    ([row(choice="A", auto=True), row(choice="B", said=True, reopen=True)], ["B"]),
    ([row(choice="A", kickoff=True), row(choice="B", auto=True, reopen=True)], ["A"]),
    ([row(choice="A", auto=True, task="x"), row(choice="B", auto=True, task="y"),
      row(choice="C", said=True, reopen=True, task="y")], ["A", "C"]),
    ([row(choice="A", auto=True, task="x"), row(choice="B", said=True)], ["B"]),
    ([row(choice="A", auto=True), row(choice="B", auto=True)], ["A", "B"]),  # an older log
    ([row(choice="A", auto=True), row(choice="B", auto=True, reopen=True, skill="t")], ["A", "B"]),
    (["x", {}, {"question": ["q"], "choice": 1}], [None, 1]),
]


@pytest.mark.parametrize("log, choices", LOGS)
def test_both_readers_agree_on_what_is_in_force(script, log, choices):
    keep, replaced = in_force(log)
    assert [d.get("choice") for d in keep] == choices and keep == script.current(log)
    assert len(keep) + len(replaced) == sum(isinstance(d, dict) for d in log)


def test_the_context_gives_only_what_is_in_force(forjia):
    root = Path.cwd()
    (root / "game.yaml").write_text("game:\n  name: g\n", encoding="utf-8")
    save(root, [row(choice="first", kickoff=True), row(choice="second", said=True, reopen=True),
                row("Z?", "third", auto=True, task="level-02")])
    said = forjia("project", "context")[1]["data"]
    assert "second" in said["content"] and "first" not in said["content"]
    assert "(level-02) Z? -> third" in said["content"] and said["replaced"].startswith("1 ")
    full = forjia("project", "context", "--full")[1]["data"]["content"]
    assert full.index("## Replaced") < full.index("first")
    code, person = forjia("project", "context", "--person")
    text = person["data"]["content"]
    assert code == 0 and "second" in text and "first" not in text and "third" not in text
    assert forjia("project", "context", "--person", "--page", "9")[0] == 2


@pytest.mark.parametrize("log, code, said", [
    ([row(choice="A", kickoff=True), row(choice="B", auto=True)], 1, "their answer stands"),
    ([row(choice="A", kickoff=True), row(choice="a", auto=True)], 0, "ok"),
    ([row(choice="A", auto=True), row(choice="B", auto=True)], 0, "both are read as true"),
    ([row(choice="A", auto=True, task="x"), row(choice="B", auto=True, task="y")], 0, "ok"),
    ([row(choice="A", kickoff=True), row(choice="B", said=True)], 1, "asked again"),
    ([row(choice="A", kickoff=True), row(choice="B", said=True, reopen=True),
      row(choice="B", auto=True)], 0, "ok"),
])
def test_the_log_check_sees_a_contradiction(tmp_path, log, code, said):
    done = subprocess.run([sys.executable, str(CHECK), str(save(tmp_path, log)),
                           "--oneshot-since", "2026-01-01"], capture_output=True, text=True,
                          encoding="utf-8")
    assert (done.returncode, said in done.stdout) == (code, True), done.stdout
    assert said != "ok" or "warning" not in done.stdout


def test_a_judge_is_sent_to_what_the_person_decided(script):
    work_order = importlib.import_module("work_order")
    task = {"id": "t", "title": "T", "owns": [], "notes": [], "attempts": 0, "accept": ["a"],
            "skills": [], "role": "designer"}
    for plan, judge, sent in (({}, "reviewer", True), ({}, "guardian", False),
                              ({"judges": "one"}, "guardian", True)):
        text = work_order.judge_order(plan, task, judge, "PLAN")
        assert ("project context --person" in text) is sent


def test_the_hooks_ask_to_record_and_to_read_decisions(tmp_path):
    (tmp_path / "game.yaml").write_text("collaboration:\n  mode: guided\n", encoding="utf-8")
    event = json.dumps({"cwd": str(tmp_path), "prompt": "no"})
    for name, asked in (("UserPromptSubmit", '"said": true'),
                        ("SessionStart", "forjia project context")):
        answer = json.loads(hooks.run("claude-code", name, event)[0])
        assert asked in answer["hookSpecificOutput"]["additionalContext"]
