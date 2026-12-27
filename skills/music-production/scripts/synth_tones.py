"""The instruments of the synthesiser: their overtones, their settings and which one a track gets.
Not a command."""

from __future__ import annotations

SOUNDS = ("studio", "chip")
ROOM = {"none": 0.0, "room": 0.7, "hall": 2.0, "cathedral": 3.6}  # ring to -60 dB in seconds


def saw(h: int) -> float:
    return 1 / h


def odd(h: int) -> float:
    return 1 / h if h % 2 else 0.04 / h


def drawbars(h: int) -> float:
    return {1: 1, 2: 0.8, 3: 0.6, 4: 0.45, 6: 0.3, 8: 0.3}.get(h, 0)


def few(h: int) -> float:
    return 1 / h ** 2.2


def reedy(h: int) -> float:
    return 0.5 if h == 1 else h ** -0.8


def rolloff(power: float):
    return lambda h: h ** -power


def partials(**gains: float):
    """Only these overtones: partials(h1=1, h4=0.5)."""
    return lambda h: gains.get(f"h{h}", 0)


# Voices: overtones, body resonances (Hz, gain, width), bright and dark overtone limits (Hz),
# seconds to fade from bright to dark, attack, decay (0 = held), release, copies, detune, vibrato
# (depth, Hz), breath noise, room send, gain. Values set by comparing spectra (common practice).
VOICES = {
    "piano": (saw, (), 5200, 900, 0.5, 0.002, 2.6, 0.18, 2, 0.0007, (0, 0), 0.02, 0.3, 1.0),
    "epiano": (few, ((1800, 1.5, 700),), 4200, 700, 0.35, 0.002, 2.2, 0.2, 2, 0.001,
               (0, 0), 0.0, 0.3, 1.0),
    "bell": (lambda h: {1: 1, 3: 0.5, 4: 0.6, 7: 0.35, 11: 0.2}.get(h, 0), (), 12000, 1500, 0.6,
             0.001, 1.9, 0.6, 2, 0.0012, (0, 0), 0.0, 0.45, 0.8),
    "organ": (drawbars, (), 9000, 9000, 1, 0.012, 0, 0.07, 2, 0.0015, (0.0025, 5.8), 0.0,
              0.35, 0.7),
    "strings": (saw, ((480, 1.2, 180), (1150, 0.9, 350), (2700, 0.8, 700)), 6500, 4200, 1.2, 0.11,
                0, 0.32, 5, 0.0055, (0.0028, 5.3), 0.012, 0.5, 0.7),
    "choir": (saw, ((620, 4, 110), (1080, 2.6, 130), (2650, 1.5, 200), (3300, 0.8, 250)), 4500,
              3600, 1.5, 0.16, 0, 0.4, 5, 0.007, (0.004, 5.0), 0.03, 0.6, 0.8),
    "brass": (saw, ((900, 1.4, 500),), 6000, 2600, 0.35, 0.035, 0, 0.09, 3, 0.0022, (0.002, 5.2),
              0.006, 0.4, 0.8),
    "reed": (odd, ((1300, 1.6, 400), (3000, 1.0, 600)), 6000, 4200, 0.5, 0.03, 0, 0.07, 1, 0,
             (0.0035, 5.2), 0.02, 0.4, 0.8),
    "flute": (few, (), 4000, 2600, 0.4, 0.05, 0, 0.09, 1, 0, (0.004, 5.0), 0.09, 0.45, 0.9),
    "lead": (saw, (), 9500, 3200, 0.45, 0.006, 0, 0.09, 5, 0.0065, (0.002, 5.5), 0.0, 0.3, 0.7),
    "pad": (saw, (), 2600, 1100, 2.4, 0.35, 0, 0.7, 5, 0.009, (0.001, 0.7), 0.004, 0.6, 0.7),
    "bass": (saw, (), 2600, 320, 0.28, 0.004, 0, 0.05, 1, 0, (0, 0), 0.0, 0.03, 1.15),
    "synthbass": (saw, ((160, 1.0, 90),), 3800, 420, 0.22, 0.003, 0, 0.045, 3, 0.004,
                  (0, 0), 0.0, 0.03, 1.1),
    "sfx": (few, ((900, 2, 300),), 7000, 1200, 1.5, 0.2, 0, 0.8, 5, 0.012, (0.003, 0.4), 0.05,
            0.7, 0.6),
}

# Plucked strings: seconds to -60 dB, brightness 0-1, room send, gain
PLUCKED = {"guitar": (2.2, 0.55, 0.3, 1.0), "steel": (2.8, 0.8, 0.3, 1.0),
           "muted": (0.35, 0.4, 0.15, 1.0), "harp": (2.6, 0.45, 0.5, 1.0),
           "pizzicato": (0.45, 0.35, 0.4, 1.0), "koto": (1.4, 0.9, 0.35, 1.0)}
FAMILIES = ("piano", "bell", "organ", "guitar", "bass", "strings", "strings", "brass", "reed",
            "flute", "lead", "pad", "sfx", "koto", "bell", "sfx")
