"""Find functions in JavaScript and TypeScript without a parser, for check_code_size.py.

Strings, template literals, comments and regular expressions are blanked first, so a GLSL shader
or a brace in a text never counts as code. Then every `{` is read backwards: after `=>`, or after
`)` whose word is not a control keyword, it opens a function. Expression arrows without braces are
not reported.
"""

from __future__ import annotations

import bisect
import re

NOT_FUNCTIONS = {"if", "for", "while", "switch", "catch", "with", "await"}
# A `/` after one of these starts a regular expression; after a value it divides.
REGEX_BEFORE = set("(,=:[!&|?{};+-*%<>~^")
REGEX_WORDS = {"return", "typeof", "case", "in", "of", "delete", "void", "throw", "new", "else"}
RETURN_TYPE_RE = re.compile(r"\)\s*:\s*[^\s(){};=:][^(){};=]*$")
ASSIGNED_RE = re.compile(r"([\w$]+)\s*(?::[^=;{}()]*)?[=:]\s*(?:async\s*)?$")
CALLEE_RE = re.compile(r"([\w$]+)\s*\(\s*(?:async\s*)?$")
WORD_RE = re.compile(r"([\w$]+)\s*(?:<[^<>(){}]*>)?\s*$")
FUNCTION_RE = re.compile(r"\bfunction\s*\*?\s*$")
LOOK_BACK = 2000  # characters read before a brace; keeps a bundled one-line file fast
FRAME_CALLBACKS = {"requestAnimationFrame", "setAnimationLoop", "useFrame"}


def _regex_starts(before: str) -> bool:
    before = before.rstrip()
    if not before or before[-1] in REGEX_BEFORE:
        return True
    word = re.search(r"[\w$]+$", before)
    return bool(word) and word.group() in REGEX_WORDS


def _quoted_end(source: str, start: int) -> int:
    """End of a '...' or "..." string, which never passes the end of its line."""
    index = start + 1
    while index < len(source) and source[index] not in (source[start], "\n"):
        index += 2 if source[index] == "\\" else 1
    return min(index + 1, len(source))


def _regex_end(source: str, start: int) -> int:
    index, in_class = start + 1, False
    while index < len(source) and source[index] != "\n":
        char = source[index]
        if char == "\\":
            index += 1
        elif char == "/" and not in_class:
            return index + 1
        elif char in "[]":
            in_class = char == "["
        index += 1
    return start + 1  # no closing slash on the line: it was a division


def _comment_end(source: str, start: int) -> int:
    close = "\n" if source[start + 1] == "/" else "*/"
    end = source.find(close, start + 2)
    if end < 0:
        return len(source)
    return end if close == "\n" else end + 2


def blank_text(source: str) -> str:
    """The source with strings, comments and regexes replaced by spaces; lines stay in place.
    Code inside `${...}` is kept."""
    out = list(source)
    holes: list[int] = []  # open braces inside each `${` being read
    index, in_template = 0, False
    while index < len(source):
        char, end = source[index], index + 1
        blank = in_template
        if in_template:
            if char == "\\":
                end = min(index + 2, len(source))
            elif char == "`":
                in_template = False
            elif source.startswith("${", index):
                end, in_template = index + 2, False
                holes.append(0)
        elif char == "`":
            blank = in_template = True
        elif char in "'\"":
            blank, end = True, _quoted_end(source, index)
        elif char == "/" and source[index + 1:index + 2] in ("/", "*"):
            blank, end = True, _comment_end(source, index)
        elif char == "/" and _regex_starts("".join(out[max(0, index - 80):index])):
            end = _regex_end(source, index)
            blank = end > index + 1
        elif holes and char == "{":
            holes[-1] += 1
        elif holes and char == "}":
            if holes[-1] == 0:
                holes.pop()
                blank = in_template = True
            else:
                holes[-1] -= 1
        if blank:
            out[index:end] = [c if c == "\n" else " " for c in source[index:end]]
        index = end
    return "".join(out)


def _open_paren(code: str, close: int) -> int:
    depth = 0
    for index in range(close, -1, -1):
        depth += (code[index] == ")") - (code[index] == "(")
        if depth == 0:
            return index
    return -1


def _name_before(before: str) -> str:
    """Name of a function value from what it is assigned to or passed to."""
    if before.rstrip().endswith("export default"):
        return "default"
    assigned = ASSIGNED_RE.search(before)
    if assigned:
        return assigned.group(1)
    callee = CALLEE_RE.search(before)
    if callee:
        return f"{callee.group(1)} callback"
    return "anonymous"


def _function_at(code: str, brace: int) -> tuple[str, int] | None:
    """Name and start of the function whose body opens at `brace`, or None."""
    offset = max(0, brace - LOOK_BACK)
    before = code[offset:brace].rstrip()
    arrow = before.endswith("=>")
    if arrow:
        before = before[:-2].rstrip()
    typed = RETURN_TYPE_RE.search(before, max(0, len(before) - 300))
    if typed:
        before = before[:typed.start() + 1]
    if not before.endswith(")"):
        single = WORD_RE.search(before, max(0, len(before) - 100)) if arrow else None
        return (_name_before(before[:single.start()][-300:]),
                offset + single.start()) if single else None
    paren = _open_paren(before, len(before) - 1)
    if paren < 0:
        return None
    head = before[max(0, paren - 300):paren]
    if arrow:
        return _name_before(head), offset + paren
    word = WORD_RE.search(head)
    if not word or word.group(1) in NOT_FUNCTIONS:
        return None
    head_start = offset + paren - len(head)
    start = head_start + word.start()
    if word.group(1) == "function":
        return _name_before(head[:word.start()]), start
    if re.search(r"\b(?:class|extends|new)\b[^;{}\n]*$", head[:word.start()]):
        return None
    keyword = FUNCTION_RE.search(head[:word.start()])
    return word.group(1), head_start + keyword.start() if keyword else start


def functions_js(source: str) -> tuple[list[tuple[str, int, int, int]], list[str]]:
    """(name, first line, last line, own length) of each function, and the blanked lines.

    Own length leaves out the functions inside it: a module written as one factory that returns
    small functions is judged by each of them, not by their sum."""
    code = blank_text(source)
    starts = [0] + [i + 1 for i, c in enumerate(code) if c == "\n"]
    found: list[list] = []
    stack: list[int | None] = []  # index in `found` of each open brace, None for other blocks
    for index, char in enumerate(code):
        if char == "{":
            function = _function_at(code, index)
            if function:
                line = bisect.bisect_right(starts, function[1]) - 1
                found.append([function[0], line, line, 0])
            stack.append(len(found) - 1 if function else None)
        elif char == "}" and stack:
            opened = stack.pop()
            if opened is None:
                continue
            row = found[opened]
            row[2] = bisect.bisect_right(starts, index) - 1
            length = row[2] - row[1] + 1
            row[3] += length
            parent = next((i for i in reversed(stack) if i is not None), None)
            if parent is not None:
                found[parent][3] -= length
    # a function that shares a line with its parent takes that line from it; never below one
    return [(n, a, b, max(own, 1)) for n, a, b, own in found if own or b > a], code.split("\n")
