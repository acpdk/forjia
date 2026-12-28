"""Whether the files of the map exist, last long enough and can be heard. Not a command."""

from __future__ import annotations

import array
import shutil
import subprocess
import sys
import wave
from pathlib import Path

from sound_map import KEEP, takes_of, unread_files

MIN_MUSIC_S = 8.0  # a music file shorter than this is a jingle, not a cue; common practice
SILENT_PEAK = 0.01  # a file whose peak stays under this share of full scale is silence
PROBE_RATE = 48000  # Hz, stereo: how ffmpeg hands over a compressed file to measure
PROBE_TIMEOUT_S = 120
AUDIO_MAGIC = {b"RIFF": "wav", b"OggS": "ogg", b"fLaC": "flac", b"ID3": "mp3"}


def pcm_peak(raw: bytes) -> float:
    samples = array.array("h", raw[:len(raw) // 2 * 2])
    if sys.byteorder == "big":
        samples.byteswap()
    return max(max(samples), -min(samples)) / 32768 if samples else 0.0


def decoded_facts(path: Path) -> tuple[float, float] | None:
    """Seconds and peak of any audio file ffmpeg reads; None when this computer has no ffmpeg."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        return None
    try:
        done = subprocess.run([ffmpeg, "-v", "error", "-nostdin", "-i", str(path), "-vn", "-ac",
                               "2", "-ar", str(PROBE_RATE), "-f", "s16le", "-"],
                              capture_output=True, timeout=PROBE_TIMEOUT_S, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise ValueError(f"ffmpeg did not finish: {exc}") from exc
    if done.returncode or not done.stdout:
        said = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise ValueError(said[-1] if said else "no sound in it")
    return len(done.stdout) / 4 / PROBE_RATE, pcm_peak(done.stdout)


def wav_facts(path: Path) -> tuple[float, float] | None:
    with wave.open(str(path), "rb") as audio:
        frames, rate, width = audio.getnframes(), audio.getframerate(), audio.getsampwidth()
        raw = audio.readframes(frames)
    return (frames / rate, pcm_peak(raw)) if width == 2 else decoded_facts(path)


def file_problems(data: dict, root: Path, only: str | None) -> tuple[list[str], list[str]]:
    """Problems, and the files nothing here can measure."""
    problems = unread_files(data)
    unmeasured: list[str] = []
    wanted = []
    if only in (None, "music"):
        wanted += [("music", s["state"], s["music"]) for s in data["states"]
                   if s.get("music") not in (None, "", KEEP)]
    if only in (None, "sfx"):
        wanted += [("sfx", e["event"], f) for e in data["events"] for f in takes_of(e)]
    for kind, owner, name in wanted:
        path = root / name
        label = f"{kind} for {owner} ({name})"
        if not path.is_file() or path.stat().st_size == 0:
            problems.append(f"{label}: file missing or empty")
            continue
        with path.open("rb") as handle:
            head = handle.read(4)
        fmt = next((f for magic, f in AUDIO_MAGIC.items() if head.startswith(magic)), None)
        if fmt is None and head[:2] in (b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"):
            fmt = "mp3"
        if fmt is None:
            problems.append(f"{label}: not a WAV, OGG, FLAC or MP3 file")
            continue
        try:
            facts = (wav_facts if fmt == "wav" else decoded_facts)(path)
        except (wave.Error, EOFError, ValueError, ZeroDivisionError) as exc:
            problems.append(f"{label}: unreadable {fmt.upper()}: {exc}")
            continue
        if facts is None:
            unmeasured.append(name)
            continue
        seconds, peak = facts
        if peak < SILENT_PEAK:
            problems.append(f"{label}: the file is silent")
        if kind == "music" and seconds < MIN_MUSIC_S:
            problems.append(f"{label}: {seconds:.1f} s is too short for a music cue "
                            f"(at least {MIN_MUSIC_S:.0f} s)")
    return problems, unmeasured
