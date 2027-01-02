"""Animation clips for sprite_kit.py, chosen by the bones a rig has.

A clip is {"frames": count, "fps": speed, "loop": bool, "ground": false, "feet" or "all",
"rot": {bone: track}, "move": {bone: track}, "scale": {bone: track}, "lift": track}. A track is a
function of time 0-1 or a list of keys: [t, degrees] for rot (positive turns counter-clockwise, so
a hanging leg swings forward in a sprite that faces right), [t, x, y] in pixels for move,
[t, x, y] factors for scale, [t, pixels] for lift. Presets are drawn for a 32 px canvas and grow
with it. Clips stay in place: the game moves a jump or a walk. Not a command.
"""

from __future__ import annotations

import itertools
import math

TAU = 2 * math.pi
RIGS = ("biped", "front", "quadruped", "flyer", "blob", "float", "spin", "none")
NEEDS = {"biped": ("hips", "chest", "head", "thigh_N", "shin_N", "thigh_F", "shin_F",
                   "upperarm_N", "forearm_N", "upperarm_F", "forearm_F"),
         "front": ("body", "head", "arm_L", "arm_R", "leg_L", "leg_R"),
         "quadruped": ("body", "head", "front_upper_N", "front_lower_N", "front_upper_F",
                       "front_lower_F", "hind_upper_N", "hind_lower_N", "hind_upper_F",
                       "hind_lower_F"),
         "flyer": ("body", "wing_L", "wing_R")}
CLIP_KEYS = {"frames", "fps", "loop", "ground", "rot", "move", "scale", "lift"}


def sample(track, t: float) -> tuple:
    if callable(track):
        value = track(t)
        return value if isinstance(value, tuple) else (value,)
    if t <= track[0][0]:
        return tuple(track[0][1:])
    for left, right in itertools.pairwise(track):
        if t <= right[0]:
            s = (t - left[0]) / ((right[0] - left[0]) or 1.0)
            return tuple(a + (b - a) * s for a, b in zip(left[1:], right[1:]))
    return tuple(track[-1][1:])


def pose_at(clip: dict, t: float) -> dict:
    """Bone rotations, whole-pixel moves and scales at a share of the clip."""
    return {"rot": {b: sample(v, t)[0] for b, v in clip.get("rot", {}).items()},
            "move": {b: tuple(round(c) for c in sample(v, t))
                     for b, v in clip.get("move", {}).items()},
            "scale": {b: sample(v, t) for b, v in clip.get("scale", {}).items()}}


def clips_for(rig: str, bones: dict, spec: dict) -> dict:
    """The rig's presets plus the spec's own clips; null in the spec removes a preset."""
    if rig not in RIGS:
        raise ValueError(f"rig must be one of {', '.join(RIGS)}")
    missing = [b for b in NEEDS.get(rig, ()) if b not in bones]
    if missing:
        raise ValueError(f"a {rig} rig needs the bones {', '.join(missing)}")
    if rig != "none" and not bones:
        raise ValueError(f"a {rig} rig needs at least one bone")
    root = next(iter(bones), None)
    unit = spec["size"][1] / 32
    presets = {"biped": lambda: biped(spec, bones, unit), "front": lambda: front(unit),
               "quadruped": lambda: quadruped(spec, bones, unit), "flyer": lambda: flyer(unit),
               "blob": lambda: blob(root, unit), "float": lambda: floating(root, unit),
               "spin": lambda: {"spin": make(6, 10, True, scale={root: lambda t: (
                   max(0.12, abs(math.cos(math.pi * t))), 1)}, ground=False)},
               "none": dict}[rig]()
    for name, clip in spec.get("clips", {}).items():
        if clip is None:
            presets.pop(name, None)
            continue
        if not isinstance(clip, dict) or set(clip) - CLIP_KEYS:
            raise ValueError(f"clip {name}: {', '.join(sorted(CLIP_KEYS))}")
        for part, width in (("rot", 2), ("move", 3), ("scale", 3)):
            for bone, track in clip.get(part, {}).items():
                if bone not in bones:
                    raise ValueError(f"clip {name}: no bone {bone!r}")
                if not track or any(len(row) != width for row in track):
                    raise ValueError(f"clip {name}: a {part} key has {width} numbers")
        presets[name] = {"frames": 4, "fps": 8, "loop": False, "ground": False, **clip}
        if not 1 <= presets[name]["frames"] <= 32:
            raise ValueError(f"clip {name}: 1 to 32 frames")
    return presets


