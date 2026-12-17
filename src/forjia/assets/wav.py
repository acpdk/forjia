"""WAV checks with the standard `wave` module: rate, channels, duration, peak."""

from __future__ import annotations

import array
import math
import sys
import wave
from pathlib import Path

GAME_RATES = (44100, 48000)
CLIP_DBFS = -0.1
SILENCE_DBFS = -60.0
TYPECODES = {1: "b", 2: "h", 4: "i"}
FRAMES_PER_READ = 1 << 16


def _peak(handle: wave.Wave_read, width: int) -> float:
    """Largest absolute sample as a fraction of full scale."""
    full_scale = float(1 << (8 * width - 1))
    peak = 0
    while frames := handle.readframes(FRAMES_PER_READ):
        if width == 3:
            samples = [int.from_bytes(frames[i:i + 3], "little", signed=True)
                       for i in range(0, len(frames), 3)]
        elif width == 1:
            samples = [b - 128 for b in frames]
        else:
            samples = array.array(TYPECODES[width], frames)
            if sys.byteorder == "big":
                samples.byteswap()
        peak = max(peak, max((abs(s) for s in samples), default=0))
    return peak / full_scale


def to_dbfs(fraction: float) -> float | None:
    return round(20 * math.log10(fraction), 2) if fraction > 0 else None


def analyse(path: Path) -> dict:
    """Raises wave.Error for formats the module cannot read (float, compressed)."""
    with wave.open(str(path), "rb") as handle:
        rate, channels = handle.getframerate(), handle.getnchannels()
        width, frames = handle.getsampwidth(), handle.getnframes()
        peak = _peak(handle, width)
    peak_db = to_dbfs(peak)
    warnings = []
    if rate not in GAME_RATES:
        warnings.append(f"sample rate {rate} Hz: engines expect 44100 or 48000")
    if peak_db is not None and peak_db >= CLIP_DBFS:
        warnings.append(f"peak {peak_db} dBFS: likely clipping")
    if peak_db is None or peak_db < SILENCE_DBFS:
        warnings.append("file is silent or nearly silent")
    return {"kind": "audio", "format": "wav", "sample_rate": rate, "channels": channels,
            "bit_depth": width * 8, "duration_s": round(frames / rate, 3) if rate else 0,
            "peak_dbfs": peak_db, "warnings": warnings}
