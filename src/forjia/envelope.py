"""The JSON envelope every command returns, and the errors that map to exit codes."""

from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from typing import Any

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_BAD_INPUT = 2
EXIT_TOOL_MISSING = 3


@dataclass
class Envelope:
    ok: bool
    summary: str
    data: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    next: str | None = None
    exit_code: int | None = None

    def code(self) -> int:
        if self.exit_code is not None:
            return self.exit_code
        return EXIT_OK if self.ok else EXIT_FAILED

    def to_dict(self) -> dict[str, Any]:
        return {
            "ok": self.ok,
            "summary": self.summary,
            "data": self.data,
            "warnings": self.warnings,
            "next": self.next,
        }

    def to_json(self, indent: int | None = 2, ascii_only: bool = True) -> str:
        return json.dumps(self.to_dict(), indent=indent, default=str, ensure_ascii=ascii_only,
                          separators=None if indent else (",", ":"))


def ok(summary: str, data: dict | None = None, warnings: list[str] | None = None,
       next: str | None = None) -> Envelope:
    return Envelope(True, summary, data or {}, warnings or [], next)


def failed(summary: str, data: dict | None = None, warnings: list[str] | None = None,
           next: str | None = None) -> Envelope:
    return Envelope(False, summary, data or {}, warnings or [], next)


def checked(problems: list[str], pass_summary: str, fail_summary: str, data: dict,
            warnings: list[str] | None = None, next: str | None = None) -> Envelope:
    """Envelope for a check: ok when there are no problems; problems go in data.problems."""
    data = {**data, "problems": problems}
    if problems:
        return failed(fail_summary, data, warnings, next)
    return ok(pass_summary, data, warnings, next)


class ForjiaError(Exception):
    """An expected failure that becomes an envelope instead of a traceback."""

    exit_code = EXIT_FAILED

    def __init__(self, summary: str, data: dict | None = None, next: str | None = None):
        super().__init__(summary)
        self.summary = summary
        self.data = data or {}
        self.next = next

    def envelope(self) -> Envelope:
        return Envelope(False, self.summary, self.data, [], self.next, self.exit_code)


class BadInput(ForjiaError):
    exit_code = EXIT_BAD_INPUT


class ToolMissing(ForjiaError):
    exit_code = EXIT_TOOL_MISSING

    def __init__(self, tool: str, install_hint: str, purpose: str = ""):
        reason = f" to {purpose}" if purpose else ""
        super().__init__(
            f"{tool} is required{reason} but was not found.",
            {"missing_tool": tool, "install": install_hint},
            next="forjia env detect",
        )


def emit(envelope: Envelope, stream=None) -> int:
    """Print the envelope as JSON and return its exit code: indented on a terminal, for a person,
    and on one line for a program, because a model pays for every space it reads."""
    out = stream or sys.stdout
    unicode_ok = (getattr(out, "encoding", None) or "").lower().replace("-", "") == "utf8"
    print(envelope.to_json(2 if out.isatty() else None, not unicode_ok), file=out)
    return envelope.code()