def make(frames, fps, loop, rot=None, move=None, scale=None, lift=None, ground="feet") -> dict:
    out = {"frames": frames, "fps": fps, "loop": loop, "ground": ground, "rot": rot or {},
           "move": move or {}, "scale": scale or {}}
    if lift is not None:
        out["lift"] = lift
    return out


def swing(amount, phase=0.0, offset=0.0, cycles=1):
    return lambda t: offset + amount * math.sin(TAU * cycles * t + phase)


def sole(spec: dict, bones: dict, bone: str) -> tuple[float, float]:
    """The middle of the foot at the end of a leg bone, standing: of what is drawn on the ground."""
    family, points = {bone}, []
    for name, value in bones.items():
        if value["parent"] in family:
            family.add(name)
    for part in spec["parts"]:
        if part.get("bone") not in family or part["shape"] == "pixels" or part.get("only"):
            continue
        points += foot_points(part)
    low = min((y for _, y, _ in points), default=0.0)
    near = [(x, top) for x, y, top in points if y <= low + 0.6]
    if not near:
        return bones[bone]["at"][0], 0.0
    return sum(x for x, _ in near) / len(near), sum(y for _, y in near) / len(near)


def foot_points(part: dict) -> list[tuple[float, float, float]]:
    """(x, lowest y drawn there, y of the point) of each point of a part, as it stands."""
    if part["shape"] == "limb":
        return [(x, y - r, y) for x, y, r in part["path"]]
    if part["shape"] == "poly":
        return [(x, y, y) for x, y in part["points"]]
    return [(part["at"][0], part["at"][1] - part["r"][1], part["at"][1])]


def leg(hip, knee_at, foot, phase, reach, bend, duty, knee=-1):
    """(upper, lower) tracks of a stride. For `duty` of the clip the foot is down and goes back at
    one speed, so it stays on its spot of the ground when the game moves the body at that speed;
    then the leg comes forward bent. Reach: degrees of the leg at each end of the step."""
    one = knee_at[0] - hip[0], knee_at[1] - hip[1]
    two = foot[0] - knee_at[0], foot[1] - knee_at[1]
    far = math.hypot(one[0] + two[0], one[1] + two[1]) * math.sin(math.radians(reach))

    def place(t):
        """(x of the foot from the hip, share of the swing or 0)."""
        t = (t + phase) % 1.0
        if t <= duty:
            return far * (1 - 2 * t / duty), 0.0
        s = (t - duty) / (1 - duty)
        slope = -far * (1 - duty) / duty  # leaves and lands at half the speed of the ground
        return (far * (2 * s * s * (3 - 2 * s) - 1)
                + slope * (s * (1 - s) ** 2 - s * s * (1 - s))), s

    def lower(t):
        return knee * (4 + bend * math.sin(math.pi * place(t)[1]))

    def upper(t):
        turn = math.radians(lower(t))
        x = one[0] + two[0] * math.cos(turn) - two[1] * math.sin(turn)
        y = one[1] + two[0] * math.sin(turn) + two[1] * math.cos(turn)
        share = max(-0.95, min(0.95, place(t)[0] / math.hypot(x, y)))
        return math.degrees(math.asin(share) - math.atan2(x, -y))
    return upper, lower


