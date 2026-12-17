"""Load, validate and write game.yaml."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from forjia import yamlio
from forjia.envelope import BadInput, Envelope, checked, ok
from forjia.locations import GAME_FILE, data_path, find_project
from forjia.project.schema_check import validate

SCHEMA_FILE = "schemas/game.schema.json"


@lru_cache(maxsize=1)
def schema() -> dict:
    path = data_path(SCHEMA_FILE)
    if not path:
        raise BadInput(f"{SCHEMA_FILE} is missing from the forjia installation.")
    return json.loads(path.read_text(encoding="utf-8"))


def game_path(path: str | None = None) -> Path:
    if path:
        candidate = Path(path)
        return candidate / GAME_FILE if candidate.is_dir() else candidate
    root = find_project()
    if not root:
        raise BadInput(f"No {GAME_FILE} found here or in a parent folder.",
                       next="forjia project init --answers answers.json")
    return root / GAME_FILE


def load_game(path: str | None = None) -> dict:
    data = yamlio.load(game_path(path))
    if not isinstance(data, dict):
        raise BadInput(f"{GAME_FILE} must be a mapping.")
    return data


def load_game_or_empty(path: str | None = None) -> dict:
    """game.yaml when one exists, otherwise {} (for commands that work without a project)."""
    try:
        return load_game(path)
    except BadInput:
        return {}


def project_validate(path: str | None = None) -> Envelope:
    target = game_path(path)
    errors = validate(yamlio.load(target), schema())
    return checked(errors, f"{target.name} is valid.",
                   f"{target.name} has {len(errors)} problem(s).", {"path": str(target)},
                   next=None if errors else "forjia setup plan")


def project_init(answers: str | None, directory: str | None, force: bool,
                 dry_run: bool) -> Envelope:
    if not answers:
        raise BadInput("--answers FILE is required (JSON or YAML with the game.yaml fields).",
                       {"schema": SCHEMA_FILE})
    return write_game(yamlio.load(Path(answers)), directory, force, dry_run)


def write_game(data: dict, directory: str | None, force: bool, dry_run: bool) -> Envelope:
    """Validate the answers and write them as game.yaml."""
    errors = validate(data, schema())
    if errors:
        return checked(errors, "", f"The answers have {len(errors)} problem(s).", {})
    target = Path(directory or ".") / GAME_FILE
    if target.exists() and not force:
        raise BadInput(f"{target} already exists; pass --force to replace it.")
    if not dry_run:
        target.parent.mkdir(parents=True, exist_ok=True)
        yamlio.dump(data, target)
    verb = "Would write" if dry_run else "Wrote"
    return ok(f"{verb} {target}.", {"path": str(target), "dry_run": dry_run},
              next="forjia setup plan")
