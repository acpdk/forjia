"""The cold read: the text of a game exactly as its player meets it, and what a reader who has seen
nothing else understood.

Imported by narrative_review.py and by game-orchestrator; it has no command line. The export holds,
in order of play, who speaks, what is on the screen and the words. It never holds an id, the
`context`, the `meaning` or what the writer noted about a scene: a reader who sees those understands
what no player can. Python 3.10+, standard library only.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

EXPORT, STATE, COMPARISON = "cold-read.md", "cold-read.json", "comparison.md"
SCENES = "scenes.csv"  # beside each line table: scene, order, on_screen, known, purpose
SCREEN_TEXT = "T"  # the label of the text no one speaks: prompts, objectives, menus
MAX_ON_SCREEN = 160  # one neutral sentence; a longer one explains the scene (common practice)
MAX_BYTES = 50_000_000
STIFF_SHARE = 0.1  # more lines than this that nobody would say go back; common practice
VOICES_SHARE = 0.75  # with the names hidden, lines given to who says them; common practice
HIDDEN = "[hidden]"  # the speaker of a line whose name the page hides
BLANK_ANSWER = {"says": "", "refers_to": "", "follows": True, "correction": "", "aloud": ""}
UNCLEAR = re.compile(r"\W*unclear\b", re.IGNORECASE)
PLACEHOLDER = re.compile(r"^<[^<>]+>$")

INSTRUCTIONS = """# Cold read

You are a player who knows nothing about this game. This page is all you read: open no file, brief,
story or earlier answer. If you wrote any of this text or know its story, say so and stop.

Read everything once from top to bottom{language}. It is in the order a player meets it: what is on
the screen, who speaks, the words. Then answer from the words alone. Where you had to guess, the
answer is `unclear`: a kind guess hides the fault this reading exists to find.

For each scene, one or two sentences: what is going on, who wants what and what has changed at its
end; or `unclear: <what you cannot tell>`.

For each line:

- `says`: what it says, plainly, in other words than its own; or `unclear: <which words>`.
- `refers_to`: who or what its names, its pronouns and the things it does not name are, from what
  you have read so far; `nothing` when it points at nothing; `unclear: <the word>` when nothing
  before it told you. A line that asks something openly, or says that something is not known, is
  clear.
- `follows`: `false` when you cannot tell why it is said now. People also interrupt, dodge,
  misunderstand and change the subject: that follows when you can tell that it is happening.
- `correction`: the whole line written correctly when it has a language fault: agreement, tense,
  preposition, pronoun, word order, a missing word the sentence needs, spelling, punctuation, a
  phrase nobody says in this language, two regional varieties mixed. A short answer is complete when
  what was just said supplies the rest, and the spoken language of a region is not a fault. Empty
  when nothing is wrong: a line you would have written in another way is not a fault.
- `aloud`: say the line aloud, as this person to that one. When it is correct but nobody there would
  say it so (a tense or a word of books, the full name of what both have just named, sentences with
  nothing that joins them), the way they would say it, in the language of the line. Empty when
  somebody would, when the scenes show a person who speaks so on purpose, and for a choice that
  names an act or a text nobody speaks.

`says` and `refers_to` may be in English or in the language of the game. Answer with this JSON,
every number of the page in it, and nothing else:

