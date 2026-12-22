"""`forjia skills validate`: check SKILL.md files against docs/AUTHORING.md.

Checks are adapted from scripts/validate-skills.py in awesome-gamedev-agent-skills
(Apache-2.0, https://github.com/gamedev-skills/awesome-gamedev-agent-skills) and extended
with this repository's required sections.
"""

from __future__ import annotations

import re
from itertools import takewhile
from pathlib import Path

from forjia.envelope import Envelope, checked
from forjia.skills.catalog import catalog_path, is_upstream, read_entries
from forjia.skills.discovery import (
    DUPLICATE_PREFIX,
    SKILL_FILE,
    list_skill_dirs,
    require_skills_dir,
    split_frontmatter,
)

NAME_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
MD_LINK_RE = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
CODE_PATH_RE = re.compile(r"`((?:references|scripts|assets)/[^`\s]+)`")
NOT_FOR_RE = re.compile(r"\bnot for\b", re.IGNORECASE)
CONTENTS_RE = re.compile(
    r"^(?:#{1,6}\s*(?:table of )?contents\s*$|\*\*(?:table of )?contents:?\*\*|"
    r"(?:table of )?contents:)", re.IGNORECASE)
MAX_NAME = 64
MAX_DESCRIPTION = 1024
DESCRIPTION_RANGE = (300, 700)
MAX_LINES = 500
LONG_REFERENCE_LINES = 100
CONTENTS_WINDOW = 30
ALLOWED_FRONTMATTER = frozenset({"name", "description"})
REQUIRED_HEADINGS = ("When to use", "Decision points", "Workflow", "Review gate", "Gotchas")
DECISION_HEADING = "Decision points"
SOURCES_HEADING = "Sources"
SOURCES_FILE = "references/skill-sources.md"
TABLE_ROW_RE = re.compile(r"^\|.*\|$")
ONE_SHOT_RE = re.compile(r"one[- ]shot", re.IGNORECASE)
TABLE_SEPARATOR_RE = re.compile(r"^\|(?:\s*:?-+:?\s*\|)+$")


def without_fences(text: str) -> str:
    kept, fence = [], None
    for line in text.splitlines():
        stripped = line.lstrip()
        marker = next((m for m in ("```", "~~~") if stripped.startswith(m)), None)
        if marker:
            fence = None if fence == marker else marker if fence is None else fence
            continue
        if fence is None:
            kept.append(line)
    return "\n".join(kept)


def _local_target(target: str) -> str | None:
    link = target.strip().strip("<>").split("#", 1)[0].split("?", 1)[0]
    if not link or link.startswith(("http://", "https://", "mailto:", "#")):
        return None
    if "/" not in link and not link.startswith(".") and Path(link).suffix == "":
        return None
    return link


def _frontmatter_errors(fields: dict, folder: Path) -> list[str]:
    errors = [f"duplicate frontmatter key {k.removeprefix(DUPLICATE_PREFIX)!r}"
              for k in fields if k.startswith(DUPLICATE_PREFIX)]
    keys = {k for k in fields if not k.startswith(DUPLICATE_PREFIX)}
    if keys - ALLOWED_FRONTMATTER:
        errors.append(f"frontmatter must hold only name and description, found "
                      f"{', '.join(sorted(keys - ALLOWED_FRONTMATTER))}")
    if ALLOWED_FRONTMATTER - keys:
        errors.append(f"missing frontmatter: {', '.join(sorted(ALLOWED_FRONTMATTER - keys))}")
    name = fields.get("name", "")
    if name and (len(name) > MAX_NAME or not NAME_RE.fullmatch(name)):
        errors.append("name must be lowercase letters, digits and single hyphens, ≤ 64 chars")
    if name and name != folder.name:
        errors.append(f"name {name!r} must equal the folder name {folder.name!r}")
    description = fields.get("description", "")
    if not description:
        errors.append("description is empty")
    elif len(description) > MAX_DESCRIPTION:
        errors.append(f"description is {len(description)} chars (max {MAX_DESCRIPTION})")
    elif "<" in description or ">" in description:
        errors.append("description must not contain angle brackets")
    return errors


def _link_errors(text: str, folder: Path) -> list[str]:
    targets = set(MD_LINK_RE.findall(without_fences(text))) | set(CODE_PATH_RE.findall(text))
    errors = []
    for target in sorted(targets):
        link = _local_target(target)
        if link and not (folder / link).resolve().exists():
            errors.append(f"link target does not exist: {target!r}")
    return errors


