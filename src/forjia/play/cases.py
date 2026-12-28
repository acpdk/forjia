"""`forjia play cases`: write the bot routes of the menu cases of docs/qa/test-plan.json.

Screens, buttons and cancels follow from the menu flow, so their routes are written from it
(forjia.play.menus). Mechanics, limits and flows need to know the game and stay by hand. A route
written here carries `generated`, a digest of itself: once somebody edits it the digest no longer
fits, and the file is theirs and is never written again.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from forjia.envelope import BadInput, Envelope, ok
from forjia.play import menu_design, menus
from forjia.play import route as routes

PLAN = "docs/qa/test-plan.json"
CASES = "docs/qa/cases"
KINDS = ("screen", "item", "undo")


def digest(route: dict) -> str:
    body = {k: v for k, v in route.items() if k != "generated"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()[:16]


def _ours(path: Path) -> bool:
    """The file is missing, or still what this command wrote."""
    if not path.exists():
        return True
    try:
        old = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(old, dict) and old.get("generated") == digest(old)


def write(plan: str = PLAN, menu_flow: str = menu_design.MENUS, spec: str = menu_design.INPUT,
          device: str = "pc", out: str | None = None, named: bool = False,
          dry_run: bool = False) -> Envelope:
    """`named` puts the device in the routes, for a game that is played on more than one."""
    listed = menu_design.read(plan, "Test plan", "qa_cases.py plan (feature-qa)").get("cases")
    if not isinstance(listed, list):
        raise BadInput(f"{plan} has no 'cases' list.")
    maker = menus.Routes(*menu_design.load(menu_flow, spec), device)
    written, kept, same, by_hand, invalid = [], [], [], [], []
    for case in listed:
        if not isinstance(case, dict) or not isinstance(case.get("id"), str):
            raise BadInput(f"{plan}: every case needs an id.")
        cid = case["id"]
        path = Path(out) / f"{cid}.json" if out else \
            Path(case.get("route") or f"{CASES}/{cid}.json")
        if not _ours(path):
            kept.append(cid)
            continue
        if case.get("kind") not in KINDS:
            by_hand.append({"case": cid, "why": "it needs to know the game's rules"})
            continue
        try:
            route = maker.case(case)
        except menu_design.ByHand as why:
            by_hand.append({"case": cid, "why": str(why)})
            continue
        if named:
            route["profile"] = device
        if found := routes.problems(route):
            invalid.append(f"{cid}: {found[0]}")
            continue
        text = json.dumps({**route, "generated": digest(route)}, indent=1,
                          ensure_ascii=False) + "\n"
        if path.exists() and path.read_text(encoding="utf-8") == text:
            same.append(cid)
            continue
        written.append(cid)
        if not dry_run:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    if invalid:
        raise BadInput(f"{len(invalid)} routes are not valid: a step of {spec} is wrong.",
                       {"problems": invalid, "written": written})
    verb = "Would write" if dry_run else "Wrote"
    return ok(f"{verb} {len(written)} routes; {len(same)} were up to date, {len(kept)} are yours "
              f"and stay, {len(by_hand)} are to be written by hand.",
              {"written": written, "unchanged": same, "kept": kept, "by_hand": by_hand,
               **({"dry_run": True} if dry_run else {})},
              next="Write the by_hand cases, then qa_cases.py check --routes-only" if by_hand
              else "qa_cases.py check --routes-only, then forjia play run")
