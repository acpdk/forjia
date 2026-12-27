"""The cold read: the text of a game exactly as its player meets it, and what a reader who has seen
nothing else understood.

Imported by narrative_review.py and by game-orchestrator; it has no command line. The export holds,
in order of play, who speaks, what is on the screen and the words. It never holds an id, the
`context`, the `meaning` or what the writer noted about a scene: a reader who sees those understands
what no player can. Python 3.10+, standard library only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from cold_answer import aloud, answer_problems, correction, notes, open_items, voices
from cold_text import (
    SCREEN_TEXT,
    InputError,
    fingerprint,
    in_play,
    kind_of,
    speaker_of,
    tables_of,
    unnamed_lines,
    unnamed_scene,
)

EXPORT, STATE, COMPARISON = "cold-read.md", "cold-read.json", "comparison.md"
VOICES_SHARE = 0.75  # with the names hidden, lines given to who says them; common practice
HIDDEN = "[hidden]"  # the speaker of a line whose name the page hides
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
            kind, after = kind_of(row), labels.get(row.get("after", ""))
            if kind != last and kind in ("choice", "bark"):
                lines.append("The player picks one of:" if kind == "choice" else
                             "Heard one at a time during play, never one after another:")
            last = kind
            who = HIDDEN if row["label"] in hidden else speaker_of(row) or f"({kind or 'text'})"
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