```json
{{"reader": "<your agent name and model>",
 "language": "<the language and regional variety you read>",
 "scenes": {{"1": "<what is going on>"}},
 "lines": {{"1.1": {{"says": "", "refers_to": "", "follows": true, "correction": "",
                    "aloud": ""}}}}}}
```
"""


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
        elif _plain(meaning) == _plain(row["text"]) and len(meaning.split()) > 3:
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
        met |= {row["id"] for row in scene["lines"] if _kind(row) == "choice"}
    return found


def _talk(scene: dict) -> list[dict]:
    return [r for r in scene["lines"] if _kind(r) not in ("choice", "bark")]


def unnamed_scene(scenes: list[dict]) -> str:
    """The label of the scene to read with its names hidden: the last one where two people already
    heard under their names say two lines or more each. Empty when there is none."""
    heard, found = set(), ""
    for scene in scenes:
        if scene["label"] == SCREEN_TEXT:
            continue
        counts = Counter(_speaker(r) for r in _talk(scene))
        if sum(n > 1 for who, n in counts.items() if who in heard) > 1:
            found = scene["label"]
        heard |= set(counts)
    return found


def unnamed_lines(scenes: list[dict], label: str) -> list[dict]:
    """Its lines with a hidden name. Somebody who speaks there for the first time keeps the name."""
    heard: set[str] = set()
    for scene in scenes:
        if scene["label"] == label:
            return [r for r in _talk(scene) if _speaker(r) in heard]
        heard |= {_speaker(r) for r in _talk(scene)}
    return []


def _plain(text: str) -> str:
    return " ".join(re.findall(r"\w+", text.casefold()))


def fingerprint(scenes: list[dict]) -> str:
    """Of what the reader sees, so an answer never passes to other words."""
    seen = [[s["on_screen"], [[_speaker(r), _kind(r), r["text"], r.get("after", "")]
                              for r in s["lines"]]] for s in scenes]
    return hashlib.sha256(json.dumps(seen, ensure_ascii=False).encode()).hexdigest()


def _speaker(row: dict) -> str:
    """The name on the player's screen: the column `name` when it is not the speaker's id."""
    return row.get("name") or row.get("speaker", "")


def _kind(row: dict) -> str:
    kind = row.get("kind", "").lower()
    return "bark" if row["id"].startswith("bark.") else kind


def page(scenes: list[dict], language: str | None, unnamed: str = "") -> str:
    """What the reader gets, and all of it."""
    lines = [INSTRUCTIONS.format(language=f", in this language: {language}" if language else "")]
    labels = {row["id"]: row["label"] for scene in scenes for row in scene["lines"]}
    hidden = {row["label"] for row in unnamed_lines(scenes, unnamed)}
    for scene in scenes:
        spoken = scene["label"] != SCREEN_TEXT
        lines += [f"## Scene {scene['label']}", "", f"On the screen: {scene['on_screen']}", ""] \
            if spoken else ["## Scene T: text on the screen, spoken by nobody", "",
                            "Not a conversation: each text is read alone, where its kind says.", ""]
        if hidden and scene["label"] == unnamed:
            lines += [f"The names of the lines marked `{HIDDEN}` are hidden from you, not from the "
                      "player. Add `\"who\"` to each: the name, as this page writes it, of who you "
                      "think says it, by how each one talks and treats the others. A hidden name "
                      "is never a reason for `unclear` or for `false`.", ""]
        last = None
        for row in scene["lines"]:
            kind, after = _kind(row), labels.get(row.get("after", ""))
            if kind != last and kind in ("choice", "bark"):
                lines.append("The player picks one of:" if kind == "choice" else
                             "Heard one at a time during play, never one after another:")
            last = kind
            who = HIDDEN if row["label"] in hidden else _speaker(row) or f"({kind or 'text'})"
            branch = f" (only when the player picked {after})" if after else ""
            lines.append(f"- `{row['label']}`{branch} {who}: {row['text']}")
        lines.append("")
    return "\n".join(lines)


def export(names: list[str], out: Path, writers: list[str], language: str | None) -> tuple[
        list[str], dict, list[str]]:
    """Write the reader's page and its state file. (problems, data, warnings). Answers already given
    to the same words are kept; changed words start with none."""
    tables, absent = tables_of(names)
    scenes, problems = in_play(tables)
    if not writers:
        raise InputError("--writer needs who wrote the text: the reader must be somebody else")
    count = sum(len(s["lines"]) for s in scenes)
    warnings = [f"{name} does not exist yet: its scenes are not in this export" for name in absent]
    unnamed = "" if problems else unnamed_scene(scenes)
    data = {"page": str(out), "scenes": len(scenes), "lines": count, "problems": problems,
            "names_hidden": next((s["scene"] for s in scenes if s["label"] == unnamed), "")}
    if problems:
        return problems, data, warnings
    path = out.with_name(STATE)
    seen, old = fingerprint(scenes), _load(path) if path.is_file() else {}
    kept = old if old.get("seen_sha256") == seen else {}
    state = {"tables": [t.as_posix() for t in tables], "writers": writers, "seen_sha256": seen,
             "unnamed": unnamed, "readings": old.get("readings", 0),
             "reader": kept.get("reader", ""), "language": kept.get("language", ""),
             "scenes": kept.get("scenes", {}), "lines": kept.get("lines", {})}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page(scenes, language, unnamed), encoding="utf-8")
    _save(path, state)
    return [], data, warnings


def _load(path: Path) -> dict:
    if not path.is_file():
        raise InputError(f"file not found: {path}; run `narrative_review.py export` first")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (ValueError, RecursionError) as exc:
        raise InputError(f"{path}: not JSON ({exc})") from exc
    if not isinstance(data, dict):
        raise InputError(f"{path}: must be a JSON object")
    return data


def _save(path: Path, state: dict) -> None:
    path.write_text(json.dumps(state, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")


def _tables(state: dict, root: Path) -> list[Path]:
    """The tables of an export, from the folder it was run in."""
    names = state.get("tables")
    if not isinstance(names, list) or not names or not all(isinstance(n, str) for n in names):
        raise InputError(f"{STATE} names no tables; run `narrative_review.py export` again")
    return [root / n for n in names]


def same_person(name: str, others: list) -> bool:
    return _plain(name) in {_plain(str(o)) for o in others}


def answer_problems(state: dict, scenes: list[dict], answer: dict) -> list[str]:
    """Why an answer is not a complete reading by somebody else."""
    reader = str(answer.get("reader") or "").strip()
    found = [] if reader and not PLACEHOLDER.match(reader) else \
        ["the answer names no 'reader': the agent that read"]
    if reader and same_person(reader, state.get("writers", [])):
        found.append(f"the reader, {reader}, wrote the text: a writer reads what it meant. Start "
                     "somebody else")
    told, lines = answer.get("scenes"), answer.get("lines")
    if not isinstance(told, dict) or not isinstance(lines, dict):
        return [*found, "'scenes' and 'lines' must be objects with every number of the page"]
    hidden = {r["label"] for r in unnamed_lines(scenes, state.get("unnamed", ""))}
    for scene in scenes:
        if scene["label"] != SCREEN_TEXT and not str(told.get(scene["label"]) or "").strip():
            found.append(f"scene {scene['label']}: not answered")
        for row in scene["lines"]:
            given = lines.get(row["label"])
            given = given if isinstance(given, dict) else {}
            said = str(given.get("says") or "").strip()
            if not said or not str(given.get("refers_to") or "").strip():
                found.append(f"line {row['label']}: 'says' and 'refers_to' not answered")
            elif _plain(said) == _plain(row["text"]) and len(said.split()) > 3:
                found.append(f"line {row['label']}: 'says' repeats the line: say it in other words")
            if not isinstance(given.get("follows"), bool):
                found.append(f"line {row['label']}: 'follows' must be true or false")
            if row["label"] in hidden and not str(given.get("who") or "").strip():
                found.append(f"line {row['label']}: 'who' not answered: its name is hidden")
    return found


def record(path: Path, raw: str, root: Path = Path()) -> tuple[list[str], dict]:
    """Keep a reader's JSON answer. (problems, data): nothing is kept while it is incomplete."""
    state = _load(path)
    scenes, _ = in_play(_tables(state, root))
    if fingerprint(scenes) != state.get("seen_sha256"):
        return ["the text changed since this page was exported: export it again and give the new "
                "page to a fresh reader"], {}
    fence = re.search(r"```\w*\n(.*?)\n```", raw, re.DOTALL)
    try:
        answer = json.loads(fence[1] if fence else raw)
    except (ValueError, RecursionError) as exc:
        raise InputError(f"the answer is not valid JSON: {exc}") from exc
    if not isinstance(answer, dict):
        raise InputError("the answer must be a JSON object")
    problems = answer_problems(state, scenes, answer)
    if not problems and scenes and not any(
            isinstance(given, dict) and "aloud" in given for given in answer["lines"].values()):
        problems = ["no line has 'aloud': say each line aloud, and leave it empty where somebody "
                    "would say it so"]
    if problems:
        return problems, {}
    state.update({k: answer[k] for k in ("reader", "scenes", "lines")},
                 language=str(answer.get("language") or ""), readings=state.get("readings", 0) + 1)
    _save(path, state)
    return [], {"open": open_items(state, scenes), "readings": state["readings"],
                "notes": notes(state, scenes)}


