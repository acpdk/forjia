"""`forjia flow hook --agent A --event E`: the agent hooks that hold any model to the flow.

The agent runs this command on its own lifecycle events and passes the event as JSON on stdin.
Five decisions, the same for every agent; only the JSON shape differs per agent:

- stop (Claude Code and Codex `Stop`, Gemini CLI `AfterAgent`, Cursor `stop`): in a one-shot
  or phased game, the turn may not end while a stage fails. The agent gets the current stage
  and what to do as its next prompt. Stopping is allowed when asking the person is the step
  (the kickoff with a question, a phased run's phase stop), in guided games, and after
  MAX_SAME_BLOCKS blocks on the same problems, so a model that truly cannot pass a stage reports
  it to the person instead of looping. In a program that sends requests one at a time
  (requests.py), a turn that is not the run is never held.
- tool (`PreToolUse`, `BeforeTool`, `preToolUse`, `beforeShellExecution`): guard.py's rules.
- prompt (`UserPromptSubmit`, `BeforeAgent`): the current stage is added to the context, with
  the reminder to record what the message decides; in a
  folder with no code yet, a request to make a game marks the folder (.forjia/flow.json) so
  the rules apply from the first file; in a folder that already has code it only adds a hint.
- judge (`SubagentStop`, Claude Code and Codex): the answer of a reviewer or a guardian is kept as
  the judge gave it (judges.py), so that a verdict nobody gave is never recorded.
- session (`SessionStart`): the current stage is added to the context, with the
  command that gives the decisions in force.

A folder that holds several games is marked once, for the game asked for there. In that folder,
stop, prompt and session apply only to the session that asked for the game or that has written in
one of the games; a session about anything else is left alone. The tool rules apply to every one.

Outside a ForjIA game folder every decision is "allow" and nothing is printed. Any internal error
also allows (a broken hook must never lock the person out of their agent) and is logged to
~/.forjia/flow-hook.log.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from datetime import UTC, datetime
from pathlib import Path

from forjia.flow import context, guard, judges, requests, stages
from forjia.flow.transcript import last_message
from forjia.locations import GAME_FILE, forjia_home

AGENTS = ("claude-code", "codex", "gemini-cli", "cursor")
EVENTS = {
    "claude-code": {"Stop": "stop", "PreToolUse": "tool", "UserPromptSubmit": "prompt",
                    "SessionStart": "session", "SubagentStop": "judge"},
    "codex": {"Stop": "stop", "PreToolUse": "tool", "UserPromptSubmit": "prompt",
              "SessionStart": "session", "SubagentStop": "judge"},
    "gemini-cli": {"AfterAgent": "stop", "BeforeTool": "tool", "BeforeAgent": "prompt",
                   "SessionStart": "session"},
    "cursor": {"stop": "stop", "preToolUse": "tool", "beforeShellExecution": "tool"},
}
STATE = ".forjia/flow-hook.json"
MAX_SAME_BLOCKS = 3  # blocks on unchanged problems before the turn may end (common practice)
MAX_SESSIONS = 20  # sessions remembered per game
LOG_NAME = "flow-hook.log"
HOME_FILES = ("access.json", f"{requests.STATE}/")  # the person's answers, kept outside the game
MAKE = (r"make|build|create|code|program|develop|write|design|generate|"
        r"haz|hazme|haga|hagas|hacer|hacerme|crea|cr[eé]ame|crear|construye|construir|programa|"
        r"programar|desarrolla|desarrollar|genera|g[eé]nerame|generar|dise[ñn]a|dise[ñn]ar|"
        r"fais|faire|cr[ée]e|cr[ée]er|mach|machen|erstelle|erstellen|baue|bauen|"
        r"fai|fare|realizza|fa[çc]a|faz|fazer|cria|criar|construa|сделай|создай")
WANT = (r"i want|i need|i'?d like|quiero|quisiera|necesito|me gustar[ií]a|je veux|j'aimerais|"
        r"ich will|ich m[öo]chte|voglio|vorrei|quero|gostaria de|хочу")
GAME = (r"(?:video ?)?games?|(?:video)?juegos?|(?:video)?jogos?|jeux?|(?:video)?spiele?|"
        r"(?:video)?gio(?:chi|co)|игр\w*")
GENRE = (r"platformers?|rpgs?|jrpgs?|shooters?|roguelikes?|roguelites?|metroidvanias?|"
         r"tower defen[sc]e|visual novels?|novela visual|(?:juego de )?plataformas")
A = r"an?|one|my|un|una|mi|une|mon|ein|eine|mein|uno|um|uma|meu"
# "make ... game", "I want a ... game" and "make me a platformer"; Chinese, Japanese and Korean
# have no spaces between words, and the last two put the verb at the end.
GAME_REQUEST = re.compile(
    rf"(?is)\b(?:{MAKE})\b.{{0,80}}?\b(?:{GAME})\b"
    rf"|\b(?:{WANT})\s+(?:(?:{A})\s+)(?:[\w-]+\s+){{0,5}}?(?:{GAME})\b"
    rf"|\b(?:{MAKE})\s+(?:me\s+)?(?:(?:{A})\s+)(?:[\w-]+\s+){{0,3}}?(?:{GENRE})\b"
    r"|(?:做|制作|製作|开发|開發|写|寫).{0,20}?(?:游戏|遊戲)"
    r"|ゲーム.{0,12}?(?:作|つく|制作|開発)|게임.{0,12}?(?:만들|제작|개발)")
KEEP = ("When this message decides, changes or rejects something of the game, add it to "
        ".forjia/decisions.json with \"said\": true before you build on it (decision-cards, "
        "What the person says in the chat).")
READ = ("What was decided and is still in force: `forjia project context`. Read it before you "
        "change the game.")
SCAN_LIMIT = 2000  # entries read when looking for code; a folder this big is not a new game
SKIP_DIRS = {"node_modules", "docs"}
QUESTION = re.compile(r"[?？¿]")


class Reply:
    """What the hook answers: a block, a denial, context, or nothing."""

    def __init__(self, kind: str = "allow", text: str = ""):
        self.kind, self.text = kind, text


# ------------------------------------------------------------------ entry point


def run(agent: str, event: str, raw: str) -> tuple[str, int]:
    """(stdout, exit code) for the agent. Never raises."""
    try:
        payload = json.loads(raw) if raw.strip() else {}
        payload = payload if isinstance(payload, dict) else {}
        kind = EVENTS.get(agent, {}).get(event)
        reply = decide(kind, payload, agent) if kind else Reply()
        return render(agent, event, reply), 0
    except Exception as exc:  # a hook must fail open
        _log(f"{agent} {event}: {type(exc).__name__}: {exc}")
        return render(agent, event, Reply()), 0


def decide(kind: str, payload: dict, agent: str = "") -> Reply:
    cwd = _cwd(payload)
    if kind == "judge":
        return on_judge(payload, cwd, agent, judges.said(payload))
    if kind == "tool":
        if payload.get("tool_name") == judges.HANDBACK:
            return on_judge(payload, cwd, agent, judges.handed_back(payload))
        reply = on_tool(payload, cwd)
        if reply.kind == "allow":
            _note_verdict(payload, cwd, agent)
        return reply
    if kind == "prompt":
        return on_prompt(payload, cwd)
    if kind == "session":
        return on_session(payload, cwd)
    return on_stop(payload, cwd)


def on_judge(payload: dict, cwd: Path, agent: str, text: str) -> Reply:
    root = tracked_root(cwd, _session(payload))
    if root is not None and context.load_context(root).tracked:
        judges.record(root, agent, payload, text, _now())
    return Reply()


def _note_verdict(payload: dict, cwd: Path, agent: str) -> None:
    """The agent is about to record a verdict: say that this program shows its judges."""
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    if not judges.records_verdict(command):
        return
    root = tracked_root(cwd)
    if root is not None and context.load_context(root).tracked and judges.seen(root, agent):
        judges.asked(root, agent, _now())


def _cwd(payload: dict) -> Path:
    raw = payload.get("cwd")
    if not raw and isinstance(payload.get("workspace_roots"), list) and payload["workspace_roots"]:
        raw = payload["workspace_roots"][0]
    return Path(raw) if isinstance(raw, str) and raw else Path.cwd()


def _session(payload: dict) -> str | None:
    """The agent's session id (Cursor calls it conversation_id), or None when it sends none."""
    ids = (payload.get("session_id"), payload.get("conversation_id"))
    return next((i for i in ids if isinstance(i, str) and i), None)


