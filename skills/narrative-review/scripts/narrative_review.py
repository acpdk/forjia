#!/usr/bin/env python3
"""Review game writing: have it read cold, measure the line tables, check the reviewer's scores,
check play logs.

A TABLE is a CSV or a folder of them, subfolders too: dialogue line tables (dialogue-writing format:
id, speaker, text, meaning[, kind, after, context, keep, duration_s], with a scenes.csv in the same
folder) and game-text tables (game-text format: id, kind, text[, context]).

Subcommands (each prints one JSON object with --json):
  export TABLE... --writer W   write the page of the cold read (cold_read.py): the text as the
                               player meets it, with no id, context or meaning. Refused while a
                               scene has no row in scenes.csv or a line no `meaning`
  record PAGE [--file F]       keep the reader's JSON answer (stdin by default); refused while it is
                               incomplete, or when the reader is one of the writers
  read PAGE                    nothing is left open: every line understood, with a reason to be
                               said now and free of language faults, and no more than one in ten
                               that nobody would say aloud (the others are warnings)
  prepare TABLE... [--out F]   measure the tables; write review.json with the measures, the flags,
                               the score caps they imply and an empty score per rubric dimension,
                               and comparison.md: what each line means beside what the reader
                               understood. Scores already written for the same tables are kept;
                               changed text starts with no scores.
  verdict REVIEW [--floor N]   the cold read is complete and closed, the judge compared it, and
                               review.json is complete and honest: every dimension scored 0-4 (or
                               "n/a" with a reason, at most 3; never `sense` or `language`, which
                               pass only at 3), every score has evidence, every score under 4 names
                               its gap, no score above the cap a measure set, none below the floor.
                               Tables that hold no line at all pass: there is nothing to review
  play LOG... [options]        bot logs (JSONL from the playtest harness) show the writing
                               works in play: no line repeated inside the repeat window, no
                               stretch without player control longer than the limit, an active
                               objective whenever the player has control, objective text short;
                               the output states the reading pace the bot kept, because a bot
                               that skips text makes every share of time look good

Bot log events read by play (other events are ignored):
  {"run": "r1", "t": 0.0, "event": "run_start"}
  {"run": "r1", "t": 0.0, "event": "pace", "wpm": 180}
  {"run": "r1", "t": 2.0, "event": "line", "id": "bark.guard.alert.01", "speaker": "guard"}
  {"run": "r1", "t": 5.0, "event": "control", "player": false}
  {"run": "r1", "t": 9.0, "event": "objective", "id": "find_guide",
   "state": "active", "text": "Find the guide"}
  {"run": "r1", "t": 80.0, "event": "objective", "id": "find_guide", "state": "done"}
  {"run": "r1", "t": 95.0, "event": "run_end", "result": "win"}

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path

import cold_read
from cold_read import InputError, read_table

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

DIMENSIONS = ("sense", "language", "voice", "subtext", "exposition", "brevity", "flow", "barks",
              "choices", "ludonarrative", "environment", "systems_text", "tone")
REQUIRED = {"sense": 3, "language": 3}  # at every scope: text nobody follows has no other quality
MAX_NA = 3
FLOOR = 2  # 2 is "competent"; below it the writing reads as a prototype (rubric scale)
CAP = 2  # a dimension with a measured flag scores at most "competent" until it is fixed
LONG_LINE_WORDS = 25  # a spoken line longer than this is a speech; common practice
LONG_SHARE = 0.10  # more than this share of long lines caps brevity; common practice
MONOLOGUE_RUN = 4  # this many lines in a row by one speaker is a wall of text; common practice
MIN_BARK_VARIANTS = 3  # dialogue-writing default (common practice)
VOICE_MIN_LINES = 5  # a speaker needs this many lines to be measured
VOICE_SPREAD = 0.15  # mean words per line of speakers within 15% of each other; common practice
CHOICE_RATIO = 2.0  # longest choice more than twice the shortest reads as the "right" one
REPEAT_WINDOW_S = 60.0  # the same line twice inside a minute is noticed; common practice
MAX_NO_CONTROL_S = 120.0  # common practice; long cutscenes are split by a playable beat
MAX_NO_CONTROL_SHARE = 0.25  # common practice: story scenes take at most a quarter of play
MAX_NO_OBJECTIVE_S = 60.0  # common practice: a player in control always knows what to do next
PACE_WPM = 180  # dialogue-writing: the upper end of the BBC subtitle guideline
MAX_PACE_WPM = 250  # readers average 200 to 250 (visual-novel); faster is skipping
MAX_OBJECTIVE_CHARS = 80  # same limit as quest-design: one HUD line; common practice
MAX_BYTES = 50_000_000

WORD_RE = re.compile(r"[\w']+")


def words(text: str) -> list[str]:
    return WORD_RE.findall(text)


def bark_set(row: dict) -> str | None:
    """bark.<who>.<situation>.<n> or kind=bark; the set is everything before the last part."""
    line_id = row.get("id", "")
    if row.get("kind", "").lower() == "bark" or line_id.startswith("bark."):
        return line_id.rsplit(".", 1)[0] if "." in line_id else line_id
    return None


def measure(rows: list[dict]) -> tuple[dict, dict[str, list[str]], list[str]]:
    """(measures, flags, hints). A flag caps its dimension; a hint only says where to look. Every
    measure counts words, lines or options, so it holds in any language that writes spaces."""
    spoken = [r for r in rows if r.get("speaker")]
    flags: dict[str, list[str]] = defaultdict(list)
    long_lines = [r["id"] for r in spoken if len(words(r["text"])) > LONG_LINE_WORDS]
    count = max(len(spoken), 1)
    if spoken and len(long_lines) / count > LONG_SHARE:
        flags["brevity"].append(f"{len(long_lines)} of {len(spoken)} spoken lines have more "
                                f"than {LONG_LINE_WORDS} words: {', '.join(long_lines[:5])}")

    walls, run_speaker, run_ids = [], None, []
    for row in [*spoken, {"speaker": None, "id": ""}]:
        if row["speaker"] == run_speaker and bark_set(row) is None:
            run_ids.append(row["id"])
            continue
        if len(run_ids) >= MONOLOGUE_RUN:
            walls.append(f"{run_ids[0]}..{run_ids[-1]} ({len(run_ids)} lines by {run_speaker})")
        run_speaker, run_ids = row["speaker"], [row["id"]]
    if walls:
        flags["flow"].append("walls of text: " + "; ".join(walls[:5]))

    sets = Counter(s for s in (bark_set(r) for r in rows) if s)
    thin = sorted(s for s, n in sets.items() if n < MIN_BARK_VARIANTS)
    if thin:
        flags["barks"].append(f"bark sets with fewer than {MIN_BARK_VARIANTS} variants: "
                              + ", ".join(thin[:8]))
    texts = Counter(" ".join(words(r["text"].lower())) for r in rows if bark_set(r))
    repeated = [t for t, n in texts.items() if n > 1 and t]
    if repeated:
        flags["barks"].append(f"{len(repeated)} bark text(s) used under more than one id")

    per_speaker: dict[str, list[int]] = defaultdict(list)
    for row in spoken:
        if row["speaker"].lower() != "player" and bark_set(row) is None:
            per_speaker[row["speaker"]].append(len(words(row["text"])))
    means = {s: statistics.mean(v) for s, v in per_speaker.items() if len(v) >= VOICE_MIN_LINES}
    spread, hints = None, []
    if len(means) >= 2:
        values = list(means.values())
        spread = (max(values) - min(values)) / max(statistics.mean(values), 1)
        if spread < VOICE_SPREAD:
            hints.append(f"voice: speakers {', '.join(sorted(means))} use the same sentence length "
                         f"(spread {spread:.2f} < {VOICE_SPREAD}): read them with the names hidden")

    choices: dict[str, list[int]] = defaultdict(list)
    for row in rows:
        if row.get("kind", "").lower() == "choice" and "." in row["id"]:
            choices[row["id"].rsplit(".", 1)[0]].append(len(row["text"]))
    lopsided = [g for g, lengths in choices.items()
                if len(lengths) > 1 and max(lengths) > CHOICE_RATIO * max(min(lengths), 1)]
    if lopsided:
        flags["choices"].append("choice options of very different length (the long one reads "
                                "as the right one): " + ", ".join(sorted(lopsided)[:5]))

    measures = {"lines": len(rows), "spoken_lines": len(spoken),
                "speakers": len({r["speaker"] for r in spoken}),
                "long_line_share": round(len(long_lines) / count, 3) if spoken else 0.0,
                "walls_of_text": len(walls), "bark_sets": len(sets),
                "thin_bark_sets": len(thin),
                "voice_spread": None if spread is None else round(spread, 3),
                "mean_words_per_speaker": {s: round(m, 1) for s, m in sorted(means.items())},
                "choice_groups": len(choices)}
    return measures, dict(flags), hints


def export(args) -> tuple[bool, str, dict, list[str]]:
    out = Path(args.out)
    writers = [w.strip() for w in args.writer.split(",") if w.strip()]
    problems, data, warnings = cold_read.export(args.tables, out, writers,
                                                args.language or brief_language())
    if problems:
        return False, f"{len(problems)} gap(s) before anyone can read it cold", data, warnings
    return True, (f"wrote {out}: {data['lines']} line(s) in {data['scenes']} scene(s) for a reader "
                  "who gets this page and nothing else"), data, warnings


def brief_language() -> str | None:
    """The language the game is written in: the first of the brief's, when there is a brief."""
    try:
        brief = json.loads(Path(".forjia/brief.json").read_text(encoding="utf-8-sig"))
        return str(brief["content"]["languages"][0])
    except (OSError, ValueError, LookupError, TypeError):
        return None


