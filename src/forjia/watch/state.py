"""What the watch page shows, read from the files that ForjIA and the engine already write.

Nothing here writes, runs a check or asks the agent for anything: watching a run costs it no
tokens. A file that is missing, half written or broken leaves its part of the page as it was.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from forjia import yamlio
from forjia.flow.context import FINISHED
from forjia.locations import GAME_FILE, STATE_DIR_NAME
from forjia.play.check import PROVING

PLAN = f"{STATE_DIR_NAME}/plan.json"
ENV = f"{STATE_DIR_NAME}/env.json"
COVERAGE = "docs/qa/coverage.md"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg"}
# Folders of tools, engines and packages: large, and nothing the person asked to see.
SKIP_DIRS = {".git", ".godot", ".import", "node_modules", "addons", "__pycache__", ".venv",
             "Library", "Temp", "Logs", "obj", "Binaries", "Intermediate", "DerivedDataCache",
             "dist", "build", "Cache"}
SKIP_PATHS = {f"{STATE_DIR_NAME}/cache", f"{STATE_DIR_NAME}/preview"}
SIDECARS = (".import", ".uid", ".meta", ".tmp")
# Browser builds, relative to the game; the newest one is the game to play.
WEB_BUILDS = ("dist", "build/web", "export/web", "build", f"{STATE_DIR_NAME}/preview")
MAX_FILES = 60_000  # a larger project is read up to here
MAX_PICTURES = 18
MAX_FAILURES = 12
MAX_STEPS = 10
MAX_TEXT = 280
CACHE_S = 1.5  # several open pages share one reading of the disk
COVERAGE_ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*[^|]+?\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|"
                          r"\s*([^|]*?)\s*\|?$")


@dataclass(frozen=True)
class Seen:
    path: str  # relative to the game, with forward slashes
    at: float


class Watcher:
    """The state of one game; keeps the last good plan and the bot results already read."""

    def __init__(self, root: Path):
        self.root = root.resolve()
        self._lock = threading.Lock()
        self._good: dict[str, dict] = {}
        self._results: dict[str, tuple[float, dict]] = {}
        self._last: tuple[float, dict] | None = None

    def state(self) -> dict:
        with self._lock:
            now = time.monotonic()
            if self._last is None or now - self._last[0] > CACHE_S:
                self._last = (time.monotonic(), self._read())
            return self._last[1]

    def _read(self) -> dict:
        files = scan(self.root)
        plan = self._object(PLAN)
        tasks = [t for t in _list(plan.get("tasks")) if isinstance(t, dict) and t.get("id")]
        log = [e for e in _list(plan.get("log")) if isinstance(e, dict)]
        newest = max(files, key=lambda f: f.at, default=None)
        return {
            "game": self._game(),
            "tasks": [_task(t, log) for t in tasks],
            "phases": _phases(plan, tasks),
            "captures": _pictures(files, captures=True),
            "art": _pictures(files, captures=False),
            "failures": self._failures(files, tasks)[:MAX_FAILURES],
            "steps": [{"at": _epoch(e.get("at")), "task": _text(e.get("task")),
                       "to": _text(e.get("to"))} for e in reversed(log[-MAX_STEPS:])],
            "files": [{"path": f.path, "at": f.at} for f in _work_files(files)[:MAX_STEPS]],
            "changed_at": newest.at if newest else None,
            "play": self._play(tasks),
        }

    def _game(self) -> dict:
        try:
            loaded = yamlio.load(self.root / GAME_FILE)
            if isinstance(loaded, dict):
                self._good[GAME_FILE] = loaded
        except Exception:  # half written or not there yet: keep what was read before
            pass
        data = self._good.get(GAME_FILE, {})
        info, engine = _dict(data.get("game")), _dict(data.get("engine"))
        return {"name": _text(info.get("name")) or self.root.name,
                "pitch": _text(info.get("pitch")), "engine": _text(engine.get("name"))}

    def _object(self, relative: str) -> dict:
        """A JSON object; the last good one while the file is being written."""
        try:
            data = json.loads((self.root / relative).read_text(encoding="utf-8-sig"))
        except FileNotFoundError:
            self._good.pop(relative, None)
            return {}
        except (OSError, ValueError):
            return self._good.get(relative, {})
        if isinstance(data, dict):
            self._good[relative] = data
        return self._good.get(relative, {})

    # -------------------------------------------------------------- failures

    def _failures(self, files: list[Seen], tasks: list[dict]) -> list[dict]:
        found = []
        for task in tasks:
            notes = [n for n in _list(task.get("notes")) if isinstance(n, str)]
            status, sent_back = task.get("status"), task.get("attempts")
            if status == "failed" or (sent_back and status not in FINISHED):
                found.append({"kind": "failed" if status == "failed" else "returned",
                              "what": _text(task.get("title")) or str(task["id"]),
                              "why": _text(notes[-1]) if notes else ""})
        return found + self._qa_failures() + self._bot_failures(files)

    def _qa_failures(self) -> list[dict]:
        try:
            text = (self.root / COVERAGE).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return []
        rows = [m.groups() for line in text.splitlines() if (m := COVERAGE_ROW.match(line.strip()))]
        return [{"kind": "qa", "what": _text(what), "why": _text(f"{case}: {reason}")}
                for case, status, what, reason in rows
                if status.lower() == "fail"]

    def _bot_failures(self, files: list[Seen]) -> list[dict]:
        """The newest scripted or explore run of each route, when it failed. Random and
        greedy bots may lose, and QA cases have their own table once coverage.md exists."""
        runs = [f for f in files if f.path.startswith(f"{STATE_DIR_NAME}/bot-runs/")
                and f.path.endswith("/result.json")]
        self._results = {f.path: self._result(f) for f in runs}
        newest: dict[str, dict] = {}
        for run in sorted(runs, key=lambda f: f.at):
            result = self._results[run.path][1]
            # A run that ended in an error writes no policy.
            if result.get("policy", "scripted") in PROVING and result.get("level"):
                newest[str(result["level"])] = result
        has_table = (self.root / COVERAGE).is_file()
        return [{"kind": "bot", "what": level, "why": _text(r.get("reason"))}
                for level, r in newest.items() if r.get("passed") is False
                and not (has_table and level.startswith("qa."))]

    def _result(self, run: Seen) -> tuple[float, dict]:
        known = self._results.get(run.path)
        if known and known[0] == run.at:
            return known
        try:
            data = json.loads((self.root / run.path).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return known or (0.0, {})
        return run.at, _dict(data)

    # -------------------------------------------------------------- the game to play

    def web_build(self) -> Path | None:
        """The newest folder with a browser build that lies inside the game."""
        found = []
        for name in WEB_BUILDS:
            folder = self.root / name
            try:
                at = (folder / "index.html").stat().st_mtime
            except OSError:
                continue
            if folder.resolve().is_relative_to(self.root):
                found.append((at, folder))
        return max(found, default=(0, None))[1]

    def _play(self, tasks: list[dict]) -> dict:
        web = self.web_build()
        if web is not None:
            return {"web": True, "command": "", "at": (web / "index.html").stat().st_mtime}
        return {"web": False, "command": self._godot_command(tasks), "at": None}

    def _godot_command(self, tasks: list[dict]) -> str:
        """How to open a Godot game by hand, once its first playable piece is accepted."""
        playable = any(t.get("phase") == "prototype" and t.get("status") == "done" for t in tasks)
        if not playable or not (self.root / "project.godot").is_file():
            return ""
        env = self._object(ENV)
        tools = _list(_dict(env.get("data", env)).get("tools"))
        program = next((t["path"] for t in tools if isinstance(t, dict)
                        and t.get("name") == "godot" and t.get("path")), "godot")
        call = "& " if os.name == "nt" else ""  # PowerShell runs a quoted program only with &
        return f'{call}"{program}" --path "{self.root}"'


# ------------------------------------------------------------------ reading the folder


def scan(root: Path) -> list[Seen]:
    """Every file of the game with its time, without links, tool folders or package folders."""
    found: list[Seen] = []
    pending = [("", root)]
    while pending and len(found) < MAX_FILES:
        prefix, folder = pending.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError:  # removed while reading
            continue
        for entry in entries:
            path = prefix + entry.name
            try:
                if entry.is_dir(follow_symlinks=False):
                    if entry.name not in SKIP_DIRS and path not in SKIP_PATHS:
                        pending.append((path + "/", Path(entry.path)))
                elif entry.is_file(follow_symlinks=False):
                    found.append(Seen(path, entry.stat(follow_symlinks=False).st_mtime))
            except OSError:
                continue
    return found


def _pictures(files: list[Seen], captures: bool) -> list[dict]:
    """Newest first: captures of the game (under .forjia/), or the art made for it."""
    chosen = [f for f in files if Path(f.path).suffix.lower() in IMAGE_SUFFIXES
              and f.path.startswith(f"{STATE_DIR_NAME}/") == captures]
    chosen.sort(key=lambda f: f.at, reverse=True)
    return [{"path": f.path, "at": f.at} for f in chosen[:MAX_PICTURES]]


def _work_files(files: list[Seen]) -> list[Seen]:
    """The game's own files, newest first: not ForjIA's records or the engine's side files."""
    own = [f for f in files if not f.path.startswith(f"{STATE_DIR_NAME}/")
           and not f.path.endswith(SIDECARS)]
    return sorted(own, key=lambda f: f.at, reverse=True)


# ------------------------------------------------------------------ the plan


def _task(task: dict, log: list[dict]) -> dict:
    status = _text(task.get("status")) or "todo"
    since = next((_epoch(e.get("at")) for e in reversed(log)
                  if e.get("task") == task["id"] and e.get("to") == status), None)
    return {"id": str(task["id"]), "title": _text(task.get("title")) or str(task["id"]),
            "phase": _text(task.get("phase")), "role": _text(task.get("role")),
            "status": status, "since": since}


def _phases(plan: dict, tasks: list[dict]) -> list[str]:
    """Phases with tasks, in the plan's order."""
    used = [_text(t.get("phase")) for t in tasks]
    named = [p for p in _list(plan.get("phases")) if isinstance(p, str)]
    return [p for p in dict.fromkeys(named + used) if p in used]


def _epoch(stamp) -> float | None:
    try:
        return datetime.fromisoformat(str(stamp).replace("Z", "+00:00")).timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def _text(value) -> str:
    text = " ".join(str(value).split()) if value is not None else ""
    return text if len(text) <= MAX_TEXT else text[:MAX_TEXT - 1] + "…"


def _dict(value) -> dict:
    return value if isinstance(value, dict) else {}


def _list(value) -> list:
    return value if isinstance(value, list) else []
