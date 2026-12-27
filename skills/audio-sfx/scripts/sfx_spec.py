"""The recipe of a sound: its fields, its limits and what is refused. Not a command."""

from __future__ import annotations

import sfx_dsp as dsp
import sfx_takes

MAX_SECONDS, MAX_VARIATIONS, MAX_LAYERS = 60, 32, 24
FIELDS = {
    "strike": {"material", "size", "hardness", "damp"},
    "noise": {"color", "band", "band_end", "q", "env"},
    "tone": {"wave", "freq", "vibrato", "fm", "voices", "detune", "env"},
    "grains": {"rate", "grain_ms", "band", "thin_out", "env"},
    "bubbles": {"rate", "band", "env"},
    "pulses": {"freq", "rough", "band", "env"},
    "recording": {"take", "pitch", "vary", "part", "reverse", "band", "band_end", "env",
                  "per_minute"},
}
NEEDS = {"strike": {"material"}, "noise": {"band", "env"}, "tone": {"freq", "env"},
         "grains": {"rate", "band", "env"}, "bubbles": {"rate", "band", "env"},
         "pulses": {"freq", "band", "env"}, "recording": {"take"}}
SHARED = {"type", "at", "gain", "swell", "tremolo"}
TOP = {"group", "about", "layers", "length", "loop", "stereo", "space", "space_mix", "drive",
       "tuned"}


class InputError(Exception):
    pass


def numbers(value, size: int, where: str, low: float = 0.0, high: float = 24000.0) -> None:
    ok = isinstance(value, list) and len(value) == size and all(
        isinstance(v, (int, float)) and not isinstance(v, bool) and low <= v <= high
        for v in value)
    if not ok:
        raise InputError(f"{where} must be {size} numbers from {low:g} to {high:g}")


def number(value, where: str, low: float, high: float) -> None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not low <= value <= high:
        raise InputError(f"{where} must be a number from {low:g} to {high:g}; got {value!r}")


def check_spec(spec: dict, name: str) -> None:
    if not isinstance(spec, dict) or not isinstance(spec.get("layers"), list) or not (
            0 < len(spec["layers"]) <= MAX_LAYERS):
        raise InputError(f"{name}: needs 'layers', a list of 1 to {MAX_LAYERS} layers")
    if unknown := set(spec) - TOP:
        raise InputError(f"{name}: unknown field(s) {', '.join(sorted(unknown))}")
    number(spec.get("length", 1), f"{name}: length", 0.01, MAX_SECONDS)
    number(spec.get("space_mix", 0), f"{name}: space_mix", 0, 1)
    number(spec.get("drive", 0), f"{name}: drive", 0, 1)
    if not isinstance(spec.get("tuned", False), bool):
        raise InputError(f"{name}: tuned must be true or false")
    if spec.get("space") is not None and spec["space"] not in dsp.SPACES:
        raise InputError(f"{name}: space must be one of {', '.join(dsp.SPACES)}")
    if spec.get("loop") and "length" not in spec:
        raise InputError(f"{name}: a loop needs 'length' in seconds")
    for index, layer in enumerate(spec["layers"], 1):
        where = f"{name}: layer {index}"
        kind = layer.get("type") if isinstance(layer, dict) else None
        if kind not in FIELDS:
            raise InputError(f"{where}: type must be one of {', '.join(FIELDS)}")
        if unknown := set(layer) - FIELDS[kind] - SHARED:
            raise InputError(f"{where} ({kind}): unknown field(s) {', '.join(sorted(unknown))}")
        if missing := NEEDS[kind] - set(layer):
            raise InputError(f"{where} ({kind}): needs {', '.join(sorted(missing))}")
        number(layer.get("at", 0), f"{where}: at", 0, MAX_SECONDS)
        if spec.get("loop") and layer.get("at", 0) >= spec["length"]:
            raise InputError(f"{where}: at must be earlier than the loop's length")
        number(layer.get("gain", 1), f"{where}: gain", 0, 10)
        for key, low, high in (("size", 0.05, 20), ("hardness", 0, 1), ("damp", 0, 0.99),
                               ("q", 0.3, 20), ("rate", 0.05, 3000), ("rough", 0, 1),
                               ("detune", 0, 0.2), ("voices", 1, 9), ("pitch", -36, 24),
                               ("vary", 0, 12), ("per_minute", 1, 240)):
            if key in layer:
                number(layer[key], f"{where}: {key}", low, high)
        for key, size, low, high in (("band", 2, 10, 24000), ("band_end", 2, 10, 24000),
                                     ("freq", 2, 5, 20000), ("env", 3, 0, 120),
                                     ("grain_ms", 2, 0.5, 500), ("vibrato", 2, 0, 100),
                                     ("fm", 2, 0, 50), ("swell", 2, 0, 60), ("part", 2, 0, 600),
                                     ("tremolo", 2, 0, 100)):
            if key in layer:
                numbers(layer[key], size, f"{where}: {key}", low, high)
        if kind == "recording":
            if not isinstance(layer["take"], str) or not sfx_takes.files(layer["take"]):
                raise InputError(f"{where}: take {layer['take']!r} is not in the library (`list "
                                 "--takes`) and is not an audio file")
            if "part" in layer and layer["part"][0] >= layer["part"][1]:
                raise InputError(f"{where}: part must be [start, end] in seconds, end after start")
            if "per_minute" in layer and not spec.get("loop"):
                raise InputError(f"{where}: per_minute only works in a loop")
        if kind == "strike" and layer["material"] not in dsp.MATERIALS:
            raise InputError(f"{where}: material must be one of {', '.join(dsp.MATERIALS)}")
        if layer.get("color", "white") not in ("white", "pink", "brown"):
            raise InputError(f"{where}: color must be white, pink or brown")
        if layer.get("wave", "sine") not in ("sine", "triangle", "saw", "square"):
            raise InputError(f"{where}: wave must be sine, triangle, saw or square")
