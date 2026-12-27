"""What a map of music and sounds leaves without an answer. Not a command."""

from __future__ import annotations

import re
from pathlib import Path

from sound_map import KEEP, InputError, read_json, takes_of, unread_files

KINDS = ("title", "play", "menu", "cutscene", "ending", "other")
REQUIRED_KINDS = ("title", "play", "ending")
NEVER_SILENT = ("title", "play")
MAX_SILENT_SHARE = 0.25  # silent on purpose: one state, or a quarter of them; common practice
SOUND_PARTS = ("music", "sfx")
CONTRACT = "docs/completion.json"
PERSON_SAID = ("said", "asked")  # leaving sound out is never inferred or delegated
INSTRUMENTS_RE = re.compile(r"^\s*(?:[-*]\s+)?\**instruments\**\s*:\s*(.+)$", re.IGNORECASE)


def left_out(root: Path) -> frozenset[str]:
    """"music" and "sfx" when the person asked, in quoted words, for a game without them."""
    brief = root / ".forjia/brief.json"
    if brief.is_file():
        data = read_json(brief, "brief")
        data = data if isinstance(data, dict) else {}
        content, settled = (data.get(k) if isinstance(data.get(k), dict) else {}
                            for k in ("content", "settled"))
        found = set()
        for part in SOUND_PARTS:
            source = settled.get(part) if isinstance(settled.get(part), dict) else {}
            words = source.get("words")
            if content.get(part) is False and source.get("from") in PERSON_SAID \
                    and isinstance(words, str) and words.strip():
                found.add(part)
        return frozenset(found)
    game = root / "game.yaml"
    lines = game.read_text(encoding="utf-8", errors="replace") if game.is_file() else ""
    if not re.search(r"^\s+left_out_asked\s*:\s*['\"]?\w", lines, re.MULTILINE):
        return frozenset()
    return frozenset(p for p in SOUND_PARTS
                     if re.search(rf"^\s+{p}\s*:\s*false\s*(?:#.*)?$", lines, re.MULTILINE))


def bible_instruments(path: Path) -> set[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"cannot read the style bible {path}: {exc}") from exc
    for line in lines:
        match = INSTRUMENTS_RE.match(line)
        if match:
            return {i.strip().strip("`*").casefold() for i in match.group(1).split(",")
                    if i.strip()}
    raise InputError(f"{path} has no 'Instruments:' line in its Music section")


def level_ids(path: Path) -> list[str]:
    data = read_json(path, "level progression")
    levels = data.get("levels") if isinstance(data, dict) else None
    if not isinstance(levels, list):
        raise InputError(f"{path} needs a 'levels' list")
    return [str(level.get("id")) for level in levels if isinstance(level, dict) and level.get("id")]


def contract_problems(data: dict, root: Path) -> list[str]:
    """Game states that docs/completion.json names and the map leaves without music or silence."""
    if not (root / CONTRACT).is_file():
        return []
    contract = read_json(root / CONTRACT, "completion contract")
    if not isinstance(contract, dict):
        raise InputError(f"{root / CONTRACT} must be a JSON object")
    named = {"starts_at": contract.get("starts_at")}
    lose = contract.get("lose")
    named["lose.screen"] = lose.get("screen") if isinstance(lose, dict) else None
    endings = contract.get("endings")
    for index, ending in enumerate(endings if isinstance(endings, list) else []):
        named[f"endings[{index}].after"] = ending.get("after") if isinstance(ending, dict) else None
    known = {name for entry in data["states"] for name in (entry["state"], *screens_of(entry))}
    return [f"state {name}: {CONTRACT} names it in {key} and the audio map has no such state (or "
            "a state with it in 'screens')" for key, name in named.items()
            if isinstance(name, str) and name.strip() and name not in known]


def screens_of(entry: dict) -> list[str]:
    screens = entry.get("screens")
    return [str(s) for s in screens] if isinstance(screens, list) else []


def later_problems(data: dict, root: Path) -> list[str]:
    """The rules newer than some maps: `--built` turns them into warnings. A new rule for the plan
    goes here, or the flow locks the code of every game that is already being built."""
    problems = unread_files(data) + contract_problems(data, root)
    for entry in data["events"]:
        more = entry.get("variations")
        if more is not None and not (isinstance(more, list) and more
                                     and all(isinstance(f, str) and f for f in more)):
            problems.append(f"event {entry['event']}: 'variations' must list the files of its "
                            "other takes")
        elif len(set(takes_of(entry))) < len(takes_of(entry)):
            problems.append(f"event {entry['event']}: a take is listed twice")
    return problems


def plan_problems(data: dict, instruments: set[str] | None, levels: list[str],
                  without: frozenset[str] = frozenset()) -> list[str]:
    problems: list[str] = []
    states = data["states"]
    names = [s["state"] for s in states]
    for name in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"state {name}: listed twice")
    for entry in states:
        label, kind = f"state {entry['state']}", entry.get("kind")
        if kind not in KINDS:
            problems.append(f"{label}: kind must be one of {', '.join(KINDS)}")
        music, silence = entry.get("music"), entry.get("silence")
        if bool(music) == bool(silence):
            problems.append(f"{label}: give either 'music' (a file) or 'silence' (the reason), "
                            "not both and not neither")
        if music == KEEP and kind in (*NEVER_SILENT, "ending"):
            problems.append(f"{label}: a {kind} state names its own music, not '{KEEP}'")
        if music and "music" in without:
            problems.append(f"{label}: the person asked for no music; give 'silence' instead")
        if silence and kind in NEVER_SILENT and "music" not in without:
            problems.append(f"{label}: a {kind} state always has music")
        if music and instruments is not None:
            used = entry.get("instruments")
            if not isinstance(used, list) or not used:
                problems.append(f"{label}: list the 'instruments' the cue uses")
            else:
                strange = [i for i in used if str(i).strip().casefold() not in instruments]
                if strange:
                    problems.append(f"{label}: {', '.join(map(str, strange))} not in the style "
                                    "bible's instruments; the music would not sound like one game")
    kinds = {s.get("kind") for s in states}
    for kind in REQUIRED_KINDS:
        if kind not in kinds:
            problems.append(f"no {kind} state: the game has a title, play and an ending, and "
                            "each needs its music or a reasoned silence")
    silent = sum(bool(s.get("silence")) for s in states)
    if "music" not in without and silent > max(1, int(len(states) * MAX_SILENT_SHARE)):
        problems.append(f"{silent} of {len(states)} states are silent; at most one, or "
                        f"{int(MAX_SILENT_SHARE * 100)}% of the states, may be")
    for level in levels:
        if level not in names:
            problems.append(f"level {level} has no state in the audio map")
    if "sfx" in without:
        return problems + ["the person asked for no sound effects: leave 'events' empty"
                           for _ in data["events"][:1]]
    if not data["events"]:
        problems.append("no events: every player action, hit and UI event needs a sound")
    for entry in data["events"]:
        if not entry.get("sound"):
            problems.append(f"event {entry['event']}: needs a 'sound' file")
    return problems