PROGRAMS = {4: "epiano", 5: "epiano", 6: "harp", 7: "koto", 25: "steel", 26: "muted", 27: "steel",
            28: "muted", 38: "synthbass", 39: "synthbass", 45: "pizzicato", 46: "harp",
            47: "epiano", 52: "choir", 53: "choir", 54: "choir", 91: "choir", 109: "reed",
            110: "strings", 111: "reed"}

# How a General MIDI program differs from the voice it shares, so two programs never sound the
# same: overtones (None: the voice's own), then factors for the body resonances (under 1: a bigger
# instrument), brightness, attack and ring. A plucked string uses brightness and ring. A program
# that is not here is the voice as it is. Values set by comparing spectra
# (common practice).
TONES = {
    1: (None, 1, 1.7, 1, 1), 2: (rolloff(0.7), 1, 1.2, 1, 0.8), 3: (odd, 1, 1.3, 1, 0.7),
    5: (partials(h1=1, h2=0.3, h4=0.5, h7=0.3), 1, 1.4, 1, 1.2), 6: (None, 1, 2.2, 1, 0.6),
    7: (None, 1, 1, 1, 0.35), 8: (rolloff(3), 1, 0.8, 1, 0.7),
    9: (partials(h1=1, h3=0.4, h6=0.3), 1, 1, 1, 0.8),
    10: (partials(h1=1, h2=0.3, h5=0.5, h8=0.2), 1, 1, 1, 0.6),
    11: (partials(h1=1, h4=0.2), 1, 1, 2, 1.6), 12: (partials(h1=1, h4=0.5), 1, 1, 1, 0.2),
    13: (partials(h1=1, h3=0.7), 1, 1, 1, 0.12), 15: (saw, 1, 0.5, 1, 0.7),
    17: (partials(h1=1, h2=0.7, h3=0.9), 1, 1, 0.3, 1),
    18: (partials(h1=1, h2=1, h3=1, h4=0.9, h5=0.6, h6=0.6, h8=0.6), 1, 1, 1, 1),
    19: (partials(h1=1, h2=0.9, h4=0.8, h8=0.6, h16=0.3), 1, 1, 5, 4), 20: (reedy, 1, 0.5, 4, 1.5),
    21: (saw, 1, 0.7, 3, 1), 22: (reedy, 1, 0.9, 2, 1), 23: (rolloff(1.4), 1, 0.5, 4, 1.3),
    26: (None, 1, 0.6, 1, 3), 27: (None, 1, 0.6, 1, 0.8), 29: (None, 1, 1.3, 1, 1.5),
    30: (None, 1, 1.7, 1, 2.2), 31: (None, 1, 0.4, 1, 1.6), 33: (None, 1, 3, 1, 1),
    34: (rolloff(0.7), 1, 2, 0.5, 1), 35: (rolloff(1.7), 1, 1, 4, 1.5),
    36: (odd, 1, 2.5, 0.5, 0.8), 37: (rolloff(0.3), 1, 2.2, 0.5, 0.6), 39: (odd, 1, 1.6, 1, 1.2),
    40: (None, 1.5, 1.1, 0.6, 0.7), 41: (None, 0.8, 0.85, 0.7, 0.8),
    42: (None, 0.5, 0.65, 0.8, 0.9), 43: (None, 0.25, 0.4, 1, 1),
    44: (rolloff(0.7), 1.1, 0.85, 0.4, 0.7), 47: (rolloff(1.6), 0.15, 0.25, 1, 0.4),
    49: (rolloff(1.4), 1, 0.7, 3, 1.5), 50: (rolloff(0.8), 1.7, 1.4, 0.6, 1),
    51: (odd, 2.2, 0.8, 2, 1.2), 53: (None, 0.55, 0.5, 1.2, 1), 54: (odd, 1.2, 1.1, 0.6, 0.8),
    55: (None, 0.6, 1.6, 0.05, 0.5), 57: (None, 0.6, 0.65, 1.4, 1),
    58: (rolloff(1.6), 0.35, 0.35, 2, 1.2), 59: (reedy, 2.2, 1.3, 0.8, 1),
    60: (rolloff(1.5), 0.5, 0.5, 1.8, 1.3), 61: (rolloff(0.8), 0.85, 0.9, 1.4, 1.5),
    62: (rolloff(0.6), 1.4, 1.5, 0.5, 1.5), 63: (odd, 1, 0.8, 3, 2), 64: (saw, 1.4, 1.1, 1, 1),
    65: (saw, 1, 1, 1, 1), 66: (saw, 0.7, 0.85, 1.2, 1), 67: (saw, 0.4, 0.6, 1.4, 1),
    68: (reedy, 1.2, 1.2, 0.8, 1), 69: (reedy, 0.75, 0.85, 1, 1), 70: (reedy, 0.35, 0.6, 1.3, 1),
    72: (rolloff(3), 1, 1.5, 0.6, 1), 74: (odd, 1, 0.9, 0.6, 1),
    75: (rolloff(1.5), 1, 0.7, 0.4, 1.5), 76: (rolloff(5), 1, 0.5, 1.6, 1),
    77: (saw, 1, 0.8, 2, 1), 78: (rolloff(4), 1, 1.5, 0.4, 0.8),
    79: (partials(h1=1, h3=0.15), 1, 0.5, 1, 1.3), 80: (odd, 1, 1, 1, 1), 82: (few, 1, 1, 4, 1),
    83: (odd, 1, 0.4, 0.5, 1), 84: (reedy, 1, 1.5, 1, 1), 85: (rolloff(1.6), 1, 0.5, 8, 2),
    86: (lambda h: 1 / h if h % 3 else 2.4 / h, 1, 1, 1, 1), 87: (rolloff(1.3), 1, 0.4, 1, 1.4),
    89: (rolloff(1.5), 1, 0.55, 1.5, 1.2), 90: (rolloff(0.8), 1, 2, 0.15, 0.6),
    91: (rolloff(1.5), 0.85, 0.7, 2.5, 1.8), 92: (odd, 1, 1.2, 1.3, 1),
    93: (reedy, 1, 2.2, 0.8, 1), 94: (partials(h1=1, h2=0.2, h3=0.5, h5=0.3), 1, 0.7, 2, 1.5),
    95: (rolloff(0.9), 1, 1.6, 3, 1.5), 97: (saw, 0.7, 0.6, 2, 1.5),
    98: (partials(h1=1, h3=0.5, h4=0.6, h7=0.35), 1.5, 1.5, 0.05, 1),
    99: (rolloff(1.5), 1, 1, 0.1, 1), 100: (saw, 1.6, 2, 0.3, 1), 101: (odd, 0.5, 0.5, 3, 2),
    102: (odd, 1.3, 1, 0.5, 1.5), 103: (reedy, 2, 1.2, 1, 1), 104: (None, 1, 1.1, 1, 1.8),
    105: (None, 1, 0.8, 1, 0.45), 106: (None, 1, 0.6, 1, 0.3), 108: (None, 1, 0.3, 1, 0.6),
    109: (rolloff(0.5), 0.9, 1.1, 0.4, 1), 110: (rolloff(0.8), 1.9, 1.3, 0.4, 0.6),
    111: (rolloff(0.4), 1.7, 1.4, 0.7, 1), 112: (partials(h1=1, h5=0.6, h9=0.5), 1, 1, 1, 0.5),
    113: (partials(h1=1, h2=0.8, h5=0.7), 1, 1, 1, 0.2),
    114: (partials(h1=1, h2=0.9, h3=0.3), 1, 1, 1, 0.4),
    115: (partials(h1=1, h3=0.4), 1, 1, 1, 0.05), 116: (rolloff(1.6), 1, 0.1, 1, 0.3),
    117: (rolloff(2.5), 1, 0.2, 1, 0.2), 118: (rolloff(0.8), 1, 0.15, 1, 0.15),
    119: (odd, 1, 1, 400, 1), 120: (rolloff(0.4), 3, 2, 0.02, 0.1),
    121: (rolloff(5), 1, 0.5, 0.5, 0.5), 122: (rolloff(3), 0.4, 0.3, 6, 2),
    123: (rolloff(4), 3, 2, 0.1, 0.3), 124: (partials(h1=1, h3=0.8, h5=0.5), 2, 1, 0.1, 0.3),
    125: (rolloff(1.2), 0.2, 0.3, 0.5, 0.6), 126: (rolloff(0.3), 1.2, 1.2, 2, 1),
    127: (rolloff(0.7), 0.4, 1.8, 0.005, 0.4),
}
PLAIN = (None, 1, 1, 1, 1)
INSTRUMENTS = tuple(VOICES) + tuple(PLUCKED)


