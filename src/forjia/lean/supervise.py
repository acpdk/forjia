"""`forjia supervise`: keep a one-shot run going without a person watching.

Runs the agent's own non-interactive command with the resume prompt, and when it ends while
`.forjia/plan.json` still has unfinished tasks (a crash, a lost connection, a full context, a
usage limit), starts a fresh session that resumes from the plan, after a pause that doubles
each time. The plan, the progress file and the commits of each checkpoint are the state, so a
fresh session loses nothing. It stops when the plan is complete, after `--stall` sessions in a
row that finished no task, or after `--max-sessions`. A lock file keeps two supervisors off
one project. Each session's output goes to `.forjia/logs/session-<n>.log` and one line per
session to `.forjia/supervisor.jsonl`. CLI only: it runs an agent, so MCP does not expose it.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ToolMissing, failed, ok
from forjia.locations import STATE_DIR_NAME, find_project
from forjia.proc import which

PROMPT = ("Continue the ForjIA run in this folder: load the game-orchestrator skill and resume "
          "from .forjia/plan.json (workflow step 2), following the autonomy contract; ask "
          "nothing.")
# Non-interactive commands, checked 2026-12-19: Claude Code headless (`claude -p`), Codex
# (`codex exec`, read-only unless --sandbox workspace-write), Gemini CLI (`gemini -p`),
# OpenCode (`opencode run`). Tool permissions are set once by the person in each agent's own
# settings before an unattended run; forjia never adds a flag that skips them.
HOSTS = {
    "claude-code": ["claude", "-p", "{prompt}"],
    "codex": ["codex", "exec", "--sandbox", "workspace-write", "{prompt}"],
    "gemini-cli": ["gemini", "-p", "{prompt}"],
    "opencode": ["opencode", "run", "{prompt}"],
}
FINISHED = ("done", "skipped", "handoff")
FIRST_PAUSE_S = 30
MAX_PAUSE_S = 600
DEFAULT_SESSION_HOURS = 6
LOCK = "supervisor.lock"


def plan_state(plan_path: Path) -> dict:
    try:
        plan = json.loads(plan_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BadInput(f"Cannot read {plan_path}: {exc}") from exc
    tasks = plan.get("tasks", []) if isinstance(plan, dict) else []
    finished = sum(1 for t in tasks if t.get("status") in FINISHED)
    return {"finished": finished, "total": len(tasks), "complete": finished == len(tasks) > 0,
            "failed": [t.get("id") for t in tasks if t.get("status") == "failed"]}


def command_for(host: str | None, command: list[str], prompt: str) -> list[str]:
    if command:
        if "{prompt}" not in " ".join(command):
            raise BadInput("Put {prompt} where the resume prompt goes in your command, e.g. "
                           "forjia supervise -- myagent --task {prompt}")
        return [part.replace("{prompt}", prompt) for part in command]
    if host not in HOSTS:
        raise BadInput(f"Pass --host ({', '.join(HOSTS)}) or a command after --.",
                       {"hosts": list(HOSTS)})
    return [part.replace("{prompt}", prompt) for part in HOSTS[host]]


def _lock(state: Path) -> Path:
    lock = state / LOCK
    if lock.exists():
        try:
            pid = int(lock.read_text(encoding="utf-8").strip())
        except ValueError:
            pid = 0
        if pid and _alive(pid):
            raise BadInput(f"Another supervisor (pid {pid}) runs this project; stop it first.")
    lock.write_text(str(os.getpid()), encoding="utf-8")
    return lock


def _last_session(logs: Path) -> int:
    """The highest session number already logged: a second supervise keeps the first's logs."""
    numbers = [int(p.stem.removeprefix("session-")) for p in logs.glob("session-*.log")
               if p.stem.removeprefix("session-").isdigit()]
    return max(numbers, default=0)


def _alive(pid: int) -> bool:
    if sys.platform == "win32":
        return _alive_windows(pid)
    try:
        os.kill(pid, 0)
    except PermissionError:  # it runs, under another user
        return True
    except (OSError, SystemError):
        return False
    return True


