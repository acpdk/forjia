"""The brief of a run: what it asks for, with its defaults, and what is wrong with it."""

from __future__ import annotations

import datetime
import re

import game_tech
from plan_files import text
from plan_schedule import sibling_script
from run_models import BUDGETS, GUIDES

SCOPES = ("jam", "indie", "aa", "aaa")

# oneshot: no stops after the kickoff; phased: a stop with a few key cards after some phases.
MODES = ("oneshot", "phased")

# full: every level; one-level and few-levels: a finished trial, extended later with `extend`.
REACHES = ("full", "one-level", "few-levels")
TRIAL_LEVELS = {"one-level": 1, "few-levels": 3}  # few: enough to show the progression

# What the person asked for (game-completion). The small ones owe what they show, not a game.
DELIVERABLES = ("full-game", "demo", "tech-demo", "prototype")
SMALL = ("tech-demo", "prototype")

# later: the first delivery is complete and playable, with no improvement passes; a polish round
# follows when the person asks (`polish`). now: the passes run before the first delivery.
POLISH = ("later", "now")

# How much of the story is told in scenes: none, a short intro and ending, or every key moment.
CINEMATICS = ("none", "short", "full")
SOUND_PARTS = ("music", "sfx")
CONTENT = ("levels", "narrative", "cinematics", "voice", "combat", "enemies", "economy",
           "multiplayer", *SOUND_PARTS, "languages", "publish")

# What the person decides. `settled` says where each answer came from, so a doubt is asked at
# kickoff and never filled in by the agent.
SETTLED = ("deliverable", "scope", "dims", "genre", "style_family", "platform",
           "lowest_hardware", *CONTENT)
SETTLED_SMALL = ("deliverable", "dims", "platform", "lowest_hardware")  # a tech demo or a prototype
SOURCES = ("said", "implied", "asked", "delegated")
SOUL_KEYS = ("seed", "core_emotion", "odd_rule")
DIMS = ("2d", "2.5d", "3d")
EFFORTS = ("quick", "arcade", "overdrive", "insane", "ultra")
ENGINES = ("godot", "unity", "unreal", "o3de", "cryengine", "threejs", "forjia", "other")
# Where a one-shot run can deliver a game of an engine that does not reach every platform.
ONLY_TARGETS = {"forjia": ("windows", "linux", "macos", "steamdeck", "web")}
DEFAULT_LEVELS = {"jam": 1, "indie": 5, "aa": 12, "aaa": 30}  # common practice
DEFAULT_EFFORT = {"jam": "arcade", "indie": "overdrive", "aa": "insane", "aaa": "ultra"}
VISUAL_TARGETS = ("aaa",)  # the brief's visual_target; absent means no target beyond the style
ID_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def real_date(value) -> bool:
    if not (isinstance(value, str) and DATE_RE.match(value)):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def effort_of(brief: dict) -> str:
    return brief.get("effort") or DEFAULT_EFFORT[brief["scope"]]


def budget_of(brief: dict) -> str:
    return brief.get("budget") or "balanced"


def mode_of(brief: dict) -> str:
    return brief.get("mode") or "oneshot"


def reach_of(brief: dict) -> str:
    return brief.get("reach") or "full"


def polish_of(brief: dict) -> str:
    return brief.get("polish") or "later"


def delivery_of(plan: dict) -> str:
    """playable or polished. A plan from before this field always ran its passes."""
    return plan.get("delivery") or "polished"


def deliverable_of(brief: dict) -> str:
    return brief.get("deliverable") or "full-game"


def deliverable_problems(brief: dict) -> list[str]:
    """What was asked is decided at kickoff from the person's words, never assumed later."""
    kind = brief.get("deliverable")
    if kind not in DELIVERABLES:
        return [f"'deliverable' must say what the person asked for: {', '.join(DELIVERABLES)}; "
                f"got {kind!r}"]
    found = []
    if kind != "full-game" and text(brief.get("deliverable_asked")) is None:
        found.append(f"'deliverable_asked' must quote the person's words that ask for a {kind}; "
                     "without them build the full game")
    if kind in SMALL and reach_of(brief) != "full":
        found.append(f"'reach' {brief['reach']} is a trial of a whole game: a {kind} uses full")
    return found


