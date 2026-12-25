"""Tests for skills/publish-guide/scripts/publish_path.py."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
SKILL = SKILLS / "publish-guide"
SCRIPT = SKILL / "scripts/publish_path.py"
DATA = json.loads((SKILL / "assets/steps.json").read_text(encoding="utf-8"))
STORES = sorted(DATA["stores"])


def run(*args, cwd=None):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args), "--json"], cwd=cwd,
                            capture_output=True, text=True, encoding="utf-8", check=False)
    return result.returncode, json.loads(result.stdout)


def written(tmp_path, *lines):
    path = tmp_path / "path.md"
    path.write_text("## Account\n" + "\n".join(lines) + "\n", encoding="utf-8")
    return path


@pytest.mark.parametrize("store", STORES)
def test_every_store_gets_a_path_with_all_its_stages(store, tmp_path):
    assert (SKILLS / DATA["stores"][store] / "SKILL.md").is_file()
    code, report = run("new", "--store", store, cwd=tmp_path)
    path = tmp_path / report["path"]
    text = path.read_text(encoding="utf-8")
    assert code == 0 and DATA["stores"][store] in text
    for stage in text.split("\n## ")[1:]:
        assert "- [ ] {" in stage, stage
    assert [s.split("\n")[0] for s in text.split("\n## ")[1:]] == DATA["stages"]
    assert run("check", path)[0] == 0
    code, report = run("check", path, "--done")
    assert code == 1 and len(report["problems"]) == text.count("- [ ]")


def test_the_steps_name_only_known_stages_stores_and_people():
    for step in DATA["steps"]:
        assert step["stage"] in DATA["stages"] and step["who"] in ("you", "agent", "wait")
        assert set(step.get("stores", [])) <= set(STORES)
        assert "|" not in step["text"]


def test_a_path_that_exists_is_never_written_over(tmp_path):
    path = written(tmp_path, "- [x] {agent} Something done")
    before = path.read_text(encoding="utf-8")
    assert run("new", "--store", "itch", "--out", path)[0] == 1
    assert path.read_text(encoding="utf-8") == before
    fresh = tmp_path / "fresh.md"
    assert run("new", "--store", "itch", "--out", fresh, "--dry-run")[0] == 0
    assert not fresh.exists()


def test_next_names_the_first_open_step_and_what_to_do_in_a_wait(tmp_path):
    path = written(tmp_path, "- [x] {you} Pay | proof: the ID", "- [ ] {wait} Review | until: "
                   "2030-01-02", "- [ ] {you} Post it", "- [ ] {agent} Prepare the upload")
    code, report = run("next", path)
    assert code == 0 and report["closed"] == 1 and report["next"]["text"] == "Review"
    assert report["until"] == "2030-01-02" and report["meanwhile"] == "Prepare the upload"
    closed = written(tmp_path, "- [x] {agent} Prepare")
    assert run("next", closed)[1]["next"] is None


@pytest.mark.parametrize(("lines", "problem"), [
    (["- [x] {you} Pay"], "proof"),
    (["- [x] {you} Pay | proof:"], "proof"),
    (["- [ ] {you} Pay", "- [x] {you} Post | proof: the page"], "closed before line 2"),
    (["- [~] {you} Pay"], "N/A"),
    (["- [ ] {wait} Review | until: soon"], "not a date"),
    (["- [x] {wait} Review | until: 2999-01-01"], "ended early"),
])
def test_a_step_of_the_person_needs_its_proof_and_its_turn(lines, problem, tmp_path):
    code, report = run("check", written(tmp_path, *lines))
    assert code == 1 and problem in report["problems"][0]


def test_the_agent_may_go_ahead_and_a_step_may_not_be_needed(tmp_path):
    path = written(tmp_path, "- [~] {you} Bank details | N/A: the game is free",
                   "- [ ] {wait} Review", "- [x] {agent} Prepare the upload")
    assert run("check", path) == (0, {"ok": True, "problems": []})


@pytest.mark.parametrize("text", ["no steps", "- [] {you} Pay", "1. [ ] {you} Pay",
                                  "- [ ] somebody does it", "- [?] {you} Pay"])
def test_a_path_it_cannot_read_is_bad_input(text, tmp_path):
    path = tmp_path / "path.md"
    path.write_text(text, encoding="utf-8")
    assert run("next", path)[0] == 2
    assert run("next", tmp_path / "missing.md")[0] == 2


@pytest.mark.parametrize(("row", "skill", "figures"), [
    ("Steam", "steam-publish", {"USD 100": "USD 100", "21 days": "21 days",
                                "2 weeks": "at least 2 weeks"}),
    ("Google Play", "google-play-publish", {"USD 25": "USD 25", "12 testers": "≥ 12 testers",
                                            "14 days": "14 consecutive days"}),
    ("App Store", "apple-publish", {"USD 99": "USD 99", "Mac with Xcode": "Xcode"}),
    ("Epic Games Store", "epic-publish", {"USD 100": "USD 100 per title"}),
])
def test_the_costs_and_waits_are_those_of_each_store_skill(row, skill, figures):
    line = next(x for x in (SKILL / "SKILL.md").read_text(encoding="utf-8").splitlines()
                if x.startswith(f"| {row} |"))
    source = (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")
    for said, there in figures.items():
        assert said in line and there in source, said


def test_a_path_that_cannot_be_written_is_bad_input(tmp_path):
    (tmp_path / "file").write_text("", encoding="utf-8")
    assert run("new", "--store", "itch", "--out", tmp_path / "file/path.md")[0] == 2


@pytest.mark.parametrize(("store", "first", "then"), [
    ("google-play", "closed test reaches", "Apply for production"),
    ("google-play", "Apply for production", "Google answers"),
    ("google-play", "in the game's menu", "Make the release build"),
    ("app-store", "Register the bundle ID", "Create the game in App Store Connect"),
    ("steam", "note the depot IDs", "Prepare the upload scripts"),
    ("steam", "default branch", "Send the build to review"),
    ("epic", "BuildPatchTool credentials", "Prepare the upload scripts"),
])
def test_no_step_comes_before_what_it_needs(store, first, then, tmp_path):
    text = (tmp_path / run("new", "--store", store, cwd=tmp_path)[1]["path"]).read_text(
        encoding="utf-8")
    assert 0 < text.index(first) < text.index(then)
