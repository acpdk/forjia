"""Move animation clips from one skeleton to another: a free clip onto the game's own character.

Run: forjia blender run skills/blender-rigging-anim/scripts/retarget_clips.py [--blend HERO.blend]
     -- --source WALK.glb [--source RUN.bvh ...] [--target-file HERO.glb] [--target ARMATURE]
     [--clips Walk,Run] [--prefix Hero_] [--travel keep|strip|root] [--loops Walk,Run]
     [--cut 12:48] [--fps 30] [--map map.json] [--hips BONE] [--show-map]
     [--out HERO_ANIM.blend|.glb]

The target is the armature of --blend, or of --target-file (.glb, .gltf or .fbx). A source is a
.glb, .gltf, .fbx or .bvh file; meshopt-compressed .glb files are unpacked first. Bones are paired
by body part (Unreal, Mixamo, Rigify, Quaternius, SOMA and similar names, read with the shape of
the skeleton); --show-map prints the pairs and changes nothing, --map gives {"target bone":
"source bone"} for the rest. Bones named alike are paired too, so two animals of one family work.

Each bone gets the source bone's turn from its rest pose. Arms and legs are first laid along the
source's, so a T-pose clip fits a character built with its arms down. The hips move in proportion
to the leg length. --travel: keep leaves the walk's way on the hips, strip takes it out (the game
moves the body), root puts it on the bone above the hips (root motion).
--loops names clips that repeat: when a clip ends one frame before its first pose comes back, as
many library clips do, that frame is added. --cut takes only those frames of a long take (counted
at --fps); with --loops the small difference between its ends is spread over the whole clip.

The target needs a plain skeleton: bones driven by constraints (a generated Rigify rig) are
refused, because the constraints would win. Saves the .blend, or writes --out. Prints one
`FORJIA_RESULT {json}` line; ok is false when a limb has no pair or ends up more than 5 degrees
off. Written for Blender 4.2+; run with the bpy 5.0.1 module.

The method (turn from rest, hip height ratio) follows retarget.py of blender-skills by EL4CTEO
(https://github.com/EL4CTEO/blender-skills, MIT licence, notice in ForjIA's NOTICE file).
"""

import argparse
import json
import math
import re
import struct
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector

RESULT_PREFIX = "FORJIA_RESULT "
PACKS = Path(__file__).resolve().parents[2] / "model-sourcing" / "scripts"
LOOP_GAP_DEG = 0.5  # further apart than this, the last pose is not the first one again
STRIDE = 0.1  # hips that end further than this share of their height from the start have walked
MAX_SPREAD_DEG = 15.0  # common practice: more than this bends the whole clip to close its loop
MAX_LIMB_ERROR_DEG = 5.0  # a leg moved by IK already leaves 2 or 3 between shin and foot
UP = Vector((0, 0, 1))
PARTS = {
    "neck": "neck", "head": "head", "shoulder": "shoulder", "clavicle": "shoulder",
    "collar": "shoulder", "upperarm": "upperarm", "uparm": "upperarm", "arm": "upperarm",
    "forearm": "forearm", "lowerarm": "forearm", "elbow": "forearm", "hand": "hand",
    "wrist": "hand", "thigh": "thigh", "upleg": "thigh", "upperleg": "thigh", "hip": "thigh",
    "leg": "leg", "shin": "shin", "calf": "shin", "lowerleg": "shin", "knee": "shin",
    "foot": "foot", "ankle": "foot", "toe": "toe", "toebase": "toe", "toes": "toe", "ball": "toe",
}
NEXT = {"upperarm": "forearm", "forearm": "hand", "thigh": "shin", "shin": "foot"}
ABOVE = {"forearm": "upperarm", "hand": "forearm", "shin": "thigh", "foot": "shin", "toe": "foot"}
FINGER = re.compile(r"(thumb|index|middle|ring|pinky|little)")
SIDES = ((r"^left|left(?=$|[^a-z])|^l[_. ]|[_. -]l(?=$|[_. ])", "L"),
         (r"^right|right(?=$|[^a-z])|^r[_. ]|[_. -]r(?=$|[_. ])", "R"))
