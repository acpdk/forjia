#!/usr/bin/env python3
"""Write a song the agent composed as a Standard MIDI File and render it to WAV, no window.

Usage:
  python midi_song.py SONG.json --out song.mid [--render song.wav] [--soundfont FILE.sf2]
                      [--synth auto|fluidsynth|builtin] [--sound studio|chip]
                      [--stems DIR] [--dry-run]

SONG.json:
  {"bpm": 110, "time_signature": [4, 4], "bars": 8,
   "tracks": [{"name": "lead", "program": 80, "channel": 0,
               "notes": [[0, 1, "E4", 96], [1, 0.5, "G4"], ...]},     # beat, beats, pitch, vel
              {"name": "drums", "channel": 9, "notes": [[0, 0.25, 36], ...]}]}
Pitches are note names (C4 = 60) or MIDI numbers; channel 9 is General MIDI drums; program is
the General MIDI instrument number 0-127. Checks: notes inside the loop of `bars`, velocities
1-127, at most 16 channels, no overlapping notes of the same pitch on a track (they cut each
other off). For the built-in instruments a song may add "sound" (studio or chip) and "room" (none,
room, hall, cathedral), and a track "instrument" (a voice of synth_tones.py, such as pad,
strings, epiano, synthbass), "pan" -1 to 1, "gain", "reverb" 0 to 1 and "echo" 0 to 0.9.
--render runs `fluidsynth -ni -F WAV -r 44100 SOUNDFONT MIDI`; with `bars` set, both renders last
exactly those bars and the tails that ring past them start the loop. With "room": "none" in the
song the FluidSynth render has no reverb and no chorus either. Without --soundfont it looks for
FORJIA_SOUNDFONT and the usual system SoundFont paths. --synth builtin renders with the instruments
of synth_voices.py: a stereo studio set, or with --sound chip (or "sound": "chip" in the song) the
pulse, triangle and noise of an 8-bit console. A run never ends without music because FluidSynth or
a SoundFont is missing: `auto` (the default) uses FluidSynth when both are found and the built-in
instruments otherwise, and says so in `warnings`; chip music always uses the built-in ones, because
no SoundFont sounds like the hardware. --stems also renders each track alone to DIR/<track>.wav;
with `bars` set, every track ends on the loop end, so stems and the mix have the same length;
`under_mix_db` says how far each track stays under the mix where it is loudest, with a warning for
one that is too low to be heard. Prints one JSON object.
Exit codes: 0 ok, 1 a check or the render failed, 2 bad input, 3 `--synth fluidsynth` and
fluidsynth or the soundfont not found. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import array
import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import traceback
import wave
from pathlib import Path

import synth_tones
import synth_voices

TICKS = 480  # ticks per quarter note, common practice
NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NOTE_RE = re.compile(r"^([A-Ga-g])([#b]?)(-?\d)$")
RENDER_TIMEOUT_S = 600
RATE = 44100  # Hz, the same rate as the FluidSynth render
WINDOW_S = 0.4  # the EBU R 128 momentary window
UNHEARD_DB = 24  # a part this far under the mix at its loudest is masked; common practice
PEAK = 0.89  # about -1 dBFS sample peak after the built-in render; common practice
SOUNDFONTS = ("/usr/share/sounds/sf2/FluidR3_GM.sf2", "/usr/share/soundfonts/FluidR3_GM.sf2",
              "/usr/share/sounds/sf2/default-GM.sf2", "/usr/share/soundfonts/default.sf2",
              "/opt/homebrew/share/soundfonts/default.sf2",
              "/usr/local/share/soundfonts/default.sf2")


def pitch(value) -> int:
    if isinstance(value, int) and 0 <= value <= 127:
        return value
    match = NOTE_RE.match(str(value))
    if not match:
        raise ValueError(f"pitch {value!r} is not a note name like C4 or a number 0-127")
    letter, accidental, octave = match.groups()
    number = 12 * (int(octave) + 1) + NAMES[letter.upper()] + {"#": 1, "b": -1, "": 0}[accidental]
    if not 0 <= number <= 127:
        raise ValueError(f"pitch {value!r} is outside MIDI range")
    return number


def varlen(value: int) -> bytes:
    out = [value & 0x7F]
    while value > 0x7F:
        value >>= 7
        out.insert(0, (value & 0x7F) | 0x80)
    return bytes(out)


def track_chunk(events: list[tuple[int, bytes]], end: int = 0) -> bytes:
    body, last = b"", 0
    for tick, data in sorted(events, key=lambda e: (e[0], e[1][0] & 0xF0 != 0x80)):
        body += varlen(tick - last) + data
        last = tick
    body += varlen(max(0, end - last)) + b"\xff\x2f\x00"  # end of track on the loop end
    return b"MTrk" + struct.pack(">I", len(body)) + body


def build(song: dict) -> tuple[bytes, list[str], dict]:
    bpm = float(song.get("bpm", 120))
    numerator, denominator = song.get("time_signature", [4, 4])
    if not 20 <= bpm <= 300 or denominator not in (2, 4, 8, 16):
        raise ValueError("bpm must be 20-300 and the time signature denominator 2, 4, 8 or 16")
    beats_per_bar = numerator * 4 / denominator
    loop_beats = song.get("bars", 0) * beats_per_bar
    tempo = int(60_000_000 / bpm)
    meta = [(0, b"\xff\x51\x03" + tempo.to_bytes(3, "big")),
            (0, b"\xff\x58\x04" + bytes([numerator, denominator.bit_length() - 1, 24, 8]))]
    end = int(loop_beats * TICKS)
    chunks, problems, channels = [track_chunk(meta, end)], [], set()
    for index, track in enumerate(song.get("tracks", [])):
        label = track.get("name", f"track {index + 1}")
        channel = int(track.get("channel", index if index < 9 else index + 1))
        if not 0 <= channel <= 15:
            raise ValueError(f"{label}: channel must be 0-15")
        channels.add(channel)
        events = [(0, b"\xff\x03" + varlen(len(label.encode())) + label.encode())]
        if channel != 9:
            events.append((0, bytes([0xC0 | channel, int(track.get("program", 0)) & 0x7F])))
        sounding: dict[int, float] = {}
        for note in sorted(track.get("notes", []), key=lambda n: n[0]):
            start, length, value = float(note[0]), float(note[1]), pitch(note[2])
            velocity = int(note[3]) if len(note) > 3 else 90
            if not 1 <= velocity <= 127 or length <= 0 or start < 0:
                problems.append(f"{label}: note {note} needs start >= 0, length > 0, "
                                "velocity 1-127")
                continue
            if loop_beats and start + length > loop_beats + 1e-9:
                problems.append(f"{label}: note {note} ends after the {song['bars']}-bar loop")
            if sounding.get(value, -1) > start + 1e-9:
                problems.append(f"{label}: {note[2]} at beat {start} overlaps the same pitch")
            sounding[value] = start + length
            on, off = int(start * TICKS), int((start + length) * TICKS)
            events += [(on, bytes([0x90 | channel, value, velocity])),
                       (off, bytes([0x80 | channel, value, 0]))]
        chunks.append(track_chunk(events, end))
    if not song.get("tracks"):
        raise ValueError("the song has no tracks")
    header = b"MThd" + struct.pack(">IHHH", 6, 1, len(chunks), TICKS)
    seconds = (loop_beats or max((float(n[0]) + float(n[1]) for t in song["tracks"]
                                  for n in t.get("notes", [])), default=0)) * 60 / bpm
    return header + b"".join(chunks), problems, {"seconds": round(seconds, 2),
                                                 "channels": sorted(channels)}


def render(synth: str, soundfont: str, midi: Path, wav: Path, dry: bool) -> str | None:
    effects = ["-R", "0", "-C", "0"] if dry else []  # FluidSynth has both on
    result = subprocess.run([synth, "-ni", *effects, "-F", str(wav), "-r", "44100", soundfont,
                             str(midi)], capture_output=True, text=True,
                            timeout=RENDER_TIMEOUT_S, check=False)
    if result.returncode or not wav.is_file() or wav.stat().st_size <= 44:
        return f"fluidsynth did not write {wav.name}: " + (result.stderr or result.stdout)[-300:]
    return None


def wrap_tail(wav: Path, song: dict, scale: float | None = None) -> float:
    """Give a FluidSynth render the length of the song's bars: what rings past them is added to the
    start, as in the built-in render, so the loop has no gap and no cut reverb. Returns the scale
    that keeps the sum under full scale; stems pass the mix's scale so their balance stays."""
    with wave.open(str(wav), "rb") as audio:
        channels, width, rate = audio.getnchannels(), audio.getsampwidth(), audio.getframerate()
        raw = audio.readframes(audio.getnframes())
    if width != 2:
        raise ValueError(f"{wav.name}: expected a 16-bit render, got {8 * width}-bit")
    samples = array.array("h", raw)
    if sys.byteorder == "big":
        samples.byteswap()
    size = loop_frames(song, rate) * channels
    loop = array.array("l", samples[:size]) + array.array("l", [0]) * max(0, size - len(samples))
    for start in range(size, len(samples), size):
        for i, value in enumerate(samples[start:start + size]):
            loop[i] += value
    if scale is None:
        peak = max(max(loop), -min(loop)) / 32767
        scale = PEAK / peak if peak > 1 else 1.0
    pcm = array.array("h", (max(-32767, min(32767, int(v * scale))) for v in loop))
    write_wav(wav, pcm, channels, rate)
    return scale


