"""Where forjia finds its repository data, the user's game project and its own state."""

from __future__ import annotations

import os
from pathlib import Path

GAME_FILE = "game.yaml"
STATE_DIR_NAME = ".forjia"
REPO_POINTER = "repo"
BUNDLE_DIR = Path(__file__).resolve().parent / "_bundle"
PACKAGE_DIR = Path(__file__).resolve().parent


def forjia_home() -> Path:
    """Per-user forjia state (~/.forjia), overridable with FORJIA_HOME."""
    override = os.environ.get("FORJIA_HOME")
    return Path(override) if override else Path.home() / STATE_DIR_NAME


def _is_repo(path: Path) -> bool:
    # A three.js game also has src/forjia/, without the package's file.
    return (path / "skills").is_dir() and (path / "src" / "forjia" / "__init__.py").is_file()


def _walk_up(start: Path):
    start = start.resolve()
    yield start
    yield from start.parents


def find_repo(start: Path | None = None) -> Path | None:
    """The forjia checkout: walk up from cwd, then the package, then ~/.forjia/repo."""
    for candidate in _walk_up(start or Path.cwd()):
        if _is_repo(candidate):
            return candidate
    for candidate in _walk_up(PACKAGE_DIR):
        if _is_repo(candidate):
            return candidate
    pointer = forjia_home() / REPO_POINTER
    if pointer.is_file():
        target = Path(pointer.read_text(encoding="utf-8").strip())
        if _is_repo(target):
            return target
    return None


def data_path(relative: str) -> Path | None:
    """A repository data file or folder (skills, schemas, env), from a checkout or the bundle."""
    repo = find_repo()
    if repo and (repo / relative).exists():
        return repo / relative
    bundled = BUNDLE_DIR / relative
    return bundled if bundled.exists() else None


def skills_dir() -> Path | None:
    """FORJIA_SKILLS_DIR, else the checkout's skills/, else the bundled copy."""
    override = os.environ.get("FORJIA_SKILLS_DIR")
    if override:
        return Path(override)
    return data_path("skills")


def find_project(start: Path | None = None) -> Path | None:
    """The game project root: the nearest folder holding game.yaml."""
    for candidate in _walk_up(start or Path.cwd()):
        if (candidate / GAME_FILE).is_file():
            return candidate
    return None


def cache_dir(project: Path | None = None) -> Path:
    root = project or find_project() or Path.cwd()
    return root / STATE_DIR_NAME / "cache"
