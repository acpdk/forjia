"""Tests for skills/patent-check/scripts/check_patents.py."""

import json
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "skills/patent-check/scripts/check_patents.py"
TODAY = date.today().isoformat()


def part(in_game, how="the game does this"):
    return {"text": "a part of the claim", "in_game": in_game, "how": how}


def patent(*in_game, **changes):
    return {"number": "XX0000000", "url": "https://example.com/patent", "status": "in-force",
            "checked": TODAY,
            "claims": [{"claim": 1, "elements": [part(value) for value in in_game]}]} | changes


def feature(**changes):
    return {"id": "m1", "kind": "mechanic", "what": "the player does one thing and another changes",
            "searched": [{"where": "an office", "query": query, "date": TODAY}
                         for query in ("words", "a class")],
            "found": [], "decision": "clear"} | changes


def run(tmp_path, *features, args=()):
    path = tmp_path / "patents.json"
    path.write_text(json.dumps({"features": list(features)}), encoding="utf-8")
    done = subprocess.run([sys.executable, str(SCRIPT), str(path), *args, "--json"],
                          capture_output=True, text=True, encoding="utf-8", check=False)
    return done.returncode, json.loads(done.stdout)


def test_a_searched_feature_with_nothing_near_passes(tmp_path):
    code, report = run(tmp_path, feature(), args=["--release"])
    assert (code, report["problems"], report["warnings"]) == (0, [], [])


@pytest.mark.parametrize("decision", ["clear", "changed"])
def test_a_claim_met_in_full_needs_another_way(tmp_path, decision):
    other = {"what": "another mechanism", "keeps": "the same choice"}
    code, report = run(tmp_path, feature(found=[patent(True, True)], decision=decision,
                                         alternative=other))
    assert code == 1
    assert "find another way" in report["problems"][0]
    code, report = run(tmp_path, feature(found=[patent(True, False, False)], decision=decision,
                                         alternative=other))
    assert (code, report["warnings"]) == (0, [])


def test_one_claim_met_is_enough_and_one_part_apart_is_a_warning(tmp_path):
    two = patent(claims=[{"claim": 1, "elements": [part(False), part(True)]},
                         {"claim": 9, "elements": [part(True)]}])
    code, report = run(tmp_path, feature(found=[two]))
    assert code == 1
    assert ["claim 9" in line for line in report["problems"]] == [True]
    assert "equivalent" in report["warnings"][0]


@pytest.mark.parametrize("status", ["in-force", "pending"])
def test_the_claims_are_compared_not_the_abstract(tmp_path, status):
    code, report = run(tmp_path, feature(found=[patent(claims=[], status=status)]))
    assert code == 1
    assert "not its abstract" in report["problems"][0]
    code, _ = run(tmp_path, feature(found=[patent(None)]))
    assert code == 1
    code, _ = run(tmp_path, feature(found=[patent(claims=[
        {"claim": 1, "elements": [part(False, how="")]}])]))
    assert code == 1


@pytest.mark.parametrize("status", ["expired", "lapsed", "revoked"])
def test_a_patent_that_ended_stops_nothing(tmp_path, status):
    assert run(tmp_path, feature(found=[patent(status=status, claims=[])]))[0] == 0


def test_every_core_mechanic_needs_a_row(tmp_path):
    sheet = tmp_path / "mechanics.json"
    sheet.write_text(json.dumps({"mechanics": [{"id": "m1", "core": True}, {"id": "m2"},
                                               {"id": "m3", "core": True}]}), encoding="utf-8")
    code, report = run(tmp_path, feature(), args=["--mechanics", str(sheet)])
    assert code == 1
    assert len(report["problems"]) == 1
    assert report["problems"][0].startswith("m3")


@pytest.mark.parametrize("doubt", [
    {"searched": [], "unsearched": "no web access"},
    {"found": [patent(True)], "decision": "ask-lawyer"}])
def test_doubts_are_a_warning_in_design_and_a_problem_at_release(tmp_path, doubt):
    code, report = run(tmp_path, feature(**doubt))
    assert code == 0
    assert report["warnings"]
    assert run(tmp_path, feature(**doubt), args=["--release"])[0] == 1


def test_an_old_status_is_read_again_before_release(tmp_path):
    old = (date.today() - timedelta(days=91)).isoformat()
    row = feature(found=[patent(False, False, checked=old)])
    assert run(tmp_path, row)[0] == 0
    code, report = run(tmp_path, row, args=["--release"])
    assert code == 1
    assert "look again" in report["problems"][0]


@pytest.mark.parametrize("change", [
    {"searched": [{"where": "an office", "query": "words", "date": TODAY}] * 2},
    {"searched": [{"where": "an office", "query": q, "date": "2999-01-01"} for q in "ab"]},
    {"decision": "fine"}, {"kind": "idea"}, {"what": "<what>"}, {"id": ""},
    {"decision": "changed"}, {"decision": "licensed"},
    {"found": [patent(False, url="from memory")]}, {"found": [patent(False, checked="")]}])
def test_an_incomplete_row_fails(tmp_path, change):
    assert run(tmp_path, feature(**change))[0] == 1


def test_an_empty_file_fails_and_a_wrong_shape_is_bad_input(tmp_path):
    assert run(tmp_path)[0] == 1
    assert run(tmp_path, feature(found="none"))[0] == 2


def test_the_plan_checks_patents_before_code_and_before_release():
    plan = json.loads((ROOT / "skills/game-orchestrator/assets/plan-template.json").read_text(
        encoding="utf-8"))
    tasks = {task["id"]: task for task in plan["tasks"]}
    checks = {name: " ".join(a if isinstance(a, str) else a["text"] for a in task["accept"])
              for name, task in tasks.items()}
    assert "patent-check" in tasks["mechanics"]["skills"]
    assert "docs/patents.json" in tasks["mechanics"]["owns"]
    assert "check_patents.py" in checks["mechanics"]
    assert "mechanics" in tasks["core-loop"]["depends"]
    assert "--mechanics docs/mechanics.json --release" in checks["release-build"]
