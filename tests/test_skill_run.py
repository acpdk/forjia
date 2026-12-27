"""`forjia run`: a skill's script from the game's folder, whatever the computer calls Python."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def run(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "forjia", "run", *args], cwd=cwd,
                          capture_output=True, text=True, encoding="utf-8", check=False)


@pytest.fixture
def skills(tmp_path, monkeypatch) -> Path:
    """A skill whose script prints what it got and exits with the code it is told."""
    scripts = tmp_path / "skills" / "own-skill" / "scripts"
    scripts.mkdir(parents=True)
    (scripts.parent / "SKILL.md").write_text("---\nname: own-skill\n---\n", encoding="utf-8")
    (scripts / "say.py").write_text(
        "import json, os, sys\nprint(json.dumps({'args': sys.argv[1:], 'cwd': os.getcwd(),"
        "'python': sys.executable}))\nsys.stderr.write('note')\nsys.exit(int(sys.argv[1]))\n",
        encoding="utf-8")
    monkeypatch.setenv("FORJIA_SKILLS_DIR", str(tmp_path / "skills"))
    return tmp_path


@pytest.mark.parametrize("code", [0, 1, 2, 3])
def test_the_script_keeps_its_output_options_and_exit_code(skills, code):
    game = skills / "a game"
    game.mkdir()
    done = run(game, "own-skill/say.py", str(code), "--json", "-v", "--help", "--", "--dry-run")
    said = json.loads(done.stdout)
    assert done.returncode == code and done.stderr == "note"
    assert said["args"] == [str(code), "--json", "-v", "--help", "--", "--dry-run"]
    assert Path(said["cwd"]).resolve() == game.resolve() and said["python"] == sys.executable


@pytest.mark.parametrize("name", ["own-skill/say", "<skills>/own-skill/scripts/say.py",
                                  "own-skill/scripts/say.py"])
def test_the_longer_ways_to_name_it_work_too(skills, name):
    assert run(skills, name, "0").returncode == 0


@pytest.mark.parametrize(("name", "says"), [
    ("own-skill/nothing.py", "has no script"), ("nobody/say.py", "Unknown skill"),
    ("say.py", "is not a skill script"), ("../own-skill/say.py", "is not a skill script"),
    ("own-skill/../say.py", "is not a skill script")])
def test_an_unknown_script_is_bad_input(skills, name, says):
    done = run(skills, name)
    assert done.returncode == 2 and says in json.loads(done.stdout)["summary"]


def test_a_part_of_a_script_is_not_a_script(skills):
    """It would print nothing and exit 0, which reads as a check that passed."""
    scripts = skills / "skills/own-skill/scripts"
    (scripts / "say_words.py").write_text("WORDS = 1\n", encoding="utf-8")
    (scripts / "tell.py").write_text("from say_words import WORDS\nprint(WORDS)\n",
                                     encoding="utf-8")
    done = run(skills, "own-skill/say_words.py")
    said = json.loads(done.stdout)
    assert done.returncode == 2 and "has no script" in said["summary"]
    assert said["data"]["scripts"] == ["say.py", "tell.py"]


def test_a_game_with_a_folder_called_skills_does_not_hide_forjia(tmp_path, monkeypatch):
    monkeypatch.delenv("FORJIA_SKILLS_DIR", raising=False)
    for folder in ("skills", "src/forjia"):  # a three.js game about skills has both
        (tmp_path / folder).mkdir(parents=True)
    assert run(tmp_path, "feature-qa/qa_cases.py", "--help").returncode == 0


def test_no_page_of_forjia_calls_python_by_name():
    """`python` does not exist on many computers, and the folder of the skills is never known."""
    upstream = {line.split("|")[1].strip(" `") for line in
                (ROOT / "docs/UPSTREAM-REVIEW.md").read_text(encoding="utf-8").splitlines()
                if "| adopted | unchanged" in line}  # kept byte for byte
    wrong = []
    for path in [*SKILLS.rglob("*.md"), *SKILLS.rglob("*.json"), *(ROOT / "agents").glob("*.md")]:
        own = path.relative_to(SKILLS).parts[0] if SKILLS in path.parents else ""
        if own in upstream:
            continue
        text = path.read_text(encoding="utf-8")
        for call in re.finditer(r"(?<!uv run )(?<!numpy )(?<![\w.-])python3?\s+"
                                r"(?:<skills>/|skills/|\.\./|scripts/)\S+\.py", text):
            wrong.append(f"{path.relative_to(ROOT)}: {call[0]}")
    assert not wrong, wrong


def test_a_page_kept_as_its_author_wrote_it_is_read_with_the_command_that_works(forjia):
    page = SKILLS / "godot-nodes-scenes" / "SKILL.md"
    assert re.search(r"python3? scripts/check_godot_project\.py", page.read_text(encoding="utf-8"))
    content = forjia("skills", "read", "godot-nodes-scenes")[1]["data"]["content"]
    assert "forjia run godot-nodes-scenes/check_godot_project.py" in content
    assert "python3 scripts" not in content and "python scripts" not in content
