"""The poses of every clip of a sprite, standing on the ground. Not a command."""

from __future__ import annotations

import math
import re

import sprite_clips
from sprite_draw import Pose, read_bones

FEET = re.compile(r"foot|shin|leg|.*_lower")
ON_GROUND = 0.5     # px above the ground that are still drawn on it


def poses_of(spec: dict, scale: int = 1, smooth: int = 1) -> tuple[list, dict]:
    """([(frame name, pose, clip name, number)], clip name -> frames, speed and loop)."""
    bones = read_bones(spec)
    rest = {"rot": {}, "move": {}, "scale": {}}
    clips = sprite_clips.clips_for(spec.get("rig", "none"), bones, spec)
    if not clips:
        return [(spec["name"], Pose(bones, rest), None, 0)], {}
    frames, sheet = [], {}
    for name, clip in clips.items():
        rows, count, planted = [], clip["frames"] * smooth, {}
        for i in range(count):
            t = i / count if clip["loop"] else i / max(1, count - 1)
            frame = sprite_clips.pose_at(clip, t)
            if clip.get("ground"):
                settle(spec, bones, frame, clip, t, scale)
            key = f"{spec['name']}_{name}_{i}"
            pose = Pose(bones, frame)
            frames.append((key, pose, name, i))
            rows.append(key)
            if clip["loop"] and clip.get("ground") == "feet":
                for foot, x in feet_down(spec, bones, pose).items():
                    place = None if x is None else round((spec["pivot"][0] + x) * scale, 2)
                    planted.setdefault(foot, []).append(place)
        sheet[name] = {"frames": rows, "fps": clip["fps"] * smooth, "loop": clip["loop"]}
        if planted:
            sheet[name]["contacts"] = planted
    return frames, sheet


def feet_down(spec: dict, bones: dict, pose: Pose) -> dict:
    """Leg bone -> the x of its foot while it is on the ground, None in the air."""
    lows = {}
    for part in spec["parts"]:
        bone = part.get("bone")
        if bone and FEET.match(bone) and part["shape"] != "pixels" and not part.get("only"):
            lows[bone] = min(lowest(part, pose), lows.get(bone, math.inf))
    return {bone: pose.world(bone, sprite_clips.sole(spec, bones, bone))[0]
            if low < ON_GROUND else None for bone, low in lows.items()}


def settle(spec: dict, bones: dict, frame: dict, clip: dict, t: float,
           scale: int) -> None:
    """Move the root so the lowest point of the body stands on the ground, on whole pixels."""
    root = next(iter(bones))
    pose = Pose(bones, frame)
    solid = [p for p in spec["parts"] if p["shape"] != "pixels" and p.get("bone")
             and not p.get("only")]
    legs = [p for p in solid if FEET.match(p["bone"])]
    low = min((lowest(p, pose) for p in (legs if legs and clip["ground"] != "all" else solid)),
              default=0)
    x, y = frame["move"].get(root, (0, 0))
    lift = sprite_clips.sample(clip["lift"], t)[0] if "lift" in clip else 0
    frame["move"][root] = (x, round((y - low + lift) * scale) / scale)


def lowest(part: dict, pose: Pose) -> float:
    bone = part.get("bone")
    if part["shape"] == "limb":
        scale = sum(pose.scale(bone)) / 2
        return min(pose.world(bone, p[:2])[1] - p[2] * scale for p in part["path"])
    if part["shape"] == "poly":
        return min(pose.world(bone, p)[1] for p in part["points"])
    angle = math.radians(pose.turn(bone) + part.get("rot", 0))
    sx, sy = pose.scale(bone)
    return pose.world(bone, part["at"])[1] - math.hypot(part["r"][0] * sx * math.sin(angle),
                                                       part["r"][1] * sy * math.cos(angle))
