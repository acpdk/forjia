#!/usr/bin/env python3
"""Check that the game has music and sound everywhere it should, and that the player hears it.

The audio map (docs/audio-map.json, written by the audio direction) says which music plays in
each game state and which sound each game event makes:

  {"states": [
     {"state": "title", "kind": "title", "music": "audio/music/mus_title.ogg",
      "instruments": ["celesta", "nylon guitar"]},
     {"state": "level-01", "kind": "play", "music": "audio/music/mus_level_01.ogg",
      "instruments": ["nylon guitar", "fog horn"]},
     {"state": "ending", "kind": "ending", "silence": "the lamp goes out; the bible's silence"}],
   "events": [{"event": "jump", "sound": "audio/sfx/sfx_jump.wav"},
              {"event": "step", "sound": "audio/sfx/sfx_step_01.wav",
               "variations": ["audio/sfx/sfx_step_02.wav", "audio/sfx/sfx_step_03.wav"]}]}
`variations` lists the other takes the game picks from for the same event, when it has them. A
sound file under any other key is a problem, because no check would read it.

Subcommands (each prints one JSON object with --json):
  plan MAP [--bible F] [--levels F]   the map is complete: a title, play and ending state; every
                                      level of the progression has a state; music on title and
                                      play states (silence only with a reason, one state or a
                                      quarter at most); every event has a sound; every game state
                                      that docs/completion.json of --root names (start, lose,
                                      after each ending) is in the map; with --bible, every
                                      instrument is on the style bible's "Instruments:" line
                                      (--built: the game is being built, so the rules an audio
                                      map made with an older ForjIA never met are listed in
                                      'later' and only warn; the delivery gate has no --built)
  files MAP [--root DIR] [--only K]   every music and sound file exists, is audio and is not
                                      silent, and music lasts long enough (K: music or sfx).
                                      OGG, MP3, FLAC and 24-bit WAV are measured with ffmpeg;
                                      without it they are named in a warning
  play MAP LOG... [--only K]          bot logs (JSONL from the playtest harness) prove it is
                                      heard: every state was visited, each non-silent state
                                      started its music within a few seconds and never went
                                      quiet for long, and every event played its sound

Bot log events the harness writes (other events are ignored):
  {"run": "r1", "t": 0.0, "event": "state", "state": "title"}
  {"run": "r1", "t": 0.4, "event": "audio", "kind": "music", "file": "mus_title.ogg",
   "playing": true}
  {"run": "r1", "t": 3.1, "event": "audio", "kind": "sfx", "file": "sfx_jump.wav",
   "trigger": "jump"}
Music plays in real time. A browser run that `forjia play run` played on its fast clock
(`clock.pace` is `fast` in the result.json beside the log) proves states and sounds, not music that
seems late, stopped or of the state before: a run in real time ("sound": true in its route) has to
visit that state.
Files compare by name without folder or extension, so an engine's imported path matches.
A state may list the menu screens it plays under ("screens": ["main_menu"]): release-checklist's
delivery gate needs a state with music for every title, main menu, pause (or a reasoned
silence), game over and results screen of docs/menu-flow.json.

A pause or results screen over a level usually leaves the level's music playing, lower or muffled:
give such a state `"music": "keep"`. It passes while any music goes on; title, play and ending
states name their own file.

A person may ask for a game with no music or no sound effects. `plan` reads that from the
project (--root): .forjia/brief.json with `content.music` or `content.sfx` false and a `settled`
entry that quotes the person, or, with no brief, game.yaml with `music: false` or `sfx: false`
and their words in `left_out_asked`. Then every state is silent with a reason, or `events` is
empty. Without the person's words, music and sound are required.

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from pathlib import Path

from sound_files import file_problems
from sound_map import InputError, load_map
from sound_plan import bible_instruments, later_problems, left_out, level_ids, plan_problems
from sound_runs import play_problems, read_logs


def emit(args, ok: bool, summary: str, data: dict, warnings: list[str]) -> int:
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": data,
                          "warnings": warnings, "next": None}, ensure_ascii=False))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for problem in data.get("problems", []):
            print(f"  - {problem}")
        for line in warnings:
            print(f"  warning: {line}")
    return 0 if ok else 1


def run(args) -> int:
    data, warnings = load_map(Path(args.map)), []
    later: list[str] = []
    if args.command == "plan":
        instruments = bible_instruments(Path(args.bible)) if args.bible else None
        levels = level_ids(Path(args.levels)) if args.levels else []
        problems = plan_problems(data, instruments, levels, left_out(Path(args.root)))
        later = later_problems(data, Path(args.root))
        problems += [] if args.built else later
        warnings += later if args.built else []
        what = f"{len(data['states'])} state(s), {len(data['events'])} event(s)"
    elif args.command == "files":
        problems, unmeasured = file_problems(data, Path(args.root), args.only)
        if unmeasured:
            warnings.append(f"length and silence not measured in {len(unmeasured)} file(s), "
                            "because ffmpeg is not installed (tool-setup): "
                            + ", ".join(unmeasured))
        what = "every file present and audible" if not problems else "file problems"
    else:
        runs, fast_runs = read_logs([Path(p) for p in args.logs])
        problems = play_problems(data, runs, args.only, fast_runs)
        what = f"{len(runs)} bot run(s)"
    summary = f"{what}: " + ("pass" if not problems else f"{len(problems)} problem(s)")
    return emit(args, not problems, summary, {"problems": problems, **(
        {"later": later} if later and args.built else {})}, warnings)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = root.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="check the audio map is complete")
    plan.add_argument("map")
    plan.add_argument("--bible", help="docs/style-bible.md: instruments must be on its list")
    plan.add_argument("--levels", help="docs/levels/progression.json: every level has a state")
    plan.add_argument("--root", default=".", help="project folder: its brief or game.yaml says "
                      "whether the person asked for no music or no sound effects, "
                      "and its docs/completion.json which states it must hold")
    plan.add_argument("--built", action="store_true",
                      help="the game is already being built: newer rules only warn, in 'later'")
    files = sub.add_parser("files", help="check every mapped file exists and is audio")
    files.add_argument("map")
    files.add_argument("--root", default=".", help="folder the map's paths are relative to")
    files.add_argument("--only", choices=("music", "sfx"))
    play = sub.add_parser("play", help="check bot logs prove the audio is heard")
    play.add_argument("map")
    play.add_argument("logs", nargs="+")
    play.add_argument("--only", choices=("music", "sfx"))
    for cmd in (plan, files, play):
        cmd.add_argument("--json", action="store_true")
    return root


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        return run(args)
    except InputError as exc:
        if args.json:
            print(json.dumps({"ok": False, "summary": f"bad input: {exc}", "data": {},
                              "warnings": [], "next": None}))
        else:
            print(f"bad input: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"line {frame.lineno} of {Path(frame.filename).name}"
        said = f"bad input: {type(exc).__name__}: {exc} ({where})"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
