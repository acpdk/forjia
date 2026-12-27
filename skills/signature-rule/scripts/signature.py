#!/usr/bin/env python3
"""Check that the one new rule of a game is played, not only told: card, levels, play.

A rule can live in the pitch and never reach the hands of the player. These checks follow it from
paper to play.

Subcommands (each prints one JSON object with --json):
  card FILE [--scope S] [--mechanics SHEET] [--brief BRIEF] [--judged]
        docs/signature-rule.json is complete: the habit it doubts, the decision it makes the
        player take, enough consequences for the scope, a reversal, the mechanics that are the
        rule, and what each domain does for it. --mechanics: at least one of those mechanics is
        core in docs/mechanics.json. --judged: somebody else wrote the verdict, and it says the
        game is not the same without the rule. --brief: a plain genre game is what the person asked
  levels FILE PROGRESSION
        every level that is not a rest or a story names in `rule` the consequences it plays; no
        two such levels in a row play the same ones, every consequence has a level, and the
        reversal comes in the second half
  play FILE --on LOGS... [--off LOGS...] [--greybox | --levels PROGRESSION]
        bot logs: every consequence logged a {"event": "rule", "id": <consequence id>}. --greybox:
        two are enough, no level is built yet. --levels: only those of the levels played, for a
        game whose first levels are built. --off: the
        same routes played with the rule switched off log no such event, and at least half of
        them end or go differently. Runs are paired by the `level` of `run_start`; a route with
        the rule off has the level `off.<level>`

A game whose person asked for the plain genre has {"none": "<their words>"} and passes every check;
with --brief, only when the brief says so too (`soul.odd_rule` none, or no `soul`).

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from collections import defaultdict
from pathlib import Path

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8")

MAX_BYTES = 50_000_000
MIN_WORDS = 5
# Common practice: a rule that gives fewer than this is spent before the game of that size ends.
CONSEQUENCES = {"jam": 3, "indie": 5, "aa": 7, "aaa": 9}
SERVES = ("levels", "camera", "look", "sound", "story", "ui")
GREYBOX = 2  # consequences met before any level exists: the rule and what follows from it
MIN_SERVES = 3  # domains that work for the rule, levels always among them
SAME_TEXT = 0.8  # share of words two fields may have in common before one is a copy
MOMENTS = 2  # states of the rule a capture must tell apart: with one, nothing is compared
QUIET = {"rest", "story"}
OFF = "off."
TOLD = {"success", "fail", "choice", "progress", "context", "stuck"}  # what a run went through
SHARE = 0.5  # of the paired routes that must change without the rule
ID = re.compile(r"^[a-z0-9][a-z0-9_.-]*$")


class InputError(Exception):
    pass


def words(value) -> list[str]:
    return re.findall(r"\w+", value.lower()) if isinstance(value, str) else []


def says(value, least: int = MIN_WORDS) -> bool:
    return len(words(value)) >= least and not str(value).strip().startswith("<")


def rows(value) -> list[dict]:
    return [row for row in value if isinstance(row, dict)] if isinstance(value, list) else []


def part(data: dict, key: str) -> dict:
    return data[key] if isinstance(data.get(key), dict) else {}


def read_json(path: Path, what: str) -> dict:
    try:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path} is too large for {what}")
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise InputError(f"{path}: cannot read {what}: {error}") from None
    if not isinstance(data, dict):
        raise InputError(f"{path}: {what} must be a JSON object")
    return data


def plain_genre(data: dict) -> bool:
    return says(data.get("none"), 3)


def refused_none(brief: dict) -> list[str]:
    """Only the person gives up the rule of their game."""
    if "soul" not in brief or str(part(brief, "soul").get("odd_rule")).strip().lower() == "none":
        return []
    return ["'none' is for a person who asked for the plain genre; the brief's soul.odd_rule holds "
            "a rule: write the file from it"]


def ids(data: dict) -> list[str]:
    return [c["id"] for c in rows(data.get("consequences")) if isinstance(c.get("id"), str)]


# ---------------------------------------------------------------- card


def copies(texts: dict[str, str]) -> list[str]:
    """The names of the fields that say what an earlier field said, in the same words."""
    seen, found = [], []
    for name, value in texts.items():
        mine = set(words(value))
        if any(mine and len(mine & other) >= SAME_TEXT * max(len(mine), len(other))
               for other in seen):
            found.append(name)
        elif mine:
            seen.append(mine)
    return found


def decision_problems(decision: dict) -> list[str]:
    found = [] if says(decision.get("when")) else [
        "'decision.when' must say at which moment the rule makes the player choose"]
    options = [o for o in rows(decision.get("options"))
               if all(says(o.get(k), 2) for k in ("do", "gives", "costs"))]
    if len(options) < 2 or copies({str(i): o["do"] for i, o in enumerate(options)}):
        found.append("'decision.options' needs two or more different things to 'do', each with "
                     "what it 'gives' and 'costs': with one, the rule plays itself")
    return found


def consequence_problems(data: dict, scope: str) -> list[str]:
    listed, found = rows(data.get("consequences")), []
    good = [c for c in listed if isinstance(c.get("id"), str) and ID.match(c["id"])
            and says(c.get("because")) and says(c.get("play"))]
    if len(good) != len(listed) or len({c["id"] for c in good}) != len(good):
        found.append("every consequence needs its own 'id' (lowercase, no spaces), 'because' and "
                     "'play'")
    if len(good) < CONSEQUENCES[scope]:
        found.append(f"{len(good)} consequence(s); a game of scope {scope} needs "
                     f"{CONSEQUENCES[scope]}. When they do not come, the rule is too small: go "
                     "back to the idea")
    found += [f"consequence '{name}' plays the same as an earlier one"
              for name in copies({c["id"]: c["play"] for c in good})]
    reversal = part(data, "reversal")
    if reversal.get("consequence") not in ids(data) or not says(reversal.get("moment")):
        found.append("'reversal' needs the id of a 'consequence' and the 'moment' when the rule "
                     "the player trusts surprises them")
    return found


def serve_problems(serves: dict) -> list[str]:
    found = [f"'serves.{k}' must be a sentence, or {{\"unused\": <reason>}}" for k in SERVES
             if not says(serves.get(k)) and not says(part(serves, k).get("unused"), 3)]
    used = [k for k in SERVES if says(serves.get(k))]
    if "levels" not in used or len(used) < MIN_SERVES:
        found.append(f"at least {MIN_SERVES} domains must work for the rule, levels among them; "
                     f"now {', '.join(used) or 'none'}")
    if same := copies({k: serves[k] for k in used}):
        found.append(f"'serves': {', '.join(same)} repeat another domain")
    return found


def verdict_problems(data: dict) -> list[str]:
    verdict, found = part(data, "verdict"), []
    author, judge = words(data.get("author")), words(data.get("judge"))
    if not author or not judge or author == judge:
        found.append("'author' and 'judge' must name two different agents")
    if not says(verdict.get("left")) or verdict.get("same_game") is not False:
        found.append("'verdict' must say what is 'left' to play without the rule and that it is "
                     "not the 'same_game': when it is, the rule is a decoration")
    if verdict.get("holds_together") is not True:
        found.append("'verdict.holds_together' must be true: place, hero, rule and goal need each "
                     "other")
    if not says(verdict.get("closest_game"), 1) or not says(verdict.get("only_here")) or not (
            str(verdict.get("source")).startswith("https://")
            or says(verdict.get("unchecked"), 3)):
        found.append("'verdict' needs the 'closest_game', what the player decides 'only_here', and "
                     "the https:// 'source' about that game ('unchecked' with the reason when the "
                     "network is off)")
    return found


def card(data: dict, scope: str | None, sheet: dict | None, judged: bool) -> list[str]:
    scope = scope or data.get("scope")
    if scope not in CONSEQUENCES:
        return [f"'scope' must be one of {', '.join(CONSEQUENCES)}"]
    habit, keeps = part(data, "habit"), data.get("keeps")
    found = [] if says(data.get("rule")) else ["'rule' must be one sentence"]
    if not all(says(habit.get(k), 3) for k in ("does", "why", "now")):
        found.append("'habit' needs what games of this kind do ('does'), 'why' they do it and what "
                     "doubting it opens 'now'")
    if not isinstance(keeps, list) or len([k for k in keeps if says(k, 1)]) < 2:
        found.append("'keeps' needs two or more things players already know: a game that is new in "
                     "everything is not understood")
    found += decision_problems(part(data, "decision")) + consequence_problems(data, scope)
    found += serve_problems(part(data, "serves"))
    named = [m for m in data.get("mechanics") or [] if says(m, 1)] \
        if isinstance(data.get("mechanics"), list) else []
    if not named:
        found.append("'mechanics' must name the mechanics that are this rule")
    if sheet is not None:
        core = {m.get("id") for m in rows(sheet.get("mechanics")) if m.get("core") is True}
        known = {m.get("id") for m in rows(sheet.get("mechanics"))}
        found += [f"mechanic '{m}' is not in the mechanics sheet" for m in named if m not in known]
        if not core & set(named):
            found.append("no core mechanic of the sheet is this rule: what the player does most is "
                         "still the genre's")
    if not says(data.get("off"), 1):
        found.append("'off' must say how a test starts the game without the rule")
    return found + (verdict_problems(data) if judged else [])


# ---------------------------------------------------------------- levels


def levels(data: dict, progression: dict) -> list[str]:
    known, played, before = ids(data), {}, None
    listed = rows(progression.get("levels"))
    if not listed:
        raise InputError("the progression needs a non-empty 'levels' list")
    found = []
    for index, level in enumerate(listed):
        name = level.get("id", index + 1)
        named = level.get("rule") if isinstance(level.get("rule"), list) else []
        for wrong in [n for n in named if n not in known]:
            found.append(f"level '{name}': '{wrong}' is not a consequence of the rule")
        named = [n for n in named if n in known]
        for one in named:
            played.setdefault(one, []).append(index)
        if level.get("purpose") in QUIET:
            continue
        if not named:
            found.append(f"level '{name}': 'rule' must list the consequences of the rule it plays; "
                         "without one it is a level of any other game")
        elif set(named) == before:
            found.append(f"level '{name}': plays the same consequences as the level before it; "
                         "more enemies, size or speed do not develop a rule")
        before = set(named)
    found += [f"consequence '{one}' has no level" for one in known if one not in played]
    turn = part(data, "reversal").get("consequence")
    if turn in played and len(listed) > 1 and max(played[turn]) < len(listed) // 2:
        found.append(f"the reversal '{turn}' is over before the second half: the player must trust "
                     "the rule first")
    return found


# ---------------------------------------------------------------- seen


def seen(sheet: dict, root: Path, judged: bool) -> list[str]:
    """The captures show the rule. Only the judge's half says whether a stranger read it there."""
    listed = rows(sheet.get("moments"))
    good = [m for m in listed if isinstance(m.get("capture"), str) and says(m.get("shows"))]
    found = []
    if len(good) != len(listed) or len(good) < MOMENTS:
        found.append(f"'moments' needs {MOMENTS} or more states of the rule, each with its "
                     "'capture' and what it 'shows' the player")
    found += [f"'{m['capture']}' shows the same as an earlier one: take another state of the rule"
              for m in (good[int(i)] for i in copies({str(i): m["shows"]
                                                      for i, m in enumerate(good)}))]
    pictures = {}
    for name in dict.fromkeys(m["capture"] for m in good):
        path = root / name
        if not path.is_file():
            found.append(f"'{name}' is missing")
        elif path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path} is too large for a capture")
        else:
            pictures[name] = path.read_bytes()
    if len(set(pictures.values())) < len(pictures) or len({m["capture"] for m in good}) < len(good):
        found.append("two moments have the same picture: the look does not change with the rule")
    if not judged:
        return found
    maker, judge = words(sheet.get("author")), words(sheet.get("judge"))
    if not maker or not judge or maker == judge:
        found.append("'author' and 'judge' must name two different agents")
    for m in good:
        if not says(m.get("read")) or not says(m.get("told_by"), 2):
            found.append(f"'{m['capture']}': the judge writes what it 'read' there and the part of "
                         "the picture it was 'told_by'")
        elif words(m["read"]) == words(m["shows"]):
            found.append(f"'{m['capture']}': 'read' is a copy of 'shows': read the picture first")
        if m.get("same") is not True:
            found.append(f"'{m['capture']}': a stranger does not read the rule in it: change the "
                         "look, never the text")
    return found


