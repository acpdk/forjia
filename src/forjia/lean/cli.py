"""CLI for the token-saving tools: digest, shot, map, cache and tokens."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.envelope import BadInput


def _digest_log(a):
    from forjia.lean.logdigest import digest

    return digest(a.paths, a.full, a.top)


def _digest_tests(a):
    from forjia.lean.testdigest import digest

    return digest(a.paths, a.full, a.top)


def _shot(a):
    from forjia.lean.shots import reduce

    return reduce(a.paths, a.out, a.max_side, a.baseline, a.threshold, a.pixel_art, a.full,
                  a.dry_run)


def _map(a):
    from forjia.lean.projmap import project_map

    return project_map(a.path, a.full, a.find, a.dry_run)


def _cache_run(a):
    from forjia.lean.runcache import cached_run

    command = list(a.command)
    return cached_run(a.tag, a.input or [], command, a.force, a.timeout, a.dry_run)


def _cache_status(a):
    from forjia.lean.runcache import status

    return status()


def _supervise(a):
    from forjia.lean.supervise import supervise

    return supervise(a.host, list(getattr(a, "command", None) or []), a.max_sessions, a.stall,
                     a.session_hours, dry_run=a.dry_run)


def _tokens_add(a):
    from forjia.lean.tokens import add

    counts = {"input": a.input, "output": a.output, "cache_read": a.cache_read,
              "cache_write": a.cache_write}
    return add(a.task, counts, a.role, a.phase, a.model, a.estimate_from, a.dry_run)


def _tokens_report(a):
    from forjia.lean.tokens import report

    if a.allowance is not None and a.allowance <= 0:
        raise BadInput("--allowance must be a positive number of tokens.")
    return report(a.budget, a.allowance, a.full, a.dry_run)


def register(sub) -> None:
    digest = group(sub, "digest", "Short summaries of long outputs (logs, test reports).")
    parser = leaf(digest, "log", "Unique errors and warnings of logs, with counts and lines.",
                  _digest_log)
    parser.add_argument("paths", nargs="+", help="log files")
    parser.add_argument("--top", type=int, default=20, help="groups per severity (default 20)")
    parser.add_argument("--full", action="store_true", help="every group and every line number")
    parser = leaf(digest, "tests", "Counts and first failures of JUnit, NUnit 3 or Unreal "
                  "automation reports.", _digest_tests)
    parser.add_argument("paths", nargs="+", help="report files (.xml, Unreal index.json)")
    parser.add_argument("--top", type=int, default=10, help="failures listed (default 10)")
    parser.add_argument("--full", action="store_true", help="every case and full messages")

    shot = group(sub, "shot", "Captures sized for a model to look at.")
    parser = leaf(shot, "reduce", "Downscaled copies of the captures that changed.", _shot,
                  dry_run=True)
    parser.add_argument("paths", nargs="+", help="images or folders of images")
    parser.add_argument("--out", required=True, help="folder for the copies and index.json")
    parser.add_argument("--max-side", type=int, default=768, help="long edge in px (768)")
    parser.add_argument("--baseline", help="folder of earlier captures with the same names")
    parser.add_argument("--threshold", type=int, default=6,
                        help="hash bits (of 64) that may differ and still count as unchanged")
    parser.add_argument("--pixel-art", action="store_true",
                        help="nearest-neighbour scaling and PNG copies")
    parser.add_argument("--full", action="store_true", help="copy every capture at full size")

    parser = leaf(sub, "map", "Index of the project's scenes, scripts and assets in "
                  ".forjia/map.json.", _map, dry_run=True)
    parser.add_argument("path", nargs="?", help="project folder (default: nearest game.yaml)")
    parser.add_argument("--find", help="list files and symbols whose name contains TEXT")
    parser.add_argument("--full", action="store_true", help="return the whole map")

    cache = group(sub, "cache", "Skip checks whose inputs did not change since they passed.")
    parser = leaf(cache, "run", "Run COMMAND unless it passed before with the same inputs.",
                  _cache_run, dry_run=True)
    parser.add_argument("tag", help="name of the check, e.g. mesh-gate")
    parser.add_argument("--input", action="append", help="file or folder the check reads "
                        "(repeat)")
    parser.add_argument("--force", action="store_true", help="run even if cached")
    parser.add_argument("--timeout", type=float, default=1800, help="seconds (default 1800)")
    parser.add_argument("command", nargs="*", help="-- COMMAND ARGS...")
    leaf(cache, "status", "List the cached checks.", _cache_status)

    parser = leaf(sub, "supervise", "Keep a one-shot run going: restart the agent from the plan "
                  "whenever a session ends before the plan is complete.", _supervise,
                  dry_run=True)
    parser.add_argument("--host", choices=["claude-code", "codex", "gemini-cli", "opencode"],
                        help="the agent's own non-interactive command")
    parser.add_argument("--max-sessions", type=int, default=20, help="default 20")
    parser.add_argument("--stall", type=int, default=3,
                        help="stop after this many sessions in a row that finish no task (3)")
    parser.add_argument("--session-hours", type=float, default=6,
                        help="end a session that runs longer than this (6)")
    parser.set_defaults(command=[])

    tokens = group(sub, "tokens", "Token use per task and phase against the run's budget.")
    parser = leaf(tokens, "add", "Record the tokens a task spent.", _tokens_add, dry_run=True)
    parser.add_argument("--task", required=True, help="plan task id")
    parser.add_argument("--role", help="worker role, reviewer or guardian")
    parser.add_argument("--phase", help="plan phase (default: read from .forjia/plan.json)")
    parser.add_argument("--model", help="model or tier that ran it")
    for name in ("input", "output", "cache-read", "cache-write"):
        parser.add_argument(f"--{name}", type=int, default=0, help=f"{name} tokens")
    parser.add_argument("--estimate-from", nargs="+", metavar="FILE",
                        help="estimate input tokens from these files when the host reports none")
    parser = leaf(tokens, "report", "Spent tokens by phase, task and role against the budget.",
                  _tokens_report, dry_run=True)
    parser.add_argument("--budget", choices=["max", "balanced", "min"],
                        help="default: the brief's budget")
    parser.add_argument("--allowance", type=int, help="weighted tokens allowed per task")
    parser.add_argument("--full", action="store_true", help="include every log entry")