def _style_warnings(text: str, description: str, folder: Path, own: bool) -> list[str]:
    warnings = []
    low, high = DESCRIPTION_RANGE
    if description and not low <= len(description) <= high:
        warnings.append(f"description is {len(description)} chars (aim for {low}–{high})")
    if description and not NOT_FOR_RE.search(description):
        warnings.append("description has no 'Not for ...' clause naming the neighbouring skill")
    body = without_fences(text)
    for heading in REQUIRED_HEADINGS if own else ():
        if not re.search(rf"^##\s+{re.escape(heading)}\s*$", body, re.MULTILINE):
            warnings.append(f"missing section '## {heading}'")
    if own:
        warnings += _decision_point_warnings(body)
        if _section(body, SOURCES_HEADING) is not None:
            warnings.append(f"move '## {SOURCES_HEADING}' to {SOURCES_FILE}: every task that "
                            "loads the skill pays for it")
    for ref in sorted((folder / "references").rglob("*.md")) if (folder / "references").is_dir() \
            else []:
        lines = ref.read_text(encoding="utf-8").splitlines()
        head = lines[:CONTENTS_WINDOW]
        if len(lines) > LONG_REFERENCE_LINES and not any(CONTENTS_RE.match(h.strip())
                                                         for h in head):
            warnings.append(f"{ref.relative_to(folder)} has {len(lines)} lines but no "
                            "contents line")
    return warnings


def _section(body: str, heading: str) -> str | None:
    match = re.search(rf"^##\s+{re.escape(heading)}\s*$(.*?)(?=^##\s|\Z)", body,
                      re.MULTILINE | re.DOTALL)
    return match.group(1) if match else None


def _decision_point_warnings(body: str) -> list[str]:
    """Decision points are a table: header, separator and at least one decision row."""
    section = _section(body, DECISION_HEADING)
    if section is None:
        return []
    lines = [line.strip() for line in section.splitlines()]
    separator = next((i for i, line in enumerate(lines)
                      if i and TABLE_SEPARATOR_RE.match(line) and TABLE_ROW_RE.match(lines[i - 1])),
                     None)
    rows = [] if separator is None else \
        list(takewhile(TABLE_ROW_RE.match, lines[separator + 1:]))
    if not rows:
        return [f"'## {DECISION_HEADING}' needs a table with at least one decision "
                "(see decision-cards)"]
    if "decision-cards" not in section:
        return [f"'## {DECISION_HEADING}' must say the questions are asked with decision-cards"]
    if not ONE_SHOT_RE.search(section):
        return [f"'## {DECISION_HEADING}' must say what happens in a one-shot run (no "
                "questions after the kickoff; see game-orchestrator)"]
    return []


def validate_skill(folder: Path, own: bool = True) -> tuple[list[str], list[str]]:
    """Errors and warnings for one skill; `own` adds this repository's required sections."""
    text = (folder / SKILL_FILE).read_text(encoding="utf-8")
    fields, _ = split_frontmatter(text)
    if fields is None:
        return ["missing or malformed frontmatter"], []
    errors = _frontmatter_errors(fields, folder)
    line_count = len(text.splitlines())
    if line_count >= MAX_LINES:
        errors.append(f"SKILL.md is {line_count} lines (must be < {MAX_LINES})")
    errors += _link_errors(text, folder)
    return errors, _style_warnings(text, fields.get("description", ""), folder, own)


def validate(path: str | None = None, strict: bool = False) -> Envelope:
    root = require_skills_dir(path)
    folders = list_skill_dirs(root)
    problems: list[str] = []
    warnings: list[str] = []
    names: dict[str, str] = {}
    catalog = read_entries(catalog_path(root))
    for folder in folders:
        errors, warns = validate_skill(folder, not is_upstream(catalog.get(folder.name, {})))
        problems += [f"{folder.name}: {e}" for e in errors]
        warnings += [f"{folder.name}: {w}" for w in warns]
        fields, _ = split_frontmatter((folder / SKILL_FILE).read_text(encoding="utf-8"))
        name = (fields or {}).get("name")
        if name and name in names:
            problems.append(f"{folder.name}: duplicate skill name {name!r} (also {names[name]})")
        names.setdefault(name or folder.name, folder.name)
    if not folders:
        warnings.append(f"No skills found in {root}.")
    if strict:
        problems += [f"(strict) {w}" for w in warnings]
    data = {"skills_dir": str(root), "skills": len(folders), "strict": strict}
    return checked(problems, f"All {len(folders)} skills pass the authoring standard.",
                   f"{len(problems)} problem(s) in {len(folders)} skills.", data, warnings,
                   next="forjia skills validate" if problems else None)
