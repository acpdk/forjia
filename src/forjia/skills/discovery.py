"""Find skills and read their frontmatter.

The frontmatter reader is adapted from scripts/validate-skills.py in
awesome-gamedev-agent-skills (Apache-2.0, https://github.com/gamedev-skills/awesome-gamedev-agent-skills).
"""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput
from forjia.locations import skills_dir

SKILL_FILE = "SKILL.md"
KEY_RE = re.compile(r"^([A-Za-z0-9_-]+):\s*(.*)$")
BLOCK_INDICATORS = {">", "|", ">-", "|-", ">+", "|+"}
DUPLICATE_PREFIX = "__duplicate__"


def require_skills_dir(path: str | None = None) -> Path:
    folder = Path(path) if path else skills_dir()
    if not folder or not folder.is_dir():
        raise BadInput(
            "Skills folder not found. Set FORJIA_SKILLS_DIR or run inside the repository."
        )
    return folder


def list_skill_dirs(folder: Path) -> list[Path]:
    return sorted(p for p in folder.iterdir() if (p / SKILL_FILE).is_file())


def split_frontmatter(text: str) -> tuple[dict[str, str] | None, int]:
    """Flat `key: value` fields and folded scalars; (None, 0) when there is no frontmatter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None, 0
    end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), None)
    if end is None:
        return None, 0
    fields: dict[str, str] = {}
    i = 1
    while i < end:
        raw = lines[i]
        match = KEY_RE.match(raw)
        if not raw.strip() or raw.lstrip().startswith("#") or raw[:1] in " \t" or not match:
            i += 1
            continue
        key, inline = match.group(1), match.group(2).strip()
        if key in fields:
            fields[DUPLICATE_PREFIX + key] = ""
        if inline in BLOCK_INDICATORS:
            block: list[str] = []
            i += 1
            while i < end and (not lines[i].strip() or lines[i][:1] in " \t"):
                if lines[i].strip():
                    block.append(lines[i].strip())
                i += 1
            fields[key] = " ".join(block).strip()
            continue
        fields[key] = inline.strip("\"'")
        i += 1
    return fields, end + 1


def read_skill(folder: Path) -> dict:
    text = (folder / SKILL_FILE).read_text(encoding="utf-8")
    fields, body_start = split_frontmatter(text)
    fields = fields or {}
    return {"name": fields.get("name", folder.name), "description": fields.get("description", ""),
            "path": str(folder), "lines": len(text.splitlines()), "body_start": body_start}
