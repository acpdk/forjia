"""What this game repeats: ideas models give for any game, and the person's other games."""

from __future__ import annotations

import re
import unicodedata
from pathlib import Path

from soul_bible import COMMENT_RE, sections, table_rows
from soul_files import InputError, read_json, readable, text
from soul_options import same_idea

REPEATED = Path(__file__).resolve().parents[1] / "assets" / "repeated-ideas.json"
BIBLE = "docs/style-bible.md"
OBVIOUS = ".forjia/soul/obvious.json"
PROJECT = ("game.yaml", ".forjia/brief.json")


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
