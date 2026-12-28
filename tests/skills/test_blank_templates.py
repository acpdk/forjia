"""The skills where a game's idea is born ship blank templates: a filled example is copied, and a
template nobody filled never passes its own check."""

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from forjia.yamlio import load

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
    "menu-system/assets/menu-flow.json": ("menu-system/scripts/check_menu_flow.py",),
    "game-soul/assets/obvious.json": ("game-soul/scripts/check_soul.py", "obvious"),
    "game-soul/assets/ideas.json": ("game-soul/scripts/ideas.py", "check"),
    "signature-rule/assets/signature-rule.json": ("signature-rule/scripts/signature.py", "card"),
    "patent-check/assets/patents.json": ("patent-check/scripts/check_patents.py",),
}
# Skills an agent reads while it still decides what the game is. An invented game in them turns
# every new game into that one.
IDEA_SKILLS = ("game-soul", "gamedev-start", "mechanics-design", "level-design", "find-the-fun",
               "fun-review", "game-completion", "design-pillars", "design-lessons",
               "game-orchestrator", "decision-cards", "game-sheet-template", "narrative-structure",
               "worldbuilding-and-story", "signature-rule", "viability-check")
CRAFT = {
    "game-feel/assets/feel-spec.json": ("game-feel/scripts/check_feel.py",),
    "dialogue-writing/assets/line-table.csv": ("dialogue-writing/scripts/check_lines.py",),
    "game-text/assets/game-text.csv": ("game-text/scripts/check_game_text.py",),
    "voice-and-dialogue-audio/assets/vo-lines.csv": (
        "voice-and-dialogue-audio/scripts/check_vo_lines.py",),
    "quest-design/assets/quest-sheet.json": ("quest-design/scripts/check_quests.py",),
    "color-theory/assets/palette.json": ("color-theory/scripts/palette_check.py",),
    "set-dressing/assets/dressing.json": ("set-dressing/scripts/dress_place.py", "place"),
    "storyboard-and-previs/assets/animatic.csv": (
        "storyboard-and-previs/scripts/animatic_check.py",),
    "ux-onboarding/assets/onboarding-plan.csv": ("ux-onboarding/scripts/check_onboarding.py",),
    "cinematics-and-camera/assets/shot-list.csv": (
        "cinematics-and-camera/scripts/check_shot_list.py",),
    "store-listing/assets/listing.json": ("store-listing/scripts/check_listing.py",),
    "playtesting/assets/issue-log.csv": ("playtesting/scripts/check_report.py",),
    "asset-production-plan/assets/assets.csv": (
        "asset-production-plan/scripts/check_asset_list.py",),
    "engine-optimization/assets/perf-log.json": (
        "engine-optimization/scripts/check_perf_log.py",),
    "loading-and-streaming/assets/load-report.json": (
        "loading-and-streaming/scripts/check_load_report.py",),
    "economy-and-balancing/assets/economy.json": (
        "economy-and-balancing/scripts/simulate_economy.py",),
    "strategy-rts/assets/units.json": ("strategy-rts/scripts/counter_check.py",),
    "fighting-game/assets/moves.json": ("fighting-game/scripts/frame_advantage.py",),
    "metroidvania/assets/world-graph.json": ("metroidvania/scripts/gate_check.py",),
    "modding-support/assets/mods": (
        "modding-support/scripts/mod_check.py", "--game-version", "1.0.0"),
}
OLD_WORLD = re.compile(r"lantern|lighthouse|logbook|lamp oil|\bkeeper\b", re.IGNORECASE)


@pytest.mark.parametrize("blank", [*BLANKS, *CRAFT])
def test_an_unfilled_template_never_passes(blank):
    script, *command = {**BLANKS, **CRAFT}[blank]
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


def test_no_skill_of_ours_tells_the_invented_game():
    catalog = load(SKILLS.parent / "catalog.yaml")["skills"]
    world = re.compile(r"lantern keeper|harbou?r.?master|ferryman|\blogbook\b|npc:keeper",
                       re.IGNORECASE)
    found = [f"{path.relative_to(SKILLS)}: {match[0]}" for path in SKILLS.rglob("*")
             if path.suffix in (".md", ".json", ".csv", ".py", ".fountain")
             and catalog[path.relative_to(SKILLS).parts[0]]["source"] == "forjia"
             for match in [world.search(path.read_text(encoding="utf-8"))] if match]
    assert not found


@pytest.mark.parametrize(("page", "pairs"), [
    ("dialogue-writing/references/before-after.md", 7),
    ("cutscene-script/references/forms-and-pacing.md", 1),
    ("narrative-structure/references/patterns.md", 1),
    ("quest-design/references/quest-structures.md", 1),
    ("worldbuilding-and-story/references/environmental-storytelling.md", 1),
])
def test_the_after_of_a_lesson_is_a_shipped_game_with_its_source(page, pairs):
    text = (SKILLS / page).read_text(encoding="utf-8")
    afters = re.findall(r"^After\b.*?(?=^#|^Before\b|\Z)", text, re.MULTILINE | re.DOTALL)
    assert len(afters) == pairs
    for after in afters:
        assert re.search(r"\*[A-Z][^*]+\*", after), "names no shipped game: " + after[:80]
        assert "](https://" in after, "has no source: " + after[:80]
        assert not re.search(r"^> *[A-Z]{3,}\b.*:", after, re.MULTILINE), "invents a line"


@pytest.mark.parametrize("folder", ["art-2d/assets/recipes", "art-2d/assets/scenes",
                                    "art-2d/assets/vector-scenes", "model-sourcing/assets/recipes"])
def test_a_base_of_the_art_skills_decides_no_design(folder):
    """A base teaches joints and layers. One with a design is copied into every game."""
    files = sorted((SKILLS / folder).glob("*.json"))
    assert files
    for path in files:
        spec = json.loads(path.read_text(encoding="utf-8"))
        assert re.search(r"\b(yours|your)\b", spec["about"]), path.name
        for code in re.findall(r"#[0-9a-fA-F]{6}", path.read_text(encoding="utf-8")):
            red, green, blue = (int(code[i:i + 2], 16) for i in (1, 3, 5))
            assert max(red, green, blue) - min(red, green, blue) <= 45, (path.name, code)
