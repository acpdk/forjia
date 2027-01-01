"""The engine contract (docs/ENGINE-CONTRACT.md) and the base every backend extends."""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ToolMissing, failed, ok

# Operations that start the engine or game; a dry run stops before launching anything.
LAUNCHING_OPERATIONS = ("run", "test", "capture", "measure", "profile", "record",
                        "play")
OPERATIONS = ("project.create", "project.info", "asset.import", "scene.create", "scene.add",
              "script.add", "input.map", "run", "capture", "logs", "test", "build")
# Not part of the contract every engine implements; an engine without it gives manual steps.
EXTRA_OPERATIONS = ("measure", "profile", "record", "play")
ERROR_RE = re.compile(r"^\s*(?:SCRIPT ERROR|USER ERROR|ERROR|Error|Parse Error|"
                      r"[\w]*: Error)\b[:\s]", re.MULTILINE)
WARNING_RE = re.compile(r"^\s*(?:WARNING|USER WARNING|Warning|[\w]*: Warning)\b[:\s]",
                        re.MULTILINE)
MAX_LOG_LINES = 50


def log_issues(text: str) -> dict[str, list[str]]:
    """Error and warning lines from engine output, capped for the envelope."""
    lines = text.splitlines()
    errors = [line.strip() for line in lines if ERROR_RE.match(line)]
    warnings = [line.strip() for line in lines if WARNING_RE.match(line)]
    return {"errors": errors[:MAX_LOG_LINES], "warnings": warnings[:MAX_LOG_LINES]}


def computer_use_allowed() -> bool:
    """game.yaml lists computer-use in engine.access: the agent may do the steps on screen."""
    from forjia.project.game_file import load_game_or_empty

    return "computer-use" in ((load_game_or_empty().get("engine") or {}).get("access") or [])


def manual(engine: str, op: str, steps: list[str], verify: str) -> Envelope:
    """The operation needs the editor: numbered steps, then a check the agent can run. With
    computer use allowed in game.yaml, the agent performs the steps itself on screen."""
    data = {"access": "manual", "engine": engine, "operation": op,
            "steps": [f"{i}. {s}" for i, s in enumerate(steps, 1)], "verify": verify}
    if computer_use_allowed():
        data["access"] = "computer-use"
        return failed(f"{op} in {engine} has no command line: do data.steps yourself in the "
                      "editor with computer use, then run data.verify.", data, next=verify)
    return failed(f"{op} in {engine} needs manual steps: follow data.steps, then verify.",
                  data, next=verify)


class EngineBackend:
    """Base backend: every operation defaults to manual steps; subclasses override."""

    name = "engine"
    tool = ""                       # forjia.env.known_tools name of the executable
    install_hint = ""

    def __init__(self, project: Path | None):
        self.project = project

    def require_project(self) -> Path:
        if not self.project or not self.project.exists():
            raise BadInput(f"No {self.name} project found; pass --project PATH.")
        return self.project

    def require_binary(self, purpose: str) -> str:
        from forjia.env.tools import locate

        path = locate(self.tool) if self.tool else None
        if not path:
            raise ToolMissing(self.tool or self.name, self.install_hint, purpose)
        return path

    def dispatch(self, op: str, params: dict) -> Envelope:
        if op not in OPERATIONS + EXTRA_OPERATIONS:
            raise BadInput(f"Unknown operation '{op}'.",
                           {"operations": list(OPERATIONS + EXTRA_OPERATIONS)})
        handler = getattr(self, "op_" + op.replace(".", "_"), None)
        if handler is None:
            return self.manual_steps(op, params)
        if params.get("dry_run") and op in LAUNCHING_OPERATIONS:
            return ok(f"Would {op} the {self.name} project at {self.project}; nothing was run.",
                      {"operation": op, "params": params, "dry_run": True})
        return handler(params)

    def op_measure(self, params: dict) -> Envelope:
        return manual(self.name, "measure", [
            "Make a release-like build and open it on the device to measure, not in the editor.",
            "Read the frame and GPU times of one repeatable view with the engine's profiler "
            "(skill gpu-profiling, references/tools.md).",
            "Write one row per pass and frame to timings.csv."],
            "forjia run gpu-profiling/gpu_frame_check.py timings.csv --budget gpu-budget.json "
            "(skill gpu-profiling)")

    def op_profile(self, params: dict) -> Envelope:
        """Which resolution fits each frame rate, by measuring."""
        from forjia.engines.speed import profile

        return profile(self.op_measure, params)

    def op_record(self, params: dict) -> Envelope:
        return manual(self.name, "record", [
            "Write a route that plays what the video must show (skill playthrough-bot).",
            "Play it with `forjia play run ROUTE --record`: it keeps a video or the frames, as "
            "this engine can."],
            "forjia play run ROUTE --record")

    def op_play(self, params: dict) -> Envelope:
        return manual(self.name, "play", [
            "Build the game for this computer: forjia engine build.",
            "Ask the person to open data.artifact and play."], "forjia engine logs")

    def manual_steps(self, op: str, params: dict) -> Envelope:
        return manual(self.name, op, [f"Open the project in the {self.name} editor.",
                                      f"Perform '{op}' with: {params or 'the defaults'}.",
                                      "Save the project."], "forjia engine logs")


def run_checked(args: list[str], timeout: float, label: str, done: str, data: dict | None = None,
                cwd: Path | None = None, stop_after_timeout: bool = False) -> Envelope:
    """Run an engine command; ok when it exits 0 and its output has no error lines.

    stop_after_timeout: the program runs until stopped (a game), so the timeout is expected.
    """
    from forjia.envelope import checked
    from forjia.logfile import write_log
    from forjia.proc import run

    result = run(args, timeout=timeout, cwd=cwd)
    log = write_log(label, result.output)
    issues = log_issues(result.output)
    problems = list(issues["errors"])
    if result.timed_out and not stop_after_timeout:
        problems.append(f"timed out after {timeout:g} s")
    elif result.returncode != 0 and not result.timed_out:
        problems.append(f"exit code {result.returncode}")
    return checked(problems, done, f"{label} reported {len(problems)} problem(s).",
                   {**(data or {}), "command": args, "log": log}, issues["warnings"])