def state_of(page: str) -> Path:
    return Path(page).with_name(cold_read.STATE)


def record(args) -> tuple[bool, str, dict, list[str]]:
    raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8-sig")
    problems, data = cold_read.record(state_of(args.page), raw)
    if problems:
        return False, "the answer was not kept", {"problems": problems}, []
    left = data["open"]
    return True, (f"cold read kept; {len(left)} item(s) go back to the writer" if left else
                  "cold read kept; every line was understood"), data, left + data["notes"]


def read(args) -> tuple[bool, str, dict, list[str]]:
    found = cold_read.status(state_of(args.page))
    ok = found["state"] == "clean"
    data = {k: found[k] for k in ("state", "reader", "readings", "problems", "notes")}
    return ok, (f"{found['reader']} understood every line" if ok else
                f"the cold read is {found['state']}: {len(found['problems'])} item(s)"), data, \
        found["notes"]


def judged_text(names: list[str]) -> tuple[list[dict], list[str], str]:
    """(rows, tables, hash): the hash covers every column and the scenes, the meaning included, so
    a score belongs to the text it judged."""
    tables, _ = cold_read.tables_of(names)
    rows = [row for table in tables for row in read_table(table)]
    scenes = cold_read.scene_rows(tables)[0]
    digest = hashlib.sha256(json.dumps([rows, scenes], sort_keys=True).encode()).hexdigest()
    return rows, [t.as_posix() for t in tables], digest


