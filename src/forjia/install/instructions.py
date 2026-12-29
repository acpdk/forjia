"""The ForjIA block in an agent's always-loaded instructions file (CLAUDE.md, AGENTS.md).

Why: some agents do not show every skill description to the model. Claude Code fits the skill
listing into 1% of the context window and drops the descriptions of the least-used skills first
(https://code.claude.com/docs/en/skills#skill-descriptions-are-cut-short). Codex CLI 0.176.0
and later list only skill names and locations by default
(https://learn.chatgpt.com/docs/build-skills). With about 200 ForjIA skills, the model then
cannot match "make me a game" to `gamedev-start`. The instructions file is read on every
session, so the block names the entry skills and how to load any skill by path. OpenCode shows
every description, but it has no flow hooks: the block is the only text that still tells the
model, late in a long run, to give the plan's tasks to subagents.

The block sits between START and END. Install writes or refreshes only that block; uninstall
removes only that block, and the file too when forjia created it and nothing else is left.
"""

from __future__ import annotations

from pathlib import Path

from forjia.install.registry import Agent, expand

START = "<!-- forjia:start (written by `forjia install`; `forjia uninstall` removes it) -->"
END = "<!-- forjia:end -->"
KIND = "instructions"


def block(skills_dir: Path, source: Path) -> str:
    """The text between the markers, markers included."""
    root = skills_dir.as_posix()
    return "\n".join([
        START,
        "## ForjIA: game development skills",
        "",
        f"ForjIA skills are installed in `{root}`. Your skill list may show them without",
        "descriptions, so do not wait for a description to match. Load the entry skill first:",
        "",
        "- The person wants to make a new game (\"make me a game\", \"I want to make a game",
        "  about ...\", \"which engine\") and the folder has no `game.yaml`: load `gamedev-start`",
        "  before anything else.",
        "- The folder has `game.yaml` or `.forjia/`, or the request is about a game's design,",
        "  story, art, audio, engine work, tests or release: load `gamedev-router`; it names the",
        "  skills to load next.",
        "- `game.yaml` has `collaboration.mode: oneshot` or `phased`: load `game-orchestrator`.",
        "  You then run the plan and do not build: start one subagent `game-<role>` for each task",
        "  that `orchestrate.py next` returns, all of them in one message, and fresh",
        "  `game-reviewer`, `game-guardian` and (for dialogue) `game-reader` subagents to judge.",
        "  The person already asked for these subagents by choosing this mode. A subagent with a",
        "  work order does that order.",
        "",
        "Judge what the person asks before you build it, and say what you see: neither agree with",
        "everything nor object to everything. An ask that cannot be built, finished or kept",
        "alive, or that breaks the game, gets its reason and the version that keeps their goal",
        "(`viability-check`); then the person decides.",
        "",
        "Answer the person briefly and precisely: the result or the answer first, one to three",
        "sentences, exact names and numbers, no account of your steps and no closing summary.",
        "Give more only when they ask. Never leave out a failure, a check not run, a limit, a",
        "cost, a risk, a permission, a decision or a step that is theirs. This is about the chat",
        "only: checks, files and decision cards stay complete.",
        "",
        "Load a skill with your skill tool. If the skill is not listed there, read",
        f"`{root}/<name>/SKILL.md`, or call `skill_read` on the `forjia` MCP server. Follow the",
        "loaded skill's workflow step by step, with its decision points and checks, instead of",
        "a plan of your own. Load every skill another skill or a task names the same way.",
        "",
        "In a game folder, read `forjia project context` before you change the game: it gives the",
        "decisions in force. What the person decides, changes or rejects in the chat goes to",
        "`.forjia/decisions.json` with `\"said\": true` before you build on it (`decision-cards`).",
        "",
        "ForjIA Engine is the engine of every new game, prototypes included, unless the person",
        "asks for another. The skills of three.js, Godot, Unity, Unreal, O3DE and CRYENGINE",
        "(`engine-godot`, `godot-*`, `unity-*`...) are not in your list on purpose: load one only",
        "when `game.yaml` names that engine, the project uses it or the person asks for it, with",
        f"`skill_read` or from `{source.as_posix()}/<name>/SKILL.md`.",
        "",
        "In a game folder, run `forjia flow next` (or the `flow_next` tool of the `forjia` MCP",
        "server) before you start and after every step: it checks the game's files and names",
        "the one step to do now. The steps are enforced: game code waits for the design, the",
        "run does not end while a step fails, and evidence (QA coverage, bot runs) comes only",
        "from ForjIA's tools.",
        END,
    ])


