"""Two-pass loudness normalisation with ffmpeg loudnorm, trimming silence at both ends."""

from __future__ import annotations

import json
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


def normalize(source: str, target: float, peak: float, out: str, trim: bool = True,
              dry_run: bool = False) -> Envelope:
    src = Path(source)
    if not src.is_file():
        raise BadInput(f"Not found: {source}")
    ffmpeg = require("ffmpeg", "normalise loudness")
    measured = _first_pass(ffmpeg, src, target, peak, trim)
    loudnorm = (f"loudnorm=I={target}:TP={peak}:LRA={DEFAULT_LRA}"
                f":measured_I={measured['input_i']}:measured_TP={measured['input_tp']}"
                f":measured_LRA={measured['input_lra']}"
                f":measured_thresh={measured['input_thresh']}"
                f":offset={measured['target_offset']}:linear=true")
    command = [ffmpeg, "-nostdin", "-hide_banner", "-nostats", "-y", "-i", str(src), "-af",
               _filters(trim, loudnorm), "-ar", str(OUTPUT_RATE), out]
    data = {"input": str(src), "out": out, "measured": measured, "command": command,
            "dry_run": dry_run}
    if dry_run:
        return ok(f"Would normalise {src.name} to {target} LUFS.", data)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    result = run(command, timeout=PASS_TIMEOUT_S)
    if not result.ok:
        return failed(f"ffmpeg failed to write {out}.", {**data, "output": result.stderr[-1500:]})
    return ok(f"Normalised {src.name} from {measured['input_i']} to {target} LUFS into {out}.",
              data, next=f"forjia audio report {out}")
