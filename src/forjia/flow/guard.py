"""What an agent may write in a ForjIA game, decided before each tool call.

Two rules, for every model and every agent whose hooks call `forjia flow hook`:

1. Evidence is written by tools, never by the model: the feature-qa coverage report, the bot
   runs, the flow's own files and self-made pass files (`.forjia/qa.json`) are refused to file
   tools, and to shell commands that write them without running the tool that makes them.
2. Design before code: while the kickoff, the plan (one shot and phased) or the design stage
   fails, game code files (scripts, scenes, web pages, shaders) are refused, except the owned
   paths of a setup task that is running (the project's own files). In a guided game the person
   decides the order, so only rule 1 applies.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

PROTECTED = ("docs/qa/coverage.md", ".forjia/bot-runs/", ".forjia/flow.json",
             ".forjia/flow-hook.json", ".forjia/judge-answers.jsonl", ".forjia/access.json",
             ".forjia/requests/")
SELF_MADE = (".forjia/qa.json", ".forjia/qa-result.json", "qa.json")
# Commands that write evidence the right way.
EVIDENCE_TOOLS = re.compile(r"qa_cases\.py|delivery_gate\.py|\bforjia(\.exe)?\s+play\b|"
                            r"\bforjia(\.exe)?\s+flow\s+(status|next|check)\b")
PERSON_ONLY = re.compile(r"\bforjia(\.exe)?['\"]?\s+(flow\s+off|flow\s+hook|access\s+allow)\b")
ACCESS = ".forjia/access.json"
# A shell command is judged one simple command at a time, because reading evidence is what the
# agent must do: `grep x .forjia/bot-runs/a.jsonl 2>&1 | tail > /tmp/x` is fine.
SEPARATORS = re.compile(r"&&|\|\||[;\n|]|(?<![>&])&(?![>&])")
# These write (or delete) a file they are given.
CHANGES_ITS_FILES = re.compile(r"\brm\b|\bsed\s+(?:-\w+\s+)*-i|\btruncate\b|\bmv\b|Set-Content|"
                               r"Out-File|Add-Content|Remove-Item|New-Item|Move-Item|\bdd\b.*\bof=",
                               re.IGNORECASE)
COPIES = re.compile(r"^\s*(?:sudo\s+)?(?:cp|copy|Copy-Item|install|rsync)\s+(.+)$", re.IGNORECASE)
CODE_WRITES = re.compile(r"\bwrite_(?:text|bytes)\b|\b(?:write|append)File|"
                         r"\bopen\([^)]*,\s*(?:mode\s*=\s*)?['\"][rbt]*[wax+]|"
                         r"\.open\(\s*(?:mode\s*=\s*)?['\"][rbt]*[wax+]")
ENTERS = re.compile(r"^\s*(?:cd|pushd|Set-Location)\b", re.IGNORECASE)
ASSIGNS = re.compile(r"(?:^|\s)\$?\w+\s*=")
CODE_EXT = {".gd", ".gdshader", ".tscn", ".scn", ".tres", ".cs", ".cpp", ".cc", ".c", ".h",
            ".hpp", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html", ".htm", ".css",
            ".lua", ".py", ".rs", ".go", ".java", ".kt", ".unity", ".prefab", ".glsl",
            ".wgsl", ".hlsl", ".shader", ".vue", ".svelte", ".zig", ".odin", ".hx"}
# Folders where code is not game code: design and state files, agent configs, the test harness
# and asset generators. The plan's setup and design tasks write these before the design passes.
NOT_GAME = ("docs/", "tests/", "tools/", "art-source/", ".forjia/", ".git/", ".github/",
            ".claude/", ".codex/", ".gemini/", ".cursor/", ".opencode/", ".agents/",
            "node_modules/")
SHELL_TOOLS = {"bash", "shell", "run_shell_command", "local_shell", "exec_command", "terminal",
               "run_terminal_cmd", "powershell"}
PATH_KEYS = ("file_path", "path", "filePath", "notebook_path", "target_file", "absolute_path",
             "filename")
WRITE_TOOL = re.compile(r"write|edit|replace|patch|create|notebook|str_replace|insert|multi",
                        re.IGNORECASE)
PATCH_FILE = re.compile(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$|^\*\*\* Move to: (.+)$",
                        re.MULTILINE)
# Not `=>` or `->`, which are code in an inline script.
REDIRECT_TARGET = re.compile(r"(?:(?<![=-])>>?|\btee\s+(?:-a\s+)?)\s*['\"]?([^\s'\";|&]+)")


@dataclass
class Call:
    """A tool call reduced to what the rules read."""
    paths: list[str]
    command: str | None


def read_call(tool_name: str, tool_input) -> Call:
    name = (tool_name or "").strip()
    data = tool_input if isinstance(tool_input, dict) else {}
    command = None
    if name.lower() in SHELL_TOOLS or ("command" in data and not WRITE_TOOL.search(name)):
        raw = data.get("command") or data.get("cmd")
        if isinstance(raw, list):
            raw = " ".join(str(part) for part in raw)
        command = raw if isinstance(raw, str) else None
    paths: list[str] = []
    if command is None:
        for key in PATH_KEYS:
            if isinstance(data.get(key), str) and (WRITE_TOOL.search(name) or not name):
                paths.append(data[key])
        for value in _strings(data):
            for match in PATCH_FILE.finditer(value):
                paths.append((match.group(1) or match.group(2)).strip())
    return Call(paths, command)


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for item in value.values():
            yield from _strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item)


def relative(path: str, root: Path, cwd: Path) -> str | None:
    """path as a POSIX path under root, or None when it lies outside."""
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = cwd / candidate
    try:
        return PurePosixPath(candidate.resolve().relative_to(root.resolve())).as_posix()
    except (ValueError, OSError):
        return None


def is_protected(rel: str) -> bool:
    return any(rel == p or (p.endswith("/") and rel.startswith(p)) for p in PROTECTED)


def is_self_made(rel: str) -> bool:
    return rel in SELF_MADE


def is_game_code(rel: str) -> bool:
    if any(rel.startswith(prefix) for prefix in NOT_GAME):
        return False
    return PurePosixPath(rel).suffix.lower() in CODE_EXT


def evidence_reason(rel: str) -> str:
    if rel == ACCESS:
        return "What ForjIA may do on this computer is the person's to say: `forjia access`."
    if is_self_made(rel):
        return (f"{rel} is a pass file written by hand. ForjIA never reads it as evidence: only "
                "feature-qa's test plan, the bot runs and the delivery gate count. Fix the "
                "game instead, then run the real checks.")
    return (f"{rel} is evidence that ForjIA's tools write (qa_cases.py --report, forjia play "
            "run, forjia flow and its hooks). Writing it by hand is refused. Run the tool that "
            "makes it, or start the judge whose answer it keeps.")


def shell_reason(command: str) -> str | None:
    """Why a shell command is refused under rule 1, or None."""
    person = PERSON_ONLY.search(command)
    if person and person.group(2).startswith("access"):
        return ("Only the person can allow again what they denied, in their own terminal. Ask "
                "them, or go on without it.")
    if person and "hook" in person.group(2):
        return "`forjia flow hook` is for the agent's program, never for the agent itself."
    if person:
        return ("Only the person can turn the ForjIA flow off, in their own terminal. Follow "
                "the current stage instead (`forjia flow next`).")
    parts = [p for p in SEPARATORS.split(command.replace("\\", "/"))
             if p.strip() and not EVIDENCE_TOOLS.search(p)]
    script = "\n".join(parts)
    hidden = None  # evidence reached through `cd` or a variable, so later targets do not name it
    for part in parts:
        named = _evidence_in(part)
        targets = shell_code_targets(part)
        copied = COPIES.search(part)
        if copied:
            targets.append(copied.group(1).split()[-1])
        for target in targets:
            found = _evidence_in(target)
            if not found and hidden and not target.startswith(("/dev/", "/tmp/")):
                by_variable, name = hidden
                found = name if not by_variable or "$" in target else None
            if found:
                return evidence_reason(found)
        if named and CHANGES_ITS_FILES.search(part):
            return evidence_reason(named)
        if named and (ENTERS.search(part) or ASSIGNS.search(part)):
            hidden = (not ENTERS.search(part), named)
    named = _evidence_in(script)
    return evidence_reason(named) if named and CODE_WRITES.search(script) else None


def _evidence_in(text: str) -> str | None:
    # A bare qa.json is too common a name to match.
    return next((n for n in (*PROTECTED, *SELF_MADE[:2]) if n.rstrip("/") in text), None)


def shell_code_targets(command: str) -> list[str]:
    """Files a shell command writes with a redirect or tee (heredocs included)."""
    return [m.group(1) for m in REDIRECT_TARGET.finditer(command)]


def code_reason(rel: str, stage: dict | None) -> str:
    where = f"stage {stage['id']} ({stage['title']})" if stage else "the kickoff"
    todo = stage["do"] if stage else "Load the skill gamedev-start and follow it."
    return (f"Game code ({rel}) is refused until the design is done. ForjIA is at {where}. "
            f"Do now: {todo} Run `forjia flow next` to see what is missing.")
