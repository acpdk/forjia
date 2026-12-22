"""CLI for skills list, validate and catalog."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.skills.catalog import regenerate
from forjia.skills.listing import list_skills, skill_path
from forjia.skills.validate import validate


def register(sub) -> None:
    skills = group(sub, "skills", "List, validate and catalog the skills.")
    parser = leaf(skills, "list", "List skills with their layer and description.",
                  lambda a: list_skills(a.dir, a.layer, a.engines))
    parser.add_argument("--layer", help="only skills of this layer (core, craft, engines, ...)")
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
    parser.add_argument("--engines", metavar="LIST",
                        help="also list these engines' skills: godot, unity, unreal, o3de, "
                             "cryengine or all (default: three.js and the engine in game.yaml)")
    parser = leaf(skills, "path", "Where a skill is on disk, also when the agent does not list "
                  "it (skills of other engines).", lambda a: skill_path(a.name, a.dir))
    parser.add_argument("name", help="skill name, e.g. engine-godot")
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
    parser = leaf(skills, "validate", "Validate every SKILL.md against the authoring standard.",
                  lambda a: validate(a.dir, a.strict))
    parser.add_argument("--strict", action="store_true", help="treat warnings as problems")
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
    parser = leaf(skills, "catalog", "Regenerate catalog.yaml from the skills folder.",
                  lambda a: regenerate(a.dir, a.dry_run), dry_run=True)
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
