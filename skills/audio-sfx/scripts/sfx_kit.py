#!/usr/bin/env python3
"""Build almost any game sound or ambience loop from a JSON list of layers, with nothing installed.

  python sfx_kit.py list                                     recipes by group, finishes, spaces
  python sfx_kit.py recipe footstep_metal --out art-source/audio/step_metal.json
  python sfx_kit.py build footstep_metal --out audio/sfx/footsteps --variations 6 --finish realistic
  python sfx_kit.py build art-source/audio/step_metal.json --out audio/sfx/footsteps
  python sfx_kit.py build --all --out audio/preview --variations 1

A recipe name or a spec file works in `build`. Start from the nearest recipe, change its layers
to the game's own sound, build, measure, repeat. The layer types and fields are in
references/sfx-kit-spec.md. The same spec gives four finishes:
  chip       few volume levels at a low rate, dry and mono: small pixel art and old consoles
  retro      the first sample hardware, darker and grainy: 16-bit and early 3D looks
  designed   clean and a little exaggerated: cartoon, low poly, toon, illustrated (default)
  realistic  full band with the recipe's room: realistic and near-realistic looks
--size makes the thing bigger and lower (2) or smaller and higher (0.5); --distance 0 to 1 moves
it away; --space changes the room. Each variation redraws the small differences with the seed, so
the same command always gives the same files. One take has one pitch: every layer of it moves
together, so an object struck twice rings the same note twice. --tuned (or "tuned": true in the
spec) keeps every take on the written pitch, for a game whose sounds are notes.

The realistic finish starts from real recordings: `list` names the recipes that have them under
"recorded", and `list --takes` shows the library (CC0, assets/recordings/), which any spec can use
with a "recording" layer. They need ffmpeg; without it the kit synthesises and says so.

  python sfx_kit.py build scream door_creak --finish realistic --dry --out public/audio

--dry leaves the echo out, for a game that adds it to every sound at once (sfx_room.py).

Writes 48 kHz 16-bit WAV, mono for sounds placed in the world and stereo for wide ambiences,
peak at -1 dBFS (ambiences at -6), no leading silence, loops that meet their own start. Prints
one JSON object; for each file: seconds, channels, whether it loops, and the seam jump of a loop.
Exit codes: 0 ok, 2 bad input, 3 ffmpeg missing for a spec that needs it. Python 3.10+, standard
library only.
"""

from __future__ import annotations

import argparse
import json
import random
import re
import sys
import traceback
import wave
from functools import cache
from itertools import pairwise
from pathlib import Path

import sfx_dsp as dsp
import sfx_room
import sfx_takes
from sfx_layers import mix_layers
from sfx_spec import MAX_VARIATIONS, InputError, check_spec

RECORDED = Path(__file__).resolve().parents[1] / "assets" / "recorded-recipes.json"
RECIPES = Path(__file__).resolve().parents[1] / "assets" / "recipes.json"
FINISHES = ("chip", "retro", "designed", "realistic")
ONE_SHOT_PEAK, LOOP_PEAK = -1.0, -6.0  # dBFS; common practice, levels are set in the mix


@cache
def echo_of(name: str) -> list[list[float]]:
    return sfx_room.impulse(*sfx_room.PLACES[name])


def in_place(signal: list[float], name: str, mix: float, side: int, loop: bool) -> list[float]:
    """The sound with the true echo of a place; a mix of 0.25 is the source at one metre."""
    wet = sfx_room.convolve(signal, echo_of(name)[side])
    if loop:  # the echo of the end is heard over the start
        for i in range(len(signal), len(wet)):
            wet[i % len(signal)] += wet[i]
        wet = wet[:len(signal)]
    dry = signal + [0.0] * (len(wet) - len(signal))
    return [a + 4 * mix * b for a, b in zip(dry, wet)]


