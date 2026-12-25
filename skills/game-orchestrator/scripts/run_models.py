"""Which model tier and effort each role runs on, and how closed its instructions are.

Imported by orchestrate.py; it has no command line. The tables live in references/roles.md
(Models). Nothing here names a vendor's model: a tier says how capable the model is, and a tier
nobody knows gives the standard guide. Python 3.10+, standard library only.
"""

from __future__ import annotations

from pathlib import Path

from plan_schedule import InputError

BUDGETS = ("max", "balanced", "min")  # the brief's token budget; balanced when absent
MAX_ATTEMPTS = 3  # review rounds before a task fails and the orchestrator replans it
# Worker and reviewer of a task's last round, by budget (tier, effort).
ESCALATION = {"max": ("strongest", "xhigh"), "balanced": ("strongest", "xhigh"),
              "min": ("strong", "high")}
ROLES_FILE = Path(__file__).resolve().parents[1] / "references" / "roles.md"
HOST_COLUMNS = {"claude-code": "claude code", "codex": "codex", "gemini-cli": "gemini cli"}
EFFORT_ORDER = ("low", "medium", "high", "xhigh", "max")
# A line nobody understands is written, and passed, by a weak model: what characters say never runs
# below this, whatever the budget gives the role (Models in roles.md).
TEXT_SKILLS = {"dialogue-writing", "cutscene-script"}
TEXT_FLOOR = "strong"
HOST_EFFORTS = {"claude-code": EFFORT_ORDER, "codex": EFFORT_ORDER[:4], "gemini-cli": ()}


def _table_rows(text: str, first: str) -> tuple[list[str], list[list[str]]]:
    """Header and rows of the first Markdown table whose header holds `first`."""
    lines = text.splitlines()
    for i, line in enumerate(lines):
        row = [c.strip().strip("`") for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and first in [c.lower() for c in row]:
            body = []
            for nxt in lines[i + 1:]:  # the table ends at its first line that is not a row
                if not nxt.strip().startswith("|"):
                    break
                cells = [c.strip().strip("`") for c in nxt.strip().strip("|").split("|")]
                if not set("".join(cells)) <= set("-: "):
                    body.append(cells)
            return [c.lower() for c in row], body
    raise InputError(f"{ROLES_FILE.name} has no table with a '{first}' column")


def role_models(plan: dict, host: str | None = None) -> dict:
    """Tier and effort of each role for the plan's budget, from the roles.md Models table."""
    budget = plan.get("budget") or "balanced"
    if budget not in BUDGETS:
        raise InputError(f"the plan's budget {budget!r} must be one of {', '.join(BUDGETS)}")
    if not ROLES_FILE.is_file():
        raise InputError(f"{ROLES_FILE} not found; the models need references/roles.md")
    text = ROLES_FILE.read_text(encoding="utf-8")
    header, rows = _table_rows(text, "balanced")
    names = {}
    if host:
        tier_head, tier_rows = _table_rows(text, "tier")
        column = tier_head.index(HOST_COLUMNS[host])
        names = {r[0]: r[column] for r in tier_rows}

    def entry(tier: str, effort: str) -> dict:
        if not host:
            return {"tier": tier, "effort": effort}
        allowed = HOST_EFFORTS[host]  # the levels the host's agents take, weakest first
        while allowed and effort not in allowed:
            effort = EFFORT_ORDER[EFFORT_ORDER.index(effort) - 1]
        return {"tier": tier, "effort": effort if allowed else "default", "model": names[tier]}

    roles = {row[0]: entry(*row[header.index(budget)].split()) for row in rows}
    last = entry(*ESCALATION[budget])
    return {"budget": budget, "max_attempts": plan.get("max_attempts", MAX_ATTEMPTS),
            "roles": roles, "last_round": last}


def writes_text(task: dict) -> bool:
    return bool(TEXT_SKILLS & set(task.get("skills", [])))


# ---------------------------------------------------------------- guide

GUIDES = ("open", "standard", "closed")  # freest first
TIER_GUIDE = {"strongest": "open", "strong": "open", "fast": "standard", "cheap": "closed"}


def guide_of(plan: dict, task: dict, host: str | None = None,
             tier: str | None = None) -> tuple[str, str]:
    """(guide, why) for the task's next worker. The brief's `guidance` wins; then the tier the
    worker runs on; an unknown tier gets the standard guide. A task a review sent back gets one
    level more closed, because that model missed something with the freedom it had."""
    fixed = plan.get("guidance") or "auto"
    if fixed != "auto":
        return fixed, "the brief's guidance"
    if tier is None and host:
        models = role_models(plan, host)
        last = task["attempts"] and task["attempts"] >= models["max_attempts"] - 1
        row = models["last_round"] if last else models["roles"].get(task["role"], {})
        tier = row.get("tier")
        if tier and writes_text(task):
            tier = min(tier, TEXT_FLOOR, key=list(TIER_GUIDE).index)
    if tier is None:
        return "standard", "the model's tier is not known"
    level = GUIDES.index(TIER_GUIDE[tier])
    if task["attempts"] and level < len(GUIDES) - 1:
        return GUIDES[level + 1], f"{tier} tier, one level more closed after a review's fix"
    return GUIDES[level], f"{tier} tier"
