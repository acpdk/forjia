#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# dependencies = ["Pillow>=13.0.0,<14"]
# ///
"""Look inside the frames of an animated sprite: stray pixels, parts that shake, feet that slide.

Usage:
  python sprite_motion.py specks SPRITE [--clip NAME] [--largest 2] [--allow 0]
  python sprite_motion.py steady SPRITE --clip NAME --region X,Y,W,H [--move 0] [--budget 0]
                          [--preview LOOK.png]
  python sprite_motion.py feet SHEET.json --clip NAME --speed PX_PER_S [--tolerance 1]
                          [--foot NAME=X,X,-,-,...]

SPRITE is a sheet's JSON (sprite_kit.py, pixel_sprite.py, aseprite_timing.py), a folder with one
PNG per frame, or a sheet PNG with --frame WxH.

specks: groups of up to --largest pixels that touch nothing, and closed holes as small. --allow is
how many each frame may have on purpose.
steady: the region of the clip's first frame must be the same drawing in every frame. --move lets
the part travel that many pixels as one piece, such as a head that bobs; --budget lets that many
pixels differ.
feet: a planted foot must stay on its spot of the ground while the game moves the sprite at --speed
sprite pixels per second (negative for a sprite that faces left). The planted places come from
"contacts" in the JSON, which sprite_kit.py writes, or from --foot: the x of that foot in each
frame of the clip, "-" when it is in the air. With neither it lists what touches the ground.
Prints one JSON line. Exit codes: 0 pass, 1 problems, 2 bad input. Needs Pillow.

The questions come from Wet Pixels (MIT, Copyright (c) 2026 Dead Internet Studios),
https://github.com/DeadInternetStudios/wet-pixels; the code and the measures are ForjIA's.
"""

from __future__ import annotations

import argparse
import itertools
import json
import re
import sys
import traceback
from pathlib import Path

import cut_out
from cut_out import Image, InputError

SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))
AROUND = (*SIDES, (1, 1), (1, -1), (-1, 1), (-1, -1))
MOST_MOVE = 16      # px: a part that travels further is another pose
LISTED = 20         # problems written out; the rest are counted


# ---------------------------------------------------------------- the frames

def natural(name: str) -> list:
    """walk_2 before walk_10."""
    return [(0, int(t), "") if t.isdigit() else (1, 0, t) for t in re.findall(r"\d+|\D+", name)]


def read_sheet(path: Path) -> dict:
    try:
        info = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"cannot read {path}: {exc}") from exc
    if not isinstance(info, dict) or not isinstance(info.get("frames"), dict) \
            or not isinstance(info.get("clips", {}), dict):
        raise InputError(f"{path} is not the JSON of a sheet: it needs 'frames' by name")
    return info


def load(sprite: str, size: str | None) -> tuple[dict, dict]:
    """(frame name -> picture, clip name -> clip)."""
    path = Path(sprite)
    if path.is_dir():
        files = sorted(path.glob("*.png"), key=lambda p: natural(p.stem))
        frames = {p.stem: cut_out.open_picture(str(p)) for p in files}
        if len({f.size for f in frames.values()}) > 1:
            raise InputError(f"the pictures in {sprite} have different sizes; if one is the sheet, "
                             "give its JSON")
        clips = {}
    elif path.suffix.lower() == ".json":
        info = read_sheet(path)
        sheet = cut_out.open_picture(str(path.parent / info["meta"]["image"]))
        frames = {}
        for name, entry in info["frames"].items():
            x, y, w, h = (entry["frame"][k] for k in "xywh")
            if x < 0 or y < 0 or x + w > sheet.width or y + h > sheet.height:
                raise InputError(f"frame {name} is outside the sheet")
            # a trimmed frame goes back to its place on the full canvas
            full, at = entry.get("sourceSize", {"w": w, "h": h}), entry.get("spriteSourceSize", {})
            frames[name] = Image.new("RGBA", (full["w"], full["h"]), (0, 0, 0, 0))
            frames[name].paste(sheet.crop((x, y, x + w, y + h)), (at.get("x", 0), at.get("y", 0)))
        clips = info.get("clips", {})
    else:
        if not size or not re.fullmatch(r"[1-9]\d*x[1-9]\d*", size):
            raise InputError("a sheet PNG needs --frame WxH")
        w, h = map(int, size.split("x"))
        sheet = cut_out.open_picture(sprite)
        if sheet.width % w or sheet.height % h:
            raise InputError(f"{sheet.width}x{sheet.height} does not divide into {size} frames")
        cells = [sheet.crop((x, y, x + w, y + h)) for y in range(0, sheet.height, h)
                 for x in range(0, sheet.width, w)]
        frames, clips = {str(i): c for i, c in enumerate(cells) if c.getbbox()}, {}
    if not frames:
        raise InputError(f"no frames in {sprite}")
    return frames, clips


