"""Finished notes and drum hits, studio and chip. Not a command."""

from __future__ import annotations

import math
import random

from synth_tones import PLAIN, PLUCKED, TONES, VOICES

RATE = 44100
TAU = 2 * math.pi
SIZE = 2048  # wavetable length
SOFT_START = 48  # samples (1 ms), so a loop that opens on a note does not click at the seam


def frequency(note: int) -> float:
    return 440.0 * 2 ** ((note - 69) / 12)


class Kit:
    """Wavetables and finished notes, kept because songs repeat them."""

    def __init__(self) -> None:
        self.tables: dict = {}
        self.notes: dict = {}
        self.sine = [math.sin(TAU * i / SIZE) for i in range(SIZE)]

    def table(self, name: str, freq: float, limit: float, program: int | None) -> list[float]:
        overtones, size = TONES.get(program, PLAIN)[:2]
        shape = overtones or VOICES[name][0]
        body = [(f * size, g, w * size) for f, g, w in VOICES[name][1]]
        top = max(1, min(80, int(min(RATE * 0.45, limit * 2.5) / freq)))
        key = (name, round(freq, 2), round(limit), program)
        if key not in self.tables:
            out, total = [0.0] * SIZE, 0.0
            for h in range(1, top + 1):
                hz = freq * h
                gain = shape(h) / (1 + (hz / max(limit, freq * 1.2)) ** 4)
                if body:
                    gain *= 0.25 + sum(g * math.exp(-((hz - f) / w) ** 2 / 2) for f, g, w in body)
                if gain < 1e-4:
                    continue
                total += gain * gain
                sine, spot = self.sine, (h * h * 37) % SIZE  # spread phases: a lower peak
                for i in range(SIZE):
                    out[i] += gain * sine[(spot + i * h) % SIZE]
            scale = 1 / math.sqrt(total or 1)
            self.tables[key] = [v * scale for v in out]
        return self.tables[key]

    def note(self, name: str, pitch: int, length: int, level: int,
             program: int | None = None) -> tuple[list, list]:
        program = program if program in TONES else None
        key = (name, pitch, length, level, *([] if program is None else [program]))
        if key not in self.notes:
            make, rng = self.pluck if name in PLUCKED else self.voice, random.Random(repr(key))
            self.notes[key] = make(name, pitch, length, level, rng, program)
        return self.notes[key]

    def voice(self, name: str, pitch: int, length: int, level: int, rng,
              program: int | None) -> tuple[list, list]:
        (_, _, bright, dark, fade, attack, decay, release, copies, detune, vibrato, breath, _,
         _) = VOICES[name]
        _, _, light, slow, ringing = TONES.get(program, PLAIN)
        bright, dark, attack = bright * light, dark * light, attack * slow
        decay, release = decay * ringing, release * ringing
        freq, force = frequency(pitch), level / 8
        count = length + int(release * RATE)
        first = self.table(name, freq, max(freq * 2, bright * (0.35 + 0.65 * force)), program)
        last = self.table(name, freq, max(freq * 1.5, dark * (0.5 + 0.5 * force)), program)
        depth, speed = vibrato
        left, right = [0.0] * count, [0.0] * count
        ring = decay * (220 / freq) ** 0.35 if decay else 0
        morph = [math.exp(-i * 64 / RATE / fade) for i in range(count // 64 + 1)]
        bend = [1 + depth * min(1, i * 64 / RATE / 0.4) * math.sin(TAU * speed * i * 64 / RATE)
                for i in range(count // 64 + 1)] if depth else None
        for copy in range(copies):
            place = 0 if copies == 1 else 2 * copy / (copies - 1) - 1
            step = freq * (1 + place * detune) / RATE * SIZE
            phase = rng.random() * SIZE
            side = place * (0.35 if copy % 2 else -0.35)  # sharp and flat copies on both sides
            to_left, to_right = 0.5 - side, 0.5 + side
            for block in range(0, count, 64):
                mix = morph[block // 64]
                rest, move = 1 - mix, step * bend[block // 64] if bend else step
                for i in range(block, min(block + 64, count)):
                    spot = int(phase) % SIZE
                    value = first[spot] * mix + last[spot] * rest
                    phase += move
                    left[i] += value * to_left
                    right[i] += value * to_right
        scale = (0.35 + 0.65 * force) * force / math.sqrt(copies)
        rise, fall = max(1, int(attack * RATE)), max(1, count - length)
        drop = 10 ** (-3 / (ring * RATE)) if ring else 1.0
        amp, air = scale, 0.0
        for i in range(count):
            env = amp
            if i < rise:
                env *= i / rise
            if i >= length:
                env *= (1 - (i - length) / fall) ** 2
            if breath:
                air += 0.25 * (rng.random() * 2 - 1 - air)
                hiss = breath * air * 3
                left[i] = (left[i] + hiss) * env
                right[i] = (right[i] + hiss) * env
            else:
                left[i] *= env
                right[i] *= env
            amp *= drop
        return left, right

    def pluck(self, name: str, pitch: int, length: int, level: int, rng,
              program: int | None) -> tuple[list, list]:
        _, _, light, _, ringing = TONES.get(program, PLAIN)
        ring, bright = PLUCKED[name][0] * ringing, min(1.0, PLUCKED[name][1] * light)
        freq, force = frequency(pitch), level / 8
        count = length + int(min(ring, 0.25) * RATE)
        period = RATE / freq - 0.5  # the averaging filter below adds half a sample
        size = max(2, int(period))
        frac = period - size
        tune = (1 - frac) / (1 + frac)
        smooth, held, line = 0.15 + 0.85 * bright * (0.5 + 0.5 * force), 0.0, []
        for _ in range(size):
            held += smooth * (rng.random() * 2 - 1 - held)
            line.append(held)
        mean = sum(line) / size
        pick = max(1, size // 5)  # where the finger meets the string
        line = [line[i] - mean - 0.7 * (line[i - pick] - mean) for i in range(size)]
        peak = max(map(abs, line)) or 1.0
        feed = 10 ** (-3 / (ring * (220 / freq) ** 0.3 * freq))
        out, spot, before, x1, y1 = [], 0, 0.0, 0.0, 0.0
        fall, gain = count - length, force / peak * 0.9
        for i in range(count):
            value = line[spot]
            average = 0.5 * (value + before) * feed
            before = value
            y1 = tune * average + x1 - tune * y1  # all-pass: the fraction of a sample in tune
            x1 = average
            line[spot] = y1
            spot = spot + 1 if spot + 1 < size else 0
            out.append(value * gain * min(1.0, i / SOFT_START)
                       * (1.0 if i < length else (1 - (i - length) / fall) ** 2))
        return out, out


def drum_hit(note: int, level: int) -> tuple[list[float], float]:
    """One hit of the drum kit and its place from left (-1) to right (1)."""
    rng, force = random.Random(note * 31 + level), level / 8
    kick, snare = note in (35, 36), note in (37, 38, 39, 40)
    hat, tom = note in (42, 44, 46), note in (41, 43, 45, 47, 48, 50)
    seconds = (0.42 if kick else 0.26 if snare else (0.3 if note == 46 else 0.07) if hat
               else 0.4 if tom else 1.3 if note in (49, 52, 55, 57) else 0.5 if note in (51, 53, 59)
               else 0.12)
    count, out = int(seconds * RATE), []
    phase, low, before, high = 0.0, 0.0, 0.0, 0.0
    base = 48 if kick else 185 if snare else 82 * 2 ** ((note - 41) / 12) if tom else 800
    ringing = [rng.uniform(3000, 11000) * TAU / RATE for _ in range(5)]
    for i in range(count):
        t, left = i / RATE, 1 - i / count
        white = rng.random() * 2 - 1
        if kick:
            phase += TAU * (base + 210 * math.exp(-t * 55) + 55 * math.exp(-t * 14)) / RATE
            low += 0.3 * (white - low)
            value = math.sin(phase) * left ** 2 + low * math.exp(-t * 350) * 0.7
        elif snare:
            phase += TAU * (base + 70 * math.exp(-t * 60)) / RATE
            high = 0.75 * (high + white - before)
            value = (0.55 * math.sin(phase) * math.exp(-t * 22)
                     + (0.45 * high + 0.25 * white) * math.exp(-t * 17))
        elif tom:
            phase += TAU * base * (1 + 0.5 * math.exp(-t * 18)) / RATE
            value = math.sin(phase) * left ** 2 + white * math.exp(-t * 120) * 0.2
        elif hat or seconds > 0.3:  # cymbals: filtered noise and a few ringing partials
            high = 0.45 * (high + white - before)
            ring = sum(math.sin(w * i) for w in ringing) * 0.07
            value = (high + ring) * math.exp(-t * (5 / seconds))
        else:
            phase += TAU * base / RATE
            value = (0.6 * math.sin(phase) + 0.4 * white) * math.exp(-t * 45)
        before = white
        out.append(value * force * (1.0 if kick else 0.75 if snare or tom else 0.42)
                   * min(1.0, i / SOFT_START, (count - i) / 200))
    place = 0 if kick or snare else 0.35 if hat else (note - 45) / 12 if tom else -0.4
    return out, place


def chip_note(program: int, pitch: int, length: int, level: int) -> list[float]:
    freq, volume = frequency(pitch), max(1, round(level * 15 / 8))
    bass, bell = 32 <= program < 40, program < 16 or program >= 112 or 24 <= program < 32
    duty = (0.5, 0.25, 0.125, 0.75)[program % 4]
    out, phase, step = [], 0.0, freq / RATE
    fall = max(1, int(0.004 * RATE))
    for i in range(length):
        if bass:  # 32-step triangle, always at full volume as on the hardware
            stair = int(phase * 32)
            value = ((stair if stair < 16 else 31 - stair) - 7.5) / 7.5 * 0.9
        else:
            now = volume
            if bell:
                now = volume * math.exp(-i / RATE * 5)
            elif i > length * 0.7:
                now = volume * 0.7
            value = (1 if phase < duty else -1) * round(now) / 15 * 0.5
        if length - i < fall:
            value *= (length - i) / fall
        out.append(value * min(1.0, i / SOFT_START))
        t = i / RATE
        phase += step * (1 + 0.006 * math.sin(TAU * 6 * t) if t > 0.25 and not bass else 1)
        phase -= int(phase)
    return out


def chip_drum(note: int, level: int) -> list[float]:
    kick, hat = note in (35, 36), note in (42, 44, 46)
    seconds, rate = (0.1, 0) if kick else (0.04, 22000) if hat else (0.14, 9000)
    if note in (46, 49, 51, 57):
        seconds, rate = 0.3, 16000
    register, held, due, phase, out = 1, 1.0, 0.0, 0.0, []
    count = int(seconds * RATE)
    for i in range(count):
        volume = round(level * 15 / 8 * (1 - i / count) ** 1.5) / 15
        if kick:
            phase += (50 + 190 * (1 - i / count) ** 3) / RATE
            stair = int(phase % 1 * 32)
            out.append(((stair if stair < 16 else 31 - stair) - 7.5) / 7.5 * (1 - i / count))
            continue
        if i >= due:
            bit = (register ^ (register >> 1)) & 1
            register = (register >> 1) | (bit << 14)
            held, due = (1.0 if register & 1 else -1.0), due + RATE / rate
        out.append(held * volume * (0.3 if hat else 0.5))
    for i in range(SOFT_START):
        out[i] *= i / SOFT_START
    return out
