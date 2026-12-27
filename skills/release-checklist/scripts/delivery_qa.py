"""Feature QA: every case of the test plan was played and passed."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from delivery_files import MENUS, RUN_PLAN, sibling

PLAN = "docs/qa/test-plan.json"
MECHANICS = "docs/mechanics.json"
COVERAGE = "docs/qa/coverage.md"

# Pass files an agent may write for itself; the gate never reads them as evidence.
SELF_MADE = (".forjia/qa.json", ".forjia/qa-result.json", "qa.json")
COVERAGE_MARK = "Written by `qa_cases.py check --report`"
PROVEN = ("pass", "n/a")
ROW = re.compile(r"^\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|\s*([^|]+?)\s*\|")


class InFolder:
    """Run a check from the project root: test plans name their routes relative to it."""

    def __init__(self, folder: Path):
        self.folder, self.before = folder, None

    def __enter__(self):
        self.before = Path.cwd()
        os.chdir(self.folder)

    def __exit__(self, *_):
        os.chdir(self.before)


def coverage_rows(path: Path) -> dict[str, str] | None:
    """Case id -> status from a coverage report, or None when qa_cases.py did not write it."""
    text = path.read_text(encoding="utf-8", errors="replace")
    if COVERAGE_MARK not in text:
        return None
    rows = {}
    for line in text.splitlines():
        match = ROW.match(line.strip())
        if not match or match.group(1) in ("Case", "---") or set(match.group(1)) <= {"-"}:
            continue
        rows[match.group(1)] = match.group(3)
    return rows


def delivery_of(root: Path) -> str:
    """What this delivery owes: playable for a first delivery, polished after a polish round."""
    path = root / RUN_PLAN
    if not path.is_file():
        return "playable"
    try:
        plan = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return "polished"  # an unreadable plan is checked as the strictest
    return "playable" if isinstance(plan, dict) and plan.get("delivery") == "playable" \
        else "polished"


def qa_problems(root: Path, runs: list[Path]) -> tuple[list[str], list[str], dict]:
    qa = sibling("feature-qa", "qa_cases")
    problems, warnings = [], []
    for name in SELF_MADE:
        if (root / name).is_file():
            warnings.append(f"{name} is ignored: a pass file the agent wrote is not evidence; "
                            "only feature-qa's test plan and its bot runs count")
    missing = [p for p in (PLAN, MECHANICS, MENUS) if not (root / p).is_file()]
    if missing:
        return [f"{p} is missing: feature-qa builds the test plan from the mechanics sheet and "
                "the menu flow, then proves every case with a bot run" for p in missing], \
            warnings, {}
    with InFolder(root):
        try:
            plan = qa.read_json(Path(PLAN), "Test plan")
            _, diff = qa.build_plan(Path(MECHANICS), Path(MENUS), plan)
        except qa.InputError as exc:
            return [str(exc)], warnings, {}
        problems += [f"{PLAN}: case {c} is missing: the plan is older than the design files; "
                     "rerun qa_cases.py plan" for c in diff["added"]]
        problems += [f"{PLAN}: case {c} has no source in the design files: a case the agent "
                     "made up does not count" for c in diff["removed"]]
        kinds = {c.get("kind") for c in plan.get("cases", []) if isinstance(c, dict)}
        if "mechanic" not in kinds:
            problems.append(f"{PLAN} has no mechanic case: {MECHANICS} lists no mechanic")
        if "screen" not in kinds:
            problems.append(f"{PLAN} has no menu screen case: {MENUS} lists no screen")
        try:
            rows, failing, _ = qa.check_plan(plan, qa.find_runs([str(r) for r in runs]), None,
                                             delivery_of(root))
        except qa.InputError as exc:
            return [*problems, str(exc)], warnings, {}
    problems += [f"feature-qa case {line}" for line in failing]
    fresh = {r["id"]: r["status"] for r in rows}
    report = root / COVERAGE
    if not report.is_file():
        problems.append(f"{COVERAGE} is missing: run qa_cases.py check {PLAN} --runs <runs> "
                        f"--report {COVERAGE}")
    else:
        written = coverage_rows(report)
        if written is None:
            problems.append(f"{COVERAGE} was not written by qa_cases.py check --report")
        else:
            for cid in sorted(set(fresh) - set(written)):
                problems.append(f"{COVERAGE} leaves out case {cid} (an --only run, or older "
                                "than the plan): write it again without --only")
            for cid in sorted(set(written) - set(fresh)):
                problems.append(f"{COVERAGE} lists case {cid}, which is not in the test plan")
            for cid, status in sorted(written.items()):
                if cid in fresh and status not in PROVEN and \
                        not status == fresh[cid] == "later":
                    problems.append(f"{COVERAGE}: case {cid} is {status}")
                elif cid in fresh and status != fresh[cid]:
                    problems.append(f"{COVERAGE} says {cid} is {status}, but its bot runs say "
                                    f"{fresh[cid]}: write the report again")
    passed = sum(s in PROVEN for s in fresh.values())
    later = sorted(cid for cid, status in fresh.items() if status == "later")
    if later:
        warnings.append(f"{len(later)} finer case(s) wait for the polish round")
    return problems, warnings, {"cases": len(fresh), "proven": passed, "later": later}
