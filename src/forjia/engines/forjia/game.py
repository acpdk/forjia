"""Compile a game of ForjIA Engine and ask its program, which answers with JSON."""

from __future__ import annotations

import json
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from forjia.env.system import os_name
from forjia.env.tools import require
from forjia.envelope import EXIT_TOOL_MISSING, BadInput, ForjiaError, ToolMissing
from forjia.proc import ProcResult, run

# The first build compiles SDL, wgpu and the physics; a final build optimizes everything together.
BUILD_TIMEOUT_S = 3600
ASK_TIMEOUT_S = 600
MAX_PROBLEMS = 20
SDL_NEEDS = ("SDL did not compile: CMake, a C compiler or, on Linux, system packages are missing. "
             "The person installs them once; on Linux scripts/install-linux-packages.sh of the "
             "engine does it with administrator rights: "
             "https://github.com/acpdk/forjia-engine#try-it. If it still fails afterwards, "
             "`cargo clean -p sdl3-sys` forgets what was missing")
SDL_MISSING_RE = re.compile(r"Couldn't find dependency package for (\w+)")
# Below its folder, compiling SDL makes paths of 163 letters, and Visual Studio stops at 260.
MAX_WINDOWS_FOLDER = 90


@dataclass
class Compiled:
    problems: list[str]
    warnings: list[str]
    log: str
    program: Path | None = None


@dataclass
class Answer:
    """What a command of the game says."""

    ok: bool
    summary: str
    data: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    next: str | None = None
    code: int = 0

    @property
    def diagnostics(self) -> list[dict]:
        return self.data.get("diagnostics") or []

    def problems(self) -> list[str]:
        if self.ok:
            return []
        return [f"{d.get('path')}: {d.get('message')}. {d.get('fix')}" for d in self.diagnostics] \
            or [self.summary]


def write_project_log(project: Path, label: str, problems: list[str], output: str) -> str:
    """The problems go first, in the form that `forjia engine logs` counts."""
    folder = project / ".forjia" / "logs"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"forjia-{label}-{time.strftime('%Y%m%d-%H%M%S')}.log"
    head = "".join(f"ERROR: {line}\n" for text in problems for line in text.splitlines()[:1])
    path.write_text(head + output, encoding="utf-8", errors="replace")
    return str(path)


def cargo(purpose: str) -> str:
    return require("cargo", purpose)


def require_short_path(project: Path) -> None:
    """Said at once: the compiler fails after minutes, and never says that this is the reason."""
    length = len(str(project.resolve()))
    if os_name() == "windows" and length > MAX_WINDOWS_FOLDER \
            and not os.environ.get("CARGO_TARGET_DIR"):
        raise BadInput(f"The folder of the game has {length} letters, and the tools of Windows "
                       f"cannot compile this engine in one of more than {MAX_WINDOWS_FOLDER}. "
                       "Use a shorter folder, or set CARGO_TARGET_DIR to one.")


def compile_game(project: Path, command: str = "build", release: bool = False,
                 options: tuple[str, ...] = ()) -> Compiled:
    """`cargo build`, or `cargo clippy` to also refuse what would make plays differ. `options` are
    more options of Cargo."""
    require_short_path(project)
    args = [cargo("compile the rules of the game"), command, "--message-format=json",
            *(["--release"] if release else []), *options]
    result = run(args, timeout=BUILD_TIMEOUT_S, cwd=project)
    problems, warnings, texts, program = [], [], [], None
    for line in result.stdout.splitlines():
        message = _json_line(line)
        if message.get("reason") == "compiler-artifact" and message.get("executable"):
            program = Path(message["executable"])
        if message.get("reason") != "compiler-message":
            continue
        found = message.get("message") or {}
        texts.append(found.get("rendered") or "")
        if found.get("level") == "error" and found.get("spans"):
            problems.append(_at_its_place(found))
        elif found.get("level") == "warning" and found.get("spans"):
            warnings.append(_at_its_place(found))
    if not result.ok and not problems:
        problems = last_errors(result)
    output = "".join(texts) + result.stderr
    log = write_project_log(project, command, problems, output)
    return Compiled(problems[:MAX_PROBLEMS], warnings[:MAX_PROBLEMS], log, program)


def built_game(project: Path, release: bool = False) -> Path:
    """The program of the game with its last changes."""
    compiled = compile_game(project, release=release)
    if compiled.problems or not compiled.program:
        raise ForjiaError("The rules of the game do not compile.",
                          {"problems": compiled.problems, "log": compiled.log},
                          next="Correct the first problem and run the operation again.")
    return compiled.program


def ask(project: Path, program: Path, arguments: list[str], label: str | None = None) -> Answer:
    """Run a command of the game in the project folder. A missing graphics driver is a missing
    tool, as for every other engine."""
    result = run([str(program), *arguments], timeout=ASK_TIMEOUT_S, cwd=project)
    said = _json_line(result.stdout.strip())
    if "ok" not in said:
        reason = "took too long" if result.timed_out else f"ended with {result.returncode}"
        said = {"ok": False, "summary": f"the game {reason} without an answer: "
                                        f"{result.stderr.strip()[-400:]}"}
    answer = Answer(bool(said["ok"]), said.get("summary") or "", said.get("data") or {},
                    said.get("warnings") or [], said.get("next"), result.returncode)
    if label:
        log = write_project_log(project, label, answer.problems(), result.output)
        answer.data["log"] = log
    if result.returncode == EXIT_TOOL_MISSING:
        raise ToolMissing("a graphics driver or a screen", answer.next or answer.summary,
                          "draw the game")
    return answer


def _json_line(line: str) -> dict:
    if not line.startswith("{"):
        return {}
    try:
        return json.loads(line)
    except ValueError:
        return {}


def _at_its_place(found: dict) -> str:
    span = next((s for s in found["spans"] if s.get("is_primary")), found["spans"][0])
    return f"{span['file_name']}:{span['line_start']}: {found['message']}"


def last_errors(result: ProcResult) -> list[str]:
    """What Cargo says when no message of the compiler tells the reason."""
    if result.timed_out:
        return [f"cargo took longer than {BUILD_TIMEOUT_S} s"]
    lines = [line.strip() for line in result.stderr.splitlines()]
    errors = [line for line in lines if line.startswith("error")]
    if any("build command for `sdl3" in line for line in errors):
        missing = ", ".join(dict.fromkeys(SDL_MISSING_RE.findall(result.stderr)))
        errors.insert(0, SDL_NEEDS + (f". SDL did not find: {missing}" if missing else ""))
    return errors or \
        [f"cargo ended with {result.returncode}"]
