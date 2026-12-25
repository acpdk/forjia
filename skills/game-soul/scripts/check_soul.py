#!/usr/bin/env python3
"""Check that a game keeps its soul: no obvious choices, a style bible, no clichés, no look-alikes.

Subcommands (each prints one JSON object with --json):
  obvious FILE [--judged]   .forjia/soul/obvious.json: every key decision discarded the five most
                            obvious options, explains its choice from the seed and does not
                            repeat the choice of another game of the person. With --judged, or
                            once 'judge' is filled: an agent that did not write the choices
                            listed the obvious options again without seeing them, compared each
                            choice with the nearest of all, and found another idea, not other
                            words for the same one. A game with a story (content.narrative in
                            the brief) also decides its ending
  bible FILE                docs/style-bible.md: every section filled, references from outside
                            video games, a palette that is not all grey, a seed trace, and no
                            reference that models repeat (assets/repeated-ideas.json) or that
                            another game of the person already used
  text PATH... [--bible F]  player-facing text with no vetoed cliché (assets/cliches.json) and
                            none of the bible's own banned phrases. The working notes of a line
                            table (meaning, context and the like) are not player-facing
  screenshots FILE          .forjia/soul/screenshot-test.json: every capture and text was described
                            blind, every track measured, and none is mistaken for a known game
  cohesion FILE --bible F   .forjia/soul/cohesion.json: every artifact of the finished game was
                            judged against each cohesion rule of its domain in the bible, every
                            domain has artifacts, and nothing breaks a rule (one game, not a
                            collage of styles)

The person's other games are the ForjIA projects (a game.yaml or .forjia/brief.json) in the folder
that holds this one. What the person asked for in their own words (quoted in .forjia/brief.json)
wins: a work or an earlier game of theirs that they named is never refused.

When the person asked for a game with no music or no sound effects (check_audio_map.py
`left_out`, read from the current folder's brief or game.yaml), the checks that need them are
dropped.

--json goes before or after the subcommand.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import colorsys
import csv
import importlib.util
import io
import json
import re
import sys
import unicodedata
from pathlib import Path

# Windows consoles default to a legacy code page; game text may be in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

CLICHES = Path(__file__).resolve().parents[1] / "assets" / "cliches.json"
REPEATED = CLICHES.with_name("repeated-ideas.json")
BIBLE = "docs/style-bible.md"
OBVIOUS = ".forjia/soul/obvious.json"
PROJECT = ("game.yaml", ".forjia/brief.json")
KEY_DECISIONS = ("premise", "protagonist", "mechanic", "palette", "music", "title")
OBVIOUS_MIN = 5
MIN_DIFFERENCE_WORDS = 6  # shorter says "it is different", not how; common practice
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
TEXT_SUFFIXES = {".md", ".txt", ".json", ".csv", ".tsv", ".po", ".pot", ".yaml", ".yml",
                 ".ink", ".yarn", ".dialogue", ".xliff", ".html"}
# Columns of a line table and its scenes.csv that no player reads (dialogue-writing). They say in
# plain words what a line means, and a list of banned words may not stand in the way of that.
NOTES = {"meaning", "context", "keep", "known", "purpose"}
HEX_RE = re.compile(r"#([0-9a-fA-F]{6})\b")
LIST_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(.*\S)\s*$")
COMMENT_RE = re.compile(r"<!--.*?-->", re.DOTALL)
PLACEHOLDER_RE = re.compile(r"<[a-z][^>\n]*>", re.IGNORECASE)
ALLOWED_RE = re.compile(r"^\s*(?:[-*]\s+)?`?([A-Za-z0-9-]+)`?\s*[:—]\s*(\S.*)$")
GREY_SATURATION = 0.2  # common practice: below this an HSV colour reads as grey or brown-grey
MAX_BYTES = 2_000_000


class InputError(Exception):
    pass


def left_out() -> frozenset[str]:
    """"music" and "sfx" when the person asked for a game without them."""
    script = Path(__file__).resolve().parents[2] / "audio-to-engine/scripts/check_audio_map.py"
    if not script.is_file():
        return frozenset()
    spec = importlib.util.spec_from_file_location("soul_audio_map", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    try:
        return module.left_out(Path("."))
    except module.InputError as error:
        raise InputError(str(error)) from None


def has_story() -> bool:
    """The brief of this folder asks for a story."""
    brief = Path(".forjia/brief.json")
    data = read_json(brief, "brief") if brief.is_file() else {}
    content = data.get("content") if isinstance(data, dict) else None
    return isinstance(content, dict) and content.get("narrative") is True


def text(value) -> str | None:
    return value.strip() if isinstance(value, str) and value.strip() else None


def read_json(path: Path, what: str):
    try:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path} is too large for a {what}")
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise InputError(f"{path}: no such {what} file") from None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as error:
        raise InputError(f"{path}: cannot read the {what}: {error}") from None


def words(value: str) -> set[str]:
    return set(re.findall(r"\w+", value.lower()))


def same_idea(choice: str, obvious: str) -> bool:
    a, b = words(choice), words(obvious)
    if not a or not b:
        return False
    return a == b or len(a & b) / len(a | b) >= 0.6


# ---------------------------------------------------------------- other games


def project_of(file: Path, relative: str) -> Path | None:
    """The ForjIA project that holds `file` at `relative`, or None."""
    file = file.resolve()
    root = file.parents[len(Path(relative).parts) - 1]
    return root if file == root / relative and is_game(root) else None


def other_games(root: Path | None, relative: str) -> list[tuple[str, Path]]:
    """(folder name, the same file) of every other ForjIA project beside this one, except those
    the person named: a second part takes from the first on purpose."""
    if root is None:
        return []
    asked = person_words(root)
    return [(game.name, game / relative) for game in sorted(root.parent.iterdir())
            if game != root and (game / relative).is_file() and is_game(game)
            and not any(names(asked, title) for title in titles(game))]


def titles(game: Path) -> list[str]:
    path = game / "game.yaml"
    lines = path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""
    named = re.search(r"^\s+name\s*:\s*[\"']?([^\"'#\n]+)", lines, re.MULTILINE)
    return [game.name, *([named[1]] if named else [])]


def plain(value: str) -> str:
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode().lower()
    return " ".join(re.findall(r"[a-z0-9]+", folded))


def names(asked: str, title: str) -> bool:
    return bool(plain(title)) and f" {plain(title)} " in f" {plain(asked)} "


def person_words(root: Path | None) -> str:
    """What the person said, from the brief's fields that quote them; never what the agent chose
    (the brief's pitch and references may be the agent's)."""
    path = root / ".forjia/brief.json" if root else None
    brief = read_json(path, "brief") if path and path.is_file() else {}
    brief = brief if isinstance(brief, dict) else {}
    settled, soul = (brief.get(k) if isinstance(brief.get(k), dict) else {}
                     for k in ("settled", "soul"))
    said = [brief.get(k) for k in ("deliverable_asked", "art_style", "constraints", "notes")]
    said += [row.get("words") for row in settled.values() if isinstance(row, dict)]
    if soul.get("seed_source") != "agent":
        said += [soul.get("seed"), soul.get("personal_details")]
    flat = [w for part in said for w in (part if isinstance(part, list) else [part])]
    return "\n".join(w for w in flat if isinstance(w, str))


def is_game(folder: Path) -> bool:
    return any((folder / name).is_file() for name in PROJECT)


def reference_id(name: str) -> str:
    """A reference as an id for "Allowed on purpose": `the-little-prince`."""
    return "-".join(plain(name).split()[:4])


def references_of(markdown: str) -> list[str]:
    return [row[0] for row in table_rows(sections(COMMENT_RE.sub("", markdown)).get(
        "references outside games", []))]


def repeated_references(file: Path, markdown: str, allowed: dict) -> list[str]:
    ideas = read_json(REPEATED, "list of repeated ideas")["ideas"]
    root = project_of(file, BIBLE)
    asked = person_words(root)
    others = [(name, ref) for name, path in other_games(root, BIBLE) if readable(path)
              for ref in references_of(path.read_text(encoding="utf-8"))]
    found = []
    for ref in references_of(markdown):
        idea = next((i for i in ideas if re.search(i["pattern"], ref, re.IGNORECASE)), None)
        if idea:
            if idea["id"] not in allowed and not re.search(idea["pattern"], asked, re.IGNORECASE):
                found.append(f"reference '{ref}': models give it for any game; take one from the "
                             f"seed's own place, trade or people, or allow `{idea['id']}` on "
                             "purpose with its reason. If the person asked for it, quote them in "
                             "the brief's `notes`")
            continue
        game = next((name for name, theirs in others if same_idea(ref, theirs)), None)
        if game and reference_id(ref) not in allowed:
            found.append(f"reference '{ref}' is already in the game '{game}'; choose another, or "
                         f"allow `{reference_id(ref)}` on purpose with its reason")
    return found


def repeated_choices(file: Path, data) -> list[str]:
    """Key decisions that another game of the person already made, as in a series on purpose."""
    def choices(source) -> dict[str, dict]:
        rows = source.get("decisions") if isinstance(source, dict) else None
        return {str(r.get("decision")).strip().lower(): r for r in rows or []
                if isinstance(r, dict) and text(r.get("choice"))}
    found, mine = [], choices(data)
    for game, path in other_games(project_of(file, OBVIOUS), OBVIOUS):
        try:
            theirs = choices(read_json(path, "obvious-options"))
        except InputError:
            continue  # a broken file of another game is not this game's problem
        found += [f"{name}: the choice '{row['choice']}' is the one of the game '{game}'; choose "
                  "another, or say why in 'repeated_on_purpose'" for name, row in mine.items()
                  if name in theirs and same_idea(row["choice"], theirs[name]["choice"])
                  and text(row.get("repeated_on_purpose")) is None]
    return found


# ---------------------------------------------------------------- obvious


def nearest_problems(name: str, nearest, obvious: list[str]) -> list[str]:
    """Shared words miss an obvious idea told in other words, so a judge compares the meaning."""
    if not isinstance(nearest, dict) or nearest.get("option") not in obvious:
        return [f"{name}: 'nearest.option' must copy the obvious option closest in meaning to the "
                "choice"]
    if nearest.get("same") is not False:
        return [f"{name}: the choice is the obvious option '{nearest['option']}' in other words; "
                "push past it" if nearest.get("same") is True else
                f"{name}: 'nearest.same' must be true or false: would a player do the same thing?"]
    difference = text(nearest.get("difference"))
    if difference is None or len(words(difference)) < MIN_DIFFERENCE_WORDS:
        return [f"{name}: 'nearest.difference' must say in a sentence what the player does or sees "
                "that the obvious option does not have"]
    return []


def options_problems(name: str, key: str, options) -> list[str]:
    if not isinstance(options, list) or not all(text(o) for o in options):
        return [f"{name}: '{key}' must list the options anyone would think of first"]
    distinct = len({o.strip().lower() for o in options})
    return [] if distinct >= OBVIOUS_MIN else [
        f"{name}: '{key}': list at least {OBVIOUS_MIN} different obvious options; got {distinct}"]


def signature_problems(data: dict, judged: bool) -> list[str]:
    """The author of a choice always finds it new, so another agent judges it."""
    author, judge = text(data.get("author")), text(data.get("judge"))
    if author is None:
        return ["'author' must name who made and wrote the choices"]
    if judged and judge is None:
        return ["'judge' must name who compared the choices with the obvious options: a fresh "
                "agent that did not choose"]
    if judge and judge.casefold() == author.casefold():
        return ["'author' and 'judge' must name two different agents: whoever made a choice does "
                "not judge it"]
    return []


def obvious_problems(data, judged: bool) -> list[str]:
    if not isinstance(data, dict) or not isinstance(data.get("decisions"), list):
        return ["the file must be an object with a 'decisions' list"]
    judged = judged or text(data.get("judge")) is not None
    found, seen = signature_problems(data, judged), set()
    if PLACEHOLDER_RE.search(json.dumps([data.get("author"), data["decisions"]])):
        found.append("a template placeholder <...> is left")
    for index, item in enumerate(data["decisions"]):
        if not isinstance(item, dict) or text(item.get("decision")) is None:
            found.append(f"decisions[{index}]: needs a 'decision' name")
            continue
        name = item["decision"].strip().lower()
        seen.add(name)
        lists = ("obvious", "fresh") if judged else ("obvious",)
        found += [p for key in lists for p in options_problems(name, key, item.get(key))]
        obvious = [o for key in lists if isinstance(item.get(key), list)
                   for o in item[key] if text(o)]
        choice = text(item.get("choice"))
        if choice is None:
            found.append(f"{name}: 'choice' is empty")
        else:
            close = [o for o in obvious if same_idea(choice, o)]
            if close:
                found.append(f"{name}: the choice '{choice}' is one of the discarded obvious "
                             f"options ('{close[0]}'); push past it")
            found += nearest_problems(name, item.get("nearest"), obvious) if judged else []
        link = text(item.get("seed_link"))
        if link is None or len(words(link)) < 6:
            found.append(f"{name}: 'seed_link' must say in a full sentence how the choice "
                         "comes from the seed")
    keys = (*KEY_DECISIONS, *(("ending",) if has_story() else ()))
    missing = [d for d in keys if d not in seen and d not in left_out()]
    if missing:
        found.append(f"missing key decisions: {', '.join(missing)}")
    return found


# ---------------------------------------------------------------- bible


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


# ---------------------------------------------------------------- text


def readable(path: Path) -> bool:
    try:
        path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    return True


def text_files(paths: list[Path]) -> tuple[list[Path], list[str]]:
    """Text files under the paths. A missing path is bad input, so a typo never passes."""
    files, warnings = [], []
    for path in paths:
        if path.is_file():
            candidates = [path]
        elif path.is_dir():
            candidates = sorted(p for p in path.rglob("*")
                                if p.is_file() and p.suffix.lower() in TEXT_SUFFIXES)
        else:
            raise InputError(f"{path} does not exist; pass only folders and files that exist")
        for candidate in candidates:
            if readable(candidate):
                files.append(candidate)
            else:
                warnings.append(f"{candidate} is not UTF-8 text; skipped")
    return files, warnings


def seen(path: Path) -> list[tuple[int, str]]:
    """The numbered lines of a file that reach the player, without the notes of a line table and
    the voice sheets beside it, which name the words a character never says."""
    said = path.read_text(encoding="utf-8")
    if path.suffix.lower() == ".md" and said.startswith("# Voice sheet:"):
        return []
    if path.suffix.lower() == ".csv":
        rows = csv.reader(io.StringIO(said.lstrip("\ufeff")))
        notes = [n for n, name in enumerate(next(rows, [])) if name.strip().lower() in NOTES]
        if notes:
            return [(rows.line_num, "\n".join(c for n, c in enumerate(row) if n not in notes))
                    for row in rows]
    return list(enumerate(said.splitlines(), 1))


def text_hits(files: list[Path], allowed: dict, banned: list[str]) -> list[dict]:
    rules = [(c["id"], re.compile(c["pattern"], 0 if c.get("case_sensitive") else re.IGNORECASE))
             for c in read_json(CLICHES, "cliché list")["cliches"] if c["id"] not in allowed]
    rules += [("banned", re.compile(re.escape(b), re.IGNORECASE)) for b in banned]
    hits = []
    for path in files:
        for number, line in seen(path):
            for rule_id, pattern in rules:
                match = pattern.search(line)
                if match:
                    hits.append({"file": str(path), "line": number, "cliche": rule_id,
                                 "match": match.group(0)})
    return hits


# ---------------------------------------------------------------- screenshots


def artifact_exists(root: Path, artifact: str) -> bool:
    try:
        return (root / artifact).exists()
    except (OSError, ValueError):
        return False


def screenshot_problems(data, root: Path) -> list[str]:
    if not isinstance(data, dict):
        return ["the file must be a JSON object"]
    found = []
    neighbours = data.get("neighbours")
    if not isinstance(neighbours, list) or len({str(n).lower() for n in neighbours}) < 3:
        found.append("'neighbours' must list at least 3 well-known games of the genre")
    items = data.get("items")
    if not isinstance(items, list) or not items:
        return [*found, "'items' must list every capture, text excerpt and track judged"]
    if not any(isinstance(i, dict) and i.get("kind") == "image" for i in items):
        found.append("judge at least one capture (kind image)")
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            found.append(f"items[{index}] must be an object")
            continue
        name = text(item.get("artifact")) or f"items[{index}]"
        if item.get("kind") not in ("image", "text", "audio"):
            found.append(f"{name}: 'kind' must be image, text or audio")
        if text(item.get("artifact")) and not artifact_exists(root, item["artifact"]):
            found.append(f"{name}: the artifact does not exist")
        if item.get("kind") == "audio":
            if text(item.get("measured")) is None:
                found.append(f"{name}: an agent cannot hear: give what a tool 'measured' (forjia "
                             "audio report, the score's key, tempo and instruments)")
        elif text(item.get("blind_description")) is None:
            found.append(f"{name}: needs the 'blind_description' written before comparing")
        confused = text(item.get("confused_with"))
        verdict = item.get("verdict")
        if verdict not in ("pass", "fail"):
            found.append(f"{name}: 'verdict' must be pass or fail")
        elif verdict == "fail" or confused:
            found.append(f"{name}: could be mistaken for {confused or 'a known game'}; change "
                         "it toward the style bible and judge it again")
    return found


# ---------------------------------------------------------------- cohesion


def cohesion_problems(data, rules: dict[str, str], root: Path, levels: list[str]) -> list[str]:
    if not isinstance(data, dict) or not isinstance(data.get("artifacts"), list) \
            or not isinstance(data.get("verdicts"), list):
        return ["the file must be an object with 'artifacts' and 'verdicts' lists"]
    found = []
    artifacts: dict[str, list[str]] = {}
    for index, item in enumerate(data["artifacts"]):
        name = text(item.get("id")) if isinstance(item, dict) else None
        if name is None:
            found.append(f"artifacts[{index}] needs an 'id'")
            continue
        domains = item.get("domains")
        if not isinstance(domains, list) or not domains or \
                any(d not in COHESION_DOMAINS for d in domains):
            found.append(f"{name}: 'domains' must list domains from {', '.join(COHESION_DOMAINS)}")
            domains = []
        files = item.get("files")
        if not isinstance(files, list) or not files:
            found.append(f"{name}: 'files' must list the captures or audio files judged")
        else:
            found += [f"{name}: {f} does not exist" for f in files
                      if not (isinstance(f, str) and artifact_exists(root, f))]
        artifacts[name] = domains
    used = {d for domains in artifacts.values() for d in domains}
    ruled = {rule.rsplit("-", 1)[0] for rule in rules}
    for domain in sorted(ruled - used):
        found.append(f"no artifact judged for the '{domain}' rules of the bible")
    for level in levels:
        if "scenery" not in artifacts.get(level, []):
            found.append(f"level {level}: needs an artifact with id {level} in domain scenery")
    verdicts: dict[tuple[str, str], dict] = {}
    for index, verdict in enumerate(data["verdicts"]):
        if not isinstance(verdict, dict) or verdict.get("rule") not in rules \
                or verdict.get("artifact") not in artifacts:
            found.append(f"verdicts[{index}]: 'artifact' and 'rule' must name an artifact here "
                         "and a rule id of the bible (art-1, music-2, ...)")
            continue
        verdicts[(verdict["artifact"], verdict["rule"])] = verdict
        if not isinstance(verdict.get("fits"), bool) or text(verdict.get("evidence")) is None:
            found.append(f"{verdict['artifact']} {verdict['rule']}: needs 'fits' true or false "
                         "and the 'evidence' seen")
        elif not verdict["fits"]:
            found.append(f"{verdict['artifact']} breaks {verdict['rule']} "
                         f"('{rules[verdict['rule']]}'): {verdict['evidence']}; change it "
                         "toward the rule and judge it again")
    for name, domains in artifacts.items():
        for rule in rules:
            if rule.rsplit("-", 1)[0] in domains and (name, rule) not in verdicts:
                found.append(f"{name}: no verdict for {rule}")
    return found


def level_ids(path: Path) -> list[str]:
    data = read_json(path, "level progression")
    levels = data.get("levels") if isinstance(data, dict) else None
    if not isinstance(levels, list):
        raise InputError(f"{path} needs a 'levels' list")
    return [str(level["id"]) for level in levels if isinstance(level, dict) and level.get("id")]


# ---------------------------------------------------------------- command line


def emit(args, ok: bool, summary: str, data: dict, warnings: list[str] | None = None) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data,
                          "warnings": warnings or [], "next": None},
                         indent=2, ensure_ascii=False))
    else:
        print(summary)
        for line in data.get("problems", []):
            print(f"  problem: {line}")
        for hit in data.get("hits", []):
            print(f"  {hit['file']}:{hit['line']}: {hit['cliche']}: {hit['match']}")
        for line in warnings or []:
            print(f"  warning: {line}")
    return 0 if ok else 1


def read_bible(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise InputError(f"{path}: cannot read the style bible: {error}") from None


def run(args) -> int:
    if args.command == "obvious":
        data = read_json(Path(args.file), "obvious-options")
        found = obvious_problems(data, args.judged) + repeated_choices(Path(args.file), data)
        waiting = [] if found or text(data.get("judge")) else [
            "not judged yet: a fresh agent fills 'fresh', 'nearest' and 'judge', then --judged"]
        return emit(args, not found, "Every key decision pushed past the obvious." if not found
                    else f"{len(found)} problem(s) with the obvious options.",
                    {"problems": found}, waiting)
    if args.command == "bible":
        markdown = read_bible(Path(args.file))
        found, info = bible_problems(markdown)
        found += repeated_references(Path(args.file), markdown, info["allowed"])
        return emit(args, not found, "Style bible passes." if not found
                    else f"{len(found)} problem(s) in the style bible.",
                    {"problems": found, **info})
    if args.command == "text":
        allowed, banned = {}, []
        if args.bible:
            _, info = bible_problems(read_bible(Path(args.bible)))
            allowed, banned = info["allowed"], info["banned"]
        files, warnings = text_files([Path(p) for p in args.paths])
        if not files:
            return emit(args, True, "No player-facing text file found; nothing to check.",
                        {"files": 0, "hits": [], "allowed": sorted(allowed)},
                        [*warnings, "no text file found: keep player-facing text in data "
                         "files (localization) so it can be checked"])
        hits = text_hits(files, allowed, banned)
        return emit(args, not hits, f"{len(files)} file(s) checked, {len(hits)} cliché(s) found.",
                    {"files": len(files), "hits": hits, "allowed": sorted(allowed)}, warnings)
    if args.command == "cohesion":
        bible = read_bible(Path(args.bible))
        bible_found, _ = bible_problems(bible)
        rules, _ = cohesion_rules(sections(COMMENT_RE.sub("", bible)).get("cohesion"))
        if not rules:
            raise InputError(f"{args.bible} has no cohesion rules; run the bible check first")
        levels = level_ids(Path(args.levels)) if args.levels else []
        found = cohesion_problems(read_json(Path(args.file), "cohesion review"), rules,
                                  Path(args.root), levels)
        return emit(args, not found, "Every artifact follows the bible's cohesion rules."
                    if not found else f"{len(found)} cohesion problem(s).",
                    {"problems": found, "rules": sorted(rules)},
                    [f"bible: {p}" for p in bible_found])
    found = screenshot_problems(read_json(Path(args.file), "screenshot test"), Path(args.root))
    return emit(args, not found, "Nothing could be mistaken for a known game." if not found
                else f"{len(found)} problem(s) in the screenshot test.", {"problems": found})


def parser() -> argparse.ArgumentParser:
    main = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    main.add_argument("--json", action="store_true", help="print one JSON object")
    sub = main.add_subparsers(dest="command", required=True)
    options = sub.add_parser("obvious", help="check .forjia/soul/obvious.json")
    options.add_argument("file")
    options.add_argument("--judged", action="store_true",
                         help="fail until another agent judged the choices")
    sub.add_parser("bible", help="check docs/style-bible.md").add_argument("file")
    scan = sub.add_parser("text", help="scan player-facing text for clichés")
    scan.add_argument("paths", nargs="+")
    scan.add_argument("--bible", help="style bible: its allowed ids and banned phrases apply")
    shots = sub.add_parser("screenshots", help="check .forjia/soul/screenshot-test.json")
    shots.add_argument("file")
    shots.add_argument("--root", default=".", help="folder the artifact paths are relative to")
    together = sub.add_parser("cohesion", help="check .forjia/soul/cohesion.json")
    together.add_argument("file")
    together.add_argument("--bible", required=True, help="docs/style-bible.md: its cohesion rules")
    together.add_argument("--levels", help="docs/levels/progression.json: every level judged")
    together.add_argument("--root", default=".", help="folder the file paths are relative to")
    for command in sub.choices.values():  # SUPPRESS keeps a --json given before the subcommand
        command.add_argument("--json", action="store_true", default=argparse.SUPPRESS,
                             help="print one JSON object")
    return main


def main(argv: list[str]) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except (InputError, AttributeError, LookupError, RecursionError, TypeError, ValueError) as exc:
        error = exc if isinstance(exc, InputError) else f"bad input: {type(exc).__name__}: {exc}"
        if args.json:
            print(json.dumps({"ok": False, "summary": str(error), "data": {}, "warnings": [],
                              "next": None}, ensure_ascii=False))
        else:
            print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
