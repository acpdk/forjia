"""A question of taste is answered from the game: no option of its row is recommended."""

import re
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[2] / "skills"
NOTE = "A row marked *Taste* has no recommended option"
STYLE = re.compile(r"\b[Ww](hat|hich) (visual |art |painting |overall |final |colour )?"
                   r"(style|mood|tone|look|feeling|scheme|sound|energy|rhythm)\b")


def rows():
    for path in sorted(SKILLS.glob("*/SKILL.md")):
        section = path.read_text(encoding="utf-8").partition("\n## Decision points\n")[2]
        section = section.partition("\n## ")[0]
        table = [line for line in section.splitlines() if line.startswith("| ")]
        yield path.parent.name, section, [[c.strip() for c in line.strip("|").split("|")]
                                          for line in table[1:]]


ROWS = list(rows())


@pytest.mark.parametrize(("name", "section", "table"), ROWS, ids=[row[0] for row in ROWS])
def test_a_row_of_taste_recommends_nothing(name, section, table):
    taste = [row for row in table if row[2].startswith("*Taste.*")]
    assert bool(taste) == (NOTE in section), name
    for question, options, _ in taste:
        assert "(recommended" not in options, (name, question)


def test_a_question_of_style_is_marked_as_taste():
    plain = [(name, row[0]) for name, _, table in ROWS for row in table
             if STYLE.search(row[0]) and not row[2].startswith("*Taste.*")]
    assert not plain
    assert sum(row[2].startswith("*Taste.*") for _, _, table in ROWS for row in table) > 100
