"""The text of a game as the player meets it: its tables, its scenes in order and who speaks.
Not a command."""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

SCENES = "scenes.csv"  # beside each line table: scene, order, on_screen, known, purpose
SCREEN_TEXT = "T"  # the label of the text no one speaks: prompts, objectives, menus
MAX_ON_SCREEN = 160  # one neutral sentence; a longer one explains the scene (common practice)
MAX_BYTES = 50_000_000
PLACEHOLDER = re.compile(r"^<[^<>]+>$")


class InputError(Exception):
    pass


def read_table(path: Path, needed: tuple[str, ...] = ("id", "text")) -> list[dict]:
    if not path.is_file():
        raise InputError(f"file not found: {path}")
    if path.stat().st_size > MAX_BYTES:
        raise InputError(f"{path}: larger than 50 MB")
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            if not set(needed) <= set(reader.fieldnames or []):
                raise InputError(f"{path}: needs at least the columns {' and '.join(needed)}")
            rows = []
            for row in reader:
                row = {k: (v or "").strip() for k, v in row.items()
                       if isinstance(k, str) and isinstance(v, str | None)}
                rows.append({**dict.fromkeys(needed, ""), **row})
            return rows
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: not UTF-8 text") from exc


def tables_of(names: list[str]) -> tuple[list[Path], list[str]]:
    """The tables named, with every table of a named folder and its subfolders, and the folders that
    do not exist yet: a story scene may be written after the conversations. A missing .csv is an
    error, and so is one in a folder that is no line table: its lines would reach no reader."""
    found, absent, strange = [], [], []
    for name in names:
        path = Path(name)
        if path.is_dir():
            inside = [p for p in sorted(path.rglob("*")) if p.is_file()
                      and p.suffix.lower() == ".csv" and p.name != SCENES]
            strange += [p.as_posix() for p in inside if not {"id", "text"} <= set(_header(p))]
            found += inside
        elif path.suffix.lower() == ".csv":
            found.append(path)
        else:
            absent.append(name)
    if strange:
        raise InputError(f"no columns id and text in {', '.join(strange)}: give a line table its "
                         "header, or keep what no player reads in another folder")
    if not found:
        raise InputError(f"no table with the columns id and text in: {', '.join(names)}")
    return list(dict.fromkeys(found)), absent


def _header(path: Path) -> list[str]:
    try:
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return next(csv.reader(handle), [])
    except UnicodeDecodeError as exc:
        raise InputError(f"{path}: not UTF-8 text") from exc


def _order(row: dict) -> float | None:
    try:
        return float(row.get("order", ""))
    except ValueError:
        return None


def scene_rows(tables: list[Path]) -> tuple[list[dict], list[str]]:
    """Every scene in order of play: by `order` when the tables give one, else as written."""
    rows, problems = [], []
    for folder in dict.fromkeys(t.parent for t in tables):
        if (folder / SCENES).is_file():
            rows += read_table(folder / SCENES, ("scene",))
    names = [r["scene"] for r in rows]
    problems += [f"scene {n}: two rows in {SCENES}" for n in sorted({n for n in names
                                                                    if names.count(n) > 1})]
    given = [_order(r) for r in rows]
    if any(o is not None for o in given):
        problems += [f"scene {r['scene']}: give its 'order' in play as a number, like the others"
                     for r, o in zip(rows, given) if o is None]
        rows = [r for _, r in sorted(zip(given, rows), key=lambda p: (p[0] is None, p[0] or 0))]
    return rows, problems


