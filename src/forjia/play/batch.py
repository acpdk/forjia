"""`forjia play run` with several routes: play them side by side and report every failure at once.

A model that plays one case, reads one failure and fixes it pays a round per failure. This plays
the whole list first and groups the failures that share an engine error, so one broken function
reads as one problem with its cases, not as one problem per case.

Each route gets its own folder under --out, named after its file; a folder that already holds a
run is kept and the new run goes to `<name>-2`, `<name>-3`, so the history of a fix stays.
`--pending` skips the routes whose newest run passed with the same route. `--seeds N` plays each
route that measures fun (any policy but scripted and explore) N times with N seeds, for a
find-the-fun round.
"""

from __future__ import annotations

import json
import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ForjiaError, ToolMissing, checked, ok
from forjia.locations import STATE_DIR_NAME, find_project
from forjia.play import route as routes
from forjia.play.check import PROVING
from forjia.play.run import engine_and_project, play_route

MAX_JOBS = 4
ONE_AT_A_TIME = {"unity", "unreal"}  # a player build may allow one copy only
MAX_SEEDS = 500


def default_jobs() -> int:
    """Half the processors: each game brings a browser or an engine with its own threads."""
    return max(1, min(MAX_JOBS, (os.cpu_count() or 2) // 2))


def _runs_of(base: Path, name: str, level: str) -> list[tuple[int, Path]]:
    """The numbered folders of a route's runs, oldest first. Another route may be called
    `<name>-2`: its folder names another level."""
    numbered = re.compile(re.escape(name) + r"(?:-(\d+))?$")
    found = []
    for folder in base.iterdir() if base.is_dir() else []:
        match = numbered.match(folder.name)
        if match and _read(folder / "route.json").get("level") == level:
            found.append((int(match.group(1) or 1), folder))
    return sorted(found)


def _next_folder(base: Path, name: str, runs: list[tuple[int, Path]]) -> Path:
    number = runs[-1][0] + 1 if runs else 1
    while True:
        folder = base / (name if number == 1 else f"{name}-{number}")
        if not folder.exists():
            return folder
        number += 1


def _read(path: Path) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def _proven(runs: list[tuple[int, Path]], route: dict) -> bool:
    if not runs:
        return False
    newest = runs[-1][1]
    result, played = _read(newest / "result.json"), _read(newest / "route.json")
    keys = ["start", "goal", "steps", "controls", "profile", "resolution", "policy"]
    if route["policy"] not in PROVING:
        keys += ["opening", "slips", "action"]
    return result.get("passed") is True and all(played.get(k) == route.get(k) for k in keys)


def _plan(paths: list[str], base: Path, seeds: int, pending: bool) -> tuple[list, list[str]]:
    """The runs to play as (name, route, folder), and the routes already proven."""
    todo, kept, names, broken = [], [], set(), []
    for raw in paths:
        try:
            route = routes.load(raw)
        except BadInput as exc:
            broken += [f"{raw}: {p}" for p in exc.data.get("problems") or [exc.summary]]
            continue
        stem = Path(raw).stem
        many = seeds > 1 and route["policy"] not in PROVING
        for offset in range(seeds if many else 1):
            name = f"{stem}-seed{route['seed'] + offset}" if many else stem
            if name in names:
                raise BadInput(f"Two routes are named {name}: their runs would share a folder.")
            names.add(name)
            runs = _runs_of(base, name, route["level"])
            if pending and _proven(runs, route):
                kept.append(name)
                continue
            todo.append((name, {**route, "seed": route["seed"] + offset},
                         _next_folder(base, name, runs)))
    if broken:
        raise BadInput(f"{len(broken)} route problems; nothing was played.", {"problems": broken})
    return todo, kept


def _problems(rows: list[dict]) -> list[str]:
    """One line per failure; the runs with the same engine error share one line."""
    by_error: dict[str, list[str]] = {}
    alone = []
    for row in rows:
        if row["ok"]:
            continue
        if row["errors"]:
            first = re.sub(r"^\d+x ", "", row["errors"][0])
            by_error.setdefault(first, []).append(row["name"])
        else:
            alone.append(f"{row['name']}: {row['why']}")
    shared = sorted(by_error.items(), key=lambda item: -len(item[1]))
    return [f"engine error in {len(names)} of the runs ({', '.join(names)}): {error}"
            for error, names in shared] + alone


def _row(name: str, route: dict, folder: Path, envelope: Envelope) -> dict:
    data = envelope.data
    errors = data.get("log_errors") or []
    # A random or single-action run measures the game: losing is a result, not a failure.
    measured = route["policy"] not in PROVING and data.get("outcome") != "error" and not errors
    return {"name": name, "ok": envelope.ok or measured, "outcome": data.get("outcome", "error"),
            "seconds": data.get("seconds"), "why": envelope.summary, "errors": errors,
            "captures": data.get("captures") or [], "run": str(folder),
            "pace": (data.get("clock") or {}).get("pace")}


def play_many(paths: list[str], engine: str | None = None, project: str | None = None,
              out: str | None = None, render: bool = False, record: bool = False,
              build: str | None = None, dry_run: bool = False, jobs: int | None = None,
              pending: bool = False, seeds: int = 1) -> Envelope:
    if not 1 <= seeds <= MAX_SEEDS:
        raise BadInput(f"--seeds must be from 1 to {MAX_SEEDS}.")
    if jobs is not None and jobs < 1:
        raise BadInput("--jobs must be at least 1.")
    name, _ = engine_and_project(engine, project)
    base = Path(out) if out else (find_project() or Path.cwd()) / STATE_DIR_NAME / "bot-runs" / \
        f"batch-{time.strftime('%Y%m%d-%H%M%S')}"
    todo, kept = _plan(paths, base, seeds, pending)
    if dry_run:
        return ok(f"Would play {len(todo)} runs; {len(kept)} are already proven.",
                  {"play": [run for run, _, _ in todo], "kept": kept, "out": str(base),
                   "dry_run": True})

    def one(item) -> dict:
        run, route, folder = item
        try:
            envelope = play_route(route, engine, project, str(folder), render, record, build)
        except ToolMissing:
            raise
        except ForjiaError as exc:
            envelope = exc.envelope()
        return _row(run, route, folder, envelope)

    started = time.monotonic()
    workers = 1 if name in ONE_AT_A_TIME else jobs or default_jobs()
    # Runs in real time go last and alone: a busy machine makes their sound stutter.
    quick = [item for item in todo if not item[1]["sound"]]
    # Two drawing Godot games that start together both create the shader cache folder of a new
    # project, and the slower one logs an error. The first run creates it alone.
    alone = quick[:1] if name == "godot" and render else []
    rows = [one(item) for item in alone]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        rows += pool.map(one, quick[len(alone):])
    rows += [one(item) for item in todo if item[1]["sound"]]
    problems = _problems(rows)
    failed = sum(not row["ok"] for row in rows)
    took = time.monotonic() - started
    also = f" {len(kept)} already proven were not replayed." if kept else ""
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["outcome"]] = counts.get(row["outcome"], 0) + 1
    data = {"played": len(rows), "failed": failed, "outcomes": counts, "kept": kept,
            "wall_seconds": round(took, 1), "out": str(base),
            "in_real_time": [row["name"] for row in rows if row["pace"] == "real"],
            "failures": [{k: row[k] for k in ("name", "why", "errors", "captures", "run")}
                         for row in rows if not row["ok"]]}
    return checked(problems, f"All {len(rows)} runs are good.{also}",
                   f"{failed} of {len(rows)} runs failed, from {len(problems)} causes.{also}",
                   data, next=None if not problems else
                   "Fix every cause listed, build once, then run the same command with --pending: "
                   "it replays only what has not passed.")