def prepare(args) -> tuple[bool, str, dict, list[str]]:
    rows, tables, judged = judged_text(args.tables)
    measures, flags, hints = measure(rows)
    out = Path(args.out)
    old = {}
    if out.is_file():
        try:
            old = json.loads(out.read_text(encoding="utf-8"))
            old = old if old.get("text_sha256") == judged else {}
        except (json.JSONDecodeError, AttributeError):
            old = {}
    old_scores = old.get("scores", {})
    blank = {"score": None, "evidence": "", "gap": ""}
    scores = {d: old_scores.get(d, dict(blank)) if isinstance(old_scores.get(d), dict)
              else dict(blank) for d in DIMENSIONS}
    out.parent.mkdir(parents=True, exist_ok=True)
    beside, found, warnings = out.with_name(cold_read.COMPARISON), None, []
    try:
        found = cold_read.status(out.with_name(cold_read.STATE))
    except InputError as exc:
        warnings.append(f"no cold read yet, so `verdict` will refuse: {exc}")
    if found and found["state"] in ("open", "clean"):
        right, lines, mixed = cold_read.voices(found["answers"], found["scenes"])
        if right < cold_read.VOICES_SHARE * lines:
            flags["voice"] = [f"with the names hidden, the reader gave {right} of {lines} lines to "
                              f"who says them; not {', '.join(mixed[:5])}"]
        beside.write_text(cold_read.comparison(found), encoding="utf-8")
    elif found:
        warnings.append(f"the cold read is {found['state']}, so `verdict` will refuse: "
                        + found["problems"][0])
    warnings = [f"{d}: {msg}" for d, msgs in flags.items() for msg in msgs] + hints + warnings
    review = {"tables": tables, "text_sha256": judged,
              "measures": measures, "flags": flags, "caps": {d: CAP for d in flags},
              "hints": hints, "comparison": old.get("comparison") or {"judge": "", "different": {}},
              "scores": scores}
    out.write_text(json.dumps(review, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return True, f"measured {measures['lines']} line(s); {len(flags)} dimension(s) capped; " \
                 f"wrote {out}", {"review": str(out), "measures": measures, "flags": flags}, \
        warnings


def compared_problems(path: Path, review: dict) -> list[str]:
    """The cold read, before any score: complete, closed, of this text, and compared by a judge who
    neither wrote the text nor read it cold."""
    names = review.get("tables")
    if not isinstance(names, list) or not names:
        raise InputError(f"{path}: names no tables; run prepare first")
    if judged_text([str(n) for n in names])[2] != review.get("text_sha256"):
        return ["the text changed since `prepare`: run it again, then judge the new text"]
    try:
        found = cold_read.status(path.with_name(cold_read.STATE))
    except InputError as exc:
        return [f"no cold read: {exc}"]
    read_tables = set(found["answers"]["tables"])
    if missing := [n for n in names if n not in read_tables]:
        return [f"nobody has read {', '.join(missing)} cold: export every table of this review"]
    problems = [f"cold read: {line}" for line in found["problems"]]
    if found["state"] in ("stale", "unread"):
        return problems
    held = review.get("comparison")
    held = held if isinstance(held, dict) else {}
    judge, different = str(held.get("judge") or "").strip(), held.get("different")
    if not judge:
        problems.append("comparison: sign 'judge' once every line of comparison.md is compared")
    elif cold_read.same_person(judge, [found["reader"], *found["writers"]]):
        problems.append(f"comparison: {judge} wrote the text or read it cold; a third one judges")
    if not isinstance(different, dict):
        return [*problems, "comparison: 'different' must be an object: line id -> the difference"]
    return problems + [f"{name}: understood in another way than meant: {what}"
                       for name, what in different.items()]


def wordless(path: Path) -> bool:
    """The export beside this review found no line at all: a game whose scenes say nothing."""
    try:
        found = cold_read.status(path.with_name(cold_read.STATE))
    except InputError:
        return False
    return found["state"] == "clean" and not found["scenes"]


def verdict(args) -> tuple[bool, str, dict, list[str]]:
    path = Path(args.review)
    if wordless(path):
        return True, "no line of text in the exported tables: nothing to review", \
            {"problems": []}, []
    if not path.is_file():
        raise InputError(f"file not found: {path}")
    try:
        review = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as exc:
        raise InputError(f"{path}: not JSON ({exc})") from exc
    scores = review.get("scores") if isinstance(review, dict) else None
    if not isinstance(scores, dict):
        raise InputError(f"{path}: no scores object; run prepare first")
    # Caps come from the measured flags, never from a value the reviewer could edit.
    flags = review.get("flags") if isinstance(review.get("flags"), dict) else {}
    caps = {dim: CAP for dim in flags if dim in DIMENSIONS}
    problems = compared_problems(path, review)
    gaps, total, reached, not_applicable = [], 0, 0, 0
    for dim in DIMENSIONS:
        entry = scores.get(dim)
        if not isinstance(entry, dict):
            problems.append(f"{dim}: not scored")
            continue
        score, evidence, gap = entry.get("score"), str(entry.get("evidence") or "").strip(), \
            str(entry.get("gap") or "").strip()
        floor = max(args.floor, REQUIRED.get(dim, 0))
        if score == "n/a" and dim in REQUIRED:
            problems.append(f"{dim}: always scored, never n/a")
            continue
        if score == "n/a":
            not_applicable += 1
            if not evidence:
                problems.append(f"{dim}: n/a needs the reason in evidence")
            continue
        if isinstance(score, bool) or not isinstance(score, int) or not 0 <= score <= 4:
            problems.append(f"{dim}: score must be 0-4 or \"n/a\", got {score!r}")
            continue
        if not evidence:
            problems.append(f"{dim}: score {score} has no evidence (quote a line id or a file)")
        if score < 4 and not gap:
            problems.append(f"{dim}: score {score} must name what is missing in gap")
        if dim in caps and score > caps[dim]:
            problems.append(f"{dim}: score {score} is above the cap {caps[dim]} set by a "
                            f"measured flag; fix the flag or lower the score")
        if score < floor:
            problems.append(f"{dim}: score {score} is under the floor {floor}: "
                            f"{gap or 'rewrite this dimension'}")
        total += 4
        reached += score
        gaps.append((score, dim, gap))
    if not_applicable > MAX_NA:
        problems.append(f"{not_applicable} dimensions are n/a; at most {MAX_NA}")
    percent = round(100 * reached / total) if total else 0
    widest = [{"dimension": d, "score": s, "gap": g} for s, d, g in sorted(gaps)[:3] if s < 4]
    ok = not problems
    summary = (f"writing reaches {percent}% of the target" if ok
               else f"{len(problems)} problem(s) in the narrative review")
    return ok, summary, {"percent": percent, "widest_gaps": widest, "problems": problems}, []


def read_events(paths: list[str]) -> dict[str, list[dict]]:
    found: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            found += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            found.append(path)
        else:
            raise InputError(f"not found: {path}")
    if not found:
        raise InputError("no .jsonl bot logs found")
    runs: dict[str, list[dict]] = defaultdict(list)
    for path in found:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path}: larger than 50 MB")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            raise InputError(f"{path}: not UTF-8 text") from exc
        for number, line in enumerate(text.splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except json.JSONDecodeError as exc:
                raise InputError(f"{path}:{number}: not JSON ({exc})") from exc
            t = event.get("t") if isinstance(event, dict) else None
            if isinstance(t, bool) or not isinstance(t, int | float):
                raise InputError(f"{path}:{number}: event needs a numeric t")
            runs[f"{path}:{event.get('run', '?')}"].append(event)
    for events in runs.values():
        events.sort(key=lambda e: e["t"])
    return runs


def play_run(name: str, events: list[dict], args) -> tuple[list[str], dict]:
    problems = []
    last_heard: dict[str, float] = {}
    repeats = 0
    for event in events:
        if event.get("event") != "line" or not event.get("id"):
            continue
        line_id, t = str(event["id"]), float(event["t"])
        if line_id in last_heard and t - last_heard[line_id] < args.repeat_window:
            repeats += 1
            if repeats <= 5:
                problems.append(f"{name}: line {line_id} repeated after "
                                f"{t - last_heard[line_id]:.0f}s (window "
                                f"{args.repeat_window:g}s)")
        last_heard[line_id] = t
    start, end = float(events[0]["t"]), float(events[-1]["t"])
    control, since, longest, without = True, start, 0.0, 0.0
    active: set[str] = set()
    idle_since: float | None = start  # in control with no active objective since this time
    longest_idle = 0.0
    for event in events:
        t, kind = float(event["t"]), event.get("event")
        if kind == "control":
            player = bool(event.get("player"))
            if not control and player:
                without += t - since
                longest = max(longest, t - since)
            if control and not player:
                since = t
            control = player
        elif kind == "objective":
            objective = str(event.get("id"))
            text = str(event.get("text") or "")
            if event.get("state") == "active":
                active.add(objective)
                if not text:
                    problems.append(f"{name}: objective {objective} shown with no text")
                elif len(text) > args.max_objective_chars:
                    problems.append(f"{name}: objective {objective} text has {len(text)} "
                                    f"characters (max {args.max_objective_chars})")
            elif event.get("state") in ("done", "failed", "removed"):
                active.discard(objective)
        idle = control and not active
        if idle and idle_since is None:
            idle_since = t
        elif not idle and idle_since is not None:
            longest_idle = max(longest_idle, t - idle_since)
            idle_since = None
    if not control:
        without += end - since
        longest = max(longest, end - since)
    if idle_since is not None:
        longest_idle = max(longest_idle, end - idle_since)
    duration = max(end - start, 1e-9)
    if longest > args.max_no_control:
        problems.append(f"{name}: {longest:.0f}s without player control (max "
                        f"{args.max_no_control:g}s); split the scene with a playable beat")
    if without / duration > args.max_no_control_share:
        problems.append(f"{name}: {100 * without / duration:.0f}% of the run without control "
                        f"(max {100 * args.max_no_control_share:.0f}%)")
    if longest_idle > args.max_no_objective:
        problems.append(f"{name}: {longest_idle:.0f}s in control with no active objective (max "
                        f"{args.max_no_objective:g}s)")
    lines = sum(1 for e in events if e.get("event") == "line")
    paces = [e["wpm"] for e in events if e.get("event") == "pace"
             and isinstance(e.get("wpm"), (int, float)) and not isinstance(e["wpm"], bool)]
    if paces and max(paces) > MAX_PACE_WPM:
        problems.append(f"{name}: the bot read at {max(paces):g} words per minute; nobody reads "
                        f"over {MAX_PACE_WPM}, so its times are not a player's: play at {PACE_WPM}")
    return problems, {"lines_heard": lines, "reading_wpm": max(paces, default=None),
                      "repeats": repeats,
                      "longest_no_control_s": round(longest, 1),
                      "no_control_share": round(without / duration, 3),
                      "longest_no_objective_s": round(longest_idle, 1)}


def play(args) -> tuple[bool, str, dict, list[str]]:
    runs = read_events(args.logs)
    problems, per_run = [], {}
    for name, events in sorted(runs.items()):
        run_problems, stats = play_run(name, events, args)
        problems += run_problems
        per_run[name] = stats
    if not any(s["lines_heard"] for s in per_run.values()):
        problems.append("no line events in the logs; the harness must log every line it plays "
                        "(playthrough-bot bridge)")
    silent = [name for name, s in per_run.items() if s["lines_heard"] and not s["reading_wpm"]]
    warnings = [f"{name}: no reading pace in the log, so its times without control may be those of "
                f"a bot that skips text: log {{\"event\": \"pace\", \"wpm\": {PACE_WPM}}} and keep "
                "every line on screen that long" for name in silent]
    pace = max((s["reading_wpm"] for s in per_run.values() if s["reading_wpm"]), default=None)
    ok = not problems
    read_at = f"{pace:g} words per minute" if pace and not silent else "an unknown pace"
    summary = (f"{len(runs)} run(s): no repeated lines, control and objectives within limits, "
               f"read at {read_at}"
               if ok else f"{len(problems)} problem(s) in play")
    return ok, summary, {"runs": per_run, "problems": problems}, warnings


def emit(as_json: bool, ok: bool, summary: str, data: dict, warnings: list[str],
         code: int) -> int:
    if as_json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in data.get("problems", []) + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Have game writing read cold, measure it, check the narrative reviewer's "
                    "scores, check play logs.",
        epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    sub = parser.add_subparsers(dest="command", required=True)
    e = sub.add_parser("export", help="write the page of the cold read")
    e.add_argument("tables", nargs="+", help="CSV line tables, or folders that hold them")
    e.add_argument("--writer", required=True,
                   help="who wrote the text, comma-separated; the reader must be somebody else")
    e.add_argument("--language", help="language and regional variety (default: the brief's first)")
    e.add_argument("--out", default=f".forjia/narrative/{cold_read.EXPORT}")
    r = sub.add_parser("record", help="keep the reader's JSON answer")
    r.add_argument("page", help="the exported page")
    r.add_argument("--file", default="-", help="the answer (default: stdin)")
    c = sub.add_parser("read", help="what the cold read left open")
    c.add_argument("page", help="the exported page")
    for command in (e, r, c):
        command.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    p = sub.add_parser("prepare", help="measure line tables and write review.json")
    p.add_argument("tables", nargs="+", help="CSV line tables, or folders that hold them")
    p.add_argument("--out", default=".forjia/narrative/review.json")
    p.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    v = sub.add_parser("verdict", help="check the reviewer's scores")
    v.add_argument("review")
    v.add_argument("--floor", type=int, default=FLOOR,
                   help=f"lowest score accepted on any dimension (default {FLOOR}; sense and "
                        "language: 3 at least)")
    v.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    g = sub.add_parser("play", help="check bot logs for repeats, control and objectives")
    g.add_argument("logs", nargs="+", help="JSONL bot logs or folders of them")
    g.add_argument("--repeat-window", type=float, default=REPEAT_WINDOW_S)
    g.add_argument("--max-no-control", type=float, default=MAX_NO_CONTROL_S)
    g.add_argument("--max-no-control-share", type=float, default=MAX_NO_CONTROL_SHARE)
    g.add_argument("--max-no-objective", type=float, default=MAX_NO_OBJECTIVE_S)
    g.add_argument("--max-objective-chars", type=int, default=MAX_OBJECTIVE_CHARS)
    g.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    handler = {"export": export, "record": record, "read": read, "prepare": prepare,
               "verdict": verdict, "play": play}[args.command]
    try:
        ok, summary, data, warnings = handler(args)
    except InputError as exc:
        return emit(args.json, False, str(exc), {}, [], 2)
    return emit(args.json, ok, summary, data, warnings, 0 if ok else 1)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
