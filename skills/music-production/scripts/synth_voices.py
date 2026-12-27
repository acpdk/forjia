"""The built-in instruments of midi_song.py: a studio set and a chip set, with nothing installed.

studio  stereo. Each General MIDI family is a band-limited wavetable voice (its own overtones,
        body resonances, brightness that fades, detuned copies, vibrato) or a plucked string
        (Karplus-Strong), and each program of a family has a tone of its own (TONES),
        with a drum kit, an echo and a room. Every tail that passes the loop end rings into the
        loop start, so a loop has no gap and no cut reverb.
chip    mono. Pulse waves with four duty cycles, a stepped triangle for the bass, and shift-register
        noise for the drums, with 16 volume levels and no room, like an 8-bit console.

render() returns the channels; the same song always gives the same samples. Standard library only.
"""

from __future__ import annotations

from array import array

from synth_notes import RATE, Kit, chip_drum, chip_note, drum_hit
from synth_tones import PLUCKED, ROOM, VOICES, instrument, program_of

COMBS, ALLPASSES = (1557, 1617, 1491, 1422, 1277, 1356), (556, 441)  # as in Freeverb


def add(target: array, part: list[float], start: int, gain: float, loop: bool) -> None:
    size = len(target)
    for i, value in enumerate(part, start):
        if i >= size:
            if not loop:
                break
            i %= size  # the tail rings into the start of the loop
        target[i] += value * gain


def echo(left: array, right: array, delay: int, mix: float, loop: bool) -> None:
    """Three repeats that swap sides."""
    size, dry_left, dry_right = len(left), left[:], right[:]
    for turn in range(1, 4):
        gain, shift = mix * 0.5 ** (turn - 1), delay * turn
        a, b = (dry_right, dry_left) if turn % 2 else (dry_left, dry_right)
        for i in range(size if loop else max(0, size - shift)):
            spot = (i + shift) % size
            left[spot] += a[i] * gain
            right[spot] += b[i] * gain


def room(signal: array, ring: float, side: int, loop: bool) -> list[float]:
    """The diffuse sound of a room. A loop is played twice and the second pass kept, so the tail
    of the end is already ringing at the start."""
    passes = 2 if loop else 1
    size = len(signal)
    warm = 0 if not loop else max(0, size - int(ring * 1.2 * RATE))  # only the tail matters
    source = [*signal[warm:], *signal] if passes == 2 else list(signal)
    out = [0.0] * len(source)
    for length in COMBS:
        length += side * 23
        feed, buffer, held, spot = 10 ** (-3 * length / (ring * RATE)), [0.0] * length, 0.0, 0
        for i, value in enumerate(source):
            y = buffer[spot]
            held = y * 0.65 + held * 0.35
            buffer[spot] = value + held * feed
            out[i] += y
            spot = spot + 1 if spot + 1 < length else 0
    for length in ALLPASSES:
        length += side * 23
        buffer, spot = [0.0] * length, 0
        for i, value in enumerate(out):
            y = buffer[spot]
            buffer[spot] = value + y * 0.5
            out[i] = y - value
            spot = spot + 1 if spot + 1 < length else 0
    return out[len(out) - size:]


def notes_of(song: dict, to_pitch) -> list[tuple]:
    bpm = float(song.get("bpm", 120))
    out = []
    for index, track in enumerate(song["tracks"]):
        channel = int(track.get("channel", index if index < 9 else index + 1))
        for note in track.get("notes", []):
            level = max(1, min(8, round((int(note[3]) if len(note) > 3 else 90) / 16)))
            out.append((index, channel == 9, int(float(note[0]) * 60 / bpm * RATE),
                        max(1, int(float(note[1]) * 60 / bpm * RATE)), to_pitch(note[2]), level))
    return out


def render(song: dict, count: int, to_pitch, sound: str) -> list[array]:
    """The song as one (chip) or two (studio) channels of `count` samples, not yet scaled."""
    loop, tracks = bool(song.get("bars")), song["tracks"]
    if sound == "chip":
        out, hits = array("d", bytes(8 * count)), {}
        for index, drums, start, length, pitch, level in notes_of(song, to_pitch):
            program = int(tracks[index].get("program", 0))
            key = (drums, program, pitch, length, level)
            if key not in hits:
                hits[key] = (chip_drum(pitch, level) if drums
                             else chip_note(program, pitch, length, level))
            add(out, hits[key], start, float(tracks[index].get("gain", 1)), loop)
        return [out]
    kit = Kit()
    main = [array("d", bytes(8 * count)) for _ in range(2)]
    wet = [array("d", bytes(8 * count)) for _ in range(2)]
    beds: dict[int, list[array]] = {}
    drums_made: dict = {}
    for index, drums, start, length, pitch, level in notes_of(song, to_pitch):
        track = tracks[index]
        gain = float(track.get("gain", 1))
        if drums:
            if (pitch, level) not in drums_made:
                drums_made[pitch, level] = drum_hit(pitch, level)
            hit, place = drums_made[pitch, level]
            left = right = hit
            send = 0.02 if pitch in (35, 36) else 0.16
        else:
            name = instrument(track)
            left, right = kit.note(name, pitch, length, level, program_of(track))
            place = max(-1.0, min(1.0, float(track.get("pan", 0))))
            send, own = (PLUCKED[name][2:] if name in PLUCKED else VOICES[name][12:])
            gain *= own * 0.5
        send = float(track.get("reverb", send))
        target = main
        if track.get("echo"):
            target = beds.setdefault(index, [array("d", bytes(8 * count)) for _ in range(2)])
        for side, part in enumerate((left, right)):
            level_side = gain * (1 - max(0.0, place if side == 0 else -place) * 0.8)
            add(target[side], part, start, level_side, loop)
            if send:
                add(wet[side], part, start, level_side * send, loop)
    beat = 60 / float(song.get("bpm", 120)) * RATE
    for index, bed in beds.items():
        echo(bed[0], bed[1], max(1, int(beat * 0.75)), float(tracks[index]["echo"]), loop)
        for side in range(2):
            for i, value in enumerate(bed[side]):
                main[side][i] += value
    ring = ROOM[song.get("room", "room")]
    if ring:
        for side in range(2):
            for i, value in enumerate(room(wet[side], ring, side, loop)):
                main[side][i] += value * 0.22
    return main
