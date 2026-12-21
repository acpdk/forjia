"""Judge a finished end-to-end one-shot run of a game built from a brief (D13).

Usage: `uv run python scripts/check_e2e_run.py GAME --since YYYY-MM-DD`.

For the person's own computer, not CI: the run itself takes hours of model time. GAME is the
game folder an agent built from an `evals/one-shot/` brief (docs/REAL-ENGINE-TESTS.md). It
passes when:
- `.forjia/plan.json` is complete (`orchestrate.py status`);
- every decision after the kickoff is automatic (`check_decisions.py --oneshot-since`);
- the bot finished every level and the whole game (`forjia play check --full-game`) with no
  warning, using `docs/levels/progression.json` and the bot `result.json` files under
  `docs/playtests/` written on or after --since (both must exist);
- `docs/final-review.md` and `docs/one-shot-report.md` exist and are not empty;
- the delivery gate passes (`release-checklist/scripts/delivery_gate.py`): feature-qa coverage
  all green, music the bot heard, CREDITS.

Writes one JSON object. Exit codes: 0 pass, 1 a check failed, 2 bad input.
"""

from __future__ import annotations

import argparse
import datetime
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ORCHESTRATE = ROOT / "skills/game-orchestrator/scripts/orchestrate.py"
DECISIONS = ROOT / "skills/decision-cards/scripts/check_decisions.py"
REPORTS = ("docs/final-review.md", "docs/one-shot-report.md")
GATE = ROOT / "skills/release-checklist/scripts/delivery_gate.py"


def _run(command: list[str], cwd: Path) -> tuple[bool, str]:
    """ok when the command exits 0 and its envelope has no warning."""
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace")
    try:
        envelope = json.loads(done.stdout)
    except json.JSONDecodeError:
        return False, (done.stdout or done.stderr).strip()[-300:]
    warnings = envelope.get("warnings") or []
    summary = " ".join([envelope.get("summary", ""), *(f"Warning: {w}" for w in warnings)])
    return done.returncode == 0 and not warnings, summary


def checks(game: Path, since: str, phased: bool) -> list[dict]:
    py = sys.executable
    found = []
    plan = game / ".forjia/plan.json"
    if plan.is_file():
        done = subprocess.run([py, str(ORCHESTRATE), "status", str(plan), "--json"],
                              capture_output=True, text=True, encoding="utf-8")
        data = json.loads(done.stdout or "{}").get("data", {})
        found.append({"check": "plan complete", "ok": bool(data.get("complete")),
                      "summary": f"{data.get('finished')} of {data.get('total')} tasks finished"})
    else:
        found.append({"check": "plan complete", "ok": False, "summary": "no .forjia/plan.json"})
    log = game / ".forjia/decisions.json"
    extra = ["--phased"] if phased else []
    ok, summary = _run([py, str(DECISIONS), str(log), "--json", "--oneshot-since", since, *extra],
                       game) if log.is_file() else (False, "no .forjia/decisions.json")
    found.append({"check": "no questions after the kickoff", "ok": ok, "summary": summary})
    levels = game / "docs/levels/progression.json"
    start = datetime.datetime.fromisoformat(since).timestamp()
    results = sorted(p for p in (game / "docs/playtests").rglob("result.json")
                     if p.stat().st_mtime >= start)
    if levels.is_file() and results:
        ok, summary = _run([py, "-m", "forjia", "play", "check", *map(str, results), "--levels",
                            str(levels), "--full-game"], game)
    else:
        ok, summary = False, "no docs/levels/progression.json or bot result.json files"
    found.append({"check": "bot finishes every level and the game", "ok": ok,
                  "summary": summary})
    for name in REPORTS:
        path = game / name
        present = path.is_file() and path.stat().st_size > 0
        found.append({"check": name, "ok": present,
                      "summary": "present" if present else "missing or empty"})
    ok, summary = _run([py, str(GATE), "--root", str(game), "--json"], game)
    found.append({"check": "delivery gate", "ok": ok, "summary": summary})
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("game", help="the game folder the run built")
    parser.add_argument("--since", required=True, help="kickoff date, YYYY-MM-DD")
    parser.add_argument("--phased", action="store_true", help="a phased run (phase stops)")
    args = parser.parse_args(argv)
    game = Path(args.game).resolve()
    try:
        datetime.date.fromisoformat(args.since)
    except ValueError:
        print(json.dumps({"ok": False, "summary": "--since must be YYYY-MM-DD", "data": {}}))
        return 2
    if not (game / "game.yaml").is_file():
        print(json.dumps({"ok": False, "summary": f"{game} has no game.yaml", "data": {}}))
        return 2
    found = checks(game, args.since, args.phased)
    failed = [c["check"] for c in found if not c["ok"]]
    summary = ("End-to-end run passes." if not failed
               else f"{len(failed)} check(s) failed: {', '.join(failed)}.")
    print(json.dumps({"ok": not failed, "summary": summary, "data": {"checks": found},
                      "warnings": [], "next": None}, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