def tracked_root(start: Path, session: str | None = None) -> Path | None:
    """The game folder the flow applies to, preferring a game made inside a marked folder.

    With a session, a game inside a marked folder counts only when it is that session's game."""
    root = context.find_root(start)
    if root is None:
        return None
    if not (root / GAME_FILE).is_file():
        games = _child_games(root)
        if games:
            return games[0] if session is None else _own_game(root, games, session)
    return root


def _own_game(root: Path, games: list[Path], session: str) -> Path | None:
    """The newest game this session has written in, else the newest one if it asked for a game."""
    written = next((g for g in games if session in _sessions(read_state(g))), None)
    if written is None and context.read_marker(root).get("session") == session:
        return games[0]
    return written


def _sessions(state: dict) -> list:
    known = state.get("sessions")
    return known if isinstance(known, list) else []


def _claim(root: Path, session: str | None) -> None:
    """Record that this session writes in the game, so that a parent folder follows it there."""
    state = read_state(root)
    known = _sessions(state)
    if session and session not in known and (root / GAME_FILE).is_file():
        write_state(root, {**state, "sessions": [*known, session][-MAX_SESSIONS:]})


def _child_games(root: Path) -> list[Path]:
    """Folders one or two down whose game.yaml is newer than the marker, the newest first."""
    marker = root / context.MARKER
    since = marker.stat().st_mtime if marker.is_file() else 0.0
    found = []
    for pattern in (f"*/{GAME_FILE}", f"*/*/{GAME_FILE}"):
        for path in root.glob(pattern):
            if path.stat().st_mtime >= since and ".git" not in path.parts:
                found.append(path)
    return [p.parent for p in sorted(found, key=lambda p: p.stat().st_mtime, reverse=True)]


