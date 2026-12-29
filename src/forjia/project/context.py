"""`forjia project context`: what a worker has to know about the game, in one read.

The decision log grows with every task and every worker reads it, so it becomes the largest
thing a long run reads again and again. Every decision in force stays: those of the person and
those of the asked skills come whole, the others as question and choice. A replaced one is left out,
so nobody builds on it. `--full` gives every reason and the replaced ones, `--person` only what the
person decided.
"""

from __future__ import annotations

import json
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ok
from forjia.lean.estimate import saving, text_tokens
from forjia.lean.pages import split
from forjia.project.decisions import by_person, in_force
from forjia.project.game_file import game_path

BRIEF = ".forjia/brief.json"
DECISIONS = ".forjia/decisions.json"
PLAN = ".forjia/plan.json"
FLAGS = ("free_text", "from_prompt", "inferred", "phase_stop", "said", "reopen", "kickoff", "auto")
KNOWN = {"date", "skill", "task", "question", "choice", "recommended", "reason", *FLAGS}


def _json(path: Path, kind: type, what: str):
    """The file's value, or None when there is no file."""
    if not path.is_file():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        raise BadInput(f"{what} cannot be read: {exc}") from exc
    if not isinstance(value, kind):
        raise BadInput(f"{what} must be a JSON {'object' if kind is dict else 'list'}.")
    return value


def _task_skills(plan: dict | None, task: str) -> set[str]:
    rows = plan.get("tasks") if plan else None
    for row in rows if isinstance(rows, list) else []:
        if isinstance(row, dict) and row.get("id") == task:
            skills = row.get("skills")
            return {str(s) for s in skills} if isinstance(skills, list) else set()
    raise BadInput(f"No task '{task}' in {PLAN}.",
                   next="forjia run game-orchestrator/orchestrate.py status "
                        ".forjia/plan.json")


def _flat(value) -> str:
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return " ".join(text.split())


def _short(row: dict) -> str:
    of = f"({_flat(row['task'])}) " if row.get("task") else ""
    return f"- {of}{_flat(row.get('question', ''))} -> {_flat(row.get('choice', ''))}"


def _whole(row: dict) -> str:
    """Every field of an entry; the date is left to the file."""
    marks = [name for name in FLAGS if row.get(name)]
    text = _short(row) + (f" [{', '.join(marks)}]" if marks else "")
    if row.get("recommended") and row["recommended"] != row.get("choice"):
        text += f" Recommended: {_flat(row['recommended'])}."
    if row.get("reason"):
        text += f" Why: {_flat(row['reason'])}"
    for name in sorted(set(row) - KNOWN):
        text += f" {name}: {_flat(row[name])}"
    return text


def _by_skill(rows: list[dict], line) -> list[str]:
    groups: dict[str, list[str]] = {}
    for row in rows:
        groups.setdefault(str(row.get("skill", "")), []).append(line(row))
    return [text for skill, lines in groups.items() for text in (f"{skill}:", *lines)]


def _decisions(rows: list, wanted: set[str], full: bool) -> tuple[list[str], int, int]:
    """The lines of the log, how many reasons were left out and how many entries are replaced."""
    rows, replaced = in_force(rows)
    person = [row for row in rows if by_person(row)]
    taken = [row for row in rows if not by_person(row)]
    near = [row for row in taken if full or row.get("skill") in wanted]
    far = [row for row in taken if not (full or row.get("skill") in wanted)]
    out = []
    for title, group, line in (
            ("## Decisions of the kickoff and of the person", person, _whole),
            ("## Decisions taken in the run" if full else
             "## Decisions of the skills asked for", near, _whole),
            ("## Every other decision (question -> choice)", far, _short),
            ("## Replaced: no longer true, do not follow", replaced if full else [], _whole)):
        if group:
            out += [title, "", *_by_skill(group, line), ""]
    return out, sum(bool(row.get("reason")) for row in far), \
        0 if full else len(replaced)


def context(path: str | None = None, task: str | None = None, skills: list[str] | None = None,
            full: bool = False, page: int = 1, person: bool = False) -> Envelope:
    game = game_path(path)
    if not game.is_file():
        raise BadInput(f"{game} does not exist.", next="forjia project init --answers FILE")
    root = game.parent
    wanted = set(skills or [])
    if task:
        wanted |= _task_skills(_json(root / PLAN, dict, PLAN), task)
    if person:
        return _person(root, path, page)
    brief = _json(root / BRIEF, dict, BRIEF)
    log = _json(root / DECISIONS, list, DECISIONS)
    lines = ["# game.yaml", "", game.read_text(encoding="utf-8").rstrip(), ""]
    if brief is not None:
        lines += [f"# {BRIEF}", "", json.dumps(brief, ensure_ascii=False), ""]
    decided, hidden, replaced = _decisions(log or [], wanted, full)
    if decided:
        lines += [f"# {DECISIONS}", "", *decided]
    raw = sum(text_tokens((root / name).read_text(encoding="utf-8"))
              for name in (game.name, BRIEF, DECISIONS) if (root / name).is_file())
    pages = split("\n".join(lines) + "\n")
    if not 1 <= page <= len(pages):
        raise BadInput(f"There is no page {page}: the context takes {len(pages)}.")
    summary = f"{len(log or [])} decision(s)"
    summary += f", page {page} of {len(pages)}: read the rest too." if len(pages) > 1 else "."
    data = {"content": pages[page - 1], "missing": [
                name for name, value in ((BRIEF, brief), (DECISIONS, log)) if value is None],
            "tokens": saving(raw, text_tokens("".join(pages)))}
    if hidden:
        data["left_out"] = (f"the reasons of {hidden} decisions of other skills: --skill NAME "
                            "gives those of one, --full all")
    if replaced:
        data["replaced"] = (f"{replaced} earlier decision(s) no longer in force are left out: "
                            "--full lists them")
    return ok(summary, data,
              next=_again(path, task, skills, full, page + 1) if page < len(pages) else None)


def _person(root: Path, path: str | None, page: int) -> Envelope:
    """What the person decided and is in force, for a judge."""
    rows = [row for row in in_force(_json(root / DECISIONS, list, DECISIONS) or [])[0]
            if by_person(row)]
    pages = split("\n".join(_by_skill(rows, _whole)) + "\n")
    if not 1 <= page <= len(pages):
        raise BadInput(f"There is no page {page}: the decisions take {len(pages)}.")
    more = page < len(pages)
    summary = f"{len(rows)} decision(s) of the person"
    summary += f", page {page} of {len(pages)}: read the rest too." if len(pages) > 1 else "."
    where = f' "{path}"' if path else ""
    return ok(summary, {"content": pages[page - 1]},
              next=f"forjia project context{where} --person --page {page + 1}" if more else None)


def _again(path, task, skills, full: bool, page: int) -> str:
    words = ["forjia project context", f'"{path}"' if path else "",
             f"--task {task}" if task else "", *[f"--skill {s}" for s in skills or []],
             "--full" if full else "", f"--page {page}"]
    return " ".join(word for word in words if word)