def finish_sound(signal: list[float], spec: dict, finish: str, distance: float, room: str | None,
                 side: int) -> list[float]:
    loop = bool(spec.get("loop"))
    if distance:
        signal = dsp.filtered(signal * 2 if loop else signal, "low",
                              18000 * (1 - distance) ** 2 + 350)
        signal = signal[len(signal) // 2:] if loop else signal
    heat = spec.get("drive", 0) + (0.12 if finish == "designed" and not loop else 0)
    if heat:
        signal = dsp.drive(signal, min(1.0, heat))
    mix = {"chip": 0, "retro": 0.5, "designed": 0.7, "realistic": 1}[finish] * spec.get(
        "space_mix", 0.25 if room else 0)
    mix = min(1.0, mix + 0.5 * distance) if finish != "chip" else 0
    name = room or spec.get("space") or ("outdoors" if distance else None)
    if name and mix > 0.01 and finish == "realistic":
        signal = in_place(signal, name, mix, side, loop)
    elif name and mix > 0.01:
        if loop:  # the tail of one pass rings into the next
            count = len(signal)
            signal = dsp.space(signal * 2, name, mix, side)[count:2 * count]
        else:
            signal = dsp.space(signal, name, mix, side)
    if finish == "chip":
        signal = dsp.crush(signal, 12000, 15)
    elif finish == "retro":
        signal = dsp.crush(signal, 22050, 255)
    return signal


def make(spec: dict, seed: str, size: float, finish: str, distance: float,
         room: str | None, last: dict) -> list[list[float]]:
    wide = bool(spec.get("stereo")) and finish in ("designed", "realistic")
    channels = [finish_sound(mix_layers(spec, size, finish, random.Random(f"{seed}:{side}"), last),
                             spec, finish, distance, room, side)
                for side in range(2 if wide else 1)]
    if wide:  # keep some of each side in the other, so the ambience holds together in mono
        left, right = channels
        channels = [[a + 0.35 * b for a, b in zip(left, right)],
                    [b + 0.35 * a for a, b in zip(left, right)]]
    return channels if spec.get("loop") else [dsp.trim(c) for c in channels]


def seam_jump(channels: list[list[float]]) -> float:
    """How far the loop point jumps, against the largest step inside the sound (1 = the same)."""
    worst = 0.0
    for signal in channels:
        steps = max((abs(b - a) for a, b in pairwise(signal)), default=0.0) or 1.0
        worst = max(worst, abs(signal[0] - signal[-1]) / steps)
    return round(worst, 2)


def with_recordings(recipes: dict, args) -> tuple[dict, list[str]]:
    """The realistic finish is made from recordings wherever there is a recipe for it."""
    recorded = json.loads(RECORDED.read_text(encoding="utf-8"))
    if args.finish != "realistic" and not any(s in recorded and s not in recipes
                                              for s in args.sources):
        return recipes, []
    if args.synthetic:
        return recipes, []
    if not sfx_takes.available():
        if only := [s for s in args.sources if s in recorded and s not in recipes]:
            raise sfx_takes.MissingTool(f"ffmpeg is needed for {', '.join(only)}, which exist "
                                        "only as recordings; `forjia setup` installs it")
        return recipes, ["ffmpeg is not installed, so no recording was used: these sounds are "
                         "synthesised and will not pass for real. `forjia setup` installs it."]
    return {**recipes, **recorded}, []


def load(source: str, recipes: dict) -> tuple[str, dict]:
    if source in recipes:
        return source, recipes[source]
    path = Path(source)
    if path.suffix != ".json":
        raise InputError(f"no recipe called '{source}'; `list` shows them, or give a .json spec")
    try:
        return path.stem, json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read {source}: {exc}") from exc


def build(args, recipes: dict) -> tuple[dict, list[str]]:
    if bool(args.all) == bool(args.sources):
        raise InputError("give recipe names or spec files, or --all")
    if not 1 <= args.variations <= MAX_VARIATIONS or not 0.1 <= args.size <= 10 or not (
            0 <= args.distance <= 1):
        raise InputError(f"--variations 1 to {MAX_VARIATIONS}, --size 0.1 to 10, --distance 0 to 1")
    if args.name and (args.all or len(args.sources) != 1):
        raise InputError("--name works with one source")
    if args.name and not re.fullmatch(r"[A-Za-z0-9_.-]+", args.name):
        raise InputError("--name takes letters, digits, '_', '-' and '.'")
    recipes, warnings = with_recordings(recipes, args)
    specs = [load(s, recipes) for s in (list(recipes) if args.all else args.sources)]
    for name, spec in specs:
        check_spec(spec, name)
    files = []
    for name, spec in specs:
        loop, last = bool(spec.get("loop")), {}
        spec = dict(spec, tuned=True) if args.tuned else spec
        if args.dry:
            spec = {k: v for k, v in spec.items() if k not in ("space", "space_mix")}
        for index in range(1, (1 if loop else args.variations) + 1):
            path = Path(args.out) / (f"{args.name or name}_{index:02d}.wav" if not loop else
                                     f"{args.name or name}_loop.wav")
            entry = {"file": str(path), "loop": loop, "recorded": any(
                layer["type"] == "recording" for layer in spec["layers"])}
            if not args.dry_run:
                channels = make(spec, f"{name}:{args.seed}:{index}", args.size, args.finish,
                                args.distance, args.space, last)
                path.parent.mkdir(parents=True, exist_ok=True)
                with wave.open(str(path), "wb") as out:
                    out.setnchannels(len(channels))
                    out.setsampwidth(2)
                    out.setframerate(dsp.RATE)
                    out.writeframes(dsp.pcm16(channels, LOOP_PEAK if loop else ONE_SHOT_PEAK))
                entry.update(seconds=round(len(channels[0]) / dsp.RATE, 3),
                             channels=len(channels))
                if loop:
                    entry["seam_jump"] = seam_jump(channels)
            files.append(entry)
    return {"files": files, "finish": args.finish, "seed": args.seed,
            "dry_run": args.dry_run}, warnings


def parser() -> argparse.ArgumentParser:
    main_parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    main_parser.add_argument("--json", action="store_true", help="output is always JSON")
    commands = main_parser.add_subparsers(dest="command", required=True)
    listing = commands.add_parser("list")
    listing.add_argument("--takes", action="store_true", help="the recordings of the library")
    recipe = commands.add_parser("recipe")
    recipe.add_argument("name")
    recipe.add_argument("--recorded", action="store_true", help="the one made from recordings")
    recipe.add_argument("--out", required=True)
    recipe.add_argument("--dry-run", action="store_true")
    make_it = commands.add_parser("build")
    make_it.add_argument("sources", nargs="*")
    make_it.add_argument("--all", action="store_true")
    make_it.add_argument("--out", required=True)
    make_it.add_argument("--variations", type=int, default=4)
    make_it.add_argument("--finish", choices=FINISHES, default="designed")
    make_it.add_argument("--space", choices=sorted(dsp.SPACES))
    make_it.add_argument("--size", type=float, default=1.0)
    make_it.add_argument("--distance", type=float, default=0.0)
    make_it.add_argument("--dry", action="store_true",
                         help="no echo: the game adds it (sfx_room.py)")
    make_it.add_argument("--tuned", action="store_true",
                         help="every variation keeps the written pitch")
    make_it.add_argument("--synthetic", action="store_true", help="use no recording")
    make_it.add_argument("--seed", type=int, default=1)
    make_it.add_argument("--name")
    make_it.add_argument("--dry-run", action="store_true")
    return main_parser


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    recipes, warnings = json.loads(RECIPES.read_text(encoding="utf-8")), []
    recorded = json.loads(RECORDED.read_text(encoding="utf-8"))
    try:
        if args.command == "list" and args.takes:
            takes: dict[str, dict] = {}
            for name, entry in sfx_takes.index().items():
                takes.setdefault(entry["group"], {})[name] = (
                    f"{entry['about']} ({len(entry['files'])})")
            data, summary = {"takes": takes}, f"{len(sfx_takes.index())} recorded sounds, CC0."
        elif args.command == "list":
            groups: dict[str, dict] = {}
            for name, spec in {**recorded, **recipes}.items():
                groups.setdefault(spec["group"], {})[name] = spec["about"]
            data, summary = {"recipes": groups, "finishes": list(FINISHES),
                             "spaces": sorted(dsp.SPACES),
                             "materials": sorted(dsp.MATERIALS), "recorded": sorted(recorded)}, (
                f"{len({**recorded, **recipes})} recipes; {len(recorded)} made from recordings.")
        elif args.command == "recipe":
            name, spec = load(args.name, {**recipes, **recorded} if args.recorded
                              else {**recorded, **recipes})
            data, summary = {"file": args.out, "dry_run": args.dry_run}, (
                f"{'Would write' if args.dry_run else 'Wrote'} the {name} recipe to {args.out}.")
            if not args.dry_run:
                Path(args.out).parent.mkdir(parents=True, exist_ok=True)
                Path(args.out).write_text(json.dumps(spec, indent=1) + "\n", encoding="utf-8")
        else:
            data, warnings = build(args, recipes)
            summary = (f"{'Would write' if args.dry_run else 'Wrote'} {len(data['files'])} "
                       f"file(s), {args.finish} finish.")
    except sfx_takes.MissingTool as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 3
    except (InputError, OSError) as exc:
        print(json.dumps({"ok": False, "summary": str(exc), "data": {}, "warnings": [],
                          "next": None}, ensure_ascii=False))
        return 2
    print(json.dumps({"ok": True, "summary": summary, "data": data, "warnings": warnings,
                      "next": "forjia audio report on the files" if args.command == "build"
                      else None}, ensure_ascii=False))
    return 0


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
