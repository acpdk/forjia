"""Safe parser for the YAML subset forjia uses: block mappings and lists, flow lists and maps,
quoted and plain scalars, comments and `|`/`>` block scalars."""

from __future__ import annotations

import json
import re
from typing import Any

KEY_RE = re.compile(r"""^("[^"]*"|'[^']*'|[^\s"'#\-\[{][^:]*?|-[^\s:][^:]*?):(?:\s+(.*))?$""")


def _strip_comment(line: str) -> str:
    quote = None
    for i, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'" and (i == 0 or line[i - 1] in " \t[{,:"):
            quote = ch
        elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
            return line[:i].rstrip()
    return line.rstrip()


def parse_subset(text: str) -> Any:
    raw = text.splitlines()
    lines: list[tuple[int, str, int]] = []
    for number, line in enumerate(raw):
        if line.strip() in ("---", "..."):
            continue
        lines.append((len(line) - len(line.lstrip(" ")), line, number))
    parser = _Parser(lines)
    return parser.document()


class _Parser:
    def __init__(self, lines: list[tuple[int, str, int]]):
        self.lines = lines
        self.i = 0

    def _skip_blank(self) -> None:
        while self.i < len(self.lines) and not _strip_comment(self.lines[self.i][1]).strip():
            self.i += 1

    def _peek(self) -> tuple[int, str] | None:
        self._skip_blank()
        if self.i >= len(self.lines):
            return None
        indent, line, _ = self.lines[self.i]
        return indent, _strip_comment(line).strip()

    def document(self) -> Any:
        head = self._peek()
        if head is None:
            return None
        value = self.block(head[0])
        if self._peek() is not None:
            raise ValueError(f"unexpected content at line {self.lines[self.i][2] + 1}")
        return value

    def block(self, indent: int) -> Any:
        _, text = self._peek()  # type: ignore[misc]
        if text == "-" or text.startswith("- "):
            return self.sequence(indent)
        if KEY_RE.match(text):
            return self.mapping(indent)
        self.i += 1
        return scalar(text)

    def sequence(self, indent: int) -> list:
        items: list = []
        while (head := self._peek()) and head[0] == indent and (
                head[1] == "-" or head[1].startswith("- ")):
            rest = head[1][1:].strip()
            if not rest:
                self.i += 1
                nxt = self._peek()
                items.append(self.block(nxt[0]) if nxt and nxt[0] > indent else None)
            elif KEY_RE.match(rest) and not rest.startswith(("[", "{", '"', "'")):
                inner = indent + 2
                number = self.lines[self.i][2]
                self.lines[self.i] = (inner, " " * inner + rest, number)
                items.append(self.mapping(inner))
            else:
                self.i += 1
                items.append(scalar(rest))
        return items

    def mapping(self, indent: int) -> dict:
        result: dict = {}
        while (head := self._peek()) and head[0] == indent:
            match = KEY_RE.match(head[1])
            if not match:
                raise ValueError(f"expected 'key: value' at line {self.lines[self.i][2] + 1}")
            key = _unquote(match.group(1).strip())
            value = (match.group(2) or "").strip()
            self.i += 1
            result[key] = self._mapping_value(indent, value)
        return result

    def _mapping_value(self, indent: int, value: str) -> Any:
        if value in ("|", ">", "|-", ">-", "|+", ">+"):
            return self._block_scalar(indent, value[0] == ">", value.endswith("-"))
        if value:
            return scalar(value)
        nxt = self._peek()
        if nxt and (nxt[0] > indent or (nxt[0] == indent and nxt[1].startswith("- "))):
            return self.block(nxt[0])
        return None

    def _block_scalar(self, indent: int, folded: bool, strip: bool) -> str:
        parts: list[str] = []
        while self.i < len(self.lines):
            line_indent, line, _ = self.lines[self.i]
            if line.strip() and line_indent <= indent:
                break
            parts.append(line.strip())
            self.i += 1
        joined = " ".join(p for p in parts if p) if folded else "\n".join(parts).strip("\n")
        return joined if strip else joined + "\n"


def _unquote(text: str) -> str:
    if len(text) >= 2 and text[0] == text[-1] == '"':
        return json.loads(text)
    if len(text) >= 2 and text[0] == text[-1] == "'":
        return text[1:-1].replace("''", "'")
    return text


def scalar(text: str) -> Any:
    text = text.strip()
    if text.startswith(("[", "{")):
        value, end = _flow(text, 0)
        if text[end:].strip():
            raise ValueError(f"trailing text after flow value: {text!r}")
        return value
    if text[:1] in "\"'":
        return _unquote(text)
    lowered = text.lower()
    if lowered in ("true", "yes", "on"):
        return True
    if lowered in ("false", "no", "off"):
        return False
    if lowered in ("null", "~", ""):
        return None
    for cast in (int, float):
        try:
            return cast(text)
        except ValueError:
            pass
    return text


def _flow(text: str, i: int) -> tuple[Any, int]:
    opener = text[i]
    closer = "]" if opener == "[" else "}"
    items: list = []
    mapping: dict = {}
    i += 1
    while True:
        i = _skip_spaces(text, i)
        if i >= len(text):
            raise ValueError(f"unclosed {opener!r} in {text!r}")
        if text[i] == closer:
            return (items if opener == "[" else mapping), i + 1
        value, i = _flow_item(text, i, closer)
        if opener == "{":
            key, _, raw = value.partition(":") if isinstance(value, str) else (value, "", "")
            mapping[_unquote(key.strip())] = raw if not isinstance(raw, str) else scalar(raw)
        else:
            items.append(value)
        i = _skip_spaces(text, i)
        if i < len(text) and text[i] == ",":
            i += 1


def _flow_item(text: str, i: int, closer: str) -> tuple[Any, int]:
    if text[i] in "[{":
        return _flow(text, i)
    start, quote, depth = i, None, 0
    while i < len(text):
        ch = text[i]
        if quote:
            quote = None if ch == quote else quote
        elif ch in "\"'":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}" and depth:
            depth -= 1
        elif ch in ("," + closer) and not depth:
            break
        i += 1
    raw = text[start:i].strip()
    if closer == "}":
        return raw, i
    return scalar(raw), i


def _skip_spaces(text: str, i: int) -> int:
    while i < len(text) and text[i] in " \t":
        i += 1
    return i
