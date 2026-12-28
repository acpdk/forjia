"""The accept lines of a task: which are commands, which a judge answers, and running them."""

from __future__ import annotations

import re
import shutil
import subprocess
import sys
from pathlib import Path

SKILLS = Path(__file__).resolve().parents[2]
TIMEOUT_S = 300  # a check reads files; one that takes longer is stuck (common practice)
MAX_LINES = 8  # lines of a failed check shown to the worker

# A plan written by an older ForjIA names the script by its path.
COMMAND = re.compile(r"(?:forjia run (?P<named>[\w-]+/\w+\.py)|"
                     r"python <skills>/(?P<skill>[\w-]+)/scripts/(?P<script>\w+\.py)|"
                     r"(?P<forjia>forjia (?:project validate|play check|review visual-verdict)))"
                     r"(?P<args>(?: [^\s:;]+)*?) exits 0(?P<after>.*)", re.DOTALL)

# The words after "exits 0" that leave the command complete. "exits 0 on each file" does not.
COMPLETE = re.compile(r"$|[:;.]|,? and\b| with (?!--)")
PROSE = re.compile(r"[<>*`'\"]|^(?:on|the|each|every|a)$")

# Checks over what the reviewer or the guardian writes: they can pass only after the review.
JUDGED = ("verdict", "visual-verdict", "screenshots", "cohesion", "check_fun_gate.py", "--judged")


def commands(line: str) -> list[list[str]]:
    """The commands of an `accept` line that can run exactly as written."""
    found, rest = [], line
    while match := COMMAND.search(rest):
        rest = match["after"]
        script = match["named"] or (match["script"] and f"{match['skill']}/{match['script']}")
        words = [*([script] if script else match["forjia"].split()), *match["args"].split()]
        if words[-1] == "visual-verdict":  # named without its review file
            continue
        if COMPLETE.match(rest) and not any(PROSE.search(w) for w in words[1:]):
            found.append(words)
    return found


def is_judged(command: list[str]) -> bool:
    return any(Path(word).name in JUDGED for word in command)


def manual(task: dict) -> list[int]:
    """Numbers (from 1) of the `accept` lines the worker proves with an artifact, because the
    plan cannot run all they ask. The code size check has its own gate."""
    return [n for n, line in enumerate(task["accept"], 1)
            if not proves_all(line) and "check_code_size.py" not in line]


def proves_all(line: str) -> bool:
    """The plan runs every command of the line, and the line asks nothing after the last one."""
    ran = commands(line)
    return bool(ran) and len(ran) == line.count("exits 0") and \
        not re.match(r",? and\b", line.rsplit("exits 0", 1)[1])


def left_to_judges(line: str) -> bool:
    """Every command of the line reads what a judge writes, so no worker can make it pass."""
    ran = commands(line)
    return proves_all(line) and all(is_judged(command) for command in ran)


def shown(command: list[str]) -> str:
    return " ".join((["forjia run"] if command[0].endswith(".py") else []) + command)


def run_command(command: list[str], root: Path) -> tuple[str | None, str | None]:
    """(problem, warning) of one check: both None when it passes."""
    if command[0] == "forjia":
        exe = shutil.which("forjia")
        if exe is None:
            return None, f"not run, `forjia` is not on the PATH: {shown(command)}"
        argv = [exe, *command[1:]]
    else:
        skill, name = command[0].split("/")
        script = SKILLS / skill / "scripts" / name
        if not script.is_file():
            return f"{shown(command)}: the script is not installed next to this skill", None
        if "__main__" not in script.read_text(encoding="utf-8"):  # a module exits 0 unread
            return f"{shown(command)}: it is a part of another script and checks nothing", None
        argv = [sys.executable, str(script), *command[1:]]
    try:
        done = subprocess.run(argv, cwd=root, capture_output=True, text=True, encoding="utf-8",
                              errors="replace", timeout=TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"{shown(command)}: did not finish: {exc}", None
    if done.returncode == 0:
        return None, None
    lines = [ln.strip() for ln in (done.stdout + "\n" + done.stderr).splitlines() if ln.strip()]
    if done.returncode == 3:  # forjia: a tool this computer lacks, not a fault of the work
        return None, f"not run, a tool is missing: {shown(command)}: {' '.join(lines[:1])}"
    return (f"{shown(command)} exits {done.returncode}: " + " | ".join(lines[:MAX_LINES]),
            None)


def accept_problems(task: dict, root: Path, judged: bool) -> tuple[list[str], list[str]]:
    """Problems and warnings of the commands in `accept`; the judged ones only when asked."""
    problems, warnings = [], []
    for line in task["accept"]:
        for command in commands(line):
            if is_judged(command) and not judged:
                continue
            problem, warning = run_command(command, root)
            problems += [problem] if problem else []
            warnings += [warning] if warning else []
    return problems, warnings
