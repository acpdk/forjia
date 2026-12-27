"""`forjia skills read`: several skills or skill files in one call, without what the reader of a
chosen skill never uses.

A SKILL.md also serves whoever is still choosing a skill and every size of game. Once the skill
is chosen, its frontmatter, `When to use` and `Related skills` have done their work, and the depth
rows of bigger scopes are for other games. They are left out, always by name, and `--full`
gives them; the file on disk is never changed.
"""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ok
from forjia.lean.estimate import saving, text_tokens
from forjia.lean.pages import sections, split
from forjia.project.game_file import load_game_or_empty
from forjia.skills.discovery import SKILL_FILE, require_skills_dir, split_frontmatter
from forjia.skills.listing import read_file

SCOPES = ("jam", "indie", "aa", "aaa")
CHOOSING = ("When to use", "Related skills")
DEPTH = "Depth by scope"
OWN_SCRIPT = re.compile(r"(?<![\w.-])python3? +scripts/(\w+\.py)")


def _heading(section: str) -> str:
    first = section.split("\n", 1)[0]
    return first[3:].strip() if first.startswith("## ") else ""


def _scope_of(line: str) -> str | None:
    """The scope a table row is about, when its first cell is exactly one scope."""
    if not line.startswith("|"):
        return None
    cell = line.strip().strip("|").split("|")[0].strip(" *`").lower()
    return cell if cell in SCOPES else None


def _own_depth(section: str, scope: str) -> tuple[str, list[str]]:
    """The depth table without the rows of bigger scopes. Smaller ones stay, because a row often
    starts from them ("as indie, plus ..."), and so does a bigger one that a kept line names."""
    bigger = set(SCOPES[SCOPES.index(scope) + 1:])
    lines = section.splitlines(keepends=True)
    kept_text = "".join(line for line in lines if _scope_of(line) not in bigger)
    named = {s for s in bigger if re.search(rf"\b{s}\b", kept_text.split("\n", 1)[-1])}
    dropped = [s for s in SCOPES if s in bigger - named
               and any(_scope_of(line) == s for line in lines)]
    return "".join(line for line in lines if _scope_of(line) not in dropped), dropped


def lean(text: str, scope: str | None) -> tuple[str, list[str]]:
    """A SKILL.md for somebody who already chose it, and the names of what was left out."""
    _fields, start = split_frontmatter(text)
    body = "".join(text.splitlines(keepends=True)[start:]).lstrip("\n")
    kept, left = [], ["frontmatter"] if start else []
    for section in sections(body):
        heading = _heading(section)
        if heading in CHOOSING and "](" not in section:  # a link to a page of the skill stays
            left.append(heading)
            continue
        if heading == DEPTH and scope in SCOPES:
            section, dropped = _own_depth(section, scope)
            left += [f"{DEPTH}: {', '.join(dropped)}"] if dropped else []
        kept.append(section)
    return "".join(kept), left


def _target(name: str) -> tuple[str, str]:
    skill, _, relative = name.replace("\\", "/").strip("/").partition("/")
    return skill, relative or SKILL_FILE


def _runnable(text: str, folder: Path) -> str:
    """Pages kept as their authors wrote them call `python scripts/x.py`, which works only in the
    skill's folder and where `python` exists; the reader gets the command that always works."""
    def command(match: re.Match) -> str:
        found = (folder / "scripts" / match[1]).is_file()
        return f"forjia run {folder.name}/{match[1]}" if found else match[0]
    return OWN_SCRIPT.sub(command, text)


def read(names: list[str], path: str | None = None, full: bool = False,
         page: int = 1) -> Envelope:
    """Each NAME is a skill, or a file of one (`game-soul/references/ideas.md`)."""
    root = require_skills_dir(path)
    scope = (load_game_or_empty().get("game") or {}).get("scope")
    texts, left_out, raw = [], {}, 0
    for name in dict.fromkeys(names):
        skill, relative = _target(name)
        text = read_file(skill, relative, path).data["content"]
        raw += text_tokens(text)
        text = _runnable(text, root / skill)
        if relative == SKILL_FILE and not full:
            text, left = lean(text, scope)
            if left:
                left_out[skill] = left
        texts.append(f"<!-- file: {skill}/{relative} -->\n{text.rstrip()}\n\n")
    pages = split("".join(texts))
    if not 1 <= page <= len(pages):
        raise BadInput(f"There is no page {page}: these files take {len(pages)}.")
    again = "forjia skills read " + " ".join(dict.fromkeys(names))
    if path:
        again += f' --dir "{path}"'
    if full:
        again += " --full"
    more = page < len(pages)
    summary = f"Read {len(texts)} file(s)"
    summary += f", page {page} of {len(pages)}: read the rest too." if len(pages) > 1 else "."
    return ok(summary, {"skills_dir": str(root), "content": pages[page - 1],
                        "left_out": left_out,
                        "tokens": saving(raw, text_tokens("".join(pages)))},
              next=f"{again} --page {page + 1}" if more else None)
