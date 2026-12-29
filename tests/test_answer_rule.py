"""The answer rule: the chat is brief and precise, and brevity never hides what the person must know
(gamedev-method, Answers to the person)."""

from pathlib import Path

import pytest

from forjia.install import instructions
from forjia.mcp import server

ROOT = Path(__file__).resolve().parents[1]


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def section(rel: str, title: str) -> str:
    return read(rel).split(f"## {title}\n", 1)[1].split("\n## ", 1)[0]


def ways_in() -> dict[str, str]:
    texts = {
        "method": section("skills/gamedev-method/SKILL.md", "Answers to the person"),
        "block": instructions.block(Path("skills"), Path("source")),
        "mcp": server.INSTRUCTIONS,
    }
    return {name: " ".join(text.split()) for name, text in texts.items()}


def test_every_way_in_asks_for_brief_answers():
    for name, text in ways_in().items():
        assert "brief" in text and "precise" in text, name
    assert "Answers to the person" in read(
        "skills/game-orchestrator/references/autonomy-contract.md")
    template = " ".join(read("skills/verify/assets/report-template.md").split())
    assert "Answers to the person" in template


def test_brevity_never_hides_what_the_person_must_know():
    for name, text in ways_in().items():
        for kept in ("a failure", "a limit", "a cost", "step that is theirs"):
            assert kept in text, (name, kept)


@pytest.mark.parametrize("skill", ["game-orchestrator", "verify", "visual-review",
                                   "gamedev-start", "decision-cards"])
def test_the_words_given_for_the_person_are_brief(skill):
    words = section(f"skills/{skill}/SKILL.md", "Explain to the user").split()
    assert len(words) <= 100, len(words)
