"""CRYENGINE backend: no supported headless command line, so most operations are manual."""

from __future__ import annotations

import json

from forjia.engines.base import EngineBackend, log_issues, manual
from forjia.envelope import BadInput, Envelope, ok

STEPS = {
    "project.create": ["Open the CRYENGINE Launcher.", "Projects > New > choose a template.",
                       "Save it inside the game folder and set engine.path in game.yaml."],
    "asset.import": ["Copy the file into the project's Assets folder.",
                     "In the Sandbox Editor, use the Asset Browser > Import.",
                     "Fix any warnings in the Console."],
    "build": ["Sandbox Editor > File > Export to Engine.",
              "Use the Launcher's Package Build for the target platform."],
}


class CryengineBackend(EngineBackend):
    name = "cryengine"

    def manual_steps(self, op: str, params: dict) -> Envelope:
        steps = STEPS.get(op, ["Open the project in the Sandbox Editor.",
                               f"Perform '{op}' with: {params or 'the defaults'}.", "Save."])
        return manual("cryengine", op, steps, "forjia engine logs")

    def op_project_info(self, p: dict) -> Envelope:
        project = self.require_project()
        found = sorted(project.glob("*.cryproject"))
        if not found:
            raise BadInput(f"No .cryproject in {project}.")
        data = json.loads(found[0].read_text(encoding="utf-8"))
        version = data.get("require", {}).get("engine") or data.get("info", {}).get("version")
        return ok(f"CRYENGINE project {found[0].stem}.",
                  {"engine": "cryengine", "project": str(found[0]), "version": version})

    def op_logs(self, p: dict) -> Envelope:
        log = self.require_project() / "Game.log"
        if not log.is_file():
            return ok("No Game.log found.", {"log": str(log)})
        issues = log_issues(log.read_text(encoding="utf-8", errors="replace"))
        return ok(f"{len(issues['errors'])} errors in Game.log.", {"log": str(log), **issues})