def _alive_windows(pid: int) -> bool:
    # os.kill(pid, 0) on Windows sends CTRL_C_EVENT to the whole console group instead of
    # probing the process, so ask the kernel for the process exit code.
    import ctypes
    from ctypes import wintypes

    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = (wintypes.DWORD, wintypes.BOOL, wintypes.DWORD)
    kernel32.GetExitCodeProcess.argtypes = (wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD))
    kernel32.CloseHandle.argtypes = (wintypes.HANDLE,)
    handle = kernel32.OpenProcess(0x1000, False, pid)  # PROCESS_QUERY_LIMITED_INFORMATION
    if not handle:
        return False
    try:
        code = wintypes.DWORD()
        if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return False
        return code.value == 259  # STILL_ACTIVE
    finally:
        kernel32.CloseHandle(handle)


def supervise(host: str | None, command: list[str], max_sessions: int = 20, stall: int = 3,
              session_hours: float = DEFAULT_SESSION_HOURS, prompt: str = PROMPT,
              dry_run: bool = False, sleep: Callable[[float], None] = time.sleep) -> Envelope:
    root = find_project()
    if root is None:
        raise BadInput("No game.yaml here: run forjia supervise from the game project.")
    state = root / STATE_DIR_NAME
    plan_path = state / "plan.json"
    if not plan_path.is_file():
        raise BadInput("No .forjia/plan.json yet: start the run with gamedev-start, then "
                       "supervise it.")
    argv = command_for(host, command, prompt)
    program = which(argv[0])
    if not program:
        raise ToolMissing(argv[0], "Install the agent's command line and sign in once.",
                          "run the agent without a window")
    start = plan_state(plan_path)
    if dry_run:
        return ok(f"Would run up to {max_sessions} sessions of {argv[0]} until the plan is "
                  f"complete ({start['finished']} of {start['total']} tasks finished).",
                  {"command": argv, "plan": start, "dry_run": True})
    if start["complete"]:
        return ok("The plan is already complete; nothing to resume.", {"plan": start})
    argv[0] = program  # Windows does not find .cmd shims (npm's claude.cmd) by bare name
    lock = _lock(state)
    earlier = _last_session(state / "logs")
    sessions, idle, pause = [], 0, FIRST_PAUSE_S
    try:
        for number in range(1, max_sessions + 1):
            before = plan_state(plan_path)
            log_path = state / "logs" / f"session-{earlier + number}.log"
            log_path.parent.mkdir(parents=True, exist_ok=True)
            began = time.monotonic()
            with log_path.open("w", encoding="utf-8", errors="replace") as log:
                try:
                    code = subprocess.run(argv, cwd=root, stdin=subprocess.DEVNULL, stdout=log,
                                          stderr=subprocess.STDOUT, check=False,
                                          timeout=session_hours * 3600).returncode
                except subprocess.TimeoutExpired:
                    code = -1
            after = plan_state(plan_path)
            record = {"session": earlier + number, "exit_code": code,
                      "minutes": round((time.monotonic() - began) / 60, 1),
                      "finished_before": before["finished"], "finished_after": after["finished"],
                      "total": after["total"], "log": str(log_path),
                      "at": time.strftime("%Y-%m-%dT%H:%M:%S")}
            sessions.append(record)
            with (state / "supervisor.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record) + "\n")
            if after["complete"]:
                return ok(f"The plan is complete after {number} sessions.",
                          {"sessions": sessions, "plan": after},
                          next="Read docs/one-shot-report.md.")
            if after["finished"] > before["finished"]:
                idle, pause = 0, FIRST_PAUSE_S
            else:
                idle += 1
                if idle >= stall:
                    return failed(f"{idle} sessions in a row finished no task; stopped. Read the "
                                  "last session log and .forjia/progress.md.",
                                  {"sessions": sessions, "plan": after},
                                  next=f"Open {log_path}.")
            sleep(pause)
            pause = min(pause * 2, MAX_PAUSE_S) if idle else FIRST_PAUSE_S
        return failed(f"Stopped after {max_sessions} sessions with {after['finished']} of "
                      f"{after['total']} tasks finished.", {"sessions": sessions, "plan": after},
                      next="forjia supervise again to continue, with a higher --max-sessions.")
    finally:
        lock.unlink(missing_ok=True)