def in_play(tables: list[Path]) -> tuple[list[dict], list[str]]:
    """The scenes in order of play, each with its lines and their labels, and what the writer left
    out. The last one holds the text no one speaks. A line belongs to the scene whose name is the
    longest start of its id."""
    scenes, problems = scene_rows(tables)
    by_name = {s["scene"]: {**s, "lines": []} for s in scenes}
    loose = {"scene": "", "on_screen": "", "lines": []}
    lost: dict[str, str] = {}
    for table in tables:
        for row in read_table(table):
            if not row["text"]:
                continue
            if not row.get("speaker"):
                loose["lines"].append(row)
                continue
            parts = row["id"].split(".")
            name = next((n for n in (".".join(parts[:k]) for k in range(len(parts), 0, -1))
                         if n in by_name), None)
            if name is None:
                lost.setdefault(row["id"].rsplit(".", 1)[0], row["id"])
            else:
                by_name[name]["lines"].append(row)
    problems += [f"scene {name}: no row in {SCENES} (first line {first}): write its on_screen, "
                 "known and purpose" for name, first in lost.items()]
    ordered = [s for s in by_name.values() if s["lines"]]
    for number, scene in enumerate(ordered, 1):
        scene["label"] = str(number)
        problems += _scene_problems(scene)
    problems += _reply_problems(ordered)
    ordered += [{**loose, "label": SCREEN_TEXT}] if loose["lines"] else []
    for scene in ordered:
        for number, row in enumerate(scene["lines"], 1):
            row["label"] = f"{scene['label']}.{number}"
    return ordered, problems


def _scene_problems(scene: dict) -> list[str]:
    where, found = f"scene {scene['scene']}", []
    for key, what in (("on_screen", "who is there and what just happened in play"),
                      ("known", "what the player already knows that its lines use"),
                      ("purpose", "what happens in it, in one plain sentence")):
        said = scene.get(key, "")
        if not said or PLACEHOLDER.match(said):
            found.append(f"{where}: no '{key}' in {SCENES}: {what}")
    if len(scene.get("on_screen", "")) > MAX_ON_SCREEN:
        found.append(f"{where}: on_screen is over {MAX_ON_SCREEN} characters: say who is there and "
                     "what just happened, never what the lines mean")
    for row in scene["lines"]:
        meaning = row.get("meaning", "")
        if not meaning or PLACEHOLDER.match(meaning):
            found.append(f"{row['id']}: no 'meaning': what the player must understand, plainly")
        elif plain_text(meaning) == plain_text(row["text"]) and len(meaning.split()) > 3:
            found.append(f"{row['id']}: 'meaning' repeats the line: say it in plain words")
    return found


def _reply_problems(scenes: list[dict]) -> list[str]:
    """`after` names a line of the same scene, or a choice the player has met in an earlier one."""
    found, met = [], set()
    for scene in scenes:
        here = {row["id"] for row in scene["lines"]}
        found += [f"{row['id']}: 'after' names {row['after']}, no line of its scene and no choice "
                  "of an earlier one" for row in scene["lines"]
                  if row.get("after") and row["after"] not in here | met]
        met |= {row["id"] for row in scene["lines"] if kind_of(row) == "choice"}
    return found


def _talk(scene: dict) -> list[dict]:
    return [r for r in scene["lines"] if kind_of(r) not in ("choice", "bark")]


def unnamed_scene(scenes: list[dict]) -> str:
    """The label of the scene to read with its names hidden: the last one where two people already
    heard under their names say two lines or more each. Empty when there is none."""
    heard, found = set(), ""
    for scene in scenes:
        if scene["label"] == SCREEN_TEXT:
            continue
        counts = Counter(speaker_of(r) for r in _talk(scene))
        if sum(n > 1 for who, n in counts.items() if who in heard) > 1:
            found = scene["label"]
        heard |= set(counts)
    return found


def unnamed_lines(scenes: list[dict], label: str) -> list[dict]:
    """Its lines with a hidden name. Somebody who speaks there for the first time keeps the name."""
    heard: set[str] = set()
    for scene in scenes:
        if scene["label"] == label:
            return [r for r in _talk(scene) if speaker_of(r) in heard]
        heard |= {speaker_of(r) for r in _talk(scene)}
    return []


def plain_text(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def fingerprint(scenes: list[dict]) -> str:
    """Of what the reader sees, so an answer never passes to other words."""
    seen = [[s["on_screen"], [[speaker_of(r), kind_of(r), r["text"], r.get("after", "")]
                              for r in s["lines"]]] for s in scenes]
    return hashlib.sha256(json.dumps(seen, ensure_ascii=False).encode()).hexdigest()


def speaker_of(row: dict) -> str:
    """The name on the player's screen: the column `name` when it is not the speaker's id."""
    return row.get("name") or row.get("speaker", "")


def kind_of(row: dict) -> str:
    kind = row.get("kind", "").lower()
    return "bark" if row["id"].startswith("bark.") else kind
