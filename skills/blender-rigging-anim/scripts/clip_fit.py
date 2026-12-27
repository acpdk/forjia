"""Moving a clip from one skeleton to another, frame by frame. Not a command.

The method (turn from rest, hip height ratio) follows retarget.py of blender-skills by EL4CTEO
(https://github.com/EL4CTEO/blender-skills, MIT licence, notice in ForjIA's NOTICE file).
"""

from __future__ import annotations

import math

import bpy
from clip_bones import UP, head_of, upright
from clip_files import Problem, use_action
from mathutils import Matrix, Quaternion, Vector

LOOP_GAP_DEG = 0.5  # further apart than this, the last pose is not the first one again
STRIDE = 0.1  # hips that end further than this share of their height from the start have walked
NEXT = {"upperarm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot"}
ABOVE = {"forearm": "upperarm", "hand": "forearm", "shin": "thigh", "foot": "shin", "toe": "foot"}


def turn(matrix) -> Quaternion:
    return matrix.to_3x3().normalized().to_quaternion()


class Fit:
    """Everything about the two skeletons that does not change from frame to frame."""

    def __init__(self, source, target, pair: dict, theirs: dict, ours: dict, hips: str) -> None:
        self.source, self.target, self.pair, self.hips = source, target, pair, hips
        self.ours = {bone: key for key, bone in ours.items()}
        self.world = target.matrix_world.copy()
        self.order = sorted(target.data.bones, key=lambda b: len(b.parent_recursive))
        self.rest = {b.name: b.parent.matrix_local.inverted() @ b.matrix_local if b.parent
                     else b.matrix_local.copy() for b in self.order}
        self.stand = {source: upright(source, theirs), target: upright(target, ours)}
        self.rest_turn = {b: self.stand[target] @ turn(
            self.world @ target.data.bones[b].matrix_local) for b in pair}
        self.source_rest = {b: self.stand[source] @ turn(
            source.matrix_world @ source.data.bones[b].matrix_local) for b in pair.values()}
        self.face = Quaternion()
        if theirs and ours:
            across = [self.at_rest(r, p[("thigh", "L")]) - self.at_rest(r, p[("thigh", "R")])
                      for r, p in ((source, theirs), (target, ours))]
            angle = [math.atan2(v.y, v.x) for v in across]
            self.face = Quaternion(UP, angle[1] - angle[0])
        self.lay = self.laid(theirs, ours)
        self.loose = {ours[(p, s)]: ours[(ABOVE[p], s)] for p, s in ours if p in ABOVE
                      and (ABOVE[p], s) in ours and ours[(ABOVE[p], s)] not in
                      [b.name for b in target.data.bones[ours[(p, s)]].parent_recursive]}
        self.loose.update(self.pieces(ours))
        done: list = []
        while len(done) < len(self.order):  # a loose bone is posed after the bone it follows
            ready = [b for b in self.order if b not in done and (not b.parent or b.parent in done)
                     and (b.name not in self.loose or
                          target.data.bones[self.loose[b.name]] in done)]
            if not ready:
                raise Problem("The skeleton's loose bones follow each other: parent them first")
            done += ready
        self.order = done
        self.tall = 1.0
        self.ratio = self.size(theirs, ours)

    def pieces(self, ours: dict) -> dict:
        """Bones with no parent beside the hips' own chain, and the body bone each one follows."""
        bones = self.target.data.bones
        if not ours or bones[self.hips].parent:
            return {}
        trunk = [self.hips, *(b for (part, _), b in ours.items() if part == "spine")]
        out = {}
        for bone in bones:
            if bone.parent or bone.name == self.hips:
                continue
            part, side = self.ours.get(bone.name, ("", ""))
            above = {"thigh": ("hips", ""), "upperarm": ("shoulder", side)}.get(part)
            near = min(trunk, key=lambda b: (bones[b].head_local - bone.head_local).length)
            out[bone.name] = ours.get(above, near)
        return out

    def at_rest(self, rig, bone: str) -> Vector:
        return self.stand[rig] @ head_of(rig, bone)

    def size(self, theirs: dict, ours: dict) -> float:
        def height(rig, parts, hips):
            feet = [self.at_rest(rig, parts[("foot", s)]).z for s in "LR" if ("foot", s) in parts]
            floor = min(feet or [self.at_rest(rig, b.name).z for b in rig.data.bones])
            return self.at_rest(rig, hips).z - floor
        if not self.hips:
            return 1.0
        low = height(self.source, theirs, self.pair[self.hips])
        self.tall = height(self.target, ours, self.hips)
        return self.tall / low if low > 1e-6 else 1.0

    def laid(self, theirs: dict, ours: dict) -> dict:
        """Per target bone, the turn that lays its limb along the source's in the rest pose."""
        out = {}
        for (part, side), bone in ours.items():
            after = (NEXT.get(part), side)
            if after in ours and after in theirs and (part, side) in theirs:
                a = self.at_rest(self.target, ours[after]) - self.at_rest(self.target, bone)
                b = self.at_rest(self.source, theirs[after]) \
                    - self.at_rest(self.source, theirs[(part, side)])
                if a.length > 1e-6 and b.length > 1e-6:
                    out[bone] = a.rotation_difference(self.face @ b)
        for side in "LR":  # the hand and its fingers go with the forearm
            arm, hand = ours.get(("forearm", side)), ours.get(("hand", side))
            if arm in out and hand:
                for name in [hand, *(b.name for b in
                                     self.target.data.bones[hand].children_recursive)]:
                    out[name] = out[arm]
        return out

    def pose(self) -> tuple[dict, dict]:
        """Turns and moves of the target's bones for the source's present pose."""
        turns, moves, posed = {}, {}, {}
        self.axes: dict = {}
        flat = turn(self.world).inverted()
        for bone in self.order:
            name = bone.name
            base = (posed[bone.parent.name] if bone.parent else Matrix()) @ self.rest[name]
            theirs, move = self.pair.get(name), Vector()
            if theirs:
                now = turn(self.source.matrix_world @ self.source.pose.bones[theirs].matrix)
                change = self.face @ (now @ self.source_rest[theirs].inverted()) \
                    @ self.face.inverted()
                want = change @ self.lay.get(name, Quaternion()) @ self.rest_turn[name]
                turns[name] = turn(base).inverted() @ flat @ want
            elif name in self.loose:
                led = self.loose[name]
                turns[name] = turn(base).inverted() @ turn(posed[led]) @ turn(
                    self.target.data.bones[led].matrix_local).inverted() @ turn(bone.matrix_local)
            elif bone.parent is None and self.stand[self.target].angle > 0.01:
                turns[name] = turn(base).inverted() @ flat @ self.stand[self.target] \
                    @ turn(self.world) @ turn(base)
            place = None
            if name == self.hips:
                gone = self.source.matrix_world @ self.source.pose.bones[theirs].head \
                    - self.at_rest(self.source, theirs)
                place = self.at_rest(self.target, name) + (self.face @ gone) * self.ratio
            elif name in self.loose:  # as a foot that hangs from the root follows its shin
                led = self.loose[name]
                place = self.world @ posed[led] @ (
                    self.target.data.bones[led].matrix_local.inverted() @ bone.head_local)
            if place is not None:
                move = base.inverted() @ (self.world.inverted() @ place)
                moves[name] = move
                self.axes[name] = self.world.to_3x3() @ base.to_3x3()
            posed[name] = base @ Matrix.Translation(move) @ turns.get(
                name, Quaternion()).to_matrix().to_4x4()
        return turns, moves