PREFIXES = re.compile(r"^(mixamorig\d*[:_]?|def[-_]|org[-_]|cc_base_|bip0?1[ _]?|b_|bn_)")


class Problem(Exception):
    pass


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def parse() -> argparse.Namespace:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="retarget_clips.py", description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--source", action="append", required=True, help="file with the clips")
    parser.add_argument("--target-file", help="character file, instead of --blend")
    parser.add_argument("--target", help="armature object (default: the only one)")
    parser.add_argument("--clips", default="", help="comma-separated clip names (default: all)")
    parser.add_argument("--prefix", default="", help="put before each clip's name")
    parser.add_argument("--travel", choices=("keep", "strip", "root"), default="keep")
    parser.add_argument("--loops", default="", help="comma-separated clips that repeat")
    parser.add_argument("--cut", help="first:last frame of the only clip to take")
    parser.add_argument("--fps", type=int, help="frame rate of the new clips (default: the scene)")
    parser.add_argument("--map", help='JSON file {"target bone": "source bone"}, over the pairs')
    parser.add_argument("--hips", help="target bone that carries the body")
    parser.add_argument("--show-map", action="store_true")
    parser.add_argument("--out", help=".blend or .glb to write (default: save the open .blend)")
    return parser.parse_args(argv)


# ---------------------------------------------------------------- files

def unpacked(path: Path, folder: Path) -> Path:
    """A meshopt-compressed .glb as a plain one: Blender before 5.3 does not open them."""
    data = path.read_bytes()
    if data[:4] != b"glTF" or b"EXT_meshopt_compression" not in data[:200_000]:
        return path
    sys.path.insert(0, str(PACKS))
    from model_packs import Glb
    model = Glb(path)
    body = bytearray()
    for index, view in enumerate(model.doc["bufferViews"]):
        raw = model.view(index)
        packed = view.pop("extensions", {}).get("EXT_meshopt_compression")
        if packed and packed["mode"] == "ATTRIBUTES" and "target" in view:
            view["byteStride"] = packed["byteStride"]
        view.update(buffer=0, byteOffset=len(body), byteLength=len(raw))
        body += raw + bytes(-len(raw) % 4)
    model.doc["buffers"] = [{"byteLength": len(body)}]
    for key in ("extensionsUsed", "extensionsRequired"):
        left = [e for e in model.doc.pop(key, []) if e != "EXT_meshopt_compression"]
        if left:
            model.doc[key] = left
    head = json.dumps(model.doc).encode()
    head += b" " * (-len(head) % 4)
    plain = folder / path.name
    plain.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(head) + len(body))
                      + struct.pack("<I4s", len(head), b"JSON") + head
                      + struct.pack("<I4s", len(body), b"BIN\0") + body)
    return plain


def load(path: Path, folder: Path) -> list:
    """Import a file and return its new objects."""
    if not path.is_file():
        raise Problem(f"File not found: {path}")
    before = set(bpy.data.objects)
    kind = path.suffix.lower()
    if kind in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=str(unpacked(path, folder)))
    elif kind == ".fbx":
        bpy.ops.import_scene.fbx(filepath=str(path))
    elif kind == ".bvh":
        bpy.ops.import_anim.bvh(filepath=str(path), use_fps_scale=True, axis_forward="-Z",
                                axis_up="Y")
        bpy.context.active_object.animation_data.action.name = path.stem
    else:
        raise Problem(f"{path.name}: use a .glb, .gltf, .fbx or .bvh file")
    return [o for o in bpy.data.objects if o not in before]


def only_armature(objects: list, name: str | None, what: str):
    found = [o for o in objects if o.type == "ARMATURE" and name in (None, o.name)]
    if len(found) != 1:
        names = [o.name for o in objects if o.type == "ARMATURE"]
        raise Problem(f"The {what} needs one armature; found {names or 'none'}"
                      + (", choose with --target" if what == "target" and names else ""))
    return found[0]


# ---------------------------------------------------------------- which bone is which

