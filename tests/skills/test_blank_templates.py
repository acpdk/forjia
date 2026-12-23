"""The skills where a game's idea is born ship blank templates: a filled example is copied, and a
template nobody filled never passes its own check."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
BLANKS = {
    "mechanics-design/assets/mechanics-sheet.json": (
        "mechanics-design/scripts/check_mechanics.py",),
    "level-design/assets/level-progression.json": ("level-design/scripts/check_progression.py",),
    "level-design/assets/level-spec.json": ("level-design/scripts/check_level.py",),
    "find-the-fun/assets/fun-gate.json": ("find-the-fun/scripts/check_fun_gate.py",),
    "find-the-fun/assets/fun-gate-bot.json": ("find-the-fun/scripts/check_fun_gate.py",),
    "fun-review/assets/core-loop.json": ("fun-review/scripts/fun_review.py", "loop"),
    "fun-review/assets/review.json": ("fun-review/scripts/fun_review.py", "verdict"),
    "game-completion/assets/completion.json": ("game-completion/scripts/check_completion.py",
                                               "contract"),
    "game-soul/assets/obvious.json": ("game-soul/scripts/check_soul.py", "obvious"),
    "game-soul/assets/ideas.json": ("game-soul/scripts/ideas.py", "check"),
}
# Skills an agent reads while it still decides what the game is. An invented game in them turns
# every new game into that one.
IDEA_SKILLS = ("game-soul", "gamedev-start", "mechanics-design", "level-design", "find-the-fun",
               "fun-review", "game-completion", "design-pillars", "design-lessons",
               "game-orchestrator", "decision-cards", "game-sheet-template", "narrative-structure",
               "worldbuilding-and-story")
OLD_WORLD = re.compile(r"lantern|lighthouse|logbook|lamp oil|\bkeeper\b", re.IGNORECASE)


@pytest.mark.parametrize("blank", BLANKS)
def test_an_unfilled_template_never_passes(blank):
    script, *command = BLANKS[blank]
    done = subprocess.run([sys.executable, str(SKILLS / script), *command, str(SKILLS / blank)],
                          capture_output=True, text=True, encoding="utf-8")
    assert done.returncode in (1, 2) and "Traceback" not in done.stderr, done.stdout + done.stderr


@pytest.mark.parametrize("blank", BLANKS)
def test_a_template_of_an_idea_skill_tells_no_game(blank):
    def told(value):
        if isinstance(value, dict):
            return [t for k, v in value.items() if k != "_comment" for t in told(v)]
        if isinstance(value, list):
            return [t for v in value for t in told(v)]
        return [value] if isinstance(value, str) else []
    data = json.loads((SKILLS / blank).read_text(encoding="utf-8"))
    sentences = [t for t in told(data) if len(t.split()) > 3 and not t.startswith("<")]
    assert not sentences, "a template says what to write, never writes it"


@pytest.mark.parametrize("skill", IDEA_SKILLS)
def test_the_invented_example_world_is_gone(skill):
    found = [f"{path.relative_to(SKILLS)}: {match[0]}" for path in (SKILLS / skill).rglob("*")
             if path.suffix in (".md", ".json", ".csv", ".py")
             for match in [OLD_WORLD.search(path.read_text(encoding="utf-8"))] if match]
    assert not found
