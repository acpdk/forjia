"""Pick the backend, project folder and access level for `forjia engine OP`."""

from __future__ import annotations

from pathlib import Path

from forjia.access import policy
from forjia.engines.base import LAUNCHING_OPERATIONS, EngineBackend
from forjia.engines.cryengine import CryengineBackend
from forjia.engines.forjia.backend import ForjiaBackend
from forjia.engines.godot.backend import GodotBackend
from forjia.engines.o3de import O3deBackend
from forjia.engines.routing import mcp_route
from forjia.engines.speed import keep_and_compare
from forjia.engines.threejs.backend import ThreejsBackend
from forjia.engines.unity import UnityBackend
from forjia.engines.unreal import UnrealBackend
from forjia.envelope import BadInput, Envelope, failed
from forjia.locations import find_project
from forjia.project.game_file import load_game_or_empty
from forjia.services import scan

BACKENDS: dict[str, type[EngineBackend]] = {
    "godot": GodotBackend, "unity": UnityBackend, "unreal": UnrealBackend,
    "o3de": O3deBackend, "cryengine": CryengineBackend, "threejs": ThreejsBackend,
    "forjia": ForjiaBackend,
}
DEFAULT_ACCESS = ["cli", "manual"]
KEY_FILE_BYTES = 8 * 1024 * 1024  # a key is in a script or a setting, not in a bigger file


def _project_dir(explicit: str | None, engine_cfg: dict) -> Path | None:
    if explicit:
        return Path(explicit).resolve()
    root = find_project()
    if root and engine_cfg.get("path"):
        return (root / engine_cfg["path"]).resolve()
    return root or Path.cwd()


def run_operation(op: str, params: dict, engine: str | None = None, project: str | None = None,
                  access: str | None = None) -> Envelope:
    engine_cfg = load_game_or_empty().get("engine") or {}
    name = engine or engine_cfg.get("name")
    if not name:
        raise BadInput("No engine: pass --engine or set engine.name in game.yaml.",
                       {"engines": sorted(BACKENDS)})
    if name not in BACKENDS:
        raise BadInput(f"forjia has no backend for '{name}'.", {"engines": sorted(BACKENDS)})
    if op == "build" and not params.get("dry_run"):
        leaked = scan.leaks(_project_dir(project, engine_cfg), KEY_FILE_BYTES)[0]
        if leaked:
            return failed("Not built: a service key is inside the game.", {"problems": leaked},
                          next="forjia services scan")
    order = [access] if access else list(engine_cfg.get("access") or DEFAULT_ACCESS)
    if order and order[0] == "mcp":
        routed = mcp_route(name, op, params)
        if routed:
            return routed
    if op == "project.create" and not params.get("version") and engine_cfg.get("version"):
        params = {**params, "version": str(engine_cfg["version"])}
    if op == "project.create":
        # A new project goes to --path, --project or game.yaml engine.path, else a folder named
        # after --name: never into the current folder by default.
        folder = _project_dir(project, engine_cfg) if project or engine_cfg.get("path") else None
    else:
        folder = _project_dir(project, engine_cfg)
    if op in LAUNCHING_OPERATIONS and not params.get("dry_run"):
        policy.require("run", folder)
    answer = BACKENDS[name](folder).dispatch(op, params)
    return keep_and_compare(answer, params) if op == "measure" else answer