def move_clip(fit: Fit, action, name: str, travel: str, loop: bool, cut: tuple | None,
              theirs: dict, ours: dict) -> dict:
    scene, source, target = bpy.context.scene, fit.source, fit.target
    use_action(source, action)
    first, last = cut or action.frame_range
    steps = max(1, round(last - first))
    turns: dict = {}
    moves: dict = {}
    for step in range(steps + 1):
        at = first + (last - first) * step / steps
        scene.frame_set(math.floor(at), subframe=at - math.floor(at))
        now, moved = fit.pose()
        for bone, value in now.items():
            line = turns.setdefault(bone, [])
            if line and line[-1].dot(value) < 0:
                value.negate()  # the short way round between two keys
            line.append(value)
        for bone, value in moved.items():
            moves.setdefault(bone, []).append(value)
    way = Vector()
    bones = target.data.bones
    if fit.hips:
        way = fit.axes[fit.hips] @ (moves[fit.hips][-1] - moves[fit.hips][0])
        way.z = 0.0
    keys = steps
    spread = 0.0
    if loop and cut:
        spread = close(fit, turns, moves, way, steps)
    elif loop and any(math.degrees(line[0].rotation_difference(line[-1]).angle) > LOOP_GAP_DEG
                    for line in turns.values()):
        keys += 1
        way *= keys / steps if way.length > STRIDE * fit.tall else 0.0
        for line in turns.values():
            line.append(line[0] if line[-1].dot(line[0]) >= 0 else -line[0])
        for bone, line in moves.items():
            line.append(line[0] + fit.axes[bone].inverted() @ way)
    if fit.hips and travel != "keep":
        for bone, line in moves.items():  # the hips, and loose feet placed along with them
            back = fit.axes[bone].inverted()
            for step in range(keys + 1):
                line[step] -= back @ (way * step / keys)
        if travel == "root":
            root = bones[fit.hips].parent_recursive[-1].name
            axes = (fit.world @ bones[root].matrix_local).to_3x3().inverted()
            moves[root] = [axes @ (way * step / keys) for step in range(keys + 1)]
    new = bpy.data.actions.new(name)
    new.use_fake_user = True
    use_action(target, new)
    for posed in target.pose.bones:
        posed.matrix_basis = Matrix()
    for path, values in (("rotation_quaternion", turns), ("location", moves)):
        for bone, line in values.items():
            posed = target.pose.bones[bone]
            posed.rotation_mode = "QUATERNION"
            for step, value in enumerate(line):
                setattr(posed, path, value)
                posed.keyframe_insert(path, frame=step, group=bone)
    worst, lowest = 0.0, 0.0
    feet = [ours[("foot", s)] for s in "LR" if ("foot", s) in ours]
    for step in range(steps + 1):
        at = first + (last - first) * step / steps
        scene.frame_set(math.floor(at), subframe=at - math.floor(at))
        now = {b.name: b.head.copy() for b in source.pose.bones}
        worst = max(worst, limb_error_at(fit, now, step, theirs, ours))
        for foot in feet:
            lowest = min(lowest, (fit.world @ target.pose.bones[foot].head).z
                         - fit.at_rest(target, foot).z)
    return {"clip": name, "from": action.name, "frames": [0, keys],
            "seconds": round(keys / scene.render.fps, 3), "limb_error_deg": round(worst, 2),
            "loop_spread_deg": round(spread, 2),
            "ankle_below_rest_m": round(-lowest, 3),
            "travel_m": round(way.length, 3) if travel != "keep" else None}