def named(bone: str) -> tuple[str, str]:
    """('upperarm', 'L') from DEF-upper_arm.L, mixamorig:LeftArm or upperarm_l."""
    text = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", PREFIXES.sub("", bone.replace("mixamorig:", "")))
    text, side = PREFIXES.sub("", text.lower()), ""
    for pattern, letter in SIDES:
        if re.search(pattern, text):
            text, side = re.sub(pattern, "", text, count=1), letter
            break
    return re.sub(r"[^a-z0-9]", "", text), side


def head_of(rig, bone: str) -> Vector:
    return rig.matrix_world @ rig.data.bones[bone].head_local


def upright(rig, parts: dict) -> Quaternion:
    """The turn that stands the rest pose up: some files bind their character lying down."""
    feet = [head_of(rig, parts[(p, s)]) for p in ("foot", "shin") for s in "LR" if (p, s) in parts]
    if not feet or ("head", "") not in parts:
        return Quaternion()
    tall = head_of(rig, parts[("head", "")]) - sum(feet, Vector()) / len(feet)
    axis = max(range(3), key=lambda i: abs(tall[i]))
    snapped = Vector([math.copysign(1, tall[i]) if i == axis else 0 for i in range(3)])
    return snapped.rotation_difference(UP)


def fingers(rig, hand: str, side: str) -> dict:
    """The three joints of each finger; a bone inside the palm and a tip do not count."""
    chains: dict = {}
    for bone in rig.data.bones[hand].children_recursive:
        found = FINGER.search(bone.name.lower())
        if found and not re.search(r"leaf|_end|tip|metacarpal", bone.name.lower()):
            finger = found[1].replace("little", "pinky")
            chains.setdefault(finger, []).append(bone)
    out = {}
    for finger, bones in chains.items():
        bones.sort(key=lambda b: len(b.parent_recursive))
        wrist = head_of(rig, hand)
        far = (head_of(rig, bones[-1].name) - wrist).length
        palm = (head_of(rig, bones[0].name) - wrist).length
        if finger != "thumb" and len(bones) > 3 and palm < 0.3 * far:
            bones = bones[1:]
        out.update({(f"{finger}{i}", side): b.name for i, b in enumerate(bones[:3])})
    return out


def body(rig) -> dict:
    """{(part, side): bone} of a two-legged skeleton; empty for any other."""
    bones, parts = rig.data.bones, {}
    for bone in sorted(bones, key=lambda b: len(b.parent_recursive)):
        core, side = named(bone.name)
        part = PARTS.get(core) or PARTS.get(re.sub(r"\d+$", "", core))
        if part and (side or part in ("neck", "head")):
            parts.setdefault((part, side), bone.name)
    for side in "LR":  # "leg" is the shin next to an UpLeg, and the thigh next to a Shin
        leg = parts.pop(("leg", side), None)
        if leg:
            parts.setdefault(("thigh" if ("thigh", side) not in parts else "shin", side), leg)
    column = [b.name for b in bones if named(b.name)[0].rstrip("0123456789") == "spine"]
    if ("head", "") not in parts and len(column) == 7:  # Rigify: spine to spine.006
        column.sort(key=lambda b: len(bones[b].parent_recursive))
        parts[("neck", "")], parts[("head", "")] = column[4], column[6]
    ends = [parts.get(k) for k in (("thigh", "L"), ("thigh", "R"), ("head", ""))]
    if None in ends:
        return {}
    lines = [[b.name for b in bones[end].parent_recursive] for end in ends]
    shared = [b for b in lines[0] if all(b in line for line in lines)]
    # the deform bones of a Rigify rig come out in pieces: there the spine's first bone is the hips
    hips = shared[0] if shared else lines[2][-1] if lines[2] else None
    if not hips:
        return {}
    parts[("hips", "")] = hips
    spine = list(reversed(lines[2][:lines[2].index(hips)]))
    if parts.get(("neck", "")) in spine:
        spine = spine[:spine.index(parts[("neck", "")])]
    parts.update({("spine", str(i)): b for i, b in enumerate(spine)})
    for side in "LR":
        if ("hand", side) in parts:
            parts.update(fingers(rig, parts[("hand", side)], side))
    return parts