# ---------------------------------------------------------------- play


def read_runs(paths: list[str]) -> list[list[dict]]:
    files = []
    for path in map(Path, paths):
        if not path.exists():
            raise InputError(f"not found: {path}")
        files += sorted(path.rglob("*.jsonl")) if path.is_dir() else [path]
    if not files:
        raise InputError("no .jsonl bot logs found")
    runs = []
    for path in files:
        if path.stat().st_size > MAX_BYTES:
            raise InputError(f"{path}: larger than 50 MB")
        found = defaultdict(list)
        try:
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                if line.strip():
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        raise InputError(f"{path}:{number}: an event must be a JSON object")
                    found[str(event.get("run"))].append(event)
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
            raise InputError(f"{path}: not a bot log: {error}") from None
        runs += found.values()
    return runs


def level_of(run: list[dict]) -> str:
    return next((str(e.get("level")) for e in run if e.get("event") == "run_start"), "None")


def story(run: list[dict]) -> str:
    """What happened in a run, in order and without times: two equal ones were the same play."""
    told = [[e["event"], *(e.get(k) for k in ("what", "group", "option", "id", "where"))]
            for e in run if e.get("event") in TOLD]
    ends = [e.get("result") for e in run if e.get("event") == "run_end"]
    return json.dumps([told, ends], sort_keys=True)


