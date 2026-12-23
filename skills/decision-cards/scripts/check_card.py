#!/usr/bin/env python3
"""Check a text decision card against the ForjIA card layout.

A card has one `**Decision: ...?**` line followed by two to four numbered options with exactly one
marked `(recommended)` and listed first, and a last numbered option that is the free answer
(`Other:` or one of the translations in FREE_LABELS).

Usage: check_card.py CARD.md [--json]
Exit codes: 0 the card passes, 1 the card has problems, 2 bad input.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

# Windows consoles default to a legacy code page; cards are written in any language.
for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

QUESTION_RE = re.compile(r"^\*\*Decision:\s*(.+\?)\*\*\s*$")
OPTION_RE = re.compile(r"^(\d+)\.\s+(.+)$")
# The free option's label, in the languages ForjIA users write most; extend when needed.
FREE_LABELS = ("other", "something else", "otra", "otro", "otra cosa", "otra opción", "autre",
               "autre chose", "andere", "anderes", "altro", "outro", "outra", "inny", "inne",
               "другое", "其他", "その他", "기타")
RECOMMENDED = "(recommended)"
MIN_CHOICES, MAX_CHOICES = 2, 4


def parse(text: str) -> tuple[list[str], list[tuple[int, str]]]:
    """Questions, and the numbered list that follows the first question (the card's options).

    Numbered lines before the question or after the options list ends are not part of the card.
    """
    questions, options = [], []
    ended = blank = False
    for line in text.splitlines():
        stripped = line.strip()
        question = QUESTION_RE.match(stripped)
        if question:
            questions.append(question.group(1))
            continue
        if not questions or ended:
            continue
        option = OPTION_RE.match(stripped)
        if option:
            options.append((int(option.group(1)), option.group(2)))
        elif options and stripped and blank and not line[:1].isspace():
            ended = True  # a paragraph after the list closes the card's options
        blank = not stripped
    return questions, options


def problems(text: str) -> list[str]:
    questions, options = parse(text)
    found = []
    if len(questions) != 1:
        found.append(f"expected one '**Decision: ...?**' line, found {len(questions)}")
    if not options:
        return [*found, "no numbered options after the question"]
    if [number for number, _ in options] != list(range(1, len(options) + 1)):
        found.append("options must be numbered 1, 2, 3... in order")
    choices, free = [body for _, body in options[:-1]], options[-1][1]
    label = free.split(":", 1)[0].strip().strip("*").strip().lower()
    if ":" not in free or label not in FREE_LABELS:
        found.append("the last option must be the free answer, e.g. 'Other: describe ...'")
    if not MIN_CHOICES <= len(choices) <= MAX_CHOICES:
        found.append(f"expected {MIN_CHOICES}-{MAX_CHOICES} options before the free one, "
                     f"found {len(choices)}")
    marked = [i for i, choice in enumerate(choices) if RECOMMENDED in choice.lower()]
    if len(marked) != 1:
        found.append(f"expected exactly one '{RECOMMENDED}' option, found {len(marked)}")
    elif marked[0] != 0:
        found.append("the recommended option must be listed first")
    return found


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("card", type=Path)
    parser.add_argument("--json", action="store_true", help="print a JSON result")
    args = parser.parse_args()
    try:
        text = args.card.read_text(encoding="utf-8-sig")  # Notepad adds a BOM
    except (OSError, UnicodeDecodeError) as error:
        print(f"cannot read {args.card}: {error}", file=sys.stderr)
        return 2
    found = problems(text)
    if args.json:
        print(json.dumps({"ok": not found, "problems": found}, ensure_ascii=False))
    else:
        print("card ok" if not found else "\n".join(f"- {p}" for p in found))
    return 1 if found else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
