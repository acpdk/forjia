"""`forjia skills list` and reading one skill file safely (for the MCP server)."""

from __future__ import annotations

from forjia.envelope import BadInput, Envelope, ok
from forjia.skills.catalog import catalog_path, read_entries
from forjia.skills.discovery import SKILL_FILE, list_skill_dirs, read_skill, require_skills_dir

MAX_READ_BYTES = 200_000


def list_skills(path: str | None = None, layer: str | None = None) -> Envelope:
    root = require_skills_dir(path)
    catalog = read_entries(catalog_path(root))
    skills = []
    for folder in list_skill_dirs(root):
        info = read_skill(folder)
        entry = catalog.get(info["name"], {})
        if layer and entry.get("layer") != layer:
            continue
        skills.append({"name": info["name"], "layer": entry.get("layer", "unknown"),
                       "description": info["description"]})
    return ok(f"{len(skills)} skills available.", {"skills_dir": str(root), "skills": skills},
              next="forjia mcp (skill_read) or open skills/<name>/SKILL.md")


def read_file(name: str, relative: str = SKILL_FILE, path: str | None = None) -> Envelope:
    """Read SKILL.md or a file inside one skill; paths cannot leave the skill folder."""
    root = require_skills_dir(path)
    folder = (root / name).resolve()
    if folder.parent != root.resolve() or not (folder / SKILL_FILE).is_file():
        raise BadInput(f"Unknown skill '{name}'.", next="forjia skills list")
    target = (folder / relative).resolve()
    if not target.is_relative_to(folder) or not target.is_file():
        raise BadInput(f"'{relative}' is not a file inside skill '{name}'.")
    if target.stat().st_size > MAX_READ_BYTES:
        raise BadInput(f"'{relative}' is larger than {MAX_READ_BYTES} bytes.")
    try:
        content = target.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise BadInput(f"'{relative}' is not a text file.") from exc
    files = sorted(str(p.relative_to(folder)).replace("\\", "/")
                   for p in folder.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
    return ok(f"Read {name}/{relative}.",
              {"skill": name, "file": relative, "content": content,
               "files": files})