def settled_problems(brief: dict) -> list[str]:
    """Each choice that is the person's has a source in their words: they said it, their words
    imply it, they answered a card, or they told the agent to decide."""
    small = brief.get("deliverable") in SMALL
    settled = brief.get("settled")
    if not isinstance(settled, dict):
        return ["'settled' must say where each choice came from (said, implied, asked or "
                "delegated, with the person's words); ask the person about every open one"]
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    found = []
    for key in SETTLED_SMALL if small else SETTLED:
        entry = settled.get(key)
        if not isinstance(entry, dict):
            found.append(f"'settled.{key}' is missing: nothing the person said settles it, so "
                         "ask them; never choose it for them")
            continue
        if entry.get("from") not in SOURCES:
            found.append(f"'settled.{key}.from' must be one of {', '.join(SOURCES)}; got "
                         f"{entry.get('from')!r}")
        if text(entry.get("words")) is None:
            found.append(f"'settled.{key}.words' must quote the person's words that settle it")
        if key in CONTENT and key not in content:
            found.append(f"'content.{key}' must hold the settled answer")
        if key in SOUND_PARTS and content.get(key) is False \
                and entry.get("from") not in ("said", "asked"):
            found.append(f"'content.{key}' false needs the person to say so or answer a card: "
                         "leaving it out is never implied or delegated")
    platform = brief.get("platform") if isinstance(brief.get("platform"), dict) else {}
    profiles = platform.get("profiles") if isinstance(platform.get("profiles"), list) else []
    found += [f"'platform.profiles[{i}].lowest_hardware' must name the weakest machine the game "
              "has to run well on" for i, p in enumerate(profiles)
              if isinstance(p, dict) and text(p.get("lowest_hardware")) is None]
    return found


def brief_problems(brief) -> list[str]:
    if not isinstance(brief, dict):
        return ["the brief must be a JSON object"]
    found = deliverable_problems(brief) + settled_problems(brief)
    small = brief.get("deliverable") in SMALL
    for key in ("game", "pitch", "player_experience", "core_loop"):
        if key == "core_loop" and brief.get("deliverable") == "tech-demo":
            continue
        if text(brief.get(key)) is None:
            found.append(f"'{key}' must be a non-empty string")
    if text(brief.get("game")) and not ID_RE.match(brief["game"]):
        found.append("'game' must be lowercase words joined by hyphens, as in game.yaml")
    if "effort" in brief and brief["effort"] not in EFFORTS:
        found.append(f"'effort' must be one of {', '.join(EFFORTS)}; got {brief['effort']!r}")
    for key, allowed in (("mode", MODES), ("reach", REACHES), ("budget", BUDGETS),
                         ("polish", POLISH), ("guidance", ("auto", *GUIDES))):
        if key in brief and brief[key] not in allowed:
            found.append(f"'{key}' must be one of {', '.join(allowed)}; got {brief[key]!r}")
    trial = TRIAL_LEVELS.get(brief.get("reach"))
    if trial and brief.get("scope") in SCOPES and isinstance(brief.get("content", {}), dict):
        levels = brief.get("content", {}).get("levels")
        whole = levels if isinstance(levels, int) else DEFAULT_LEVELS[brief["scope"]]
        if whole <= trial:
            found.append(f"'reach' {brief['reach']} builds {trial} level(s) but the game has "
                         f"{whole}: use reach full")
    for key, allowed in (("scope", SCOPES), ("dims", DIMS), ("engine", ENGINES)):
        if brief.get(key) not in allowed:
            found.append(f"'{key}' must be one of {', '.join(allowed)}; got {brief.get(key)!r}")
    targets = brief.get("targets")
    if not isinstance(targets, list) or not targets or not all(text(t) for t in targets):
        found.append("'targets' must list at least one platform")
    elif outside := set(targets) - set(ONLY_TARGETS.get(brief.get("engine"), targets)):
        found.append(f"engine {brief['engine']} cannot deliver {', '.join(sorted(outside))} yet: "
                     "use another engine or leave them out")
    content = brief.get("content", {})
    if not isinstance(content, dict):
        found.append("'content' must be an object")
    else:
        levels = content.get("levels")
        if levels is not None and (isinstance(levels, bool) or not isinstance(levels, int)
                                   or not 1 <= levels <= 500):
            found.append("'content.levels' must be a whole number from 1 to 500")
        for flag in ("narrative", "voice", "combat", "economy", "enemies", "music", "sfx",
                     "publish"):
            if flag in content and not isinstance(content[flag], bool):
                found.append(f"'content.{flag}' must be true or false")
        if content.get("cinematics", "none") not in CINEMATICS:
            found.append(f"'content.cinematics' must be one of {', '.join(CINEMATICS)}")
        if content.get("multiplayer", "none") not in ("none", "local", "online"):
            found.append("'content.multiplayer' must be none, local or online")
        languages = content.get("languages", ["en"])
        if not isinstance(languages, list) or not languages or \
                not all(text(x) for x in languages):
            found.append("'content.languages' must list at least one language code")
    found += viability().problems(brief) + visual_target_problems(brief) + game_tech.problems(brief)
    found += platform_problems(brief.get("platform"), targets)
    if not small or "style_family" in brief:
        found += sibling_script("art-style-profiles", "style_profile").family_problems(
            brief.get("style_family"), brief.get("dims"))
    if not small or "soul" in brief:
        found += soul_problems(brief.get("soul"))
    found += acceptance_problems(brief.get("acceptance"))
    allowed = brief.get("allowed", {})
    if not isinstance(allowed, dict) or not all(isinstance(v, bool) for v in allowed.values()):
        found.append("'allowed' must map actions (install_tools, paid_tools, network) to "
                     "true or false")
    if not real_date(brief.get("date")):
        found.append("'date' must be the kickoff date, YYYY-MM-DD")
    return found


