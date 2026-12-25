"""Tests for skills/design-pillars/scripts/check_pillars.py."""

import json
import subprocess
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[2] / "skills/design-pillars"
SCRIPT = SKILL / "scripts/check_pillars.py"

GOOD = """# Design: lantern keeper

## Target aesthetics
- Challenge: every storm is a test
- Discovery: the coast hides memories

## Pillars
1. **Light is life** (`light`) — every action spends or earns light
2. **The sea remembers** (`memory`) — places tell what happened
3. **One more night** (`night`) — a night is short and ends on a hook

## Core loop
1. Explore the coast by day
2. Gather fuel and memories
3. Defend the light at night

## Traceability
| Feature | Pillars | Priority |
|---|---|---|
| Lantern fuel | 1 | must |
| Memory shards | `memory` | must |
| Night timer | 3, 1 | must |
| Fishing | | cut |
"""


def run(*args):
    result = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                            capture_output=True, text=True)
    return result.returncode, result.stdout


def test_filled_section_passes(tmp_path):
    path = tmp_path / "design.md"
    path.write_text(GOOD, encoding="utf-8")
    code, out = run(path, "--json")
    assert code == 0, out
    assert json.loads(out)["data"]["pillars"] == ["Light is life", "The sea remembers",
                                                  "One more night"]


def test_orphan_feature_unserved_pillar_and_bad_aesthetic(tmp_path):
    text = GOOD.replace("| Night timer | 3, 1 | must |", "| Crafting | | must |")
    text = text.replace("- Discovery:", "- Fun:")
    path = tmp_path / "design.md"
    path.write_text(text, encoding="utf-8")
    code, out = run(path, "--json")
    problems = "\n".join(json.loads(out)["data"]["problems"])
    assert code == 1
    assert "'Crafting' serves no pillar" in problems
    assert "'One more night' has no must/should feature" in problems
    assert "not one of the eight MDA kinds" in problems


def test_template_is_not_filled():
    code, out = run(SKILL / "assets/gdd-design-section.md")
    assert code == 1
    assert "placeholder" in out


def test_bad_input(tmp_path):
    assert run(tmp_path / "missing.md")[0] == 2


def problems_of(tmp_path, text):
    path = tmp_path / "design.md"
    path.write_text(text, encoding="utf-8")
    return "\n".join(json.loads(run(path, "--json")[1])["data"]["problems"])


def test_the_core_loop_has_three_to_five_steps_of_its_own(tmp_path):
    last = "3. Defend the light at night\n"
    notes = last + "   - a detail of the step\n\n### Session\n- one\n- two\n- three\n"
    assert problems_of(tmp_path, GOOD.replace(last, notes)) == ""
    assert "core loop has 2 steps" in problems_of(tmp_path, GOOD.replace(last, "### More\n- a\n"))
    many = last + "4. d\n5. e\n6. f\n"
    assert "core loop has 6 steps" in problems_of(tmp_path, GOOD.replace(last, many))


def test_every_pillar_has_its_own_id(tmp_path):
    assert "'Light is life' needs an id" in problems_of(tmp_path, GOOD.replace(" (`light`)", ""))
    assert "id 'memory' is used twice" in problems_of(tmp_path,
                                                      GOOD.replace("(`light`)", "(`memory`)"))
