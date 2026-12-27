"""Every case has a valid route and a bot run that proves it."""

from __future__ import annotations

import json
from pathlib import Path

from qa_files import InputError, as_list, read_json
from qa_plan import CASES_DIR

PREFIX = "qa."  # route level of a case; `forjia play check` leaves these out of the levels
PLATFORM = "docs/platform.json"
KINDS = ("mechanic", "limit", "interaction", "screen", "item", "undo", "flow", "extra")
INPUT_OPS = ("press", "hold", "sequence", "smooth", "go", "talk")
CHECK_OPS = ("expect", "wait")

# Case ids the first delivery may leave for the polish round: the game is complete without them.
LATER = ("limit.", "combo.", "flow.rapid-input")


def checks(steps: list, ops) -> list[tuple[int, dict]]:
    found = []
    for index, step in enumerate(steps):
        if isinstance(step, dict):
            for op in ops:
                if isinstance(step.get(op), dict):
                    found.append((index, step[op]))
    return found


def on_phone(route: dict) -> bool:
    """The route plays on a phone, where nothing has focus: its profile, else the game's first one,
    else a route that only touches."""
    device = route.get("profile")
    if device is None and Path(PLATFORM).is_file():
        profiles = read_json(Path(PLATFORM), "Platform plan").get("profiles")
        first = profiles[0] if isinstance(profiles, list) and profiles else None
        device = first.get("device") if isinstance(first, dict) else None
    if device is not None:
        return device == "mobile"
    controls = route.get("controls")
    names = [n for v in controls.values() for n in (v if isinstance(v, list) else [v])] \
        if isinstance(controls, dict) else []
    return bool(names) and all(str(n).startswith(("touch:", "phone:")) for n in names)


def route_problems(case: dict, route) -> list[str]:
    if not isinstance(route, dict):
        return ["the route is not a JSON object"]
    found = []
    if route.get("level") != PREFIX + case["id"]:
        found.append(f"level must be '{PREFIX}{case['id']}', got {route.get('level')!r}")
    if route.get("policy", "scripted") != "scripted":
        found.append("policy must be scripted")
    if route.get("goal_at") != "end":
        found.append('goal_at must be "end", so the run cannot win before its checks ran')
    steps = route.get("steps")
    if not isinstance(steps, list) or not steps:
        return [*found, "steps are missing"]
    inputs = [i for i, s in enumerate(steps) if isinstance(s, dict)
              and any(op in s for op in INPUT_OPS)]
    if not inputs:
        return [*found, "no step presses, holds, walks or talks: the case tests nothing"]
    before = [c for i, c in checks(steps, CHECK_OPS) if i < inputs[0]]
    after = [c for i, c in checks(steps, CHECK_OPS) if i > inputs[-1]]
    goal = route.get("goal") if isinstance(route.get("goal"), dict) else {}
    after_all = [*after, goal]
    if not before:
        found.append("no expect or wait before the first input: the state it changes is "
                     "never seen first")
    if not after:
        found.append("no expect or wait after the last input: the result is never checked")
    first = {k: v for c in before for k, v in c.items()}
    last = {k: v for c in after_all for k, v in c.items()}
    shared = set(first) & set(last)
    if before and after:
        if case.get("steady"):
            # What play brought about first counts too, when the route then opens and backs out.
            early = [c for i, c in checks(steps, CHECK_OPS) if i < inputs[max(len(inputs) - 2, 0)]]
            if not any(k in last and last[k] == v for c in [*before, *early]
                       for k, v in c.items()):
                found.append("a steady case must check one key before and after with the same "
                             "value: nothing may change")
        elif not any(first[k] != last[k] for k in shared):
            found.append("no key checked before the input has a different value after it: the "
                         "route does not prove the input did anything")
    reached = [c for i, c in checks(steps, CHECK_OPS) if i < inputs[-1] or case["kind"] == "screen"]
    lacks = {k: v for k, v in (case.get("state") or {}).items()
             if not any(k in c and c[k] is v for c in reached)}
    if lacks:
        found.append(f"never checks the state the case is about, {json.dumps(lacks)}, before its "
                     "last input: play until the game is in it, then expect it")
    seen = {k for _, c in checks(steps, CHECK_OPS) for k in c} | set(goal)
    all_checks = [*(c for _, c in checks(steps, CHECK_OPS)), goal]
    if case["kind"] == "screen":
        if not any(c.get("ui.screen") == case.get("screen") for c in all_checks):
            found.append(f"never checks ui.screen == {case.get('screen')!r}")
        if case.get("focus") and not on_phone(route) and \
                not any(c.get("ui.focus") == case["focus"] for c in all_checks):
            found.append(f"never checks the default focus ui.focus == {case['focus']!r}")
    opens = case.get("opens") or []
    opens = [opens] if isinstance(opens, str) else opens
    after_first = [*(c for i, c in checks(steps, CHECK_OPS) if i > inputs[0]), goal]
    if opens and not any(c.get("ui.screen") in opens for c in after_first):
        found.append(f"never checks that ui.screen becomes {' or '.join(opens)} after the input")
    if case["kind"] in ("mechanic", "limit", "interaction") and \
            not any(not k.startswith("ui.") for k in seen):
        found.append("checks only ui.* keys: a mechanic case must check the game state the "
                     "rule changes")
    return found