def viability():
    return sibling_script("viability-check", "check_viability")


def new_brief_problems(brief) -> list[str]:
    """Kickoff also asks for the fields that briefs of older runs do not have."""
    found = brief_problems(brief)
    return found + viability().missing(brief) if isinstance(brief, dict) else found


def visual_target_problems(brief: dict) -> list[str]:
    """The AAA target describes realistic 3D frames (art-style-profiles' aaa-target.md)."""
    if "visual_target" not in brief:
        return []
    if brief["visual_target"] not in VISUAL_TARGETS:
        return [f"'visual_target' must be one of {', '.join(VISUAL_TARGETS)}; got "
                f"{brief['visual_target']!r}"]
    if brief.get("dims") != "3d" or brief.get("style_family") != "realistic":
        return ["'visual_target' aaa needs dims 3d and style_family realistic: the target is "
                "a realistic 3D frame"]
    return []


def platform_problems(platform, targets) -> list[str]:
    """Devices, screens and orientation from the kickoff, checked by platform-profile's script."""
    return sibling_script("platform-profile", "check_platform").profile_problems(
        platform, targets if isinstance(targets, list) else [])


def devices(brief: dict) -> set[str]:
    platform = brief.get("platform")
    profiles = platform.get("profiles") if isinstance(platform, dict) else None
    return {p["device"] for p in profiles or [] if isinstance(p, dict)
            and isinstance(p.get("device"), str)}


def soul_problems(soul) -> list[str]:
    """The soul comes from the person at kickoff; without it the run builds a generic game."""
    if not isinstance(soul, dict):
        return ["'soul' must hold the kickoff's seed, core_emotion and odd_rule (game-soul)"]
    found = [f"'soul.{key}' must be a non-empty string" for key in SOUL_KEYS
             if text(soul.get(key)) is None]
    for key in ("personal_details", "banned"):
        if key in soul and (not isinstance(soul[key], list)
                            or not all(text(x) for x in soul[key])):
            found.append(f"'soul.{key}' must be a list of non-empty strings")
    if soul.get("seed_source", "person") not in ("person", "agent"):
        found.append("'soul.seed_source' must be person or agent")
    return found


def acceptance_problems(items) -> list[str]:
    if not isinstance(items, list) or not items:
        return ["'acceptance' must list at least one measurable criterion"]
    found, seen = [], set()
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            found.append(f"acceptance[{index}] must be an object")
            continue
        cid = text(item.get("id"))
        if cid is None or cid in seen:
            found.append(f"acceptance[{index}]: needs a unique 'id'")
        seen.add(cid)
        for key in ("criterion", "check"):
            if text(item.get(key)) is None:
                found.append(f"acceptance[{index}]: '{key}' must say "
                             + ("what must be true" if key == "criterion" else
                                "the command or artifact that proves it"))
    return found


def genres(brief: dict) -> list[str]:
    return sibling_script("game-completion", "check_completion").genres_of(
        brief.get("genre") or "")


def technologies(brief: dict) -> list[str]:
    return game_tech.technologies(brief, genres(brief))


def total_levels(brief: dict) -> int:
    """Levels of the whole game, designed in every reach."""
    return brief.get("content", {}).get("levels") or DEFAULT_LEVELS[brief["scope"]]
