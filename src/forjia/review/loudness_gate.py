"""Loudness gate: a full-mix capture against the platform target.

Targets: console/PC (home) -24 LUFS ±2 and mobile -18 LUFS ±2, true peak at or below -1 dBTP
(PlayStation loudness guidance as published by Audiokinetic, 2024; the same figures appear in
the Audio Standards Working Group's ASWG-R001). The audio-mix skill holds the sources.
The gate applies to a recording of the mixed game, not to single sound files.
"""

from __future__ import annotations

from forjia.audio.loudness import audio_files, measure
from forjia.envelope import Envelope, checked
from forjia.project.game_file import load_game_or_empty

TARGETS = {"console": (-24.0, 2.0), "pc": (-24.0, 2.0), "mobile": (-18.0, 2.0)}
MAX_TRUE_PEAK_DBTP = -1.0
MOBILE_TARGETS = {"android", "ios"}


def default_platform() -> str:
    targets = set((load_game_or_empty().get("game") or {}).get("targets") or [])
    return "mobile" if targets and targets <= MOBILE_TARGETS else "console"


def gate(paths: list[str], platform: str | None = None) -> Envelope:
    platform = platform or default_platform()
    target, tolerance = TARGETS[platform]
    results, problems = [], []
    for path in audio_files(paths):
        values = measure(path)
        results.append({"path": str(path), **values})
        lufs, peak = values["integrated_lufs"], values["true_peak_dbtp"]
        if lufs is None:
            problems.append(f"{path.name}: silent or unmeasurable")
        elif abs(lufs - target) > tolerance:
            problems.append(f"{path.name}: {lufs} LUFS, target {target} ±{tolerance} "
                            f"({platform})")
        if peak is not None and peak > MAX_TRUE_PEAK_DBTP:
            problems.append(f"{path.name}: true peak {peak} dBTP above {MAX_TRUE_PEAK_DBTP}")
    return checked(problems, f"Loudness within {target} ±{tolerance} LUFS ({platform}).",
                   f"{len(problems)} loudness problem(s).",
                   {"platform": platform, "target_lufs": target, "files": results},
                   next=None if not problems else
                   f"forjia audio normalize FILE --target {target} --out FILE")
