"""Normalisation with ffmpeg, trimming silence at both ends: to a loudness with a two-pass
loudnorm, or to a true peak with one gain. Integrated loudness is measured on blocks of 400 ms
(ITU-R BS.1770), so a shorter sound has none and only its peak can be set."""

from __future__ import annotations

import json
import math
import re
from pathlib import Path

from forjia.env.tools import require
from forjia.envelope import BadInput, Envelope, failed, ok
from forjia.proc import run

PASS_TIMEOUT_S = 600
DEFAULT_LRA = 11.0
OUTPUT_RATE = 48000
SILENCE_THRESHOLD = "-60dB"
TRIM = (f"silenceremove=start_periods=1:start_threshold={SILENCE_THRESHOLD},areverse,"
        f"silenceremove=start_periods=1:start_threshold={SILENCE_THRESHOLD},areverse")
JSON_BLOCK_RE = re.compile(r"\{[^{}]*\"input_i\"[^{}]*\}", re.DOTALL)


def _filters(trim: bool, loudnorm: str) -> str:
    return f"{TRIM},{loudnorm}" if trim else loudnorm


def _first_pass(ffmpeg: str, src: Path, target: float, peak: float, trim: bool) -> dict:
    loudnorm = f"loudnorm=I={target}:TP={peak}:LRA={DEFAULT_LRA}:print_format=json"
    result = run([ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-i", str(src), "-af",
                  _filters(trim, loudnorm), "-f", "null", "-"], timeout=PASS_TIMEOUT_S)
    match = JSON_BLOCK_RE.search(result.stderr)
    if not result.ok or not match:
        raise BadInput(f"ffmpeg could not measure {src.name}: {result.stderr[-300:]}")
    return json.loads(match.group(0))


def _filter(measured: dict, name: str, target: float, peak: float,
            to_peak: float | None) -> str:
    loudness, top = float(measured["input_i"]), float(measured["input_tp"])
    if not math.isfinite(top):
        raise BadInput(f"{name} is silent.")
    if to_peak is not None:
        return f"volume={to_peak - top:.2f}dB"
    if not math.isfinite(loudness):
        raise BadInput(f"{name} is too short to have a loudness: set its peak with --to-peak.")
    return (f"loudnorm=I={target}:TP={peak}:LRA={DEFAULT_LRA}"
            f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
            f":measured_LRA={measured['input_lra']}:measured_thresh={measured['input_thresh']}"
            f":offset={measured['target_offset']}:linear=true")


def normalize(source: str, target: float, peak: float, out: str | list[str], trim: bool = True,
              dry_run: bool = False, to_peak: float | None = None) -> Envelope:
    src = Path(source)
    if not src.is_file():
        raise BadInput(f"Not found: {source}")
    ffmpeg = require("ffmpeg", "normalise loudness")
    measured = _first_pass(ffmpeg, src, target, peak, trim)
    outs = [out] if isinstance(out, str) else out
    level = _filter(measured, src.name, target, peak, to_peak)
    command = [ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-y", "-i", str(src)]
    for path in outs:
        command += ["-af", _filters(trim, level), "-ar", str(OUTPUT_RATE), path]
    shown = " and ".join(outs)
    goal, was = (f"{target} LUFS", measured["input_i"]) if to_peak is None else \
        (f"a peak of {to_peak} dBTP", measured["input_tp"])
    data = {"input": str(src), "out": shown if len(outs) == 1 else outs, "measured": measured,
            "command": command, "dry_run": dry_run}
    if dry_run:
        return ok(f"Would normalise {src.name} to {goal}.", data)
    for path in outs:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    result = run(command, timeout=PASS_TIMEOUT_S)
    if not result.ok:
        return failed(f"ffmpeg failed to write {shown}.",
                      {**data, "output": result.stderr[-1500:]})
    return ok(f"Normalised {src.name} from {was} to {goal} into {shown}.", data,
              next=f"forjia audio report {' '.join(outs)}")