def biped(spec: dict, bones: dict, u: float) -> dict:
    """Side view facing right; _N is the near side, _F the far side."""
    def stride(frames, fps, reach, bend, arms, elbow, lean, lift, duty):
        rot = {"chest": lambda t: -lean, "head": lambda t: lean * 0.7}
        for tag, phase in (("N", 0.0), ("F", math.pi)):
            thigh, shin = f"thigh_{tag}", f"shin_{tag}"
            rot[thigh], rot[shin] = leg(bones[thigh]["at"], bones[shin]["at"],
                                        sole(spec, bones, shin), phase / TAU, reach, bend, duty)
            rot[f"upperarm_{tag}"] = lambda t, p=phase: -arms * math.cos(TAU * t + p)
            rot[f"forearm_{tag}"] = lambda t, p=phase: elbow - arms * 0.3 * math.cos(TAU * t + p)

        def flight(t):  # only while neither foot is down
            air = (t % 0.5 - duty) / (0.5 - duty) if duty < 0.5 else 0.0
            return lift * u * math.sin(math.pi * air) if air > 0 else 0.0
        return make(frames, fps, True, rot, lift=flight)
    both = "NF"
    return {
        "idle": make(4, 5, True, {"upperarm_N": swing(3), "upperarm_F": swing(-3),
                                  "forearm_N": lambda t: 10, "forearm_F": lambda t: 10},
                     {"chest": lambda t: (0, -0.8 * u * (0.25 < t < 0.8))}),
        "walk": stride(8, 11, 28, 80, 24, 14, 3, 0, 0.5),
        "run": stride(6, 13, 34, 85, 48, 70, 14, 1.4, 0.25),
        "jump": make(5, 10, False, {
            "chest": [[0, -14], [.25, 0], [1, -10]],
            **{f"thigh_{s}": [[0, 52], [.25, -8], [.5, 38], [.75, 18], [1, 44]] for s in both},
            **{f"shin_{s}": [[0, -92], [.25, -6], [.5, -62], [.75, -20], [1, -78]] for s in both},
            **{f"upperarm_{s}": [[0, -40], [.25, 130], [.5, 100], [.75, 60], [1, -10]]
               for s in both}}),
        "attack": make(6, 14, False, {
            "chest": [[0, 0], [.2, 14], [.4, 14], [.6, -20], [.8, -18], [1, 0]],
            "head": [[0, 0], [.4, -10], [.6, 12], [1, 0]],
            "upperarm_N": [[0, 0], [.2, 130], [.4, 160], [.6, 62], [.8, 30], [1, 0]],
            "forearm_N": [[0, 14], [.2, 50], [.4, 62], [.6, 4], [.8, 0], [1, 14]],
            "upperarm_F": [[0, 0], [.4, 38], [.6, -36], [1, 0]],
            "forearm_F": [[0, 12], [.4, 45], [1, 12]],
            "thigh_N": [[0, 0], [.4, 4], [.6, -26], [.8, -24], [1, 0]],
            "shin_N": [[0, 0], [.6, -8], [1, 0]],
            "thigh_F": [[0, 0], [.4, 8], [.6, 34], [.8, 32], [1, 0]],
            "shin_F": [[0, 0], [.4, -12], [.6, -34], [.8, -30], [1, 0]]},
            {"hips": [[0, 0, 0], [.4, -1 * u, 0], [.6, 2 * u, 0], [.8, 2 * u, 0], [1, 0, 0]]}),
        "hit": make(3, 10, False, {
            "chest": [[0, 26], [.5, 16], [1, 0]], "head": [[0, 16], [.5, 8], [1, 0]],
            **{f"upperarm_{s}": [[0, 58], [.5, 34], [1, 0]] for s in both},
            **{f"forearm_{s}": [[0, 40], [1, 12]] for s in both},
            "thigh_F": [[0, 16], [1, 0]], "thigh_N": [[0, -14], [1, 0]]},
            {"hips": [[0, -2 * u, 0], [1, 0, 0]]}),
        "death": make(6, 9, False, {
            "hips": [[0, 6], [.2, 14], [.6, 78], [.8, 88], [1, 90]],
            "chest": [[0, 14], [.2, 10], [.6, 0], [1, 0]], "head": [[0, 14], [.6, -14], [1, 4]],
            **{f"thigh_{s}": [[0, 10], [.2, 42], [.6, 26], [1, a]]
               for s, a in (("N", 2), ("F", 9))},
            **{f"shin_{s}": [[0, -12], [.2, -66], [.6, -40], [1, -6]] for s in both},
            "upperarm_N": [[0, 34], [.6, 70], [1, 12]],
            "upperarm_F": [[0, 34], [.6, 100], [1, 24]]},
            {"hips": [[0, 0, 0], [.2, 0, 0], [1, 5 * u, 0]]}, ground="all"),
    }