def met_problems(data: dict, runs: list[list[dict]], greybox: bool,
                 progression: dict | None) -> list[str]:
    met = {e.get("id") for run in runs for e in run if e.get("event") == "rule"}
    if greybox:
        there = len(met & set(ids(data)))
        return [] if there >= GREYBOX else [
            f"{there} consequence(s) of the rule happened in the greybox, {GREYBOX} needed: build "
            "the rule and what follows from it before anything else"]
    owed = ids(data)
    if progression is not None:
        played = {level_of(run) for run in runs}
        there = [n for level in rows(progression.get("levels")) if level.get("id") in played
                 and isinstance(level.get("rule"), list) for n in level["rule"]]
        owed = [one for one in owed if one in there]
        if not owed:
            return ["no level played names a consequence in its `rule`"]
    return [f"consequence '{one}' never happened in play: no run logged "
            f"{{\"event\": \"rule\", \"id\": \"{one}\"}}" for one in owed if one not in met]


def play(data: dict, on: list[list[dict]], off: list[list[dict]] | None, greybox: bool = False,
         progression: dict | None = None) -> tuple[list[str], dict]:
    on = [run for run in on if not level_of(run).startswith(OFF)]
    found, facts = met_problems(data, on, greybox, progression), {"runs": len(on)}
    if off is None:
        return found, facts
    off = [run for run in off if level_of(run).startswith(OFF)]
    with_rule = defaultdict(set)
    for run in on:
        with_rule[level_of(run)].add(story(run))
    pairs = [(level_of(run), story(run)) for run in off if level_of(run)[len(OFF):] in with_rule]
    if not pairs:
        return [*found, "no route was played both ways: copy a route, give it the level "
                f"`{OFF}<level>` and the start of 'off', and play it"], facts
    found += [f"'{level_of(run)}' logged a rule event: the rule was not switched off"
              for run in off if any(e.get("event") == "rule" for e in run)]
    same = sorted({name for name, told in pairs if told in with_rule[name[len(OFF):]]})
    names = {name for name, _ in pairs}
    facts |= {"played_both_ways": len(names), "same_without_the_rule": same}
    if len(names) - len(same) < SHARE * len(names):
        found.append(f"{len(same)} of {len(names)} routes go exactly the same without the rule "
                     f"({', '.join(same)}): it decorates the game. Make the player need it, or go "
                     "back to the idea")
    return found, facts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0],
                                     epilog="Exit codes: 0 pass, 1 problems, 2 bad input.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, about in (("card", "check the rule on paper"),
                        ("levels", "check that the levels develop it"),
                        ("seen", "check that captures show it without words"),
                        ("play", "check in bot logs that it is played, and that it matters")):
        command = commands.add_parser(name, help=about)
        command.add_argument("file", help="docs/signature-rule.json")
        command.add_argument("--json", action="store_true", help="print one JSON object")
        if name == "card":
            command.add_argument("--scope", choices=CONSEQUENCES)
            command.add_argument("--mechanics", help="docs/mechanics.json")
            command.add_argument("--brief", help=".forjia/brief.json")
            command.add_argument("--judged", action="store_true")
        elif name == "levels":
            command.add_argument("progression", help="docs/levels/progression.json")
        elif name == "seen":
            command.add_argument("sheet", help=".forjia/soul/rule-seen.json")
            command.add_argument("--root", default=".", help="the project, where captures start")
            how = command.add_mutually_exclusive_group()
            how.add_argument("--judged", action="store_true")
            how.add_argument("--blind", action="store_true",
                             help="only list the captures, for the judge to read first")
        else:
            command.add_argument("--on", nargs="+", required=True, help="bot logs or folders")
            command.add_argument("--off", nargs="+", help="logs of the same routes, rule off")
            how = command.add_mutually_exclusive_group()
            how.add_argument("--greybox", action="store_true")
            how.add_argument("--levels", help="docs/levels/progression.json")
    args = parser.parse_args(argv)
    facts: dict = {}
    try:
        data = read_json(Path(args.file), "the signature rule")
        if plain_genre(data):
            brief = getattr(args, "brief", None)
            found = refused_none(read_json(Path(brief), "the brief")) if brief else []
        elif args.command == "card":
            sheet = read_json(Path(args.mechanics), "the mechanics sheet") if args.mechanics \
                else None
            found = card(data, args.scope, sheet, args.judged)
        elif args.command == "levels":
            found = levels(data, read_json(Path(args.progression), "the progression"))
        elif args.command == "seen":
            unused = says(part(part(data, "serves"), "look").get("unused"), 3)
            sheet = {} if unused else read_json(Path(args.sheet), "the captures' file")
            found = []
            if args.blind:
                facts = {"captures": [m.get("capture") for m in rows(sheet.get("moments"))]}
            elif not unused:
                found = seen(sheet, Path(args.root), args.judged)
        else:
            found, facts = play(data, read_runs(args.on),
                                read_runs(args.off) if args.off else None, args.greybox,
                                read_json(Path(args.levels), "the progression")
                                if args.levels else None)
    except InputError as error:
        print(json.dumps({"ok": False, "summary": str(error), "data": {}, "warnings": [],
                          "next": None}) if args.json else f"error: {error}")
        return 2
    summary = f"{len(found)} problem(s) with the signature rule." if found else (
        "The person asked for the plain genre: no rule to check." if plain_genre(data) else
        "Read each capture before you open the file." if "captures" in facts else
        f"The signature rule passes ({args.command}).")
    if args.json:
        print(json.dumps({"ok": not found, "summary": summary, "data": {**facts, "problems": found},
                          "warnings": [], "next": None}, ensure_ascii=False))
    else:
        print(summary)
        for name in facts.get("captures", []):
            print(f"  capture: {name}")
        for line in found:
            print(f"  problem: {line}")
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