def open_items(state: dict, scenes: list[dict]) -> list[str]:
    """What goes back to the writer, by the id of the line. A correction the writer answered with a
    reason in the column `keep` is left to the judge."""
    found = []
    for scene in scenes:
        said = str(state["scenes"].get(scene["label"], ""))
        if UNCLEAR.match(said):
            found.append(f"scene {scene['scene']}: {said}")
        for row in scene["lines"]:
            given = {**BLANK_ANSWER, **state["lines"][row["label"]]}
            for key in ("says", "refers_to"):
                if UNCLEAR.match(str(given[key])):
                    found.append(f"{row['id']}: {key} {given[key]}")
            if not given["follows"]:
                found.append(f"{row['id']}: does not follow from what was just said")
            if (right := correction(row, given)) and not row.get("keep"):
                found.append(f"{row['id']}: language fault; correct: {right}")
    stiff = stiff_lines(state, scenes)
    return found + stiff if _too_stiff(stiff, scenes) else found


def stiff_lines(state: dict, scenes: list[dict]) -> list[str]:
    """Lines that are correct and that nobody would say so, unless the writer gave a reason in
    `keep`."""
    return [f"{row['id']}: nobody would say it so; aloud: {said}"
            for scene in scenes if scene["label"] != SCREEN_TEXT for row in scene["lines"]
            if (said := aloud(row, state["lines"][row["label"]])) and not row.get("keep")]