def pairs(source, target) -> tuple[dict, dict, dict]:
    """({target bone: source bone}, source parts, target parts)."""
    theirs, ours = body(source), body(target)
    found = {bone: theirs[key] for key, bone in ours.items()
             if key[0] != "spine" and key in theirs}
    count = [len([k for k in side if k[0] == "spine"]) for side in (theirs, ours)]
    for i in range(count[1] if count[0] else 0):  # chains of another length share the bend
        place = round((i + 1) * count[0] / count[1]) - 1
        found[ours[("spine", str(i))]] = theirs[("spine", str(max(0, place)))]
    alike = {named(b.name): b.name for b in source.data.bones}
    taken = set(found.values())
    for bone in target.data.bones:
        same = alike.get(named(bone.name))
        if bone.name not in found and same and same not in taken and \
                bone.name not in ours.values() and not (ours and bone.parent is None):
            found[bone.name] = same
    return found, theirs, ours


# ---------------------------------------------------------------- the move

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


def use_action(rig, action) -> None:
    data = rig.animation_data or rig.animation_data_create()
    for track in list(data.nla_tracks):
        track.mute = True
    data.action = action
    if action and getattr(data, "action_slot", False) is None:  # Blender 4.4 and later
        slots = list(data.action_suitable_slots)
        if slots:
            data.action_slot = slots[0]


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


# ---------------------------------------------------------------- command

def driven(target, bones) -> list[str]:
    return sorted(b for b in bones
                  if any(not c.mute for c in target.pose.bones[b].constraints))