def instrument(track: dict) -> str:
    """The voice of a track: its own `instrument`, or the one for its General MIDI program."""
    named = track.get("instrument")
    if named:
        if named not in INSTRUMENTS:
            raise ValueError(f"instrument {named!r} is not one of {', '.join(INSTRUMENTS)}")
        return named
    program = program_of(track)
    return PROGRAMS.get(program, FAMILIES[program // 8])


def program_of(track: dict) -> int | None:
    """The General MIDI program that shapes the voice; a track with an `instrument` has none."""
    return None if track.get("instrument") else int(track.get("program", 0)) & 0x7F


def check(song: dict) -> None:
    """Refuse a bad instrument, room or mix value before anything is written."""
    if song.get("room", "room") not in ROOM:
        raise ValueError(f"room must be one of {', '.join(ROOM)}")
    if song.get("sound", "studio") not in SOUNDS:
        raise ValueError(f"sound must be one of {', '.join(SOUNDS)}")
    for track in song.get("tracks", []):
        instrument(track)
        for key, low, high in (("pan", -1, 1), ("gain", 0, 4), ("reverb", 0, 1), ("echo", 0, 0.9)):
            value = track.get(key, 0)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not (
                    low <= value <= high):
                raise ValueError(f"track {track.get('name', '?')}: {key} must be {low} to {high}")
