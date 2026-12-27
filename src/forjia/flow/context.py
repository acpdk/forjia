"""The project a flow runs in: where it is, what its brief asks for and what is already built."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from forjia import yamlio
from forjia.flow import guard
from forjia.locations import GAME_FILE, STATE_DIR_NAME, forjia_home, skills_dir

MARKER = f"{STATE_DIR_NAME}/flow.json"
BRIEF = f"{STATE_DIR_NAME}/brief.json"
PLAN = f"{STATE_DIR_NAME}/plan.json"
MODES = ("oneshot", "phased", "guided")
DELIVERABLES = ("full-game", "demo", "tech-demo", "prototype")
FINISHED = ("done", "skipped", "handoff")  # as plan_schedule.py

# Files under src/ that the three.js template writes before any design (engines/threejs/template)
TEMPLATE_CODE = ("src/main.js", "src/forjia/")
DEFAULT_MODE = "oneshot"  # game-orchestrator: the mode when the brief names none


@dataclass
class Context:
    root: Path
    game: dict
    mode: str
    scope: str
    skills: Path | None
    tracked: bool  # game.yaml or .forjia/flow.json is here: the flow applies
    deliverable: str = "full-game"  # what the person asked for; missing means a full game
    reach: str = "full"
    warnings: list[str] = field(default_factory=list)  # what the stage being checked let pass

    def has(self, relative: str) -> bool:
        return (self.root / relative).exists()

    def skill_script(self, skill: str, name: str) -> Path | None:
        if self.skills is None:
            return None
        path = self.skills / skill / "scripts" / name
        return path if path.is_file() else None


def find_root(start: Path | None = None) -> Path | None:
    """The nearest folder with game.yaml or a ForjIA flow marker, never the home folder."""
    home = Path.home().resolve()
    here = (start or Path.cwd()).resolve()
    for candidate in (here, *here.parents):
        if candidate == home or candidate == forjia_home().resolve().parent:
            break
        if (candidate / GAME_FILE).is_file() or (candidate / MARKER).is_file():
            return candidate
    return None


def read_marker(root: Path) -> dict:
    path = root / MARKER
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def load_context(root: Path) -> Context:
    game: dict = {}
    path = root / GAME_FILE
    if path.is_file():
        try:
            loaded = yamlio.load(path)
            game = loaded if isinstance(loaded, dict) else {}
        except Exception:  # an unreadable game.yaml is the kickoff stage's problem
            game = {}
    collab = game.get("collaboration") if isinstance(game.get("collaboration"), dict) else {}
    brief, plan = _object(root / BRIEF), _object(root / PLAN)
    mode = next((m for m in (collab.get("mode"), brief.get("mode")) if m in MODES), DEFAULT_MODE)
    info = game.get("game") if isinstance(game.get("game"), dict) else {}
    scope = info.get("scope") if info.get("scope") in ("jam", "indie", "aa", "aaa") else "indie"
    deliverable = next((d for d in (brief.get("deliverable"), info.get("deliverable"))
                        if d in DELIVERABLES), "full-game")
    reach = str(plan.get("reach") or brief.get("reach") or "full")
    marker = read_marker(root)
    tracked = (path.is_file() or bool(marker)) and marker.get("enforce") is not False
    return Context(root, game, mode, scope, skills_dir(), tracked, deliverable, reach)


def setup_owns(root: Path, rel: str) -> bool:
    """Whether a running setup task owns this file, such as the page and the build settings that
    `setup-project` makes while the design is still being written."""
    tasks = _object(root / PLAN).get("tasks")
    owned = [str(path) for t in (tasks if isinstance(tasks, list) else []) if isinstance(t, dict)
             and t.get("phase") == "setup" and t.get("status") == "doing"
             for path in t.get("owns") or []]
    return any(rel == path or (path.endswith("/") and rel.startswith(path)) for path in owned)


def past_design(root: Path) -> bool:
    """The game is already being built: its design tasks are finished, a later task has started
    (a design task may be open again), or src/ holds code that the template did not write."""
    tasks = _object(root / PLAN).get("tasks")
    tasks = [t for t in tasks if isinstance(t, dict)] if isinstance(tasks, list) else []
    design = [t.get("status") for t in tasks if t.get("phase") == "design"]
    if design and all(status in FINISHED for status in design):
        return True
    if any(t.get("phase") not in ("setup", "design") and t.get("status") not in ("todo", None)
           for t in tasks):
        return True
    code = (p.relative_to(root).as_posix() for p in (root / "src").rglob("*") if p.is_file())
    return any(guard.is_game_code(rel) and not rel.startswith(TEMPLATE_CODE) for rel in code)


def _object(path: Path) -> dict:
    data = read_json(path)
    return data if isinstance(data, dict) else {}


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


def project_name(ctx: Context) -> str:
    info = ctx.game.get("game") if isinstance(ctx.game.get("game"), dict) else {}
    return str(info.get("name") or ctx.root.name)