# ------------------------------------------------------------------ stop


def on_stop(payload: dict, cwd: Path) -> Reply:
    root = tracked_root(cwd, _session(payload))
    if root is None:
        return Reply()
    ctx = context.load_context(root)
    if not ctx.tracked or ctx.mode == "guided" or requests.is_request(_turn(payload, cwd)) \
            or stages.phase_stop(ctx):
        return Reply()
    result = stages.evaluate(ctx)
    state = read_state(root)
    current = result["current"]
    if current is None:
        write_state(root, {**state, "stop": {}})
        return Reply()
    said = last_message(payload)
    if current["person"] and (not said or QUESTION.search(said)):
        # The kickoff asks the person; their answer is the next step. An agent that does not
        # pass its last message (Cursor) gets the benefit of the doubt here.
        return Reply()
    key = hashlib.sha256(json.dumps([current["id"], current["problems"]],
                                    sort_keys=True).encode()).hexdigest()[:16]
    stop = state.get("stop") if isinstance(state.get("stop"), dict) else {}
    blocks = stop.get("blocks", 0) + 1 if stop.get("key") == key else 1
    if blocks > MAX_SAME_BLOCKS:
        write_state(root, {**state, "stop": {"key": key, "blocks": blocks},
                           "stalled": {"stage": current["id"], "at": _now(),
                                       "problems": current["problems"]}})
        return Reply()
    write_state(root, {**state, "stop": {"key": key, "blocks": blocks}})
    text = stages.brief_text(result, one_step=blocks > 1)
    if current["person"]:
        text += ("\nIf you need the person's answers, ask them now as questions; otherwise do "
                 "the step.")
    if blocks == MAX_SAME_BLOCKS:
        text += ("\nThis is the last hold on this stage: if you cannot pass it, tell the person "
                 "exactly which check fails and why, in their language.")
    else:
        text += "\nKeep working: the game is not finished until every stage passes."
    return Reply("block", text)


# ------------------------------------------------------------------ tools


