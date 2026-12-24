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
import array
import json
import re
import shutil
import subprocess
import sys
import traceback
import wave
from pathlib import Path, PurePosixPath

KINDS = ("title", "play", "menu", "cutscene", "ending", "other")
REQUIRED_KINDS = ("title", "play", "ending")
NEVER_SILENT = ("title", "play")
MAX_SILENT_SHARE = 0.25  # silent on purpose: one state, or a quarter of them; common practice
MIN_MUSIC_S = 8.0  # a music file shorter than this is a jingle, not a cue; common practice
SILENT_PEAK = 0.01  # a file whose peak stays under this share of full scale is silence
START_WITHIN_S = 3.0  # music must start this soon after a state begins; common practice
GAP_S = 3.0  # music stopped this long inside a non-silent state is a gap; common practice
SOUND_PARTS = ("music", "sfx")
KEEP = "keep"  # as `music`: the music of the state before goes on
CONTRACT = "docs/completion.json"
PROBE_RATE = 48000  # Hz, stereo: how ffmpeg hands over a compressed file to measure
PROBE_TIMEOUT_S = 120
PERSON_SAID = ("said", "asked")  # leaving sound out is never inferred or delegated
AUDIO_MAGIC = {b"RIFF": "wav", b"OggS": "ogg", b"fLaC": "flac", b"ID3": "mp3"}
SOUND_FILE_RE = re.compile(r"\.(?:wav|ogg|mp3|flac|opus|m4a|webm)$", re.IGNORECASE)
INSTRUMENTS_RE = re.compile(r"^\s*(?:[-*]\s+)?\**instruments\**\s*:\s*(.+)$", re.IGNORECASE)


class InputError(Exception):
    pass


def read_json(path: Path, what: str):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise InputError(f"{what} not found: {path}") from exc
    except (OSError, UnicodeDecodeError, ValueError) as exc:
        raise InputError(f"{what} is not valid JSON: {path}: {exc}") from exc


def left_out(root: Path) -> frozenset[str]:
    """"music" and "sfx" when the person asked, in quoted words, for a game without them."""
    brief = root / ".forjia/brief.json"
    if brief.is_file():
        data = read_json(brief, "brief")
        data = data if isinstance(data, dict) else {}
        content, settled = (data.get(k) if isinstance(data.get(k), dict) else {}
                            for k in ("content", "settled"))
        found = set()
        for part in SOUND_PARTS:
            source = settled.get(part) if isinstance(settled.get(part), dict) else {}
            words = source.get("words")
            if content.get(part) is False and source.get("from") in PERSON_SAID \
                    and isinstance(words, str) and words.strip():
                found.add(part)
        return frozenset(found)
    game = root / "game.yaml"
    lines = game.read_text(encoding="utf-8", errors="replace") if game.is_file() else ""
    if not re.search(r"^\s+left_out_asked\s*:\s*['\"]?\w", lines, re.MULTILINE):
        return frozenset()
    return frozenset(p for p in SOUND_PARTS
                     if re.search(rf"^\s+{p}\s*:\s*false\s*(?:#.*)?$", lines, re.MULTILINE))


def stem(path: str) -> str:
    return PurePosixPath(str(path).replace("\\", "/")).stem.casefold()


