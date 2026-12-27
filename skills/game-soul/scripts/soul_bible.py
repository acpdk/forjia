"""The sections docs/style-bible.md must hold, and the rules it sets."""

from __future__ import annotations

import colorsys
import re
from pathlib import Path

from soul_files import InputError, left_out, words

BIBLE_SECTIONS = ("seed", "core emotion", "odd rule", "tone", "palette", "writing voice",
                  "sound", "music", "cohesion", "references outside games", "neighbours",
                  "seed trace")
SECTION_OF = {"music": "music", "sfx": "sound"}  # bible section of a part a game may leave out
MUSIC_LINES = ("instruments", "key", "tempo", "motif")
MAX_INSTRUMENTS = 8  # a short list keeps every cue sounding like one game; common practice
COHESION_DOMAINS = ("art", "characters", "scenery", "ui", "vfx", "music", "sfx", "voice",
                    "writing")
COHESION_REQUIRED = ("art", "scenery", "ui", "music", "sfx")
MEDIA = ("film", "painting", "photography", "music", "literature", "poetry", "comics",
         "architecture", "craft", "place", "theatre", "dance", "design", "science", "food",
         "fashion", "sculpture", "radio", "board game", "other")
GAME_MEDIA = ("game", "games", "juego", "juegos")  # board games are welcome; video games are not
HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")
LIST_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(.*\S)\s*$")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
PLACEHOLDER_RE = re.compile(r"<[a-z][^>\n]*>", re.IGNORECASE)
ALLOWED_RE = re.compile(r"^\s*(?:[-*]\s+)?`?([A-Za-z0-9-]+)`?\s*[:—]\s*(\S.*)$")
GREY_SATURATION = 0.2  # common practice: below this an HSV colour reads as grey or brown-grey


def sections(markdown: str) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    current = None
    for line in markdown.splitlines():
        heading = re.match(r"^##\s+(.+?)\s*$", line)
        if heading:
            current = heading.group(1).strip().lower()
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return found


def list_items(lines: list[str]) -> list[str]:
    return [m.group(1) for m in (LIST_RE.match(line) for line in lines) if m]


def table_rows(lines: list[str]) -> list[list[str]]:
    rows = []
    for line in lines:
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue
        rows.append(cells)
    return rows[1:] if rows else []