def on_tool(payload: dict, cwd: Path) -> Reply:
    name = payload.get("tool_name") or ("Shell" if "command" in payload else "")
    tool_input = payload.get("tool_input")
    if tool_input is None and "command" in payload:
        tool_input = {"command": payload["command"]}
    call = guard.read_call(str(name), tool_input)
    if call.command is not None:
        return _shell(call.command, cwd)
    for path in call.paths:
        target = Path(path) if Path(path).is_absolute() else cwd / path
        kept = guard.relative(path, forjia_home(), cwd)
        if kept and kept.startswith(HOME_FILES):
            return Reply("deny", guard.evidence_reason(f".forjia/{kept}"))
        root = tracked_root(target.parent if target.suffix else target)
        if root is None or not context.load_context(root).tracked:
            continue
        rel = guard.relative(path, root, cwd)
        if rel is None:
            continue
        _claim(root, _session(payload))
        if guard.is_protected(rel) or guard.is_self_made(rel):
            return Reply("deny", guard.evidence_reason(rel))
        if guard.is_game_code(rel):
            reason = _code_locked(root, rel)
            if reason:
                return Reply("deny", reason)
    return Reply()


def _shell(command: str, cwd: Path) -> Reply:
    root = tracked_root(cwd)
    if root is None or not context.load_context(root).tracked:
        return Reply()
    reason = guard.shell_reason(command)
    if reason:
        return Reply("deny", reason)
    for target in guard.shell_code_targets(command):
        rel = guard.relative(target, root, cwd)
        if rel and guard.is_game_code(rel):
            reason = _code_locked(root, rel)
            if reason:
                return Reply("deny", reason)
    return Reply()


def _code_locked(root: Path, rel: str) -> str | None:
    ctx = context.load_context(root)
    if ctx.mode == "guided" and (root / GAME_FILE).is_file():
        return None
    unlocked, stage = design_state(ctx)
    return None if unlocked or context.setup_owns(root, rel) else guard.code_reason(rel, stage)


def design_state(ctx: context.Context) -> tuple[bool, dict | None]:
    """Whether game code is unlocked, cached on the design files' sizes and times and on whether
    the game is already being built, which decides how newer design rules count."""
    key = f"{_design_key(ctx.root)}-{'built' if context.past_design(ctx.root) else 'design'}"
    state = read_state(ctx.root)
    cached = state.get("design") if isinstance(state.get("design"), dict) else {}
    if cached.get("key") == key:
        return bool(cached.get("unlocked")), cached.get("stage")
    result = stages.evaluate(ctx)
    unlocked = result["code_unlocked"]
    stage = None if unlocked else result["current"]
    write_state(ctx.root, {**state, "design": {"key": key, "unlocked": unlocked,
                                               "stage": stage}})
    return unlocked, stage


def _design_key(root: Path) -> str:
    files = [root / GAME_FILE, root / context.BRIEF, root / context.PLAN, root / context.MARKER]
    docs = root / "docs"
    if docs.is_dir():
        files += sorted(p for p in docs.rglob("*") if p.is_file())
    stamp = []
    for path in files:
        try:
            info = path.stat()
            stamp.append([str(path.relative_to(root)), info.st_size, info.st_mtime_ns])
        except OSError:
            stamp.append([str(path), None, None])
    return hashlib.sha256(json.dumps(stamp).encode()).hexdigest()[:16]


# ------------------------------------------------------------------ prompts and sessions


def on_prompt(payload: dict, cwd: Path) -> Reply:
    root = tracked_root(cwd, _session(payload))
    if root is not None:
        ctx = context.load_context(root)
        return Reply("context", _prompt_text(ctx, payload, cwd) + "\n" + KEEP) \
            if ctx.tracked else Reply()
    prompt = payload.get("prompt")
    asks_game = isinstance(prompt, str) and GAME_REQUEST.search(prompt[:4000]) is not None
    if requests.one_by_one():
        requests.note(_turn(payload, cwd), prompt, asks_game)
    if not asks_game:
        return Reply()
    if has_code(cwd):
        # someone's project: the request may be about a game menu or a test, so nothing here is
        # locked until gamedev-start writes a game.yaml
        return Reply("context", (
            "ForjIA: if this asks for a new game, or to continue one with no game.yaml, load the "
            "skill gamedev-start first (gamedev-router for one change in an existing game). "
            "Otherwise ignore this note."))
    if not mark(cwd, "the person asked for a game", session=_session(payload)):
        return Reply()
    return Reply("context", (
        "ForjIA: this is a request to make a game, and ForjIA's steps are enforced in this "
        "folder. Load the skill gamedev-start before anything else and follow its workflow "
        "(kickoff questions, game.yaml, the brief), then `forjia flow next` after each step. "
        "Game code is refused until the kickoff and the design are done."))


