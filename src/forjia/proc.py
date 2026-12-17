"""Run external programs with a timeout and capture their output."""

from __future__ import annotations

import logging
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TIMEOUT_S = 60
log = logging.getLogger("forjia")


@dataclass
class ProcResult:
    args: list[str]
    returncode: int
    stdout: str
    stderr: str
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out

    @property
    def output(self) -> str:
        return self.stdout + self.stderr


def run(args: list[str], timeout: float = DEFAULT_TIMEOUT_S, cwd: Path | str | None = None,
        env: dict[str, str] | None = None, input_text: str | None = None) -> ProcResult:
    """Run a command, never raising on non-zero exit or timeout."""
    log.info("run: %s", " ".join(str(a) for a in args))
    full_env = {**os.environ, **env} if env else None
    try:
        done = subprocess.run(
            [str(a) for a in args], cwd=cwd, env=full_env, input=input_text,
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=timeout, check=False,
        )
    except subprocess.TimeoutExpired as exc:
        return ProcResult(list(args), -1, _text(exc.stdout), _text(exc.stderr), timed_out=True)
    except OSError as exc:
        return ProcResult(list(args), -1, "", f"{type(exc).__name__}: {exc}")
    return ProcResult(list(args), done.returncode, done.stdout or "", done.stderr or "")


def _text(value: bytes | str | None) -> str:
    if value is None:
        return ""
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value


def which(*names: str) -> str | None:
    """First executable found on PATH among names."""
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return None


def env_override(tool: str) -> str | None:
    """FORJIA_<TOOL> environment variable pointing at an executable, if set and present."""
    value = os.environ.get(f"FORJIA_{tool.upper().replace('-', '_')}")
    if value and Path(value).exists():
        return value
    return None