def names_of(frames: dict, clips: dict, clip: str | None) -> list[str]:
    """The frames of a clip in playing order; without clips, a name's start picks the files."""
    if clip is None:
        return list(frames)
    if clip in clips:
        names = clips[clip]["frames"]
    else:
        names = [n for n in frames if re.fullmatch(rf"(.*_)?{re.escape(clip)}_?\d+", n)]
    if not names or any(n not in frames for n in names):
        raise InputError(f"no clip {clip!r}; there are: {', '.join(clips) or 'none named'}")
    return names


# ---------------------------------------------------------------- specks

def groups(cells: set, steps) -> list[set]:
    left, found = set(cells), []
    while left:
        group, queue = set(), [left.pop()]
        while queue:
            x, y = queue.pop()
            group.add((x, y))
            for near in ((x + dx, y + dy) for dx, dy in steps):
                if near in left:
                    left.remove(near)
                    queue.append(near)
        found.append(group)
    return found


def specks_of(picture, largest: int) -> list[dict]:
    """Loose groups and closed holes of up to `largest` pixels; the whole drawing is no speck."""
    w, h = picture.size
    alpha = picture.getchannel("A").tobytes()
    solid = {(i % w, i // w) for i, a in enumerate(alpha) if a}
    clear = {(x, y) for y in range(h) for x in range(w)} - solid
    loose = groups(solid, AROUND)
    kept = [("loose", g) for g in loose if len(g) <= largest] if len(loose) > 1 else []
    kept += [("hole", g) for g in groups(clear, SIDES) if len(g) <= largest
             and all(0 < x < w - 1 and 0 < y < h - 1 for x, y in g)]
    return sorted(({"kind": kind, "at": list(min(g, key=lambda p: (p[1], p[0]))), "pixels": len(g)}
                   for kind, g in kept), key=lambda s: (s["at"][1], s["at"][0]))


def specks(args, frames: dict, clips: dict) -> tuple[list, dict]:
    if args.largest < 1 or args.allow < 0:
        raise InputError("--largest must be 1 or more and --allow 0 or more")
    problems, found = [], {}
    for name in dict.fromkeys(names_of(frames, clips, args.clip)):
        here = specks_of(frames[name], args.largest)
        if here:
            found[name] = here
        if len(here) > args.allow:
            places = ", ".join(f"{s['kind']} at {s['at'][0]},{s['at'][1]}" for s in here[:4])
            problems.append(f"{name}: {len(here)} ({places}{', ...' if len(here) > 4 else ''})")
    return problems, {"specks": found}


# ---------------------------------------------------------------- steady

def window(picture, box: tuple, dx: int = 0, dy: int = 0) -> list[bytes]:
    """The pixels of the region, moved; clear ones are all equal, whatever colour they hide."""
    x, y, w, h = box
    data = picture.crop((x + dx, y + dy, x + dx + w, y + dy + h)).tobytes()
    return [data[i:i + 4] if data[i + 3] else b"" for i in range(0, len(data), 4)]


def steady(args, frames: dict, clips: dict) -> tuple[list, dict]:
    names = names_of(frames, clips, args.clip)
    try:
        box = tuple(int(v) for v in args.region.split(","))
    except ValueError:
        box = ()
    first = frames[names[0]]
    if len(box) != 4 or min(box) < 0 or 0 in box[2:] or box[0] + box[2] > first.width \
            or box[1] + box[3] > first.height:
        raise InputError("--region is X,Y,W,H in pixels, inside the frame")
    if not 0 <= args.move <= MOST_MOVE or args.budget < 0:
        raise InputError(f"--move must be 0 to {MOST_MOVE} and --budget 0 or more")
    if len(names) < 2:
        raise InputError("the clip has one frame; nothing to compare")
    model = window(first, box)
    if not any(model):
        raise InputError("the region is empty in the first frame")
    reach = range(-args.move, args.move + 1)
    places = sorted(itertools.product(reach, reach), key=lambda p: abs(p[0]) + abs(p[1]))
    problems, rows = [], []
    for name in names[1:]:
        # the first of the nearest places wins a tie, so a still part reports no move
        changed, move = min(((sum(a != b for a, b in zip(model, window(frames[name], box, *p))), p)
                             for p in places), key=lambda c: c[0])
        seen = window(frames[name], box, *move)
        rows.append({"frame": name, "moved": list(move), "changed": changed,
                     "lost": sum(bool(a) and not b for a, b in zip(model, seen)),
                     "gained": sum(bool(b) and not a for a, b in zip(model, seen))})
        if changed > args.budget:
            problems.append(f"{name}: {changed} of {len(model)} pixels differ from {names[0]}")
    if args.preview:
        worst = max(rows, key=lambda r: r["changed"])
        save_look(args, first, frames[worst["frame"]], box, worst["moved"], model)
    return problems, {"model": names[0], "region": list(box), "frames": rows}


def save_look(args, first, other, box: tuple, move: list[int], model: list[bytes]) -> None:
    """The model, the frame that differs most and, in red, where."""
    x, y, w, h = box
    dx, dy = move
    out = Image.new("RGBA", (3 * w + 2, h), (0, 0, 0, 0))
    out.paste(first.crop((x, y, x + w, y + h)), (0, 0))
    out.paste(other.crop((x + dx, y + dy, x + dx + w, y + dy + h)), (w + 1, 0))
    for i, (a, b) in enumerate(zip(model, window(other, box, dx, dy))):
        if a != b:
            out.putpixel((2 * w + 2 + i % w, i // w), (255, 60, 80, 255))
    cut_out.save(args.sprite, {args.preview: cut_out.look(out, max(1, 512 // out.width))}, False)


# ---------------------------------------------------------------- feet

def seconds_of(clip: dict, count: int) -> list[float]:
    """How long each frame is shown: fps, and the holds of aseprite_timing.py when it has them."""
    fps, holds = clip.get("fps"), clip.get("holds", [1] * count)
    if not isinstance(fps, int | float) or fps <= 0 or len(holds) != count or min(holds) <= 0:
        raise InputError("the clip needs 'fps' above 0, and one of 'holds' per frame if it has any")
    return [hold / fps for hold in holds]


def stances(xs: list, times: list[float], loop: bool) -> list[list[tuple[float, float]]]:
    """(time, x) of every stretch of two or more frames with the foot down. In a loop a stretch
    goes on from the last frame to the first one."""
    count = len(xs)
    start = 0
    if loop:
        if None in xs:
            start = xs.index(None)
        else:
            xs, times, count = xs + xs[:1], times + times[:1], count + 1  # never lifted
    out, run, now = [], [], 0.0
    for i in range(count):
        at = (start + i) % count
        if xs[at] is None:
            out.append(run)
            run = []
        else:
            run.append((now, xs[at]))
        now += times[at]
    return [r for r in [*out, run] if len(r) > 1]


def slip(run: list[tuple[float, float]], speed: float) -> float:
    """How far over the ground the foot goes while it should stay."""
    places = [x + speed * t for t, x in run]
    return max(places) - min(places)


def best_speed(runs: list) -> float:
    """The speed at which the worst slip is smallest. The worst slip is convex in the speed."""
    slopes = [(a[1] - b[1]) / (b[0] - a[0]) for r in runs for a, b in itertools.combinations(r, 2)]
    low, high = min(slopes), max(slopes)
    for _ in range(80):
        one, two = low + (high - low) / 3, high - (high - low) / 3
        if max(slip(r, one) for r in runs) <= max(slip(r, two) for r in runs):
            high = two
        else:
            low = one
    return (low + high) / 2


def read_feet(given: list[str], clip: dict, count: int) -> dict:
    feet = dict(clip.get("contacts", {}))
    if given:
        feet = {}
    for text in given:
        name, _, values = text.partition("=")
        try:
            feet[name] = [None if v.strip() == "-" else float(v) for v in values.split(",")]
        except ValueError as exc:
            raise InputError(f"--foot {text}: write NAME=X,X,-,- with one value a frame") from exc
    for name, xs in feet.items():
        if len(xs) != count:
            raise InputError(f"foot {name} has {len(xs)} places and the clip {count} frames")
    return feet


def touching(frames: dict, names: list[str]) -> dict:
    """What is drawn on the lowest row of the clip, as [first x, last x] in each frame."""
    boxes = [frames[n].getchannel("A").getbbox() for n in names]
    if not any(boxes):
        raise InputError("the clip is empty")
    ground = max(b[3] for b in boxes if b) - 1
    out = {}
    for name in names:
        picture = frames[name]
        row = picture.getchannel("A").crop((0, ground, picture.width, ground + 1)).tobytes()
        xs = [x for x, a in enumerate(row) if a]
        cut = [0, *(i for i in range(1, len(xs)) if xs[i] > xs[i - 1] + 1), len(xs)]
        out[name] = [[xs[a], xs[b - 1]] for a, b in itertools.pairwise(cut) if b > a]
    return {"ground_row": ground, "touching": out}


def feet(args, frames: dict, clips: dict) -> tuple[list, dict]:
    if args.clip not in clips:
        raise InputError(f"no clip {args.clip!r} in the JSON; there are: {', '.join(clips)}")
    if args.tolerance <= 0:
        raise InputError("--tolerance must be above 0")
    clip = clips[args.clip]
    names = names_of(frames, clips, args.clip)
    placed = read_feet(args.foot, clip, len(names))
    if not placed:
        return ["no feet to measure"], touching(frames, names) | {
            "next": "look at the frames and give --foot NAME=X,X,-,- with the x of each foot in "
                    "every frame where it is planted"}
    times = seconds_of(clip, len(names))
    runs = {name: stances(xs, times, clip.get("loop", True)) for name, xs in placed.items()}
    every = [r for found in runs.values() for r in found]
    if not every:
        raise InputError("no foot is down for two frames in a row, so nothing can be measured")
    fit = best_speed(every)
    least = max(slip(r, fit) for r in every)
    slips = {name: round(max((slip(r, args.speed) for r in found), default=0.0), 2)
             for name, found in runs.items()}
    problems = [f"{name} slides {value} px at {args.speed:g} px/s" for name, value in slips.items()
                if value > args.tolerance]
    data = {"slip": slips, "fits_speed": round(fit, 1), "slip_at_fit": round(least, 2)}
    if problems and least > args.tolerance:
        data["next"] = ("no speed fits: redraw the planted frames so that the foot goes back the "
                        "same distance in the same time")
    elif problems and fit * args.speed > 0:
        data["fps_for_speed"] = round(clip["fps"] * args.speed / fit, 2)
        data["next"] = (f"the drawing fits {fit:.1f} px/s: move at that speed, or play the clip at "
                        f"{data['fps_for_speed']:g} fps")
    elif problems:
        data["next"] = "the feet go the other way: check the side that the sprite faces"
    return problems, data


# ---------------------------------------------------------------- the command

def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)
    one = sub.add_parser("specks", help="loose pixels and pinholes")
    one.add_argument("--largest", type=int, default=2, help="pixels of the largest speck")
    one.add_argument("--allow", type=int, default=0, help="specks a frame may have on purpose")
    two = sub.add_parser("steady", help="a part that must be the same drawing in every frame")
    two.add_argument("--region", required=True, help="X,Y,W,H of the part in the first frame")
    two.add_argument("--move", type=int, default=0, help="px the part may travel as one piece")
    two.add_argument("--budget", type=int, default=0, help="pixels that may differ")
    two.add_argument("--preview", help="PNG: the model, the worst frame and where they differ")
    three = sub.add_parser("feet", help="planted feet against the speed of the game")
    three.add_argument("--speed", type=float, required=True, help="sprite pixels per second")
    three.add_argument("--tolerance", type=float, default=1.0,
                       help="px a planted foot may slide: 1, times --scale of a smooth sprite")
    three.add_argument("--foot", action="append", default=[], help="NAME=X,X,-,-: x per frame")
    for command in (one, two, three):
        command.add_argument("sprite")
        command.add_argument("--clip", required=command is not one)
        command.add_argument("--frame", help="WxH, for a sheet PNG with no JSON")
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    if Image is None:
        return cut_out.answer(False, cut_out.NO_PILLOW)
    try:
        check = {"specks": specks, "steady": steady, "feet": feet}[args.command]
        problems, data = check(args, *load(args.sprite, args.frame))
    except (InputError, OSError) as exc:
        return cut_out.answer(False, str(exc))
    more = len(problems) - LISTED
    shown = problems[:LISTED] + ([f"and {more} more"] if more > 0 else [])
    following = data.pop("next", None)
    cut_out.answer(not problems, f"{args.command}: {len(problems)} problem(s)." if problems
                   else f"{args.command}: pass.", data | {"problems": shown}, (), following)
    return int(bool(problems))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}))
        sys.exit(2)
