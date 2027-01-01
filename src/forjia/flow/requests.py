"""One request at a time: a program such as ForjIA Editor, where each message of the person is a
request of its own and not an order to go on with the whole run.

The program says so with FORJIA_ONE_REQUEST=1 in the environment of the agent. Then a turn of a
one-shot or phased game is held until every stage passes only when the message that began it
continues the run, or answers what the run asked (the kickoff, a phase stop). The person's
message decides it, never the agent, which cannot write this state (guard.py) nor the environment
of its own hooks.
"""

from __future__ import annotations

import json
import os
import re
import unicodedata

from forjia.flow.context import PLAN, Context, past_design, read_json
from forjia.flow.stages import BEFORE_TASKS, phase_stop
from forjia.locations import forjia_home

VARIABLE = "FORJIA_ONE_REQUEST"
# By session, not by game: in a folder that holds several, the agent's own writes change which
# game its session is held to.
STATE = "requests.json"
MAX_SESSIONS = 200
# A program's own button sends this; `forjia supervise` starts its prompt with it too.
CONTINUE = re.compile(r"(?i)\s*continue the forjia run(?:\s+in this folder\b.*|\s*[.:;!].*|\s*)",
                      re.DOTALL)
# The whole message has to be this: "continue the wall to the door" is a request. "Resume" is not
# a Spanish word here: "resume el juego" asks for a summary.
GO_ON = re.compile(
    r"(?i)[\s¡]*(?:(?:yes|ok|okay|please|s[ií]|vale|por favor)[\s,.!¡]+){0,2}(?:"
    r"(?:continue|resume|keep going|go on|carry on)"
    r"(?:\s+(?:with\s+)?(?:the\s+)?(?:run|game|plan)|\s+building(?:\s+the\s+game)?)?"
    r"|(?:contin[uú]a|sigue|seguir|continuar)"
    r"(?:\s+adelante|\s+(?:con\s+)?(?:el\s+(?:juego|plan)|la\s+partida))?|adelante"
    r")(?:,?\s+(?:please|por favor))?[\s.!…]*")
# What an agent's program sends by itself: the hold of Gemini CLI comes back as a prompt, and
# Claude Code tells that a subagent ended. They belong to the request that was going on.
NOT_THE_PERSON = ("ForjIA flow, stage ", "<task-notification")


def one_by_one() -> bool:
    return os.environ.get(VARIABLE) == "1"


def continues_run(prompt: str) -> bool:
    text = unicodedata.normalize("NFC", prompt)
    return bool(CONTINUE.fullmatch(text) or GO_ON.fullmatch(text))


def asked_by_run(ctx: Context, result: dict) -> bool:
    """The run waits for the person's words, so this message answers it: the kickoff of a new
    game, or the cards of a phased run's stop."""
    current = result["current"]
    if current is not None and current["id"] in BEFORE_TASKS:
        return not past_design(ctx.root)
    plan = read_json(ctx.root / PLAN) if ctx.mode == "phased" else None
    tasks = plan.get("tasks") if isinstance(plan, dict) else None
    shown = any(isinstance(t, dict) and t.get("role") == "orchestrator"
                and t.get("status") == "doing" for t in tasks or [])
    return shown or phase_stop(ctx)


def note(key: str, prompt: object, answers: bool) -> bool:
    """Keep what this message of the session is; whether it is a request of its own."""
    if not isinstance(prompt, str) or prompt.lstrip().startswith(NOT_THE_PERSON):
        return is_request(key)
    alone = not answers and not continues_run(prompt)
    known = [k for k in _sessions() if k != key] + ([key] if alone else [])
    path = forjia_home() / STATE
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f"{STATE}.{os.getpid()}.tmp")
    temporary.write_text(json.dumps(known[-MAX_SESSIONS:]) + "\n", encoding="utf-8")
    temporary.replace(path)
    return alone


def is_request(key: str) -> bool:
    return one_by_one() and key in _sessions()


def _sessions() -> list:
    known = read_json(forjia_home() / STATE)
    return known if isinstance(known, list) else []


def brief_text(result: dict) -> str:
    """What the agent reads with a request, in place of the order to go on with the stage."""
    current = result["current"]
    if current is None:
        where = "every stage of this game passed."
    else:
        where = f"this game is at stage {current['id']} ({current['title']}), and its run goes " \
                "on only when the person says so."
    lines = [f"ForjIA flow: {where}",
             "The person's message is one request. Do what it asks and nothing else of the plan, "
             "check that it works, say the result and stop (game-orchestrator, run rules, One "
             "request)."]
    if not result["code_unlocked"]:
        lines.append("Game code is refused until the design passes: when the request needs code, "
                     "say so, and that the run goes on when they write \"continue\" "
                     "(\"continúa\" in Spanish).")
    return "\n".join(lines)


SESSION_TEXT = ("In this program each message of the person is one request: wait for it. The stage "
                "is yours to finish only when they say to continue the run.")
NEXT_TEXT = ("In this program each message of the person is one request. When the last one asked "
             "for something else than to start, continue or answer the run, finish only that and "
             "stop, unless the flow holds you.")
