"""What made the conversations of a game senseless stays out of the skills: style before sense, a
review nobody owed, sample lines that push a tone, and a bible that can forbid being understood."""

import csv
import re
import subprocess
import sys

import pytest
from test_game_orchestrator import ROOT

SKILLS = ROOT / "skills"
WRITING = ("dialogue-writing", "cutscene-script", "game-text", "quest-design",
           "narrative-structure", "worldbuilding-and-story", "narrative-review", "visual-novel")
# A line somebody could say: quoted, four words or more, closed like a sentence. Questions of a
# decision card, titles of sources and blanks are not lines.
SPOKEN = re.compile(r'[“"]([A-Z][^"”<>{}\[\]]{14,200}[.!…])[”"]')


def page(skill, name="SKILL.md"):
    return (SKILLS / skill / name).read_text(encoding="utf-8")


def test_a_line_is_understood_before_it_has_a_voice_and_corrected_after():
    steps = page("dialogue-writing").split("## Workflow", 1)[1].split("## Defaults", 1)[0]
    order = ["Know what the player knows", "Say why each one talks", "Write the plain draft",
             "Read it as somebody who knows nothing", "Say it aloud", "Add voice, last",
             "Proofread", "Cold read"]
    places = [steps.index(f"**{name}") for name in order]
    assert places == sorted(places)
    assert "Never write or plan a line in English" in steps


@pytest.mark.parametrize("skill", ["dialogue-writing", "narrative-review", "cutscene-script",
                                   "game-text"])
def test_no_small_game_may_skip_being_understood(skill):
    row = next(line for line in page(skill).splitlines() if line.startswith("| jam |"))
    row = row.replace("Nothing in it is optional", "")
    assert not re.search(r"optional|skip|when there is time", row), row


@pytest.mark.parametrize("skill", WRITING)
def test_no_writing_skill_quotes_a_line_to_imitate(skill):
    found = [f"{path.name}: {m[1]}" for path in sorted((SKILLS / skill).rglob("*.md"))
             if path.name != "skill-sources.md"
             for m in SPOKEN.finditer(path.read_text(encoding="utf-8")) if len(m[1].split()) > 3]
    assert found == []


def test_a_style_bible_always_leaves_room_for_a_plain_line():
    bible = (SKILLS / "game-soul/assets/style-bible.md").read_text(encoding="utf-8")
    voice = bible.split("## Writing voice", 1)[1].split("\n## ", 1)[0]
    rules = [line for line in voice.splitlines() if line.startswith("- ")]
    assert rules[0].startswith("- Clear first:")


def test_the_step_another_skill_names_is_the_proofreading():
    step = re.search(r"^(\d+)\. \*\*Proofread", page("dialogue-writing"), re.M)[1]
    named = {skill: re.findall(r"`dialogue-writing`, step (\d+)", page(skill)) for skill in WRITING}
    assert {n for steps in named.values() for n in steps} == {step}


def test_the_tone_is_asked_open_and_barks_belong_to_any_game():
    card = next(line for line in page("dialogue-writing").splitlines()
                if line.startswith("| What should the characters sound like?"))
    assert "no menu of tones" in card
    story = next(line for line in page("worldbuilding-and-story").splitlines()
                 if line.startswith("| What tone should the story have?"))
    assert story.split("|")[2] == card.split("|")[2]  # one way to ask, in both skills
    barks = page("dialogue-writing", "references/dialogue-craft.md")
    barks = barks.split("## Bark sets", 1)[1].split("## Conversations", 1)[0]
    assert not re.search(r"enem|combat|\bally\b|\bfight|reload", barks)


def test_a_small_game_knows_which_rows_of_a_voice_sheet_it_owes():
    sheet = page("dialogue-writing", "assets/voice-sheet.md")
    owed = [line for line in sheet.splitlines() if re.match(r"\| .* \* \| \|$", line)]
    assert len(owed) == 5 and "marked `*`" in page("dialogue-writing")


def test_the_blank_tables_never_reach_a_reader(tmp_path):
    assets = SKILLS / "dialogue-writing/assets"
    with (assets / "line-table.csv").open(encoding="utf-8", newline="") as handle:
        assert {"meaning", "after", "kind"} <= set(next(csv.reader(handle)))
    done = subprocess.run([sys.executable, SKILLS / "narrative-review/scripts/narrative_review.py",
                           "export", assets, "--writer", "w", "--out", tmp_path / "page.md"],
                          capture_output=True, text=True, check=False)
    assert done.returncode == 1 and "no 'meaning'" in done.stdout
    assert not (tmp_path / "page.md").exists()
