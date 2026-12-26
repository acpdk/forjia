#!/usr/bin/env python3
"""Synthesise retro game sound effects (sfxr style) to WAV from presets or specs, with no window.

Usage:
  python sfx_synth.py PRESET --out DIR [--variations N] [--seed S] [--name NAME] [--dry-run]
  python sfx_synth.py --spec FILE.json --out DIR [--mutate AMOUNT] [--variations N] [--seed S]
  python sfx_synth.py --list

Presets: coin, jump, hit, explosion, powerup, laser, blip, select. Each variation draws its
parameters (wave, start and end pitch, envelope, vibrato) from the preset's ranges with a seeded
random generator, so the same seed always gives the same files. Every file's parameters are printed
as `spec`: save one as JSON, change it and build it with --spec to go past the presets. --list
prints each field of a spec with its unit, range and neutral value (a pitch step, pulse width,
repeats, filters and a flanger are neutral in every preset). --mutate 0.1 moves every value that is
not neutral by up to 10 %, so the variations stay relatives of one sound. Writes 44.1 kHz 16-bit
mono WAV, peak-normalised to -1 dBFS, with no leading silence. Prints one JSON object with each
file's duration, peak and spec. Exit codes: 0 ok, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import struct
import sys
import traceback
import wave
from pathlib import Path

RATE = 44100
PEAK_DBFS = -1.0  # common practice for game effects before the mix
# name: wave choices, start Hz, end Hz (ranges), attack, sustain, decay s, vibrato (depth, Hz)
PRESETS = {
    "coin": (("square",), (900, 1300), (1300, 2000), 0.0, (0.04, 0.08), (0.12, 0.25), (0, 0)),
    "jump": (("square",), (250, 400), (600, 900), 0.0, (0.05, 0.1), (0.08, 0.18), (0, 0)),
    "hit": (("noise", "square"), (180, 300), (60, 120), 0.0, (0.01, 0.03), (0.08, 0.15),
            (0, 0)),
    "explosion": (("noise",), (90, 160), (30, 60), 0.0, (0.05, 0.15), (0.4, 0.9), (0, 0)),
    "powerup": (("square", "saw"), (300, 450), (900, 1400), 0.0, (0.15, 0.3), (0.15, 0.3),
                (0.08, 10)),
    "laser": (("saw", "square"), (1200, 1800), (200, 400), 0.0, (0.05, 0.1), (0.08, 0.15),
              (0, 0)),
    "blip": (("square", "sine"), (700, 1100), (700, 1100), 0.0, (0.02, 0.04), (0.03, 0.06),
             (0, 0)),
    "select": (("sine", "square"), (500, 700), (900, 1200), 0.0, (0.03, 0.05), (0.05, 0.1),
               (0, 0)),
}


WAVES = ("square", "saw", "sine", "noise")
# field: neutral value (None: must be given), lowest, highest, unit
FIELDS = {
    "start_hz": (None, 20, 12000, "Hz, pitch at the start"),
    "end_hz": (None, 20, 12000, "Hz, pitch at the end; the slide is exponential"),
    "attack": (0, 0, 2, "s, fade in"),
    "sustain": (None, 0, 5, "s, held"),
    "punch": (0, 0, 1, "extra level when the hold starts, gone when it ends"),
    "decay": (None, 0.005, 5, "s, fade out"),
    "vibrato_depth": (0, 0, 0.5, "share of the pitch"),
    "vibrato_hz": (0, 0, 60, "Hz"),
    "step_semitones": (0, -36, 36, "pitch jump, the sfxr arpeggio"),
    "step_at": (0, 0, 5, "s, when the pitch jumps"),
    "repeat": (0, 0, 2, "s, restarts the slide and the step this often; 0 never"),
    "duty": (0.5, 0.05, 0.95, "share of a square cycle that is high"),
    "duty_end": (0.5, 0.05, 0.95, "the same at the end of the sound"),
    "lowpass_hz": (0, 0, 7000, "Hz, cuts above; 0 off"),
    "lowpass_end_hz": (0, 0, 7000, "Hz at the end of the sound; 0 stays"),
    "resonance": (0, 0, 0.95, "ring at the low-pass cutoff"),
    "highpass_hz": (0, 0, 7000, "Hz, cuts below; 0 off"),
    "flanger_ms": (0, 0, 20, "ms of delay of the copy mixed in; 0 off"),
    "flanger_end_ms": (0, 0, 20, "ms at the end of the sound"),
}
MAX_SECONDS = 10.0


def pick(rng: random.Random, span) -> float:
    low, high = span
    return rng.uniform(low, high)


def draw(preset: str, rng: random.Random) -> dict:
    """The parameters of one variation of a preset."""
    waves, start, end, attack, sustain, decay, vibrato = PRESETS[preset]
    spec = {"wave": rng.choice(waves), "start_hz": pick(rng, start), "end_hz": pick(rng, end),
            "attack": attack, "sustain": pick(rng, sustain), "decay": pick(rng, decay)}
    if vibrato[0]:
        spec["vibrato_depth"], spec["vibrato_hz"] = vibrato
    return spec


def noise_source(seed: str) -> random.Random:
    """The generator a preset had left for its noise, so its printed spec builds the same file."""
    rng = random.Random(seed)
    preset = seed.split(":", 1)[0]
    if preset in PRESETS:
        draw(preset, rng)
    return rng


def check_spec(spec) -> dict:
    """The spec with its neutral values filled in, or ValueError saying what is wrong."""
    if not isinstance(spec, dict):
        raise ValueError("a spec is one JSON object")
    unknown = sorted(set(spec) - set(FIELDS) - {"wave", "noise_seed"})
    if unknown:
        raise ValueError(f"unknown field(s) {', '.join(unknown)}; --list names them")
    if spec.get("wave") not in WAVES:
        raise ValueError(f"wave must be one of {', '.join(WAVES)}")
    full = {"wave": spec["wave"], "noise_seed": str(spec.get("noise_seed", "1"))}
    for name, (neutral, low, high, _) in FIELDS.items():
        value = spec.get(name, neutral)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError(f"{name} needs a number")
        if not low <= value <= high:
            raise ValueError(f"{name} must be {low} to {high}, not {value}")
        full[name] = value
    if full["attack"] + full["sustain"] + full["decay"] > MAX_SECONDS:
        raise ValueError(f"the sound is longer than {MAX_SECONDS:g} s")
    return full


def mutate(spec: dict, amount: float, rng: random.Random) -> dict:
    """A relative of the sound: every value that is not neutral moves by up to `amount`."""
    out = dict(spec)
    for name, (neutral, low, high, _) in FIELDS.items():
        if name in spec and spec[name] != neutral:
            moved = spec[name] * (1 + rng.uniform(-amount, amount))
            out[name] = max(low, min(high, moved))
    return out


def oscillator(spec: dict) -> list[float]:
    """The wave with its slide, step, vibrato, pulse width, repeats and envelope."""
    s, rng = spec, noise_source(spec["noise_seed"])
    total = int((s["attack"] + s["sustain"] + s["decay"]) * RATE)
    span = min(total, int(s["repeat"] * RATE)) if s["repeat"] else total
    step = 2 ** (s["step_semitones"] / 12)
    held = s["attack"] + s["sustain"]
    out, phase, noise, noise_left = [], 0.0, 0.0, 0
    for i in range(total):
        t, turn = i / RATE, i % max(1, span)
        # exponential slide, as sfxr's frequency ramp
        freq = s["start_hz"] * (s["end_hz"] / s["start_hz"]) ** (turn / max(1, span - 1))
        if turn / RATE >= s["step_at"]:
            freq *= step
        if s["vibrato_depth"]:
            freq *= 1 + s["vibrato_depth"] * math.sin(2 * math.pi * s["vibrato_hz"] * t)
        phase = (phase + freq / RATE) % 1.0
        if s["wave"] == "square":
            duty = s["duty"] + (s["duty_end"] - s["duty"]) * i / max(1, total - 1)
            sample = 1.0 if phase < duty else -1.0
        elif s["wave"] == "saw":
            sample = 2 * phase - 1
        elif s["wave"] == "sine":
            sample = math.sin(2 * math.pi * phase)
        else:  # noise held per cycle, so the pitch slide still colours it
            if noise_left <= 0:
                noise, noise_left = rng.uniform(-1, 1), max(1, int(RATE / max(freq * 8, 1)))
            noise_left -= 1
            sample = noise
        if t < s["attack"]:
            level = t / s["attack"]
        elif t < held:
            level = 1 + s["punch"] * (1 - (t - s["attack"]) / s["sustain"])
        else:
            level = max(0.0, 1 - (t - held) / s["decay"])
        out.append(sample * level)
    return out


def filtered(samples: list[float], spec: dict) -> list[float]:
    """Flanger, then a resonant low-pass with a moving cutoff, then a high-pass."""
    s, last = spec, max(1, len(samples) - 1)
    if s["flanger_ms"] or s["flanger_end_ms"]:
        dry = samples
        samples = []
        for i, value in enumerate(dry):
            ms = s["flanger_ms"] + (s["flanger_end_ms"] - s["flanger_ms"]) * i / last
            back = i - int(ms * RATE / 1000)
            samples.append(value + (dry[back] if back >= 0 else 0.0))
    if s["lowpass_hz"]:
        # state-variable filter (Chamberlin); stable below RATE / 6, the 7000 Hz cap of the field
        first, end = s["lowpass_hz"], s["lowpass_end_hz"] or s["lowpass_hz"]
        damp, low, band, wet = 2 * (1 - s["resonance"]) ** 0.5, 0.0, 0.0, []
        for i, value in enumerate(samples):
            f = 2 * math.sin(math.pi * (first + (end - first) * i / last) / RATE)
            damping = min(damp, 2 / f - f / 2 if f > 0 else damp)
            low += f * band
            band += f * (value - low - damping * band)
            wet.append(low)
        samples = wet
    if s["highpass_hz"]:
        keep, before, out, wet = math.exp(-2 * math.pi * s["highpass_hz"] / RATE), 0.0, 0.0, []
        for value in samples:
            out = keep * (out + value - before)
            before = value
            wet.append(out)
        samples = wet
    return samples


def synth(spec: dict) -> list[float]:
    full = check_spec(spec)
    return filtered(oscillator(full), full)


def write_wav(path: Path, samples: list[float]) -> float:
    peak = max((abs(s) for s in samples), default=0.0) or 1.0
    gain = 10 ** (PEAK_DBFS / 20) / peak
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        handle.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s * gain)) * 32767))
                                    for s in samples))
    return PEAK_DBFS


def refuse(summary: str) -> int:
    print(json.dumps({"ok": False, "summary": summary, "data": {}, "warnings": [], "next": None}))
    return 2


def listing() -> dict:
    fields = {name: {"neutral": neutral, "min": low, "max": high, "unit": unit}
              for name, (neutral, low, high, unit) in FIELDS.items()}
    fields["wave"] = {"one_of": list(WAVES)}
    fields["noise_seed"] = {"unit": "any text; another one gives other noise"}
    return {"ok": True, "summary": f"{len(PRESETS)} presets and the fields of a spec.",
            "data": {"presets": sorted(PRESETS), "spec": fields}, "warnings": [], "next": None}


def specs_for(args) -> list[dict]:
    """One spec per file: drawn from the preset, or read from the file and mutated."""
    base = None
    if args.spec:
        base = check_spec(json.loads(Path(args.spec).read_text(encoding="utf-8")))
    out = []
    for index in range(1, args.variations + 1):
        seed = f"{args.preset}:{args.seed}:{index}"
        if base is None:
            spec = {**draw(args.preset, random.Random(seed)), "noise_seed": seed}
            if args.mutate:
                spec = mutate(spec, args.mutate, random.Random(f"mutate:{seed}"))
        else:
            spec = dict(base)
            if args.mutate and index > 1:  # the first file is the sound as written
                spec = mutate(spec, args.mutate, random.Random(f"mutate:{args.seed}:{index}"))
                spec["noise_seed"] = f"{base['noise_seed']}/{args.seed}/{index}"
        out.append(spec)
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("preset", nargs="?")
    parser.add_argument("--spec", help="JSON file with the sound's own parameters")
    parser.add_argument("--mutate", type=float, default=0.0,
                        help="0 to 0.5: how far variations move")
    parser.add_argument("--out")
    parser.add_argument("--variations", type=int)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--name")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    if args.list:
        print(json.dumps(listing()))
        return 0
    if args.variations is None:
        args.variations = 1 if args.spec and not args.mutate else 3
    if bool(args.spec) == bool(args.preset) or (args.preset and args.preset not in PRESETS) \
            or not args.out or not 1 <= args.variations <= 32:
        return refuse("give a preset from --list or --spec FILE, --out DIR and "
                      "--variations 1 to 32")
    if not 0 <= args.mutate <= 0.5:
        return refuse("--mutate must be 0 to 0.5")
    if args.spec and args.variations > 1 and not args.mutate:
        return refuse("variations of a spec need --mutate, or they are all the same file")
    try:
        specs = specs_for(args)
    except (OSError, ValueError) as exc:
        return refuse(f"cannot use the spec: {exc}")
    out, name = Path(args.out), args.name or args.preset or Path(args.spec).stem
    files = []
    for index, spec in enumerate(specs, 1):
        samples = synth(spec)
        path = out / f"{name}_{index:02d}.wav"
        if not args.dry_run:
            out.mkdir(parents=True, exist_ok=True)
            write_wav(path, samples)
        files.append({"file": str(path), "seconds": round(len(samples) / RATE, 3),
                      "peak_dbfs": PEAK_DBFS, "spec": spec})
    print(json.dumps({"ok": True, "summary": f"{'Would write' if args.dry_run else 'Wrote'} "
                      f"{len(files)} {name} variation(s).",
                      "data": {"files": files, "seed": args.seed, "dry_run": args.dry_run},
                      "warnings": [], "next": "sfx_batch.py for loudness and trimming"}))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
