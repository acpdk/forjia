"""Find errors that are caught and dropped with no reason written, for check_code_size.py.

An empty handler is accepted when a comment inside it says why nothing is done.
"""

from __future__ import annotations

import ast
import bisect
import re

PARAMETERS = r"\((?:[^(){};]|\{[^{}]*\})*\)"  # destructuring included, nested calls not
EMPTY_BRACES_RE = re.compile(
    r"(?<![.\w$])catch\s*(?:" + PARAMETERS + r"\s*)?(?:when\s*\([^{};]*\)\s*)?\{([\s;]*)\}"
    r"|\.catch\(\s*(?:(?:async\s*)?(?:" + PARAMETERS + r"(?:\s*:\s*[\w<>]+)?|[\w$]+)\s*=>"
    r"|function\b\s*[\w$]*\s*" + PARAMETERS + r")\s*\{([\s;]*)\}")
LINTER_MARK_RE = re.compile(r"#\s*(?:noqa|type:|pylint:|pragma:)")
WHY = "error caught and dropped; handle it, or write in a comment inside why nothing is done"


def silent_in_braces(code: str, source: str) -> list[str]:
    """One problem per empty handler in JavaScript, TypeScript, C# or C++. `code` is `source`
    with strings and comments blanked in place, so an offset means the same in both."""
    line_ends = [i for i, char in enumerate(code) if char == "\n"]
    return [f"line {bisect.bisect_left(line_ends, match.start()) + 1}: {WHY}"
            for match in EMPTY_BRACES_RE.finditer(code)
            if not source[slice(*match.span(match.lastindex))].strip(" \t\r\n;")]


def silent_in_python(source: str) -> list[str]:
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return []  # Python itself refuses this file, so its author learns of it elsewhere
    lines = source.splitlines()
    return [f"line {node.lineno}: {WHY}" for node in ast.walk(tree)
            if isinstance(node, ast.ExceptHandler) and all(map(_does_nothing, node.body))
            and not _explained(lines, node)]


def _does_nothing(statement: ast.stmt) -> bool:
    return isinstance(statement, ast.Pass) or (
        isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)
        and statement.value.value is Ellipsis)


def _explained(lines: list[str], handler: ast.ExceptHandler) -> bool:
    """A comment on the handler's lines, or just below them at the depth of its body."""
    end = handler.end_lineno
    while end < len(lines) and lines[end].strip().startswith("#") and \
            len(lines[end]) - len(lines[end].lstrip()) > handler.col_offset:
        end += 1
    return any("#" in line and not LINTER_MARK_RE.search(line)
               for line in lines[handler.lineno - 1:end])
