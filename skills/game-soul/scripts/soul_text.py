"""Clichés and banned phrases in the text the player reads."""

from __future__ import annotations

import csv
import io
import re
from pathlib import Path

from soul_files import InputError, read_json, readable

CLICHES = Path(__file__).resolve().parents[1] / "assets" / "cliches.json"
TEXT_SUFFIXES = {".md", ".txt", ".json", ".csv", ".tsv", ".po", ".pot", ".yaml", ".yml",
                 ".ink", ".yarn", ".dialogue", ".xliff", ".html"}

# Columns of a line table and its scenes.csv that no player reads (dialogue-writing). They say in
# plain words what a line means, and a list of banned words may not stand in the way of that.
NOTES = {"meaning", "context", "keep", "known", "purpose"}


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
