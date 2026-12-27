"""The layers of a sound, synthesised or recorded, and their mix. Not a command."""

from __future__ import annotations

import math
import random

import sfx_dsp as dsp
import sfx_takes
from sfx_spec import MAX_SECONDS

LOOP_OVERLAP_S = 0.5


def layer_seconds(layer: dict, size: float) -> float:
    if layer["type"] == "strike":
        ring = dsp.MATERIALS[layer["material"]][1]
        big = layer.get("size", 1) * size
        return ring * big ** 0.5 * (1 - layer.get("damp", 0)) * 1.3 + 0.03
    attack, hold, decay = layer["env"]
    return attack + hold + decay * size ** 0.4


def object_modes(material: str, struck: dict, rng: random.Random) -> list[float]:
    """How far each mode of this take's object sits from the table: drawn once per material, so
    two strikes of one take are the same object."""
    if material not in struck:
        struck[material] = [rng.uniform(0.985, 1.015) for _ in dsp.MATERIALS[material][3]]
    return struck[material]


def render_layer(layer: dict, count: int, size: float, loop_s: float, bend: float,
                 struck: dict | None, rng: random.Random) -> list[float]:
    kind, small = layer["type"], size ** -0.35

    def scaled(pair):
        return [v * small * bend for v in pair]

    if kind == "strike":
        return dsp.strike(count, layer["material"], layer.get("size", 1) * size / bend,
                          layer.get("hardness", 0.5), layer.get("damp", 0), rng,
                          None if struck is None else object_modes(layer["material"], struck, rng))
    if kind == "tone":
        start, end = (v * size ** -0.6 * (1 if loop_s else bend) for v in layer["freq"])
        vibrato, ratio_index = layer.get("vibrato", [0, 0]), layer.get("fm", [1, 0])
        voices, detune = int(layer.get("voices", 1)), layer.get("detune", 0.008)
        if not loop_s:
            return dsp.tone(count, layer.get("wave", "sine"), start, end, vibrato, ratio_index,
                            voices, detune, rng)
        out = [0.0] * count  # whole cycles per loop, so the end meets the start exactly
        ratio = max(1, round(start * ratio_index[0] * loop_s)) / max(1, round(start * loop_s))
        for voice in range(voices):
            spread = 0 if voices == 1 else detune * (2 * voice / (voices - 1) - 1)
            freq = max(1, round(start * (1 + spread) * loop_s)) / loop_s
            speed = round(vibrato[1] * loop_s) / loop_s
            part = dsp.tone(count, layer.get("wave", "sine"), freq, freq, [vibrato[0], speed],
                            [ratio, 0], 1, 0, rng)
            out = [a + b / voices ** 0.5 for a, b in zip(out, part)]
        return out
    if kind == "noise":
        return dsp.banded(dsp.noise(count, layer.get("color", "white"), rng),
                          scaled(layer["band"]),
                          scaled(layer["band_end"]) if "band_end" in layer else None,
                          layer.get("q", 0.707))
    if kind == "grains":
        return dsp.grains(count, layer["rate"], layer.get("grain_ms", [2, 10]),
                          scaled(layer["band"]), rng, bool(layer.get("thin_out")))
    if kind == "bubbles":
        return dsp.bubbles(count, layer["rate"], scaled(layer["band"]), rng)
    start, end = (v * small * bend for v in layer["freq"])
    return dsp.pulses(count, start, end, layer.get("rough", 0.3), layer["band"], rng)


