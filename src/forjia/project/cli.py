"""CLI for project init and validate."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.project.game_file import project_init, project_validate


def register(sub) -> None:
    project = group(sub, "project", "Create and validate game.yaml.")
    parser = leaf(project, "init", "Write game.yaml from answers after validating them.",
                  lambda a: project_init(a.answers, a.dir, a.force, a.dry_run), dry_run=True)
    parser.add_argument("--answers", help="JSON or YAML file with the game.yaml fields")
    parser.add_argument("--dir", help="project folder (default: current folder)")
    parser.add_argument("--force", action="store_true", help="replace an existing game.yaml")
    parser = leaf(project, "validate", "Validate game.yaml against the schema.",
                  lambda a: project_validate(a.path))
    parser.add_argument("path", nargs="?", help="game.yaml or its folder (default: nearest)")