def find_runs(folders: list[str]) -> dict[str, list[dict]]:
    runs: dict[str, list[dict]] = {}
    for raw in folders:
        base = Path(raw)
        if not base.exists():
            raise InputError(f"Runs folder not found: {raw}")
        files = [base] if base.is_file() else sorted(base.rglob("result.json"))
        for file in files:
            try:
                result = json.loads(file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            if not isinstance(result, dict) or not str(result.get("level", "")).startswith(PREFIX):
                continue
            route_file = file.with_name("route.json")
            try:
                played = json.loads(route_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                played = None
            runs.setdefault(result["level"][len(PREFIX):], []).append(
                {**result, "_file": str(file), "_route": played, "_mtime": file.stat().st_mtime})
    for found in runs.values():
        found.sort(key=lambda r: r["_mtime"])
    return runs


def same_route(played, route: dict) -> bool:
    if not isinstance(played, dict):
        return False
    return all(played.get(k) == route.get(k) for k in
            ("start", "goal", "steps", "controls", "profile", "resolution", "expected_errors"))


def run_problem(runs: list[dict], route: dict) -> tuple[str | None, str | None]:
    if not runs:
        return "never run: forjia play run the route", None
    last = runs[-1]
    if not same_route(last.get("_route"), route):
        return "the newest run played an older version of the route: run it again", last["_file"]
    if last.get("cheats"):
        return "the game reported debug.cheats during the run", last["_file"]
    if last.get("log_errors"):
        return f"engine errors: {last['log_errors'][0]}", last["_file"]
    if not (last.get("passed") and last.get("outcome") == "win"):
        step = last.get("failed_step") or {}
        where = f" at step {step.get('index')} ({step.get('op')} " \
                f"{json.dumps(step.get('arg'))})" if step else ""
        return f"{last.get('outcome')}{where}: {last.get('reason')}", last["_file"]
    return None, last["_file"]


def check_plan(plan: dict, runs: dict | None, only: set[str] | None,
               delivery: str = "polished") -> tuple[list, list, list]:
    rows, problems, warnings = [], [], []
    for case in as_list(plan.get("cases"), "test plan: cases"):
        if not isinstance(case.get("id"), str) or case.get("kind") not in KINDS:
            raise InputError(f"every case needs an id and a kind from {', '.join(KINDS)}")
        if only and case["kind"] not in only:
            continue
        row = {"id": case["id"], "kind": case["kind"], "check": case.get("check", "")}
        if case.get("not_applicable"):
            if case["kind"] != "flow":
                row.update(status="fail", reason="only a flow case may be not_applicable; "
                           "remove the mechanic or menu item from its source instead")
            else:
                row.update(status="n/a", reason=str(case["not_applicable"]))
                warnings.append(f"{case['id']}: not applicable: {case['not_applicable']}")
                rows.append(row)
                continue
        else:
            path = Path(case.get("route") or f"{CASES_DIR}/{case['id']}.json")
            row["route"] = str(path)
            try:
                route = read_json(path, "Route")
                found = route_problems(case, route)
            except InputError as exc:
                route, found = None, [str(exc)]
            if route and route.get("expected_errors"):
                warnings.append(f"{case['id']}: passes with these errors in its log, right only "
                                "for a case about a failure: "
                                + "; ".join(map(str, route["expected_errors"])))
            if found:
                row.update(status="fail", reason="; ".join(found))
            elif runs is None:
                row.update(status="route ok")
            else:
                reason, result = run_problem(runs.get(case["id"], []), route)
                row.update(status="fail" if reason else "pass", run=result)
                if reason:
                    row["reason"] = reason
        if row["status"] == "fail" and delivery == "playable" and case["id"].startswith(LATER):
            row["status"] = "later"
        if row["status"] == "fail":
            problems.append(f"{case['id']}: {row['reason']}")
        rows.append(row)
    if not rows:
        raise InputError("the plan has no cases to check")
    return rows, problems, warnings


def report_markdown(rows: list[dict]) -> str:
    lines = ["# Feature QA coverage", "",
             "Written by `qa_cases.py check --report`. A case passes only with a winning bot run "
             "of its current route; `later` waits for the polish round.", "",
             "| Case | Kind | Status | What it proves | Run or reason |", "|---|---|---|---|---|"]
    for row in rows:
        detail = row.get("reason") or row.get("run") or ""
        text = row["check"].replace("|", "/")
        lines.append(f"| {row['id']} | {row['kind']} | {row['status']} | {text} | "
                     f"{str(detail).replace('|', '/')} |")
    return "\n".join(lines) + "\n"
