"""Tests for skills/viability-check: the limits told at the kickoff are on record and answered."""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from plan_brief import brief_problems
from plan_runs import brief_of, init, load, run

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/viability-check/scripts/check_viability.py"


def row(verdict="conditional", **changes):
    offer = {"conditional": "needs", "unproven": "test"}.get(verdict, "instead")
    return {"about": "multiplayer", "ask": "what they asked", "verdict": verdict,
            "why": "the fact it rests on", offer: "the way forward", "decided": "changed",
            "words": "what they answered"} | changes


def check(tmp_path, *rows, online=False, **changes):
    brief = {"content": {"multiplayer": "online" if online else "none"},
             "viability": list(rows)} | changes
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    done = subprocess.run([sys.executable, str(SCRIPT), str(path), "--json"],
                          capture_output=True, text=True, encoding="utf-8", check=False)
    return done.returncode, "\n".join(json.loads(done.stdout).get("problems", []))


@pytest.mark.parametrize("verdict, offer", [
    ("conditional", "needs"), ("unproven", "test"), ("oversized", "instead"),
    ("conflicting", "instead"), ("impossible", "instead")])
def test_a_limit_comes_with_a_way_forward(tmp_path, verdict, offer):
    assert check(tmp_path, row(verdict)) == (0, "")
    code, found = check(tmp_path, row(verdict, **{offer: "<what to write here>"}))
    assert code == 1 and f"needs '{offer}'" in found


def test_the_person_answers_every_limit(tmp_path):
    code, found = check(tmp_path, row(decided=None, words=" "))
    assert code == 1 and "ask them" in found and "'words'" in found


def test_they_may_keep_anything_but_the_impossible(tmp_path):
    for verdict in ("conditional", "unproven", "oversized", "conflicting"):
        assert check(tmp_path, row(verdict, decided="kept"))[0] == 0
    code, found = check(tmp_path, row("impossible", decided="kept"))
    assert code == 1 and "never 'kept'" in found


def test_what_always_carries_weight_needs_its_row(tmp_path):
    assert check(tmp_path)[0] == 0  # nothing heavy was asked
    code, found = check(tmp_path, online=True, scope="aaa", visual_target="aaa")
    assert code == 1
    assert all(f"'{key}'" in found for key in ("multiplayer", "scope", "visual_target"))
    fine = {"about": "multiplayer", "ask": "a", "verdict": "viable", "why": "their server exists"}
    assert check(tmp_path, fine, online=True)[0] == 0


def test_a_new_brief_says_that_its_asks_were_judged(tmp_path):
    brief = brief_of()
    del brief["viability"]
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief), encoding="utf-8")
    for command in (("check-brief", path), ("init", "--brief", path, "--out", tmp_path / "p.json")):
        code, out = run(*command)
        assert code == 1 and "'viability'" in "\n".join(out["data"]["problems"])
    assert brief_problems(brief) == []  # a run from before the field can still go on


def test_the_report_says_what_was_told_and_what_was_true(tmp_path):
    brief = brief_of()
    brief["viability"] = [row(result="two players met"), row(decided="kept", ask="another ask")]
    path, plan = init(tmp_path, brief)
    run("report", plan, "--brief", path, "--decisions", tmp_path / "none.json",
        "--out", tmp_path / "report.md")
    report = (tmp_path / "report.md").read_text(encoding="utf-8")
    assert "## What I told you before starting" in report
    assert "Changed to: the way forward. Result: two players met" in report
    assert "another ask" in report and "You kept it" in report


def test_the_final_review_goes_back_to_each_limit(tmp_path):
    _, plan = init(tmp_path, brief_of())
    final = next(t for t in load(plan)["tasks"] if t["id"] == "final-review")
    assert "viability" in json.dumps(final["accept"])


@pytest.mark.parametrize("path", [
    "skills/gamedev-start/SKILL.md", "skills/gamedev-start/assets/reading-the-prompt.md",
    "skills/gamedev-router/SKILL.md", "skills/gamedev-method/SKILL.md",
    "skills/decision-cards/SKILL.md", "skills/game-orchestrator/references/autonomy-contract.md",
    "src/forjia/install/instructions.py"])
def test_every_way_in_judges_the_ask(path):
    assert "viability-check" in (ROOT / path).read_text(encoding="utf-8")
