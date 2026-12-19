"""The language rule: the person reads the chat and the cards in their language; agents read every
file, so every file ForjIA writes is in English (gamedev-method, Language)."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def test_method_states_the_language_rule():
    method = read("skills/gamedev-method/SKILL.md")
    section = method.split("## Language", 1)[1].split("\n## ", 1)[0]
    assert "person's language" in section
    assert "English" in section
    for written in ("code", "`game.yaml`", "`.forjia/brief.json`", "`.forjia/decisions.json`",
                    "`docs/`", "commit messages", "PR titles"):
        assert written in section, written
    assert "faithful English" in section
    assert "`localization`" in section


def test_one_shot_runs_and_workers_carry_the_rule():
    contract = read("skills/game-orchestrator/references/autonomy-contract.md")
    assert "## Language" in contract and "Contents: language," in contract
    every_worker = read("skills/game-orchestrator/references/roles.md").split(
        "## Every worker", 1)[1].split("\n## ", 1)[0]
    assert "in English" in every_worker
    for agent in sorted((ROOT / "agents").glob("game-*.md")):
        assert "in English" in agent.read_text(encoding="utf-8"), agent.name


def test_no_skill_tells_the_agent_to_write_files_in_the_users_language():
    old_rules = re.compile(r"adapt to the user's language|keep the language of the existing docs|"
                           r"unless the user asks otherwise", re.IGNORECASE)
    found = [str(path.relative_to(ROOT)) for path in SKILLS.rglob("*.md")
             if old_rules.search(path.read_text(encoding="utf-8"))]
    assert found == []
