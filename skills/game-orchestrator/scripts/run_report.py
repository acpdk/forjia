"""The parts of the progress file and the final report that need nothing but their own data.

Imported by orchestrate.py; it has no command line. Python 3.10+, standard library only.
"""

from __future__ import annotations

import re

import decision_log


def tally(data: dict) -> str:
    """How much is done, with the skipped tasks apart: nobody made those."""
    cut = len(data["skipped"])
    return (f"{data['finished'] - cut} of {data['total']} tasks finished"
            + (f", {cut} skipped" if cut else ""))


def progress_markdown(plan: dict, data: dict, updated: str) -> str:
    lines = [f"# Progress: {plan.get('game')}", "",
             f"- Updated: {updated}",
             f"- Phase: {data['current_phase'] or 'finished'}",
             f"- Tasks: {tally(data)}",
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
    tokens = [row for row in tokens if not row.get("covered")]  # counted from a transcript too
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


def settled_lines(brief: dict, content_keys: tuple[str, ...]) -> list[str]:
    """What the game includes and the person's words behind each choice."""
    settled = brief.get("settled") if isinstance(brief.get("settled"), dict) else {}
    content = brief.get("content") if isinstance(brief.get("content"), dict) else {}
    why = {"said": "you said", "implied": "from your words", "asked": "you answered",
           "delegated": "you left it to me"}
    lines = []
    for key in content_keys:
        entry = settled.get(key)
        if isinstance(entry, dict) and key in content:
            value = content[key]
            shown = {True: "yes", False: "no"}[value] if isinstance(value, bool) else \
                ", ".join(map(str, value)) if isinstance(value, list) else str(value)
            lines.append(f"- {key}: {shown} ({why.get(entry.get('from'), 'unknown')}: "
                         f"\"{entry.get('words')}\")")
    return ["", "## What the game includes", "", *lines] if lines else []


def viability_lines(brief: dict) -> list[str]:
    """The limits told at the kickoff, what the person decided and what turned out to be true."""
    rows = brief.get("viability") if isinstance(brief.get("viability"), list) else []
    decided = {"kept": "You kept it", "changed": "Changed to", "dropped": "Left out"}
    lines = []
    for row in rows:
        if not isinstance(row, dict) or row.get("decided") not in decided:
            continue
        choice = decided[row["decided"]]
        if row["decided"] == "changed":
            choice += f": {row.get('instead') or row.get('needs') or row.get('test')}"
        lines.append(f"- {row.get('ask')}: {row.get('verdict')}, because {row.get('why')} "
                     f"{choice}. Result: {row.get('result', 'see docs/final-review.md')}")
    return ["", "## What I told you before starting", "", *lines] if lines else []


def report_markdown(plan: dict, brief: dict, decisions: list, data: dict, kind: str,
                    content_keys: tuple[str, ...], tokens: list | None = None) -> str:
    """The final report for the person. `data` is the plan's summary, `kind` the deliverable."""
    small = kind in ("tech-demo", "prototype")
    tasks = plan["tasks"]
    style = "phased" if plan.get("mode") == "phased" else "one-shot"
    lines = [f"# {brief.get('game')}: {style} report", "", brief.get("pitch", ""), "",
             f"Scope {brief.get('scope')}, effort {plan.get('effort')}, token budget "
             f"{plan.get('budget', 'balanced')}, engine "
             f"{brief.get('engine')}. {tally(data)}.", ""]
    if kind != "full-game":
        lines += [f"This is a {kind}, as you asked: \"{brief.get('deliverable_asked')}\". "
                  "Say \"make it the full game\" to go further.", ""]
    if plan.get("reach", "full") != "full":
        built = sum(1 for t in tasks if t["phase"] == "production"
                    and re.match(r"^level-\d+$", t["id"]))
        lines += [f"This is a trial: {built} of {plan.get('levels_total')} levels, finished "
                  "with art, music and polish. The whole game is already designed. Say "
                  "\"extend to the full game\" and the run adds the other levels from that "
                  "design without redoing anything.", ""]
    soul = brief.get("soul") if isinstance(brief.get("soul"), dict) else {}
    if soul or not small:
        lines += ["## The soul of the game", "",
                  f"- Seed: {soul.get('seed', '')}",
                  f"- Core emotion: {soul.get('core_emotion', '')}",
                  f"- Odd rule: {soul.get('odd_rule', '')}"]
    if soul.get("seed_source") == "agent":
        lines.append("- You did not give a seed, so I wrote one from your pitch. Tell me one "
                     "true thing of yours and the game can be rebuilt around it.")
    if not small:
        lines += ["- Clichés kept on purpose: see the Allowed on purpose section of "
                  "docs/style-bible.md."]
    if small:
        pass  # its art was never scored against a style target
    elif brief.get("visual_target") == "aaa":
        lines += ["", "## The AAA look", "",
                  "You asked for a AAA look. Every art, lighting and post task aimed at it, and "
                  "each level was scored against it: the percent reached, the three widest gaps "
                  "and what would close each are in the AAA target section of "
                  "docs/final-review.md. The target is the goal, not a promise; the gap is "
                  "reported as measured."]
    elif brief.get("style_family"):
        lines += ["", "## The style target", "",
                  f"Every art task aimed at the best of the {brief['style_family']} style, and "
                  "each level was scored against its target: the percent reached, the three "
                  "widest gaps and what would close each are in the style target section of "
                  "docs/final-review.md. Put screenshots of the look you want in "
                  "docs/style-references/ and the next round scores against them."]
    lines += settled_lines(brief, content_keys) + viability_lines(brief)
    lines += ["", "## Acceptance criteria", ""]
    for item in brief.get("acceptance", []):
        lines.append(f"- **{item.get('id')}** {item.get('criterion')} Evidence: "
                     f"{item.get('evidence', 'see docs/final-review.md')}")
    auto = [d for d in decision_log.current(decisions) if d.get("auto") is True]
    lines += ["", "## Decisions taken without asking", "",
              f"{len(auto)} decision(s) were taken during the run. Say any of "
              "them in your own words to change it.", ""]
    for entry in auto:
        lines.append(f"- {entry.get('question')} **{entry.get('choice')}** "
                     f"({entry.get('skill')})"
                     + (f". Why: {entry['reason']}" if entry.get("reason") else ""))
    handoffs = [t for t in tasks if t["status"] == "handoff"]
    stops = [t for t in tasks if t.get("role") == "orchestrator"]
    if stops:
        lines += ["", "## Your answers at each phase", ""]
        for stop in stops:
            answers = [n for n in stop["notes"] if not n.startswith("reopened:")]
            lines.append(f"- {stop['title']}: "
                         + (answers[-1] if answers and stop["status"] == "done"
                            else "not asked yet"))
    lines += ["", "## Steps that are yours", ""]
    lines += [f"- {t['title']}: {t['notes'][-1] if t['notes'] else ''}" for t in handoffs] \
        or ["- None."]
    skipped = [t for t in tasks if t["status"] == "skipped"]
    lines += ["", "## Skipped or cut", ""]
    replaced = {t["replaces"]: t["id"] for t in tasks if t.get("replaces")}
    lines += [f"- {t['id']}: {t['notes'][-1] if t['notes'] else ''}"
              + (f" (replaced by {replaced[t['id']]})" if t["id"] in replaced else "")
              for t in skipped] or ["- Nothing."]
    flaws = plan.get("polish_list", [])
    if flaws:
        lines += ["", "## Small flaws kept for a polish round", "",
                  "None of them stops play. Say \"polish it\" and the round starts with them.", ""]
        lines += [f"- {row['task']}: {row['note']}" for row in flaws]
    lines += token_lines(tokens or [])
    lines += ["", "## Limits to know", "",
              ("- It was tried by bot playthroughs, not by people." if kind == "tech-demo" else
               "- The fun gate was passed by bot playthroughs and a reviewer agent, not by "
               "people. Watch two or three people play before spending money on the game "
               "(find-the-fun, people mode)."),
              ""]
    return "\n".join(lines)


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