def recorded_layer(layer: dict, count: int, loop_s: float, overlap: int, size: float,
                   rng: random.Random, last: dict) -> list[float]:
    """A recording for a one-shot, scattered over a loop, or repeated to fill it."""
    part = sfx_takes.recording(layer, size, rng, last)
    if not loop_s:
        return part
    if "per_minute" not in layer:
        start = rng.randrange(len(part))
        need = count + overlap
        return dsp.seamless((part[start:] + part * (need // len(part) + 1))[:need], overlap)
    out, times = [0.0] * count, max(1, round(layer["per_minute"] * loop_s / 60))
    for turn in range(times):  # one in each equal share of the loop, anywhere inside it
        spot = int((turn + rng.random()) * count / times)
        level = rng.uniform(0.35, 1)
        for i, value in enumerate(sfx_takes.recording(layer, size, rng, last)):
            out[(spot + i) % count] += value * level
    return out


def mix_layers(spec: dict, size: float, finish: str, rng: random.Random,
               last: dict) -> list[float]:
    loop_s = float(spec["length"]) if spec.get("loop") else 0.0
    overlap = dsp.seconds(LOOP_OVERLAP_S) if loop_s else 0
    recorded = {index: recorded_layer(dict(layer, vary=0) if spec.get("tuned") else layer,
                                      dsp.seconds(loop_s), loop_s, overlap, size, rng, last)
                for index, layer in enumerate(spec["layers"]) if layer["type"] == "recording"}
    total = loop_s or spec.get("length") or max(
        layer.get("at", 0) * 1.06 + (len(recorded[index]) / dsp.RATE if index in recorded
                                     else layer_seconds(layer, size))
        for index, layer in enumerate(spec["layers"]))
    count = dsp.seconds(min(total, MAX_SECONDS))
    # each variation is a slightly different take, and its layers keep their intervals
    tuned = spec.get("tuned")
    bend, struck = (1.0, None) if tuned else (rng.uniform(0.96, 1.04), {})
    out = [0.0] * count
    for index, layer in enumerate(spec["layers"]):
        gain = layer.get("gain", 1)
        if finish in ("chip", "retro") and layer["type"] == "noise":
            gain *= 0.8  # low volume resolution turns quiet noise into a buzz
        start = int(layer.get("at", 0) * dsp.RATE * (1 if loop_s else rng.uniform(0.94, 1.06)))
        if start >= count:
            continue
        coherent = loop_s and layer["type"] == "tone"
        rings = loop_s and layer["type"] == "strike"  # it ends by itself, over the start if late
        if index in recorded:
            length = len(recorded[index]) if loop_s else min(count - start, len(recorded[index]))
        elif loop_s and not rings:
            length = count if coherent else count + overlap
        else:
            length = dsp.seconds(layer_seconds(layer, size))
            length = min(length, MAX_SECONDS * dsp.RATE if rings else count - start)
        if index in recorded:
            part = recorded[index][:length]
        else:
            part = render_layer(layer, length, size, loop_s, bend, struck, rng)
            if loop_s and not coherent and not rings:
                part = dsp.seamless(part, overlap)
        if layer["type"] not in ("strike", "recording") and not loop_s:
            attack, hold, decay = layer["env"]
            decay *= size ** 0.4 * (0.8 if finish == "chip" else 1)
            part = [a * b for a, b in zip(part, dsp.envelope(length, attack, hold, decay))]
        if finish == "designed" and layer["type"] == "noise" and not loop_s:
            gain *= 0.85
        level = level_normal(part, layer, bool(loop_s)) * gain * rng.uniform(0.9, 1.1)
        depth, period = layer.get("swell", [0, 1])
        pulse, speed = layer.get("tremolo", [0, 0])
        if depth and loop_s and period:
            period = loop_s / max(1, round(loop_s / period))
        if loop_s:
            speed = round(speed * loop_s) / loop_s
        lag = rng.random() * dsp.TAU
        for i, value in enumerate(part):
            if depth and period:
                value *= 1 - depth * (0.5 + 0.5 * math.cos(dsp.TAU * i / dsp.RATE / period + lag))
            if pulse:
                value *= 1 - pulse * (0.5 + 0.5 * math.cos(dsp.TAU * speed * i / dsp.RATE))
            out[(start + i) % count] += value * level
    return out


def level_normal(part: list[float], layer: dict, loop: bool) -> float:
    """Bring every layer to the same level before its gain, so gains mean the same everywhere:
    peak for short sounds and sparse grains, average level for steady beds."""
    steady = layer["type"] in ("noise", "tone", "pulses") or (
        layer["type"] == "recording" and "per_minute" not in layer)
    if loop and steady:
        power = math.sqrt(sum(v * v for v in part) / max(1, len(part)))
        return 0.25 / power if power else 0.0
    peak = max(map(abs, part), default=0.0)
    return (0.6 if loop else 1.0) / peak if peak else 0.0