def load_map(path: Path) -> dict:
    data = read_json(path, "audio map")
    if not isinstance(data, dict) or not isinstance(data.get("states"), list) \
            or not isinstance(data.get("events"), list):
        raise InputError("the audio map needs a 'states' list and an 'events' list")
    for index, entry in enumerate(data["states"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("state"), str):
            raise InputError(f"states[{index}] needs a 'state' name")
    for index, entry in enumerate(data["events"]):
        if not isinstance(entry, dict) or not isinstance(entry.get("event"), str):
            raise InputError(f"events[{index}] needs an 'event' name")
    return data


def bible_instruments(path: Path) -> set[str]:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError(f"cannot read the style bible {path}: {exc}") from exc
    for line in lines:
        match = INSTRUMENTS_RE.match(line)
        if match:
            return {i.strip().strip("`*").casefold() for i in match.group(1).split(",")
                    if i.strip()}
    raise InputError(f"{path} has no 'Instruments:' line in its Music section")


def level_ids(path: Path) -> list[str]:
    data = read_json(path, "level progression")
    levels = data.get("levels") if isinstance(data, dict) else None
    if not isinstance(levels, list):
        raise InputError(f"{path} needs a 'levels' list")
    return [str(level.get("id")) for level in levels if isinstance(level, dict) and level.get("id")]


def contract_problems(data: dict, root: Path) -> list[str]:
    """Game states that docs/completion.json names and the map leaves without music or silence."""
    if not (root / CONTRACT).is_file():
        return []
    contract = read_json(root / CONTRACT, "completion contract")
    if not isinstance(contract, dict):
        raise InputError(f"{root / CONTRACT} must be a JSON object")
    named = {"starts_at": contract.get("starts_at")}
    lose = contract.get("lose")
    named["lose.screen"] = lose.get("screen") if isinstance(lose, dict) else None
    endings = contract.get("endings")
    for index, ending in enumerate(endings if isinstance(endings, list) else []):
        named[f"endings[{index}].after"] = ending.get("after") if isinstance(ending, dict) else None
    known = {name for entry in data["states"] for name in (entry["state"], *screens_of(entry))}
    return [f"state {name}: {CONTRACT} names it in {key} and the audio map has no such state (or "
            "a state with it in 'screens')" for key, name in named.items()
            if isinstance(name, str) and name.strip() and name not in known]


def screens_of(entry: dict) -> list[str]:
    screens = entry.get("screens")
    return [str(s) for s in screens] if isinstance(screens, list) else []


def takes_of(entry: dict) -> list[str]:
    """Every file an event may play: its sound, then its variations."""
    more = entry.get("variations")
    return [str(f) for f in (entry.get("sound"), *(more if isinstance(more, list) else [])) if f]


def unread_files(data: dict) -> list[str]:
    """Sound files under a key nothing here reads: the game may play them, and no check would."""
    found = []
    for kind, read in (("states", ("music",)), ("events", ("sound", "variations"))):
        for entry in data[kind]:
            name = entry[kind[:-1]]
            for key, value in entry.items():
                parts = value if isinstance(value, list) else [value]
                if key not in read and any(isinstance(v, str) and SOUND_FILE_RE.search(v)
                                           for v in parts):
                    found.append(f"{kind[:-1]} {name}: '{key}' names sound files and is not read; "
                                 f"list them under '{read[-1]}'")
    return found


def later_problems(data: dict, root: Path) -> list[str]:
    """The rules newer than some maps: `--built` turns them into warnings. A new rule for the plan
    goes here, or the flow locks the code of every game that is already being built."""
    problems = unread_files(data) + contract_problems(data, root)
    for entry in data["events"]:
        more = entry.get("variations")
        if more is not None and not (isinstance(more, list) and more
                                     and all(isinstance(f, str) and f for f in more)):
            problems.append(f"event {entry['event']}: 'variations' must list the files of its "
                            "other takes")
        elif len(set(takes_of(entry))) < len(takes_of(entry)):
            problems.append(f"event {entry['event']}: a take is listed twice")
    return problems


def plan_problems(data: dict, instruments: set[str] | None, levels: list[str],
                  without: frozenset[str] = frozenset()) -> list[str]:
    problems: list[str] = []
    states = data["states"]
    names = [s["state"] for s in states]
    for name in sorted({n for n in names if names.count(n) > 1}):
        problems.append(f"state {name}: listed twice")
    for entry in states:
        label, kind = f"state {entry['state']}", entry.get("kind")
        if kind not in KINDS:
            problems.append(f"{label}: kind must be one of {', '.join(KINDS)}")
        music, silence = entry.get("music"), entry.get("silence")
        if bool(music) == bool(silence):
            problems.append(f"{label}: give either 'music' (a file) or 'silence' (the reason), "
                            "not both and not neither")
        if music == KEEP and kind in (*NEVER_SILENT, "ending"):
            problems.append(f"{label}: a {kind} state names its own music, not '{KEEP}'")
        if music and "music" in without:
            problems.append(f"{label}: the person asked for no music; give 'silence' instead")
        if silence and kind in NEVER_SILENT and "music" not in without:
            problems.append(f"{label}: a {kind} state always has music")
        if music and instruments is not None:
            used = entry.get("instruments")
            if not isinstance(used, list) or not used:
                problems.append(f"{label}: list the 'instruments' the cue uses")
            else:
                strange = [i for i in used if str(i).strip().casefold() not in instruments]
                if strange:
                    problems.append(f"{label}: {', '.join(map(str, strange))} not in the style "
                                    "bible's instruments; the music would not sound like one game")
    kinds = {s.get("kind") for s in states}
    for kind in REQUIRED_KINDS:
        if kind not in kinds:
            problems.append(f"no {kind} state: the game has a title, play and an ending, and "
                            "each needs its music or a reasoned silence")
    silent = sum(bool(s.get("silence")) for s in states)
    if "music" not in without and silent > max(1, int(len(states) * MAX_SILENT_SHARE)):
        problems.append(f"{silent} of {len(states)} states are silent; at most one, or "
                        f"{int(MAX_SILENT_SHARE * 100)}% of the states, may be")
    for level in levels:
        if level not in names:
            problems.append(f"level {level} has no state in the audio map")
    if "sfx" in without:
        return problems + ["the person asked for no sound effects: leave 'events' empty"
                           for _ in data["events"][:1]]
    if not data["events"]:
        problems.append("no events: every player action, hit and UI event needs a sound")
    for entry in data["events"]:
        if not entry.get("sound"):
            problems.append(f"event {entry['event']}: needs a 'sound' file")
    return problems


def pcm_peak(raw: bytes) -> float:
    samples = array.array("h", raw[:len(raw) // 2 * 2])
    if sys.byteorder == "big":
        samples.byteswap()
    return max(max(samples), -min(samples)) / 32768 if samples else 0.0


def decoded_facts(path: Path) -> tuple[float, float] | None:
    """Seconds and peak of any audio file ffmpeg reads; None when this computer has no ffmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        return None
    try:
        done = subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-i", str(path), "-vn", "-ac",
                               "2", "-ar", str(PROBE_RATE), "-f", "s16le", "-"],
                              capture_output=True, timeout=PROBE_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"ffmpeg did not finish: {exc}") from exc
    if done.returncode or not done.stdout:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ValueError(said[-1] if said else "no sound in it")
    return len(done.stdout) / 4 / PROBE_RATE, pcm_peak(done.stdout)


def wav_facts(path: Path) -> tuple[float, float] | None:
    with wave.open(str(path), "rb") as audio:
        frames, rate, width = audio.getnframes(), audio.getframerate(), audio.getsampwidth()
        raw = audio.readframes(frames)
    return (frames / rate, pcm_peak(raw)) if width == 2 else decoded_facts(path)


def file_problems(data: dict, root: Path, only: str | None) -> tuple[list[str], list[str]]:
    """Problems, and the files nothing here can measure."""
    problems = unread_files(data)
    unmeasured: list[str] = []
    wanted = []
    if only in (None, "music"):
        wanted += [("music", s["state"], s["music"]) for s in data["states"]
                   if s.get("music") not in (None, "", KEEP)]
    if only in (None, "sfx"):
        wanted += [("sfx", e["event"], f) for e in data["events"] for f in takes_of(e)]
    for kind, owner, name in wanted:
        path = root / name
        label = f"{kind} for {owner} ({name})"
        if not path.is_file() or path.stat().st_size == 0:
            problems.append(f"{label}: file missing or empty")
            continue
        with path.open("rb") as handle:
            head = handle.read(4)
        fmt = next((f for magic, f in AUDIO_MAGIC.items() if head.startswith(magic)), None)
        if fmt is None and head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
            fmt = "mp3"
        if fmt is None:
            problems.append(f"{label}: not a WAV, OGG, FLAC or MP3 file")
            continue
        try:
            facts = (wav_facts if fmt == "wav" else decoded_facts)(path)
        except (wave.Error, EOFError, ValueError, ZeroDivisionError) as exc:
            problems.append(f"{label}: unreadable {fmt.upper()}: {exc}")
            continue
        if facts is None:
            unmeasured.append(name)
            continue
        seconds, peak = facts
        if peak < SILENT_PEAK:
            problems.append(f"{label}: the file is silent")
        if kind == "music" and seconds < MIN_MUSIC_S:
            problems.append(f"{label}: {seconds:.1f} s is too short for a music cue "
                            f"(at least {MIN_MUSIC_S:.0f} s)")
    return problems, unmeasured


def read_logs(paths: list[Path]) -> tuple[dict[str, list[dict]], set[str]]:
    """The events of each run, and the runs played on the fast clock."""
    files: list[Path] = []
    for path in paths:
        if path.is_dir():
            files += sorted(path.rglob("*.jsonl"))
        elif path.is_file():
            files.append(path)
        else:
            raise InputError(f"bot log not found: {path}")
    if not files:
        raise InputError("no .jsonl bot logs found")
    runs: dict[str, list[dict]] = {}
    fast: set[str] = set()
    for file in files:
        on_fast_clock = fast_clock(file)
        for number, line in enumerate(file.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except ValueError as exc:
                raise InputError(f"{file}:{number}: not JSON: {exc}") from exc
            if isinstance(event, dict) and isinstance(event.get("t"), (int, float)):
                name = f"{file}:{event.get('run', '')}"
                runs.setdefault(name, []).append(event)
                fast |= {name} if on_fast_clock else set()
    return runs, fast


def fast_clock(log: Path) -> bool:
    """The run played faster than real time, so its seconds say nothing about its music."""
    try:
        clock = json.loads((log.parent / "result.json").read_text(encoding="utf-8")).get("clock")
    except (OSError, ValueError, AttributeError):
        return False  # a harness of the game's own: its log is in real time
    return isinstance(clock, dict) and clock.get("pace") == "fast"


def one_run(name: str, events: list[dict], by_state: dict[str, dict], only: str | None,
            late: set[str] | None = None) -> tuple[list[str], set[str], set[str]]:
    """Problems, states visited and sounds heard in one bot run. With `late`, a run on the fast
    clock, a state whose music looks late, stopped or wrong is added there: no problem yet."""
    problems: list[str] = []
    visited: set[str] = set()
    fired: set[str] = set()
    now = {"state": None, "entered": 0.0, "playing": None, "quiet": None, "started": False}

    def cue() -> str | None:
        return None if only == "sfx" else by_state.get(now["state"], {}).get("music")

    def close(at: float) -> None:
        if not cue():
            return
        if late is not None:
            quiet = now["entered"] if not now["started"] else now["quiet"]
            if quiet is not None and at - quiet > min(START_WITHIN_S, GAP_S):
                late.add(now["state"])
            return
        if not now["started"] and at - now["entered"] > START_WITHIN_S:
            problems.append(f"{name}: state {now['state']} had no music for "
                            f"{at - now['entered']:.1f} s after it began")
        elif now["started"] and now["quiet"] is not None and at - now["quiet"] > GAP_S:
            problems.append(f"{name}: music stopped in state {now['state']} for "
                            f"{at - now['quiet']:.1f} s")

    for event in sorted(events, key=lambda e: e["t"]):
        kind, t = event.get("event"), float(event["t"])
        if kind == "state":
            close(t)
            now["state"], now["entered"] = str(event.get("state")), t
            visited.add(now["state"])
            now["started"] = bool(cue() and now["playing"] and
                                  (cue() == KEEP or stem(now["playing"]) == stem(cue())))
            now["quiet"] = None if now["started"] else t
        elif kind == "audio" and event.get("kind") == "music":
            if not event.get("playing", True):
                if now["playing"] or now["quiet"] is None:  # told twice, it stopped once
                    now["quiet"] = t
                now["playing"] = None
                continue
            now["playing"] = str(event.get("file", ""))
            if not cue():
                continue
            if cue() != KEEP and stem(now["playing"]) != stem(cue()):
                if late is None:
                    problems.append(f"{name}: state {now['state']} played {now['playing']}, "
                                    f"the map says {cue()}")
                else:  # it may be the cue of the state before, late
                    late.add(now["state"])
                continue
            close(t)
            now["started"], now["quiet"] = True, None
        elif kind == "audio" and event.get("kind") == "sfx":
            fired.add(stem(event.get("file", "")))
    if events:
        close(max(float(e["t"]) for e in events))
    return problems, visited, fired


def play_problems(data: dict, runs: dict[str, list[dict]], only: str | None,
                  fast_runs: frozenset[str] | set[str] = frozenset()) -> list[str]:
    by_state = {s["state"]: s for s in data["states"]}
    visited: set[str] = set()
    fired: set[str] = set()
    problems: list[str] = []
    late: set[str] = set()
    timed: set[str] = set()  # states that a run in real time visited
    for name, events in runs.items():
        fast = name in fast_runs
        found, seen, heard = one_run(name, events, by_state, only, late if fast else None)
        problems += found
        visited |= seen
        timed |= set() if fast else seen
        fired |= heard
    problems += [f"state {name}: only runs on the fast clock visited it, and they cannot time its "
                 'music; play it in a route with "sound": true' for name in sorted(late - timed)]
    if only != "sfx":
        problems += [f"state {name} was never visited by the bots; play the whole game "
                     "(title to ending) in the logs" for name in by_state if name not in visited]
    if only != "music":
        problems += [f"event {e['event']}: its sound {e['sound']} never played"
                     + (", and no variation of it" if len(takes_of(e)) > 1 else "")
                     for e in data["events"] if e.get("sound")
                     and not fired & {stem(f) for f in takes_of(e)}]
    return problems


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
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