def _turn(payload: dict, cwd: Path) -> str:
    return _session(payload) or str(cwd)


def _prompt_text(ctx: context.Context, payload: dict, cwd: Path) -> str:
    result = stages.evaluate(ctx)
    if requests.one_by_one() and ctx.mode != "guided":
        prompt = payload.get("prompt")
        if requests.note(_turn(payload, cwd), prompt, requests.asked_by_run(ctx, result)):
            return requests.brief_text(result)
        if isinstance(prompt, str) and requests.continues_run(prompt):
            write_state(ctx.root, {**read_state(ctx.root), "stop": {}})  # the holds start again
    return stages.brief_text(result, 3)


def has_code(folder: Path) -> bool:
    """Whether the folder already holds a project's code, so it is not a new game's folder."""
    seen = 0
    for _, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        if any(Path(name).suffix.lower() in guard.CODE_EXT for name in files):
            return True
        seen += len(dirs) + len(files)
        if seen > SCAN_LIMIT:
            return True
    return False


def on_session(payload: dict, cwd: Path) -> Reply:
    root = tracked_root(cwd, _session(payload))
    ctx = context.load_context(root) if root is not None else None
    if ctx is None or not ctx.tracked:
        return Reply()
    result = stages.evaluate(ctx)
    text = stages.brief_text(result)
    if requests.one_by_one() and ctx.mode != "guided":
        if payload.get("source") != "compact":
            text += "\n" + requests.SESSION_TEXT
        elif requests.is_request(_turn(payload, cwd)):  # its work goes on after the summary
            text = requests.brief_text(result)
    return Reply("context", text + "\n" + READ)


def mark(folder: Path, reason: str, dry_run: bool = False, session: str | None = None) -> bool:
    """Write .forjia/flow.json so the flow applies here; False for the home or a system folder."""
    folder = folder.resolve()
    if folder in (Path.home().resolve(), Path(folder.anchor)) or len(folder.parts) < 3:
        return False
    marker = folder / context.MARKER
    if marker.is_file():
        return True
    if not dry_run:
        try:
            marker.parent.mkdir(parents=True, exist_ok=True)
            data = {"enforce": True, "since": _now(), "reason": reason}
            if session:
                data["session"] = session
            marker.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        except OSError:
            return False
    return True


# ------------------------------------------------------------------ state and output


def read_state(root: Path) -> dict:
    try:
        data = json.loads((root / STATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def write_state(root: Path, state: dict) -> None:
    path = root / STATE
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        _log(f"cannot write {path}: {exc}")


def render(agent: str, event: str, reply: Reply) -> str:
    """The JSON each agent reads; "" when it needs nothing."""
    empty = "{}" if agent in ("gemini-cli", "cursor") else ""
    if reply.kind == "allow":
        return empty
    if agent == "cursor":
        if reply.kind == "block":
            return json.dumps({"followup_message": reply.text})
        if reply.kind == "deny":
            return json.dumps({"permission": "deny", "agent_message": reply.text,
                               "user_message": "ForjIA refused this step: " +
                               reply.text.split(". ")[0] + "."})
        return empty
    if agent == "gemini-cli":
        if reply.kind in ("block", "deny"):
            return json.dumps({"decision": "deny", "reason": reply.text})
        return json.dumps({"hookSpecificOutput": {"hookEventName": event,
                                                  "additionalContext": reply.text}})
    if reply.kind == "block":
        return json.dumps({"decision": "block", "reason": reply.text})
    if reply.kind == "deny":
        return json.dumps({"hookSpecificOutput": {"hookEventName": event,
                                                  "permissionDecision": "deny",
                                                  "permissionDecisionReason": reply.text}})
    return json.dumps({"hookSpecificOutput": {"hookEventName": event,
                                              "additionalContext": reply.text}})


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _log(line: str) -> None:
    try:
        path = forjia_home() / LOG_NAME
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {line}\n")
    except OSError:
        pass
