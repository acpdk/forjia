#!/usr/bin/env python3
"""Check docs/patents.json: every feature searched, every claim compared, none met in full.

    check_patents.py docs/patents.json [--mechanics docs/mechanics.json] [--release] [--json]

- each feature has a mechanism in words, two different searches and a decision;
- a patent in force or pending has its page, the day its status was read and its independent
  claims split into parts, each with what the game does there;
- a claim whose every part is in the game is a problem unless the feature is licensed, dropped or
  waiting for a lawyer (allowed only before release);
- --mechanics: every core mechanic of the sheet has a row;
- --release: nothing unsearched or waiting for a lawyer, and no status older than 90 days.

It checks that the record is complete and agrees with itself. It is not legal advice.
Exit codes: 0 pass, 1 problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from datetime import date
from pathlib import Path

# Windows consoles default to a legacy code page; the JSON output is UTF-8.
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

KINDS = ("mechanic", "interface", "technique", "format", "hardware")
LIVE = ("in-force", "pending")
STATUSES = (*LIVE, "expired", "lapsed", "revoked")
DECISIONS = ("clear", "changed", "licensed", "dropped", "ask-lawyer")
MIN_SEARCHES = 2
MAX_STATUS_DAYS = 90


def filled(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not value.strip().startswith("<")


def day(value: object) -> date | None:
    try:
        found = date.fromisoformat(value) if isinstance(value, str) else None
    except ValueError:
        return None
    return found if found and found <= date.today() else None


def rows(holder: dict, key: str, label: str) -> list[dict]:
    value = holder.get(key, [])
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError(f"{label}: '{key}' must be a list of objects")
    return value


def search_problems(feature: dict, label: str, release: bool) -> tuple[list[str], list[str]]:
    if filled(feature.get("unsearched")):
        said = f"{label}: not searched ({feature['unsearched']})"
        return ([f"{said}; search it before release"], []) if release else ([], [said])
    problems, queries = [], set()
    for entry in rows(feature, "searched", label):
        if not filled(entry.get("where")) or not filled(entry.get("query")):
            problems.append(f"{label}: a search needs 'where' and 'query'")
        elif not day(entry.get("date")):
            problems.append(f"{label}: a search needs its 'date' (YYYY-MM-DD, not in the future)")
        else:
            queries.add((entry["where"].strip().lower(), entry["query"].strip().lower()))
    if len(queries) < MIN_SEARCHES:
        problems.append(f"{label}: {len(queries)} different search(es) logged, "
                        f"{MIN_SEARCHES} or more needed; with no web access fill 'unsearched'")
    return problems, []


def claim_state(claim: dict, label: str) -> tuple[list[str], int]:
    """The problems of one claim, and how many of its parts the game leaves out."""
    problems, out = [], 0
    parts = rows(claim, "elements", label)
    if not parts:
        return [f"{label}: split the claim into its parts in 'elements'"], 0
    for number, part in enumerate(parts, 1):
        if not filled(part.get("text")) or not isinstance(part.get("in_game"), bool):
            problems.append(f"{label}, part {number}: needs 'text' and 'in_game' true or false")
        elif not filled(part.get("how")):
            problems.append(f"{label}, part {number}: 'how' must say what the game does there")
        out += part.get("in_game") is False
    return problems, out


def patent_problems(patent: dict, label: str, decision: object,
                    release: bool) -> tuple[list[str], list[str]]:
    problems, warnings = [], []
    if not filled(patent.get("number")) or not str(patent.get("url", "")).startswith("https://"):
        problems.append(f"{label}: needs its 'number' and the https page where it was read")
    status, checked = patent.get("status"), day(patent.get("checked"))
    if status not in STATUSES:
        problems.append(f"{label}: 'status' must be one of {', '.join(STATUSES)}")
    if not checked:
        problems.append(f"{label}: 'checked' must be the day its status was read")
    elif release and (date.today() - checked).days > MAX_STATUS_DAYS:
        problems.append(f"{label}: status read on {checked}, more than {MAX_STATUS_DAYS} days ago; "
                        "look again before release")
    if status not in LIVE or decision == "dropped":
        return problems, warnings
    claims = rows(patent, "claims", label)
    if not claims:
        problems.append(f"{label}: read its independent claims, not its abstract, and compare them "
                        "in 'claims'")
    for claim in claims:
        name = f"{label}, claim {claim.get('claim')}"
        if not isinstance(claim.get("claim"), int) or claim["claim"] < 1:
            problems.append(f"{label}: each entry of 'claims' needs the number of its 'claim'")
        found, out = claim_state(claim, name)
        problems += found
        if found or decision in ("licensed", "ask-lawyer"):
            continue
        if out == 0:
            problems.append(f"{name}: the game does every part of it; find another way "
                            "(references/another-way.md) before building it")
        elif out == 1:
            warnings.append(f"{name}: only one part is different; make sure that it is not an "
                            "equivalent of what the claim asks")
    return problems, warnings


def feature_problems(feature: dict, label: str, release: bool) -> tuple[list[str], list[str]]:
    problems, warnings = search_problems(feature, label, release)
    if feature.get("kind") not in KINDS:
        problems.append(f"{label}: 'kind' must be one of {', '.join(KINDS)}")
    if not filled(feature.get("what")):
        problems.append(f"{label}: 'what' must describe the mechanism")
    decision = feature.get("decision")
    if decision not in DECISIONS:
        problems.append(f"{label}: 'decision' must be one of {', '.join(DECISIONS)}")
    if decision == "changed":
        other = feature.get("alternative")
        if not isinstance(other, dict) or not (filled(other.get("what"))
                                               and filled(other.get("keeps"))):
            problems.append(f"{label}: 'alternative' must say 'what' the game does now and what it "
                            "'keeps' for the player")
    if decision == "licensed" and not filled(feature.get("licence")):
        problems.append(f"{label}: 'licence' must point to the text that gives the right")
    if decision == "ask-lawyer":
        said = f"{label}: waits for a patent lawyer; build nothing on it"
        (problems if release else warnings).append(said)
    for patent in rows(feature, "found", label):
        name = f"{label}, {patent.get('number') or 'a patent without number'}"
        found, said = patent_problems(patent, name, decision, release)
        problems += found
        warnings += said
    return problems, warnings


def core_mechanics(path: str) -> list[str]:
    sheet = json.loads(Path(path).read_text(encoding="utf-8"))
    return [m["id"] for m in rows(sheet, "mechanics", path) if m.get("core") is True]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("patents", help="docs/patents.json")
    parser.add_argument("--mechanics", help="docs/mechanics.json: its core mechanics need a row")
    parser.add_argument("--release", action="store_true",
                        help="nothing unsearched or waiting, every status read again")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    record = json.loads(Path(args.patents).read_text(encoding="utf-8"))
    features = rows(record, "features", args.patents)
    problems, warnings, seen = [], [], set()
    if not features:
        problems.append("no 'features': list the core mechanics and techniques to check")
    for number, feature in enumerate(features, 1):
        name = feature.get("id")
        label = name if filled(name) else f"feature {number}"
        if not filled(name) or name in seen:
            problems.append(f"{label}: needs an 'id' of its own")
        seen.add(name)
        found, said = feature_problems(feature, label, args.release)
        problems += found
        warnings += said
    if args.mechanics:
        problems += [f"{name}: core mechanic of {args.mechanics} without a row"
                     for name in core_mechanics(args.mechanics) if name not in seen]
    report = {"ok": not problems, "features": len(features), "problems": problems,
              "warnings": warnings}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print("\n".join([*problems, *(f"warning: {w}" for w in warnings)]) or
              "The record is complete and no claim in it is met in full. Not legal advice.")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
