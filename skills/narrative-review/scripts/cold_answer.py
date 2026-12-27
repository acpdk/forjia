"""The answer of the cold reader: whether it is complete, and what goes back to the writer.
Not a command."""

from __future__ import annotations

import re

from cold_text import PLACEHOLDER, SCREEN_TEXT, plain_text, speaker_of, unnamed_lines

STIFF_SHARE = 0.1  # more lines than this that nobody would say go back; common practice
BLANK_ANSWER = {"says": "", "refers_to": "", "follows": True, "correction": "", "aloud": ""}
UNCLEAR = re.compile(r"\W*unclear\b", re.IGNORECASE)


def same_person(name: str, others: list) -> bool:
    return plain_text(name) in {plain_text(str(o)) for o in others}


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
            elif plain_text(said) == plain_text(row["text"]) and len(said.split()) > 3:
                found.append(f"line {row['label']}: 'says' repeats the line: say it in other words")
            if not isinstance(given.get("follows"), bool):
                found.append(f"line {row['label']}: 'follows' must be true or false")
            if row["label"] in hidden and not str(given.get("who") or "").strip():
                found.append(f"line {row['label']}: 'who' not answered: its name is hidden")
    return found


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
    return said if plain_text(said) != plain_text(row["text"]) else ""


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
             if not same_person(said[r["id"]], [speaker_of(r), r["speaker"]])]
    return len(rows) - len(mixed), len(rows), mixed


def correction(row: dict, given: dict) -> str:
    right = str(given.get("correction") or "").strip()
    return right if right != row["text"] else ""