def loop_frames(song: dict, rate: int) -> int:
    numerator, denominator = song.get("time_signature", [4, 4])
    beats = song.get("bars", 0) * numerator * 4 / denominator
    return round(beats * 60 / float(song.get("bpm", 120)) * rate)


def write_wav(wav: Path, pcm: array.array, channels: int, rate: int) -> None:
    if sys.byteorder == "big":
        pcm.byteswap()
    wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(wav), "wb") as out:
        out.setnchannels(channels)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(pcm.tobytes())


def window_levels(wav: Path) -> list[float]:
    """The mean square of each window of a 16-bit render, over all its channels."""
    with wave.open(str(wav), "rb") as audio:
        size = max(1, round(WINDOW_S * audio.getframerate())) * audio.getnchannels()
        samples = array.array("h", audio.readframes(audio.getnframes()))
    if sys.byteorder == "big":
        samples.byteswap()
    return [sum(v * v for v in part) / len(part)
            for part in (samples[i:i + size] for i in range(0, len(samples), size))]


def under_mix(mix: list[float], stem: Path) -> float | None:
    """How many dB the stem is under the mix in its loudest window; None when it is silent."""
    own = window_levels(stem)
    loudest = max(range(min(len(own), len(mix))), key=own.__getitem__, default=None)
    if loudest is None or not own[loudest] or not mix[loudest]:
        return None
    return round(10 * math.log10(mix[loudest] / own[loudest]), 1)


