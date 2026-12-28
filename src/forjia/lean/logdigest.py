"""`forjia digest log`: the unique errors and warnings of engine logs, with their counts.

A 5,000-line engine log usually holds a handful of distinct problems repeated every frame.
Lines are grouped by a signature with numbers, addresses, timestamps and ids removed, so the
model reads each problem once, with how often and where it happened. --full keeps every group
and every line number; the log itself is never changed.
"""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput, Envelope, checked
from forjia.lean.estimate import saving, text_tokens

DEFAULT_TOP = 20
SAMPLE_CHARS = 300
ERROR_RE = re.compile(
    r"(?:^|[\s\]:])(?:SCRIPT ERROR|USER ERROR|ERROR|Error|Parse Error|Fatal error|FATAL|"
    r"Assertion failed|panicked at|error CS\d+|error C\d+|[A-Za-z]*Exception)\b")
# The JSON answer of a game of ForjIA Engine that stopped.
REFUSAL_RE = re.compile(r'\{.*"ok": ?false\b')
WARNING_RE = re.compile(r"(?:^|[\s\]:])(?:WARNING|USER WARNING|Warning|warning CS\d+)\b")
# Godot prints the source of an error on the next line ("   at: func (file.gd:12)"); Unity
# prints a stack under an exception. Both belong to the line above.
CONTEXT_RE = re.compile(r"^\s+(?:at:|at |GDScript backtrace|\[\d+\]|in )")
PREFIX_RE = re.compile(r"^(?:\[[^\]]*\]\s*)+")          # Unreal "[2026.12.19-10.12.18:123][ 45]"
STAMP_RE = re.compile(r"\d{1,4}[-./:]\d{1,2}[-./:]\d{1,4}(?:[ T-]\d{1,2}[:.]\d{2}"
                      r"(?:[:.]\d{2})?(?:[.:]\d+)?)?")
HEX_RE = re.compile(r"0x[0-9a-fA-F]+|\b[0-9a-fA-F]{8,}\b")
UUID_RE = re.compile(r"\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b")
NUMBER_RE = re.compile(r"-?\d+(?:\.\d+)?")
SPACE_RE = re.compile(r"\s+")


def severity(line: str) -> str | None:
    if ERROR_RE.search(line) or REFUSAL_RE.match(line):
        return "error"
    if WARNING_RE.search(line):
        return "warning"
    return None


def signature(line: str) -> str:
    """The line with what changes between repeats removed: stamps, ids, addresses, numbers."""
    text = PREFIX_RE.sub("", line.strip())
    for pattern, mark in ((UUID_RE, "<id>"), (STAMP_RE, "<time>"), (HEX_RE, "<hex>"),
                          (NUMBER_RE, "<n>")):
        text = pattern.sub(mark, text)
    return SPACE_RE.sub(" ", text).strip()[:SAMPLE_CHARS]


def digest_lines(lines, source: str, groups: dict) -> dict:
    """Fold one log into groups; returns line counts. groups maps signature to its record."""
    total = errors = warnings = 0
    last: dict | None = None
    for number, raw in enumerate(lines, 1):
        total += 1
        line = raw.rstrip("\n")
        if last is not None and CONTEXT_RE.match(line):
            if not last["context"]:
                last["context"] = line.strip()[:SAMPLE_CHARS]
            continue
        level = severity(line)
        if level is None:
            last = None
            continue
        errors += level == "error"
        warnings += level == "warning"
        key = f"{level}|{signature(line)}"
        group = groups.get(key)
        if group is None:
            group = groups[key] = {
                "severity": level, "signature": key.split("|", 1)[1], "count": 0,
                "sample": line.strip()[:SAMPLE_CHARS], "context": "",
                "first": f"{source}:{number}", "last": "", "lines": []}
        group["count"] += 1
        group["last"] = f"{source}:{number}"
        group["lines"].append(f"{source}:{number}")
        last = group
    return {"lines": total, "error_lines": errors, "warning_lines": warnings}


def digest(paths: list[str], full: bool = False, top: int = DEFAULT_TOP) -> Envelope:
    files = [Path(p) for p in paths]
    missing = [str(p) for p in files if not p.is_file()]
    if missing:
        raise BadInput(f"Log not found: {', '.join(missing)}.", {"missing": missing})
    groups: dict[str, dict] = {}
    totals = {"lines": 0, "error_lines": 0, "warning_lines": 0}
    raw_chars = 0
    for path in files:
        raw_chars += path.stat().st_size
        with path.open(encoding="utf-8", errors="replace") as handle:
            counts = digest_lines(handle, path.name, groups)
        for key, value in counts.items():
            totals[key] += value
    ordered = sorted(groups.values(), key=lambda g: (g["severity"] != "error", -g["count"]))
    errors = [g for g in ordered if g["severity"] == "error"]
    warnings = [g for g in ordered if g["severity"] == "warning"]
    shown = ordered if full else errors[:top] + warnings[:top]
    if not full:
        shown = [{k: v for k, v in g.items() if k != "lines"} for g in shown]
    data = {"logs": [str(p) for p in files], **totals, "unique_errors": len(errors),
            "unique_warnings": len(warnings), "groups": shown,
            "hidden_groups": len(ordered) - len(shown)}
    data["tokens"] = saving(text_tokens(raw_chars), text_tokens(str(data)))
    problems = [f"{g['count']}x {g['sample']}" for g in errors[:top]]
    hint = None if full or not data["hidden_groups"] else \
        "forjia digest log " + " ".join(paths) + " --full"
    return checked(problems,
                   f"No errors in {totals['lines']} log lines; {len(warnings)} distinct warnings.",
                   f"{len(errors)} distinct errors ({totals['error_lines']} lines) and "
                   f"{len(warnings)} distinct warnings in {totals['lines']} log lines.",
                   data, next=hint)