def _too_stiff(stiff: list[str], scenes: list[dict]) -> bool:
    """A line or two may stay as they are; a way of writing goes back to the writer."""
    spoken = sum(len(s["lines"]) for s in scenes if s["label"] != SCREEN_TEXT)
    return len(stiff) > max(1, STIFF_SHARE * spoken)


def aloud(row: dict, given: dict) -> str:
    said = str(given.get("aloud") or "").strip()
    return said if _plain(said) != _plain(row["text"]) else ""


def notes(state: dict, scenes: list[dict]) -> list[str]:
    """What the reader found that does not send the text back by itself."""
    stiff = stiff_lines(state, scenes)
    told = [] if _too_stiff(stiff, scenes) else stiff
    right, lines, mixed = voices(state, scenes)
    return told + ([f"names hidden: {right} of {lines} lines given to who says them"
                    + (f"; not {', '.join(mixed)}" if mixed else "")] if lines else [])


def voices(state: dict, scenes: list[dict]) -> tuple[int, int, list[str]]:
    """With the names hidden: (lines given to who says them, lines, the others). (0, 0, []) when no
    scene could be read so."""
    rows = unnamed_lines(scenes, state.get("unnamed", ""))
    said = {r["id"]: str(state["lines"][r["label"]].get("who") or "") for r in rows}
    mixed = [f"{r['id']} (taken for {said[r['id']]})" for r in rows
             if not same_person(said[r["id"]], [_speaker(r), r["speaker"]])]
    return len(rows) - len(mixed), len(rows), mixed


def correction(row: dict, given: dict) -> str:
    right = str(given.get("correction") or "").strip()
    return right if right != row["text"] else ""


def status(path: Path, root: Path = Path()) -> dict:
    """Where the cold read stands: `state` is unread, stale, open or clean, with its `problems`."""
    state = _load(path)
    scenes, _ = in_play(_tables(state, root))
    data = {"reader": state.get("reader", ""), "readings": state.get("readings", 0),
            "writers": state.get("writers", []), "scenes": scenes, "answers": state, "notes": []}
    if fingerprint(scenes) != state.get("seen_sha256"):
        return {**data, "state": "stale", "problems": [
            "the text changed since the cold read: export it again and start a fresh reader"]}
    if not scenes:  # scenes with no words: nothing to understand
        return {**data, "state": "clean", "problems": []}
    if not state.get("reader"):
        return {**data, "state": "unread", "problems": [
            f"nobody has read {path.with_name(EXPORT).as_posix()} yet: give that page, and nothing "
            "else, to a fresh reader"]}
    wrong = answer_problems(state, scenes, state)
    if wrong:
        return {**data, "state": "unread", "problems": wrong}
    left = open_items(state, scenes)
    return {**data, "state": "open" if left else "clean", "problems": left,
            "notes": notes(state, scenes)}


def _cell(text) -> str:
    return str(text).replace("|", "/").replace("\n", " ") or "-"


def comparison(found: dict) -> str:
    """What the writer meant beside what the reader understood, for the judge."""
    answers = found["answers"]
    lines = ["# Meant and understood", "",
             f"Reader: {found['reader']}; language: {answers.get('language') or 'not said'}. Judge "
             "whether each pair says the same thing. Where it does not, put the id and the "
             "difference in `comparison.different` of review.json.", ""]
    right, count, mixed = voices(answers, found["scenes"])
    lines += [f"With the names hidden, the reader gave {right} of {count} lines to who says them"
              + (f"; not {', '.join(mixed)}" if mixed else "") + "." if count else
              "No scene could be read with the names hidden: judge `voice` with a sheet over them.",
              ""]
    for scene in found["scenes"]:
        spoken = scene["label"] != SCREEN_TEXT
        lines += ([f"## {scene['label']}. {scene['scene']}", "",
                   f"- On the screen: {scene['on_screen']}", f"- Known before: {scene['known']}",
                   f"- Meant: {scene['purpose']}",
                   f"- Understood: {answers['scenes'][scene['label']]}", ""]
                  if spoken else ["## Text on the screen", ""])
        lines += ["| Line | Text | Meant | Understood | Refers to | Corrected | Said aloud |",
                  "|---|---|---|---|---|---|---|"]
        for row in scene["lines"]:
            given = answers["lines"][row["label"]]
            right = correction(row, given)
            kept = f"{right} (kept: {row['keep']})" if right and row.get("keep") else right
            lines.append("| " + " | ".join(map(_cell, (
                row["id"], row["text"], row.get("meaning") or row.get("context", ""),
                given["says"], given["refers_to"], kept, aloud(row, given)))) + " |")
        lines.append("")
    return "\n".join(lines)