def front(u: float) -> dict:
    """Top-down or three-quarter view towards or away from the camera."""
    def step(frames, fps, height, arms, bob):
        def up(phase):
            return lambda t: (0, height * u * max(0.0, math.sin(TAU * t + phase)))

        def reach(phase):
            return lambda t: (0, arms * u * math.sin(TAU * t + phase))
        return make(frames, fps, True, move={
            "leg_L": up(0), "leg_R": up(math.pi), "arm_L": reach(math.pi), "arm_R": reach(0),
            "body": lambda t: (0, bob * u * abs(math.sin(TAU * t)))}, ground=False)
    return {
        "idle": make(4, 5, True, move={b: lambda t: (0, -0.8 * u * (0.25 < t < 0.8))
                                       for b in ("head", "arm_L", "arm_R")}, ground=False),
        "walk": step(8, 11, 2.6, 1.3, 1), "run": step(6, 13, 3.6, 2.2, 1.8),
        "attack": make(5, 14, False, {
            "arm_R": [[0, 0], [.25, -150], [.5, -60], [.75, 40], [1, 0]]},
            {"body": [[0, 0, 0], [.25, 0, u], [.5, 0, -2 * u], [1, 0, 0]]}, ground=False),
        "hit": make(3, 10, False, {"body": [[0, 7], [.5, -5], [1, 0]]},
                    {"body": [[0, 0, 2 * u], [1, 0, 0]]}, ground=False),
        "death": make(5, 9, False, {"body": [[0, 0], [.25, 14], [.6, 78], [1, 90]]},
                      {"body": [[0, 0, 0], [.25, 0, 0], [1, 7 * u, 0]]}, ground="all"),
    }


def quadruped(spec: dict, bones: dict, u: float) -> dict:
    def stride(frames, fps, reach, bend, order, rock, lift, duty):
        rot = {"body": swing(rock), "head": swing(-rock - 3, 0.5)}
        for name, start in order.items():
            knee = -1 if name.startswith("front") else 1
            end, side = name.split("_")
            upper, lower = f"{end}_upper_{side}", f"{end}_lower_{side}"
            rot[upper], rot[lower] = leg(bones[upper]["at"], bones[lower]["at"],
                                         sole(spec, bones, lower), -start, reach, bend, duty, knee)
        if "tail" in bones:
            rot["tail"] = swing(12, 1.0)
        return make(frames, fps, True, rot, lift=lambda t: lift * u * max(0, math.sin(TAU * t)))
    fronts = [f"front_upper_{s}" for s in "NF"]
    hinds = [f"hind_upper_{s}" for s in "NF"]
    tail = {"tail": swing(14)} if "tail" in bones else {}
    return {
        "idle": make(4, 5, True, {"head": swing(4), **tail}),
        "walk": stride(8, 11, 24, 75, {"hind_N": 0, "front_N": .25, "hind_F": .5, "front_F": .75},
                       1, 0, 0.5),
        "run": stride(6, 14, 46, 60, {"hind_N": 0, "hind_F": .1, "front_N": .5, "front_F": .6},
                      7, 2, 0.3),
        "attack": make(5, 13, False, {
            "body": [[0, 0], [.25, 8], [.5, -8], [1, 0]],
            "head": [[0, 0], [.25, 28], [.5, -22], [.75, 6], [1, 0]],
            **{b: [[0, 0], [.25, -14], [.5, 40], [1, 0]] for b in fronts},
            **{b: [[0, 0], [.25, 10], [.5, -32], [1, 0]] for b in hinds}},
            {"body": [[0, 0, 0], [.25, -2 * u, 0], [.5, 4 * u, 0], [1, 0, 0]]}),
        "hit": make(3, 10, False, {"body": [[0, 8], [1, 0]], "head": [[0, 24], [1, 0]]},
                    {"body": [[0, -2 * u, 0], [1, 0, 0]]}),
        "death": make(5, 9, False, {
            "body": [[0, 0], [.25, 10], [1, 0]], "head": [[0, 0], [.25, 20], [1, -26]],
            **{b: [[0, 0], [1, 82]] for b in fronts}, **{b: [[0, 0], [1, -82]] for b in hinds}},
            ground="all"),
    }


