"""Measure loudness with ffmpeg's ebur128 filter (EBU R128 / ITU-R BS.1770)."""

from __future__ import annotations

import re
from pathlib import Path

from forjia.cache import cached
from forjia.env.tools import require
from forjia.envelope import BadInput, Envelope, checked
from forjia.proc import run

MEASURE_TIMEOUT_S = 300
SUMMARY_RE = {
    "integrated_lufs": re.compile(r"\bI:\s+(-?[\d.]+|-inf)\s+LUFS"),
    "loudness_range_lu": re.compile(r"\bLRA:\s+(-?[\d.]+)\s+LU\b"),
    "true_peak_dbtp": re.compile(r"\bPeak:\s+(-?[\d.]+|-inf)\s+dBFS"),
}
AUDIO_SUFFIXES = {".wav", ".ogg", ".mp3", ".flac", ".opus", ".aiff", ".aif", ".m4a"}


def parse_summary(output: str) -> dict:
    """Values from the final `Summary:` block of ebur128 output (None when absent)."""
    _, _, summary = output.rpartition("Summary:")
    values = {}
    for key, pattern in SUMMARY_RE.items():
        match = pattern.search(summary)
        raw = match.group(1) if match else None
        values[key] = None if raw in (None, "-inf") else float(raw)
    return values


def measure(path: Path) -> dict:
    ffmpeg = require("ffmpeg", "measure loudness")

    def compute(target: Path) -> dict:
        result = run([ffmpeg, "-nostdin", "-nostats", "-hide_banner", "-i", str(target),
                      "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
                     timeout=MEASURE_TIMEOUT_S)
        if not result.ok:
            raise BadInput(f"ffmpeg could not read {target.name}: {result.stderr[-300:]}")
        return parse_summary(result.stderr)

    return cached("loudness", path, compute)


def audio_files(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            files += sorted(p for p in path.rglob("*") if p.suffix.lower() in AUDIO_SUFFIXES)
        elif path.is_file():
            files.append(path)
        else:
            raise BadInput(f"Not found: {raw}")
    if not files:
        raise BadInput("No audio files found.")
    return files


def report(paths: list[str]) -> Envelope:
    results = [{"path": str(p), **measure(p)} for p in audio_files(paths)]
    silent = [r["path"] for r in results if r["integrated_lufs"] is None]
    problems = [f"{p}: no measurable loudness (silent?)" for p in silent]
    return checked(problems, f"Measured {len(results)} file(s).",
                   f"{len(problems)} file(s) could not be measured.", {"files": results},
                   next="forjia review loudness PATH --platform console|mobile|pc")
