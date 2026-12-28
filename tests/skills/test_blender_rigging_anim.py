"""retarget_clips.py and clip_check.py of blender-rigging-anim. The rules that need no Blender are
tested with stand-ins for its modules; the whole path runs where Blender is installed."""

import importlib.util
import json
import sys
import types
from pathlib import Path

import pytest

from forjia.env.tools import locate

SCRIPTS = Path(__file__).resolve().parents[2] / "skills/blender-rigging-anim/scripts"
SHARED = ("clip_files", "clip_bones", "clip_fit")


class Anything(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return lambda *args, **kwargs: None


def load(name: str, monkeypatch):
    for module in ("bpy", "mathutils", "mathutils.kdtree", "numpy"):
        monkeypatch.setitem(sys.modules, module, Anything(module))
    for module in SHARED:
        monkeypatch.delitem(sys.modules, module, raising=False)
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    for module in SHARED:  # they hold the stand-ins
        sys.modules.pop(module, None)
    return script


class Bones(list):
    def __getitem__(self, key):
        return next(b for b in self if b.name == key) if isinstance(key, str) \
            else super().__getitem__(key)


def skeleton(tree: dict):
    """A stand-in armature from {bone: parent}; hands are left out, they need real positions."""
    bones = {name: types.SimpleNamespace(name=name, parent=None) for name in tree}
    for name, parent in tree.items():
        bones[name].parent = bones.get(parent)
    for bone in bones.values():
        line, up = [], bone.parent
        while up:
            line.append(up)
            up = up.parent
        bone.parent_recursive = line
    return types.SimpleNamespace(data=types.SimpleNamespace(bones=Bones(bones.values())))


UNREAL = {"root": None, "pelvis": "root", "spine_01": "pelvis", "spine_02": "spine_01",
          "neck_01": "spine_02", "head": "neck_01", "upperarm_l": "spine_02",
          "lowerarm_l": "upperarm_l", "upperarm_r": "spine_02", "lowerarm_r": "upperarm_r",
          "thigh_l": "pelvis", "calf_l": "thigh_l", "foot_l": "calf_l", "thigh_r": "pelvis",
          "calf_r": "thigh_r", "foot_r": "calf_r"}
MIXAMO = {"mixamorig:Hips": None, "mixamorig:Spine": "mixamorig:Hips",
          "mixamorig:Spine1": "mixamorig:Spine", "mixamorig:Spine2": "mixamorig:Spine1",
          "mixamorig:Neck": "mixamorig:Spine2", "mixamorig:Head": "mixamorig:Neck",
          "mixamorig:LeftArm": "mixamorig:Spine2", "mixamorig:LeftForeArm": "mixamorig:LeftArm",
          "mixamorig:RightArm": "mixamorig:Spine2",
          "mixamorig:RightForeArm": "mixamorig:RightArm",
          "mixamorig:LeftUpLeg": "mixamorig:Hips", "mixamorig:LeftLeg": "mixamorig:LeftUpLeg",
          "mixamorig:LeftFoot": "mixamorig:LeftLeg", "mixamorig:RightUpLeg": "mixamorig:Hips",
          "mixamorig:RightLeg": "mixamorig:RightUpLeg",
          "mixamorig:RightFoot": "mixamorig:RightLeg"}
RIGIFY = {"DEF-spine": None, "DEF-spine.001": "DEF-spine", "DEF-spine.002": "DEF-spine.001",
          "DEF-spine.003": "DEF-spine.002", "DEF-spine.004": "DEF-spine.003",
          "DEF-spine.005": "DEF-spine.004", "DEF-spine.006": "DEF-spine.005",
          "DEF-upper_arm.L": None, "DEF-forearm.L": "DEF-upper_arm.L", "DEF-upper_arm.R": None,
          "DEF-forearm.R": "DEF-upper_arm.R", "DEF-thigh.L": None, "DEF-shin.L": "DEF-thigh.L",
          "DEF-foot.L": "DEF-shin.L", "DEF-thigh.R": None, "DEF-shin.R": "DEF-thigh.R",
          "DEF-foot.R": "DEF-shin.R"}


@pytest.mark.parametrize(("bone", "part"), [
    ("mixamorig:LeftForeArm", ("forearm", "L")), ("DEF-upper_arm.R", ("upperarm", "R")),
    ("thigh_l", ("thigh", "L")), ("RightShin", ("shin", "R")), ("head", ("head", "")),
    ("L_Hand", ("hand", "L")), ("clavicle_r", ("clavicle", "R"))])
def test_a_bone_name_gives_its_part_and_side(monkeypatch, bone, part):
    assert load("clip_bones", monkeypatch).named(bone) == part


@pytest.mark.parametrize("source", [MIXAMO, RIGIFY], ids=["mixamo", "rigify in pieces"])
def test_skeletons_with_other_names_and_spines_are_paired_by_body_part(monkeypatch, source):
    script = load("clip_bones", monkeypatch)
    pair, _, ours = script.pairs(skeleton(source), skeleton(UNREAL))
    assert ours[("hips", "")] == "pelvis" and "root" not in pair
    named = {bone: script.named(theirs) for bone, theirs in pair.items()}
    assert {named[b][1] for b in named if b.endswith("_l")} == {"L"}
    assert {named[b][1] for b in named if b.endswith("_r")} == {"R"}
    assert set(pair) == set(UNREAL) - {"root"}
    assert pair["pelvis"] in ("mixamorig:Hips", "DEF-spine")
    assert pair["head"] in ("mixamorig:Head", "DEF-spine.006")
    assert pair["spine_02"] in ("mixamorig:Spine2", "DEF-spine.003")


def test_an_animal_is_not_taken_for_a_person(monkeypatch):
    fox = {"Root": None, "Spine1": "Root", "Head": "Spine1", "Tail1": "Root", "Tail2": "Tail1"}
    assert load("clip_bones", monkeypatch).body(skeleton(fox)) == {}


def test_a_clip_is_found_under_the_name_an_exporter_gives_it(monkeypatch):
    find = load("clip_check", monkeypatch).found
    clips = [types.SimpleNamespace(name=n) for n in ("Hero|Hero|Walk|Base Layer", "Run.001",
                                                     "Hero|Hero|Walk_Back|Base Layer")]
    assert find("Walk", clips, "Hero") is clips[0]
    assert find("Run", clips, "Hero") is clips[1]
    assert find("Hero", clips, "Hero") is None and find("Jump", clips, "Hero") is None


@pytest.mark.parametrize("text", ["12", "48:12", "a:b", "12:12", "-3:9"])
def test_a_bad_cut_is_refused(monkeypatch, text):
    script = load("retarget_clips", monkeypatch)
    assert script.span("12:48") == (12, 48) and script.span(None) is None
    with pytest.raises(script.Problem):
        script.span(text)


# ---------------------------------------------------------------- with Blender

MAKE = '''
import math, sys, bpy
from mathutils import Vector
folder, tall, names, drop = sys.argv[-4], float(sys.argv[-3]), sys.argv[-2], float(sys.argv[-1])
UNREAL = names in ("unreal", "take")
FRAMES = 50 if names == "take" else 20  # a take repeats the cycle two and a half times
bpy.ops.wm.read_factory_settings(use_empty=True)
data = bpy.data.armatures.new("rig")
rig = bpy.data.objects.new("rig", data)
bpy.context.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
def bone(name, head, tail, parent=None):
    b = data.edit_bones.new(name)
    b.head, b.tail = Vector(head) * tall, Vector(tail) * tall
    b.parent = data.edit_bones.get(parent) if parent else None
    return name
root = bone("root", (0, 0, 0), (0, .05, 0))
hips = bone("pelvis" if UNREAL else "Hips", (0, 0, .5), (0, 0, .6), root)
chest = bone("spine_01" if UNREAL else "Spine", (0, 0, .6), (0, 0, .8), hips)
bone("head" if UNREAL else "Head", (0, 0, .85), (0, 0, 1), chest)
for side, sign in (("l", 1), ("r", -1)):
    def part(a, b):
        return f"{a}_{side}" if UNREAL else {"l": "Left", "r": "Right"}[side] + b
    a = math.radians(drop)
    def arm(d):
        return (sign * (.1 + d * math.cos(a)), 0, .8 - d * math.sin(a))
    u = bone(part("upperarm", "Arm"), arm(0), arm(.15), chest)
    f = bone(part("lowerarm", "ForeArm"), arm(.15), arm(.3), u)
    bone(part("hand", "Hand"), arm(.3), arm(.35), f)
    x = sign * .06
    t = bone(part("thigh", "UpLeg"), (x, 0, .5), (x, 0, .27), hips)
    s = bone(part("calf", "Leg"), (x, 0, .27), (x, 0, .05), t)
    bone(part("foot", "Foot"), (x, 0, .05), (x, -.08, 0), s)
bpy.ops.object.mode_set(mode="OBJECT")
mesh = bpy.data.meshes.new("body")
points = [b.matrix_local @ Vector((dx * .02, b.length * y, dz * .02)) for b in data.bones
          for y in (0, 1) for dx, dz in ((0, 0), (1, 0), (0, 1))]
mesh.from_pydata(points, [], [(i, i + 1, i + 2) for i in range(0, len(points), 3)])
body = bpy.data.objects.new("body", mesh)
bpy.context.collection.objects.link(body)
for i, b in enumerate(data.bones):
    body.vertex_groups.new(name=b.name).add(list(range(6 * i, 6 * i + 6)), 1, "ADD")
body.modifiers.new("rig", "ARMATURE").object = rig
body.parent = rig
if UNREAL:
    rig.animation_data_create().action = bpy.data.actions.new("Walk")
    for frame in range(FRAMES):  # the pose of frame 20, equal to the first, is left out
        turn = 2 * math.pi * frame / 20
        for name, size in (("thigh_l", 25), ("thigh_r", -25), ("upperarm_l", 15)):
            posed = rig.pose.bones[name]
            posed.rotation_mode = "QUATERNION"
            swing = math.radians(size) * math.sin(turn)
            axis = data.bones[name].matrix_local.to_3x3().inverted() @ Vector((1, 0, 0))
            posed.rotation_quaternion = (math.cos(swing / 2), *(axis * math.sin(swing / 2)))
            posed.keyframe_insert("rotation_quaternion", frame=frame)
bpy.context.scene.frame_end = FRAMES - 1
bpy.ops.export_scene.gltf(filepath=folder, export_animations=UNREAL)
print("FORJIA_RESULT " + '{"summary": "made"}')
'''


@pytest.mark.skipif(locate("blender") is None, reason="Blender not found (set FORJIA_BLENDER)")
def test_real_blender_moves_a_walk_to_another_body_and_checks_it(forjia, tmp_path):
    (tmp_path / "make.py").write_text(MAKE, encoding="utf-8")
    clip, hero, out = (tmp_path / n for n in ("clip.glb", "hero.glb", "hero_walk.glb"))
    for file, size, names, drop in ((clip, 1.8, "unreal", 0), (hero, 1.1, "mixamo", 60)):
        code, said = forjia("blender", "run", tmp_path / "make.py", "--", file, size, names, drop)
        assert code == 0, said
    check = SCRIPTS / "clip_check.py"
    code, said = forjia("blender", "run", check, "--", "--file", clip, "--loops", "Walk")
    assert code == 1 and said["data"]["loops"][0]["last_frame_left_out"], said
    code, said = forjia("blender", "run", SCRIPTS / "retarget_clips.py", "--", "--source", clip,
                        "--target-file", hero, "--loops", "Walk", "--out", out)
    assert code == 0, said
    moved = said["data"]["clips"][0]
    assert moved["limb_error_deg"] < 0.1  # arms 60 degrees down took the T-pose clip
    assert moved["frames"] == [0, 20] and abs(moved["hips_scale"] - 1.1 / 1.8) < 0.01
    code, said = forjia("blender", "run", check, "--", "--file", out, "--loops", "Walk",
                        "--exported", out)
    assert code == 0, json.dumps(said)
    code, said = forjia("blender", "run", check, "--", "--file", out, "--exported", clip)
    assert code == 1 and "somewhere else" in said["data"]["problems"][0], said


@pytest.mark.skipif(locate("blender") is None, reason="Blender not found (set FORJIA_BLENDER)")
def test_real_blender_cuts_a_loop_out_of_a_long_take(forjia, tmp_path):
    (tmp_path / "make.py").write_text(MAKE, encoding="utf-8")
    take, hero, out = (tmp_path / n for n in ("take.glb", "hero.glb", "hero_walk.glb"))
    for file, names in ((take, "take"), (hero, "mixamo")):
        code, said = forjia("blender", "run", tmp_path / "make.py", "--", file, 1.8, names, 0)
        assert code == 0, said
    check = SCRIPTS / "clip_check.py"
    code, said = forjia("blender", "run", check, "--", "--file", take, "--find-loop", "Walk")
    assert code == 0, said
    cut = said["data"]["found"]["stretches"][0]["cut"]
    first, last = map(int, cut.split(":"))
    assert last - first == 20
    code, said = forjia("blender", "run", SCRIPTS / "retarget_clips.py", "--", "--source", take,
                        "--target-file", hero, "--cut", f"{first}:{last - 1}", "--loops", "Walk",
                        "--out", out)  # one frame short: the difference has to be spread
    assert code == 0 and said["data"]["clips"][0]["frames"] == [0, 19], said
    code, said = forjia("blender", "run", check, "--", "--file", out, "--loops", "Walk")
    assert code == 0, said