def flyer(u: float) -> dict:
    """Wings either side of the body (front or top view): bats, bees, birds seen from ahead."""
    def flap(frames, fps, amount, bob):
        return make(frames, fps, True, {
            "wing_L": lambda t: -amount * math.cos(TAU * t),
            "wing_R": lambda t: amount * math.cos(TAU * t)},
            {"body": lambda t: (0, -bob * u * math.cos(TAU * t))}, ground=False)
    return {
        "idle": flap(4, 9, 30, 1), "fly": flap(6, 14, 46, 2),
        "attack": make(5, 13, False, {"wing_L": [[0, 0], [.25, -60], [.6, 30], [1, 0]],
                                      "wing_R": [[0, 0], [.25, 60], [.6, -30], [1, 0]]},
                       {"body": [[0, 0, 0], [.25, 0, 3 * u], [.6, 0, -5 * u], [1, 0, 0]]},
                       ground=False),
        "hit": make(3, 10, False, {"body": [[0, 14], [1, 0]]},
                    {"body": [[0, -2 * u, 0], [1, 0, 0]]}, ground=False),
        "death": make(5, 9, False, {"body": [[0, 0], [1, 170]], "wing_L": [[0, -30], [1, 50]],
                                    "wing_R": [[0, 30], [1, -50]]}, ground="all"),
    }


def _squash(*keys):
    """Scale keys that keep the area: [t, height factor]."""
    return [[t, 1 / s, s] for t, s in keys]


def blob(root: str, u: float) -> dict:
    return {
        "idle": make(4, 6, True, scale={root: lambda t: (
            1 - 0.07 * math.sin(TAU * t), 1 + 0.08 * math.sin(TAU * t))}),
        "walk": make(6, 10, True, scale={root: _squash((0, .8), (.17, 1.2), (.5, 1), (.67, 1.12),
                                                       (.84, .72), (1, .8))},
                     lift=[[0, 0], [.17, 3 * u], [.4, 7 * u], [.67, 3 * u], [.8, 0], [1, 0]]),
        "attack": make(5, 13, False, {root: [[0, 0], [.25, 12], [.5, -16], [1, 0]]},
                       {root: [[0, 0, 0], [.25, -2 * u, 0], [.5, 4 * u, 0], [1, 0, 0]]},
                       {root: _squash((0, 1), (.25, .7), (.5, 1.2), (.75, .88), (1, 1))}),
        "hit": make(3, 10, False, scale={root: _squash((0, .66), (.5, 1.14), (1, 1))}),
        "death": make(5, 9, False, scale={root: [[0, .85, 1.25], [.5, 1.35, .4], [1, 1.5, .18]]}),
    }


def floating(root: str, u: float) -> dict:
    return {
        "idle": make(6, 7, True, move={root: lambda t: (0, 1.4 * u * math.sin(TAU * t))},
                     ground=False),
        "attack": make(5, 13, False, {root: [[0, 0], [.3, 16], [.6, -20], [1, 0]]},
                       {root: [[0, 0, 0], [.3, -2 * u, u], [.6, 4 * u, -u], [1, 0, 0]]},
                       ground=False),
        "hit": make(3, 10, False, {root: [[0, 16], [1, 0]]}, {root: [[0, -2 * u, 0], [1, 0, 0]]},
                    ground=False),
        "death": make(5, 9, False, scale={root: [[0, 1.1, 1.1], [.5, .6, 1.2], [1, .12, .5]]},
                      ground=False),
    }