def builtin_render(song: dict, wav: Path, scale: float | None = None,
                   sound: str = "studio") -> float:
    """Render the song to a 16-bit WAV with the built-in instruments, deterministically.
    The mix is scaled to a -1 dBFS peak; stems pass the mix's scale so their balance stays."""
    last = max((float(n[0]) + float(n[1]) for t in song["tracks"] for n in t.get("notes", [])),
               default=0)
    count = loop_frames(song, RATE) or round(last * 60 / float(song.get("bpm", 120)) * RATE)
    channels = synth_voices.render(song, count, pitch, sound)
    if scale is None:
        peak = max((max(map(abs, c), default=0.0) for c in channels), default=0.0)
        scale = PEAK / peak if peak else 1.0
    pcm = array.array("h", (int(max(-1.0, min(1.0, v * scale)) * 32767)
                            for frame in zip(*channels) for v in frame))
    write_wav(wav, pcm, len(channels), RATE)
    return scale


def find_soundfont(given: str | None) -> str | None:
    for candidate in (given, os.environ.get("FORJIA_SOUNDFONT"), *([] if given else SOUNDFONTS)):
        if candidate and Path(candidate).is_file():
            return candidate
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("song")
    parser.add_argument("--out", required=True)
    parser.add_argument("--render")
    parser.add_argument("--soundfont")
    parser.add_argument("--synth", choices=("auto", "fluidsynth", "builtin"), default="auto")
    parser.add_argument("--sound", choices=synth_tones.SOUNDS,
                        help="built-in instruments; default: the song's `sound`, else studio")
    parser.add_argument("--stems", help="also render each track alone into this folder")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)

    warnings: list[str] = []

    def emit(ok: bool, summary: str, data: dict, code: int) -> int:
        print(json.dumps({"ok": ok, "summary": summary, "data": data, "warnings": warnings,
                          "next": None}))
        return code

    try:
        song = json.loads(Path(args.song).read_text(encoding="utf-8"))
        synth_tones.check(song)
        midi, problems, info = build(song)
    except (OSError, ValueError, TypeError, IndexError, KeyError) as exc:
        return emit(False, f"bad input: {exc}", {}, 2)
    if problems:
        return emit(False, f"{len(problems)} problem(s) in the song.", {"problems": problems}, 1)
    data = {"midi": args.out, **info, "dry_run": args.dry_run}
    if args.dry_run:
        return emit(True, f"Would write {args.out} ({info['seconds']} s).", data, 0)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_bytes(midi)
    if args.stems and not song.get("bars"):
        return emit(False, "--stems needs `bars` in the song, so every stem has its length",
                    data, 2)
    if not args.render:
        return emit(True, f"Wrote {args.out} ({info['seconds']} s).", data, 0)
    sound = args.sound or song.get("sound", "studio")
    if sound == "chip" and args.synth == "auto":
        args.synth = "builtin"
    synth = shutil.which("fluidsynth") if args.synth != "builtin" else None
    soundfont = find_soundfont(args.soundfont) if args.synth != "builtin" else None
    if args.synth == "fluidsynth" and not (synth and soundfont):
        return emit(False, "rendering needs fluidsynth on PATH and a SoundFont (--soundfont "
                    "FILE.sf2 or FORJIA_SOUNDFONT; tool-setup installs both), or --synth builtin",
                    data, 3)
    use_builtin = not (synth and soundfont)
    if use_builtin and args.synth == "auto":
        warnings.append("fluidsynth or a SoundFont was not found: rendered with the built-in "
                        "synthesiser; install them (tool-setup) for recorded instruments")
    data.update(wav=args.render, synth="builtin" if use_builtin else "fluidsynth")
    if use_builtin:
        data["sound"] = sound

    mix_scale: list[float] = []

    def render_one(part: dict, midi_path: Path, wav_path: Path) -> str | None:
        if use_builtin:
            mix_scale.append(builtin_render(part, wav_path, mix_scale[0] if mix_scale else None,
                                            sound))
            return None
        failed = render(synth, soundfont, midi_path, wav_path, part.get("room") == "none")
        if not failed and part.get("bars"):
            try:
                mix_scale.append(wrap_tail(wav_path, part, mix_scale[0] if mix_scale else None))
            except (wave.Error, EOFError, ValueError) as exc:
                failed = f"the render cannot be wrapped into a loop: {exc}"
        return failed

    error = render_one(song, Path(args.out), Path(args.render))
    if not error and args.stems:
        stems, data["stems"], data["under_mix_db"] = Path(args.stems), [], {}
        mix = window_levels(Path(args.render))
        stems.mkdir(parents=True, exist_ok=True)
        for track in song["tracks"]:
            name = re.sub(r"[^A-Za-z0-9_-]+", "_", track.get("name", "track"))
            # each stem keeps the song's length, so layers stay in sync in the engine
            solo = dict(song, tracks=[track])
            (stems / f"{name}.mid").write_bytes(build(solo)[0])
            error = render_one(solo, stems / f"{name}.mid", stems / f"{name}.wav")
            data["stems"].append(str(stems / f"{name}.wav"))
            if error:
                break
            data["under_mix_db"][name] = low = under_mix(mix, stems / f"{name}.wav")
            if low is None or low > UNHEARD_DB:
                warnings.append(f"{name} cannot be heard: " + ("it is silent" if low is None else
                                f"{low:g} dB under the mix where it is loudest") +
                                "; raise its velocity or gain, or take it out")
    if error:
        return emit(False, error, data, 1)
    return emit(True, f"Wrote {args.out} and rendered {args.render} ({data['synth']}).", data, 0)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        frame = traceback.extract_tb(exc.__traceback__)[-1]
        where = f"line {frame.lineno} of {Path(frame.filename).name}"
        said = f"bad input: {type(exc).__name__}: {exc} ({where})"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
