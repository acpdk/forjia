"""CLI for the enforced flow: `forjia flow status|next|hook|on|off`."""

from __future__ import annotations

import json
import sys
from pathlib import Path

from forjia.cli_common import group, leaf
from forjia.envelope import BadInput, Envelope, ForjiaError, failed, ok
from forjia.flow import checks, context, hooks, requests, stages
from forjia.play.check import levels_now


def register(sub) -> None:
    flow = group(sub, "flow", "The steps every game takes, checked from its files, and the "
                 "agent hooks that enforce them.")
    parser = leaf(flow, "status", "Every stage of this game's flow and the first one that "
                  "fails.", _status)
    parser.add_argument("--root", help="game folder (default: the nearest with game.yaml)")
    parser.add_argument("--all", action="store_true",
                        help="check every stage, not only up to the first that fails")
    parser = leaf(flow, "next", "The one step to do now, in plain words.", _next)
    parser.add_argument("--root", help="game folder (default: the nearest with game.yaml)")
    parser = leaf(flow, "hook", "Answer an agent's hook event (JSON on stdin).", _hook)
    parser.add_argument("--agent", required=True, choices=hooks.AGENTS)
    parser.add_argument("--event", required=True)
    parser.set_defaults(raw_output=True)
    parser = leaf(flow, "on", "Enforce the flow in this folder before game.yaml exists.", _on,
                  dry_run=True)
    parser.add_argument("--root", help="folder (default: the current one)")
    parser = leaf(flow, "off", "Stop enforcing the flow in this folder (the person only).",
                  _off, dry_run=True)
    parser.add_argument("--root", help="folder (default: the nearest game folder)")


def _root(raw: str | None) -> Path:
    if raw:
        path = Path(raw).resolve()
        if not path.is_dir():
            raise BadInput(f"folder not found: {path}")
        return path
    found = hooks.tracked_root(Path.cwd())
    if found is None:
        raise BadInput("No game here: no game.yaml or .forjia/flow.json in this folder or a "
                       "parent.", next="Load the skill gamedev-start to start a game, or run "
                       "`forjia flow on` in the game's folder.")
    return found


def _evaluate(raw_root: str | None, every: bool = False) -> tuple[context.Context, dict]:
    root = _root(raw_root)
    ctx = context.load_context(root)
    result = stages.evaluate(ctx, every)
    stalled = hooks.read_state(root).get("stalled")
    if stalled and result["current"] and stalled.get("stage") == result["current"]["id"]:
        result["stalled"] = stalled
    if not ctx.tracked:
        result["enforced"] = False
    return ctx, result


def _status(args) -> Envelope:
    return status(args.root, args.all)


def _next(args) -> Envelope:
    return next_step(args.root)


def status(root: str | None = None, every: bool = False) -> Envelope:
    """Every stage of the game's flow; ok only when all of them pass."""
    ctx, result = _evaluate(root, every)
    warnings = [] if ctx.tracked else ["The flow is off in this folder (forjia flow off): the "
                                       "agent hooks do not enforce it."]
    warnings += [f"A rule newer than this game's design, owed at delivery: {p}"
                 for p in result["later"]]
    result["levels"] = []
    if ctx.has(checks.LEVELS):
        try:
            result["levels"] = levels_now(ctx.root, checks.RUNS, checks.LEVELS)
        except ForjiaError as exc:
            result["levels"] = None
            warnings.append(f"The levels are not known: {exc.summary}")
    current = result["current"]
    if current is None:
        return ok(f"Every stage of {context.project_name(ctx)} passed ({ctx.mode}).", result,
                  warnings)
    if result.get("stalled"):
        warnings.append(f"An agent stopped {hooks.MAX_SAME_BLOCKS} times at stage "
                        f"{current['id']} without changing anything: it could not pass it "
                        "alone.")
    return failed(f"Stage {current['id']} is not done: {current['title']}.", result, warnings,
                  next=current["do"])


def next_step(root: str | None = None) -> Envelope:
    """The current stage and what to do, as one short text."""
    ctx, result = _evaluate(root)
    current = result["current"]
    if current is None:
        return ok("Every stage passed: the game may be delivered.", {"current": None})
    text = stages.brief_text(result)
    if requests.one_by_one() and ctx.mode != "guided":
        text += "\n" + requests.NEXT_TEXT
    return ok(text, {"current": current, "mode": ctx.mode,
                                          "root": str(ctx.root)},
              next="forjia flow next")


def _hook(args) -> int:
    out, code = hooks.run(args.agent, args.event, sys.stdin.read())
    if out:
        sys.stdout.write(out + "\n")
    return code


def _on(args) -> Envelope:
    root = Path(args.root or Path.cwd()).resolve()
    marker = root / context.MARKER
    data = context.read_marker(root)
    if data.get("enforce") is False:
        if not args.dry_run:
            marker.write_text(json.dumps({**data, "enforce": True}, indent=2) + "\n",
                              encoding="utf-8")
    elif not hooks.mark(root, "forjia flow on", args.dry_run):
        raise BadInput(f"{root} is the home folder or a system folder: make the game in its "
                       "own folder.")
    return ok(f"The ForjIA flow is enforced in {root}.", {"marker": str(marker),
                                                         "dry_run": args.dry_run},
              next="forjia flow next")


def _off(args) -> Envelope:
    root = _root(args.root)
    marker = root / context.MARKER
    data = {**context.read_marker(root), "enforce": False}
    if not args.dry_run:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return ok(f"The ForjIA flow is no longer enforced in {root}; `forjia flow on` turns it "
              "back on.", {"marker": str(marker), "dry_run": args.dry_run})
