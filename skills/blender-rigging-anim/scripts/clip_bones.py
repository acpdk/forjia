"""Which bone is which: the parts of a two-legged skeleton, whatever its names. Not a command."""

from __future__ import annotations

import math
import re

from mathutils import Quaternion, Vector

UP = Vector((0, 0, 1))
PARTS = {
    "neck": "neck", "head": "head", "shoulder": "shoulder", "clavicle": "shoulder",
    "collar": "shoulder", "upperarm": "upperarm", "uparm": "upperarm", "arm": "upperarm",
    "forearm": "forearm", "lowerarm": "forearm", "elbow": "forearm", "hand": "hand",
    "wrist": "hand", "thigh": "thigh", "upleg": "thigh", "upperleg": "thigh", "hip": "thigh",
    "leg": "leg", "shin": "shin", "calf": "shin", "lowerleg": "shin", "knee": "shin",
    "foot": "foot", "ankle": "foot", "toe": "toe", "toebase": "toe", "toes": "toe", "ball": "toe",
}
FINGER = re.compile(r"(thumb|index|middle|ring|pinky|little)")
SIDES = ((r"^left|left(?=$|[^a-z])|^l[_. ]|[_. -]l(?=$|[_. ])", "L"),
         (r"^right|right(?=$|[^a-z])|^r[_. ]|[_. -]r(?=$|[_. ])", "R"))
PREFIXES = re.compile(r"^(mixamorig\d*[:_]?|def[-_]|org[-_]|cc_base_|bip0?1[ _]?|b_|bn_)")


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