def install(agent: Agent, scope: str, project: Path, skills_dir: Path | None,
            source: Path, dry_run: bool) -> tuple[dict | None, list[str]]:
    """Write or refresh the block; return (manifest entry or None, warnings)."""
    spec = agent.instructions
    raw = spec.get(scope)
    if not raw or skills_dir is None:
        return None, []
    path = expand(raw, project)
    warnings = [f"{agent.id}: {override} exists and is read instead of {path.name}; copy the "
                f"ForjIA block from {path} into it."
                for override in _overrides(spec, path) if override.is_file()]
    fallback = _fallback(spec, scope, project)
    if fallback and not path.exists() and fallback.is_file():
        if _has_block(fallback):
            return None, warnings  # the agent already reads the block there
        return None, [*warnings, f"{agent.id}: it reads {fallback} because {path} does not exist, "
                      "and creating that file would hide your rules. No ForjIA block was added: "
                      f"install for claude-code too, or create {path} with your rules and "
                      "install again."]
    entry = {"kind": KIND, "agent": agent.id, "scope": scope, "file": str(path),
             "created_file": not path.exists()}
    try:
        old = path.read_text(encoding="utf-8") if path.exists() else ""
    except (OSError, UnicodeDecodeError) as exc:
        return None, [*warnings, f"{agent.id}: cannot read {path} ({exc}); add the ForjIA "
                                 "block by hand (see docs/INSTALL.md)."]
    new = with_block(old, block(skills_dir, source))
    if new != old and not dry_run:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(new, encoding="utf-8")
    return entry, warnings


def uninstall(entry: dict, dry_run: bool) -> list[str]:
    path = Path(entry["file"])
    if not path.is_file():
        return []
    try:
        old = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"cannot read {path} ({exc}); remove the ForjIA block by hand."]
    new = without_block(old)
    if new == old or dry_run:
        return []
    if entry.get("created_file") and not new.strip():
        path.unlink()
    else:
        path.write_text(new, encoding="utf-8")
    return []


def with_block(text: str, new_block: str) -> str:
    """text with the block replaced in place, or appended after a blank line."""
    span = _span(text)
    if span:
        return text[:span[0]] + new_block + text[span[1]:]
    if not text.strip():
        return new_block + "\n"
    return text.rstrip("\n") + "\n\n" + new_block + "\n"


def without_block(text: str) -> str:
    """text with the block and the blank line forjia put before it removed."""
    span = _span(text)
    if not span:
        return text
    head, tail = text[:span[0]], text[span[1]:]
    if tail.startswith("\n"):
        tail = tail[1:]
    if head.endswith("\n\n") and not tail:
        head = head[:-1]
    return head + tail


def _span(text: str) -> tuple[int, int] | None:
    start = text.find(START)
    if start < 0:
        return None
    end = text.find(END, start)
    return (start, end + len(END)) if end >= 0 else None


def _overrides(spec: dict, path: Path) -> list[Path]:
    return [path.with_name(name) for name in spec.get("overrides", [])]


def _fallback(spec: dict, scope: str, project: Path) -> Path | None:
    raw = spec.get("fallback", {}).get(scope)
    return expand(raw, project) if raw else None


def _has_block(path: Path) -> bool:
    try:
        return _span(path.read_text(encoding="utf-8")) is not None
    except (OSError, UnicodeDecodeError):
        return False