def pair_up(source, target, args) -> tuple[dict, dict, dict, str | None, list[str]]:
    found, theirs, ours = pairs(source, target)
    if args.map:
        try:
            extra = json.loads(Path(args.map).read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise Problem(f"--map: {exc}") from exc
        bad = [f"{t}: {s}" for t, s in extra.items()
               if t not in target.data.bones or s not in source.data.bones]
        if bad:
            raise Problem(f"--map names bones that are not there: {', '.join(bad)}")
        found.update(extra)
    hips = args.hips or ours.get(("hips", ""))
    if hips and hips not in found:
        raise Problem(f"--hips {hips} has no source bone: add it to --map")
    bones = target.data.bones
    if not hips:  # not two-legged: the paired bone above most of the others carries the body
        def under(name: str) -> int:
            return len([b for b in bones[name].children_recursive if b.name in found])
        best = max(found, key=under, default=None)
        if best and under(best) >= 0.7 * (len(found) - 1) and 2 * len(found) >= len(bones):
            hips = best
    missing = [] if hips else ["hips"]
    missing += sorted(f"{part} {side}".strip() for (part, side), bone in ours.items()
                     if part in (*NEXT, "hips", "hand", "foot", "head") and bone not in found)
    return found, theirs, ours, hips, missing


def span(text: str | None) -> tuple[int, int] | None:
    if not text:
        return None
    found = re.fullmatch(r"(\d+):(\d+)", text)
    if not found or int(found[2]) <= int(found[1]):
        raise Problem("--cut: first:last frame, as in 12:48")
    return int(found[1]), int(found[2])


def main() -> None:
    args = parse()
    cut = span(args.cut)
    scene = bpy.context.scene
    folder = Path(tempfile.mkdtemp(prefix="forjia-retarget-"))
    if args.target_file:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        scene = bpy.context.scene
    if args.fps:
        scene.render.fps, scene.render.fps_base = args.fps, 1.0
    if args.target_file:
        load(Path(args.target_file), folder)
    elif not args.out and not args.show_map and not bpy.data.filepath:
        raise Problem("Open the character with --blend, or pass --target-file and --out.")
    target = only_armature(list(bpy.data.objects), args.target, "target")
    if args.travel == "root" and args.hips and not target.data.bones[args.hips].parent:
        raise Problem("--travel root needs a bone above the hips")
    wanted = [c.strip() for c in args.clips.split(",") if c.strip()]
    loops = [c.strip() for c in args.loops.split(",") if c.strip()]
    clips, names, warnings, shown = [], [], [], {}
    own = {a.name: a for a in bpy.data.actions}
    for name, action in own.items():  # so that a clip of the same name keeps its name
        action.name = f"own {name}"
    for path in args.source:
        before = set(bpy.data.actions)
        objects = load(Path(path), folder)
        source = only_armature(objects, None, f"source {Path(path).name}")
        actions = [a for a in bpy.data.actions if a not in before]
        pair, theirs, ours, hips, missing = pair_up(source, target, args)
        shown[Path(path).name] = {"map": pair, "hips": hips, "unpaired_parts": missing}
        names += [a.name for a in actions]
        if not args.show_map:
            if not pair:
                raise Problem(f"No bone of {path} fits: write the pairs in a --map file")
            if missing:
                raise Problem(f"{Path(path).name}: no pair for {', '.join(missing)}; see "
                              "--show-map and add them with --map")
            held = driven(target, pair)
            if held:
                raise Problem(f"Constraints drive {', '.join(held[:5])}: export the character with "
                              "deform bones only and pass that file as --target-file")
            if args.travel == "root" and not target.data.bones[hips].parent:
                raise Problem("--travel root needs a bone above the hips")
            fit = Fit(source, target, pair, theirs, ours, hips)
            chosen = [a for a in actions if not wanted or a.name in wanted]
            if cut and (len(args.source) > 1 or len(chosen) != 1):
                raise Problem("--cut takes frames of one clip: name it with --clips")
            if cut and cut[1] > chosen[0].frame_range[1]:
                raise Problem(f"--cut: {chosen[0].name} ends at {chosen[0].frame_range[1]:g}")
            for action in actions:
                if action in chosen:
                    label = action.name
                    action.name = f"source {label}"
                    done = move_clip(fit, action, args.prefix + label, args.travel, label in loops,
                                     cut, theirs, ours)
                    clips.append({**done, "from": label, "hips_scale": round(fit.ratio, 3)})
        for item in objects:
            bpy.data.objects.remove(item, do_unlink=True)
        for action in actions:
            bpy.data.actions.remove(action)
    if args.show_map:
        emit({"summary": "Pairs of bones, nothing changed.", "sources": shown, "clips": names})
        return
    absent = [c for c in wanted + loops if c not in [d["from"] for d in clips]]
    if absent or not clips:
        raise Problem(f"Clips not found: {', '.join(absent) or 'none in the files'}; "
                      f"the files have {', '.join(names)}")
    use_action(target, None)
    for posed in target.pose.bones:
        posed.matrix_basis = Matrix()
    made = {c["clip"] for c in clips}
    replaced = sorted(made & set(own))
    for name, action in own.items():
        if name in made:
            bpy.data.actions.remove(action)
        else:
            action.name = name
    if replaced:
        warnings.append(f"Replaced clips of the same name: {', '.join(replaced)}. --prefix "
                        "keeps both.")
    out = save(args.out)
    bad = [c["clip"] for c in clips
           if c["limb_error_deg"] - c["loop_spread_deg"] > MAX_LIMB_ERROR_DEG]
    warnings += [f"{c['clip']}: the ends of --cut differ by {c['loop_spread_deg']} degrees; take "
                 "another stretch (clip_check.py --find-loop)"
                 for c in clips if c["loop_spread_deg"] > MAX_SPREAD_DEG]
    emit({"ok": not bad, "summary": f"{len(clips)} clip(s) on {target.name}"
          + (f"; limbs off in {', '.join(bad)}" if bad else "") + ".",
          "clips": clips, "bones": len(pair), "out": out, "warnings": warnings})


def save(out: str | None) -> str:
    if out and Path(out).suffix.lower() == ".glb":
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.export_scene.gltf(filepath=str(Path(out).resolve()), export_format="GLB",
                                  export_animation_mode="ACTIONS")
        return out
    if out and Path(out).suffix.lower() != ".blend":
        raise Problem("--out: a .blend or .glb file")
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(out).resolve()))
        return out
    bpy.ops.wm.save_mainfile()
    return bpy.data.filepath


if __name__ == "__main__":
    try:
        main()
    except (Problem, RuntimeError) as problem:  # Blender's importers raise RuntimeError
        emit({"ok": False, "summary": str(problem)})
        sys.exit(1)
