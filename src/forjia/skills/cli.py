"""CLI for skills list, validate and catalog."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.skills.catalog import regenerate
from forjia.skills.listing import list_skills, skill_path
from forjia.skills.reading import read
from forjia.skills.running import run_script
from forjia.skills.validate import validate


def register(sub) -> None:
    parser = leaf(sub, "run", "Run a script of a skill from the game's folder, with forjia's own "
                  "Python; everything after its name goes to the script.",
                  lambda a: run_script(a.script, a.args))
    parser.add_argument("script", metavar="SKILL/SCRIPT.py",
                        help="e.g. feature-qa/qa_cases.py (add --help for its own options)")
    parser.set_defaults(raw_output=True, args=[])
    skills = group(sub, "skills", "List, read, validate and catalog the skills.")
    parser = leaf(skills, "list", "List skills with their layer and description.",
                  lambda a: list_skills(a.dir, a.layer, a.engines))
    parser.add_argument("--layer", help="only skills of this layer (core, craft, engines, ...)")
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
    parser.add_argument("--engines", metavar="LIST",
                        help="also list these engines' skills: godot, unity, unreal, o3de, "
                             "cryengine, threejs, all (default: ForjIA Engine and the one "
                             "of game.yaml)")
    parser = leaf(skills, "path", "Where a skill is on disk, also when the agent does not list "
                  "it (skills of other engines).", lambda a: skill_path(a.name, a.dir))
    parser.add_argument("name", help="skill name, e.g. engine-godot")
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
    parser = leaf(skills, "read", "Read chosen skills or skill files in one call, without the "
                  "parts for choosing a skill or for a bigger game.",
                  lambda a: read(a.names, a.dir, a.full, a.page))
    parser.add_argument("names", nargs="+", metavar="NAME",
                        help="a skill, or a file of one: game-soul/references/ideas.md")
    parser.add_argument("--full", action="store_true", help="every section, nothing left out")
    parser.add_argument("--page", type=int, default=1, help="page of a long answer (default 1)")
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
    parser = leaf(skills, "validate", "Validate every SKILL.md against the authoring standard.",
                  lambda a: validate(a.dir, a.strict))
    parser.add_argument("--strict", action="store_true", help="treat warnings as problems")
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
    parser = leaf(skills, "catalog", "Regenerate catalog.yaml from the skills folder.",
                  lambda a: regenerate(a.dir, a.dry_run), dry_run=True)
    parser.add_argument("--dir", help="skills folder (default: auto-detected)")
