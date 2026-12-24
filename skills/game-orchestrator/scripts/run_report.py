"""The parts of the progress file and the final report that need nothing but their own data.

Imported by orchestrate.py; it has no command line. Python 3.10+, standard library only.
"""

from __future__ import annotations


def progress_markdown(plan: dict, data: dict, updated: str) -> str:
    lines = [f"# Progress: {plan.get('game')}", "",
             f"- Updated: {updated}",
             f"- Phase: {data['current_phase'] or 'finished'}",
             f"- Tasks finished: {data['finished']} of {data['total']}",
             f"- Milestone reached: {data['milestone_reached'] or 'none yet'}",
             f"- Running: {', '.join(data['running']) or 'none'}",
             f"- Ready next: {', '.join(data['ready'][:8]) or 'none'}",
             f"- Critical path ({len(data['critical_path'])} tasks): "
             f"{' -> '.join(data['critical_path'][:12]) or 'none'}",
             f"- Failed, to replan: {', '.join(data['failed']) or 'none'}", "",
             "## Resume", "",
             "Run `orchestrate.py status .forjia/plan.json`, set every `doing` task back to "
             "`todo` (its worker stopped with the session), send every `review` task to a fresh "
             "reviewer again (never set it to `todo`, which would count a review round), then "
             "continue the loop in game-orchestrator. Never ask the person anything to resume"
             + (" except the cards of a phase stop that is not done yet." if
                plan.get("mode") == "phased" else "."),
             "",
             "## Last events", ""]
    for event in plan.get("log", [])[-10:]:
        lines.append(f"- {event['at']} {event['task']}: {event['from']} -> {event['to']}"
                     + (f" ({event['note']})" if event.get("note") else ""))
    return "\n".join(lines) + "\n"


def token_lines(tokens: list) -> list[str]:
    """The Tokens section: weighted spend per phase from .forjia/tokens.jsonl (forjia tokens)."""
    if not tokens:
        return []
    by_phase: dict[str, float] = {}
    for row in tokens:
        cost = (row.get("input", 0) + row.get("output", 0) + row.get("cache_write", 0)
                + 0.1 * row.get("cache_read", 0))
        by_phase[row.get("phase") or "unknown"] = by_phase.get(row.get("phase") or "unknown",
                                                               0) + cost
    estimated = sum(1 for r in tokens if r.get("estimated"))
    lines = ["", "## Tokens", "",
             f"About {sum(by_phase.values()):,.0f} weighted tokens (cache reads count a tenth). "
             "`forjia tokens report` compares each phase with the budget's allowance."
             + (f" {estimated} entries were estimated from text size." if estimated else ""), ""]
    lines += [f"- {phase}: {cost:,.0f}" for phase, cost in by_phase.items()]
    return lines


def gate_markdown(verdict: dict) -> str:
    if verdict["ok"]:
        lines = ["", "## Delivery gate", "",
                 ("Passed: every feature-qa case this delivery asks for is proven by a bot run "
                  "(docs/qa/coverage.md), "
                  + ("" if verdict["checks"].get("music", {}).get("left_out") else
                     "the bot heard the music play, ")
                  + "it played from the title to the ending, and "
                  "CREDITS lists every author.") if "feature_qa" in verdict["checks"] else
                 ("Passed: everything it promised to show worked in a bot run, and CREDITS "
                  "lists every author.")]
    else:
        lines = ["", "## Delivery gate: blocked", "",
                 "The game is not finished and must not be shipped until these are fixed:", ""]
        lines += [f"- {p}" for p in verdict["problems"]]
    lines += [f"- Warning: {w}" for w in verdict.get("warnings", [])]
    later = verdict["checks"].get("feature_qa", {}).get("later", [])
    if later:
        lines += ["", "## Left for a polish round", "",
                  "The game is complete and playable. These finer cases (mechanics at their "
                  "limits, combinations, rapid input) are not proven yet. Say \"polish it\" and a "
                  "short round of improvements covers them:", ""]
        lines += [f"- {case}" for case in later]
    return "\n" + "\n".join(lines) + "\n"