def close(fit: Fit, turns: dict, moves: dict, way: Vector, steps: int) -> float:
    """Make the last pose the first one again; each frame takes its share of the difference.
    Returns the largest turn it had to spread, in degrees."""
    most = 0.0
    if way.length <= STRIDE * fit.tall:
        way *= 0.0
    for line in turns.values():
        left = line[-1].inverted() @ line[0]
        if left.w < 0:
            left.negate()
        most = max(most, math.degrees(left.angle))
        for step in range(steps + 1):
            line[step] = line[step] @ Quaternion().slerp(left, step / steps)
    for bone, line in moves.items():
        left = line[0] + fit.axes[bone].inverted() @ way - line[-1]
        for step in range(steps + 1):
            line[step] = line[step] + left * (step / steps)
    return most


def limb_error_at(fit: Fit, heads: dict, step: int, theirs: dict, ours: dict) -> float:
    """The target at its own frame against the source heads read at another."""
    bpy.context.scene.frame_set(step)
    turned = fit.source.matrix_world.to_3x3()
    worst = 0.0
    for (part, side), bone in ours.items():
        after = (NEXT.get(part), side)
        if after not in ours or after not in theirs or (part, side) not in theirs:
            continue
        a = fit.world.to_3x3() @ (fit.target.pose.bones[ours[after]].head
                                  - fit.target.pose.bones[bone].head)
        b = turned @ (heads[theirs[after]] - heads[theirs[(part, side)]])
        worst = max(worst, math.degrees(a.angle(fit.face @ b, 0.0)))
    return worst


def driven(target, bones) -> list[str]:
    return sorted(b for b in bones
                  if any(not c.mute for c in target.pose.bones[b].constraints))