def is_grey(hex_value: str) -> bool:
    r, g, b = (int(hex_value[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return colorsys.rgb_to_hsv(r, g, b)[1] < GREY_SATURATION


def bible_problems(markdown: str) -> tuple[list[str], dict]:
    found = []
    parts = sections(COMMENT_RE.sub("", markdown))
    without = {SECTION_OF[part] for part in left_out()}
    for name in BIBLE_SECTIONS:
        if name in without:
            continue
        body = "\n".join(parts.get(name, [])).strip()
        if not body:
            found.append(f"section '## {name.capitalize()}' is missing or empty")
    if PLACEHOLDER_RE.search(COMMENT_RE.sub("", markdown)):
        found.append("a template placeholder <...> is left")
    for name, least in (("tone", 3), ("writing voice", 3), ("sound", 3), ("neighbours", 3)):
        if name not in without and parts.get(name) is not None \
                and len(list_items(parts[name])) < least:
            found.append(f"'{name}' needs at least {least} list items")
    if parts.get("writing voice") is not None and \
            not any(line.lstrip().startswith(">") for line in parts["writing voice"]):
        found.append("'writing voice' needs a sample line as a quote (> ...)")
    colours = HEX_RE.findall("\n".join(parts.get("palette", [])))
    if parts.get("palette") is not None:
        if len(colours) < 4:
            found.append("'palette' needs at least 4 colours as #rrggbb")
        elif all(is_grey(c) for c in colours):
            found.append("every palette colour is grey or brown-grey (the post-apocalyptic "
                         "grey cliché); add a colour that comes from the seed")
    refs = table_rows(parts.get("references outside games", []))
    if parts.get("references outside games") is not None:
        media = set()
        for row in refs:
            medium = row[1].strip().lower() if len(row) > 1 else ""
            if medium in GAME_MEDIA or any(v in medium for v in ("video game", "videogame",
                                                                 "videojuego")):
                found.append(f"reference '{row[0]}' is a game; references come from outside "
                             "games (games go under Neighbours)")
            elif medium:
                media.add(medium if medium in MEDIA else "other")
            if len(row) < 3 or not row[2].strip():
                found.append(f"reference '{row[0]}' must say what we take from it")
        if len(refs) < 4 or len(media) < 3:
            found.append("'references outside games' needs at least 4 rows from at least 3 "
                         f"media ({', '.join(MEDIA[:8])}, ...)")
    found += [] if "music" in without else music_problems(parts.get("music"))
    found += cohesion_rules(parts.get("cohesion"))[1]
    trace = table_rows(parts.get("seed trace", []))
    if parts.get("seed trace") is not None:
        if len(trace) < 5:
            found.append("'seed trace' needs at least 5 systems, each explained from the seed")
        for row in trace:
            if len(row) < 2 or len(words(row[1])) < 4:
                found.append(f"seed trace: '{row[0]}' does not say how it comes from the seed")
    allowed = {}
    for line in parts.get("allowed on purpose", []):
        match = ALLOWED_RE.match(line)
        if match:
            allowed[match.group(1).lower()] = match.group(2).strip()
    banned = []
    for line in parts.get("banned", []):
        phrase = re.sub(r"^\s*(?:[-*]|\d+[.)])\s+", "", line).strip(" `\"'")
        phrase = re.sub(r"^(?:no|never|nunca|sin)\s+", "", phrase, flags=re.IGNORECASE)
        if phrase and not phrase.startswith(("|", "#", ">")):
            banned.append(phrase)
    return found, {"colours": len(colours), "references": len(refs), "trace": len(trace),
                   "allowed": allowed, "banned": banned,
                   "cohesion_rules": sorted(cohesion_rules(parts.get("cohesion"))[0])}


def music_problems(lines: list[str] | None) -> list[str]:
    if lines is None:
        return []
    found = []
    items = {}
    for item in list_items(lines):
        key, _, value = item.partition(":")
        items[key.strip(" *`").lower().split(" ")[0]] = value.strip()
    for key in MUSIC_LINES:
        if not items.get(key):
            found.append(f"'music' needs a '{key.capitalize()}: ...' line")
    instruments = [i for i in items.get("instruments", "").split(",") if i.strip()]
    if items.get("instruments") and not 2 <= len(instruments) <= MAX_INSTRUMENTS:
        found.append(f"'music' instruments: list 2 to {MAX_INSTRUMENTS}, comma-separated; every "
                     "cue uses only these, so the whole score sounds like one game")
    return found


def cohesion_rules(lines: list[str] | None) -> tuple[dict[str, str], list[str]]:
    """Rules of the bible's Cohesion table as {"art-1": rule}, numbered per domain in order."""
    if lines is None:
        return {}, []
    rules: dict[str, str] = {}
    found = []
    counts: dict[str, int] = {}
    for row in table_rows(lines):
        domain = row[0].strip(" *`").lower()
        if domain not in COHESION_DOMAINS:
            found.append(f"cohesion: domain '{row[0]}' must be one of "
                         f"{', '.join(COHESION_DOMAINS)}")
            continue
        if len(row) < 3 or len(words(row[1])) < 4 or not row[2].strip():
            found.append(f"cohesion: a '{domain}' rule needs a checkable rule of 4 or more words "
                         "and where it comes from in the seed")
            continue
        counts[domain] = counts.get(domain, 0) + 1
        rules[f"{domain}-{counts[domain]}"] = row[1].strip()
    missing = [d for d in COHESION_REQUIRED if d not in counts and d not in left_out()]
    if missing:
        found.append("cohesion: needs at least one rule for " + ", ".join(missing)
                     + " (every part of the game follows the same direction)")
    return rules, found


def read_bible(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"{path}: cannot read the style bible: {error}") from None
