"""`forjia skills list` and reading one skill file safely (for the MCP server)."""

from __future__ import annotations

from pathlib import Path

from forjia.envelope import BadInput, Envelope, ok
from forjia.project.game_file import load_game_or_empty
from forjia.skills import engine_groups
from forjia.skills.catalog import catalog_path, read_entries
from forjia.skills.discovery import SKILL_FILE, list_skill_dirs, read_skill, require_skills_dir

MAX_READ_BYTES = 200_000
MAX_LISTED = 40


def list_skills(path: str | None = None, layer: str | None = None,
                engines: str | None = None) -> Envelope:
    """Every skill except those of other engines, which are only counted in `on_demand`; the
    engine in game.yaml and the ones in `engines` are listed too."""
    root = require_skills_dir(path)
    catalog = read_entries(catalog_path(root))
    shown = engine_groups.parse(engines) or set()
    shown.add((load_game_or_empty().get("engine") or {}).get("name") or "")
    skills, on_demand = [], {}
    for folder in list_skill_dirs(root):
        info = read_skill(folder)
        entry = catalog.get(info["name"], {})
        if layer and entry.get("layer") != layer:
            continue
        if not engine_groups.listed(info["name"], shown):
            engine = engine_groups.engine_of(info["name"])
            on_demand[engine] = on_demand.get(engine, 0) + 1
            continue
        skills.append({"name": info["name"], "layer": entry.get("layer", "unknown"),
                       "description": info["description"]})
    return ok(f"{len(skills)} skills available.", {"skills_dir": str(root), "skills": skills,
                                                      "on_demand": on_demand},
              next="forjia skills list --engines ENGINE" if on_demand else
              "forjia mcp (skill_read) or open skills/<name>/SKILL.md")


def skill_path(name: str, path: str | None = None) -> Envelope:
    """Where a skill is on disk, listed by the agent or not."""
    root = require_skills_dir(path)
    folder = (root / name).resolve()
    if folder.parent != root.resolve() or not (folder / SKILL_FILE).is_file():
        raise BadInput(f"Unknown skill '{name}'.", next="forjia skills list --engines all")
    return ok(f"{name} is in {folder}.", {"skill": name, "folder": str(folder),
                                          "file": str(folder / SKILL_FILE)})


def _files(folder: Path) -> list[str]:
    """Every file of the skill; a folder of many (a sound library) is one line with its count."""
    by_folder: dict[str, list[str]] = {}
    for item in sorted(folder.rglob("*")):
        if item.is_file() and "__pycache__" not in item.parts:
            name = item.relative_to(folder).as_posix()
            by_folder.setdefault(name.rpartition("/")[0], []).append(name)
    return [line for parent, names in sorted(by_folder.items())
            for line in (names if len(names) <= MAX_LISTED else
                         [f"{parent}/ ({len(names)} files)"])]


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
    files = _files(folder)
    return ok(f"Read {name}/{relative}.",
              {"skill": name, "file": relative, "content": content,
               "files": files})
