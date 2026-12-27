"""A whole character: dressed, equipped and with its clips."""

from __future__ import annotations

import kit_spec
import model_clips
import model_packs as packs
import model_skin
from human_gear import Equipped
from model_math import InputError, sub

# our clip: (the clip of the free character it comes from, does it loop)
MOTIONS = {"idle": ("Idle", True), "walk": ("Walk", True), "run": ("Run", True),
           "attack": ("Sword_Slash", False), "hit": ("HitRecieve", False),
           "death": ("Death", False), "punch": ("Punch_Right", False),
           "kick": ("Kick_Right", False), "aim": ("Idle_Gun_Pointing", True),
           "shoot": ("Gun_Shoot", False), "run_shoot": ("Run_Shoot", True),
           "guard": ("Idle_Sword", True), "interact": ("Interact", False), "wave": ("Wave", False),
           "roll": ("Roll", False), "run_back": ("Run_Back", True),
           "run_left": ("Run_Left", True), "run_right": ("Run_Right", True)}
BOOT = "shoes04"
ACTOR = "library/lowpoly/adventurer.glb"


class Person(Equipped):
    """One character being built: the body first, then what it wears, then its clips."""

    def dress(self) -> None:
        spec = self.spec
        outfits = spec.get("outfit") or []
        for outfit in [outfits] if isinstance(outfits, str) else outfits:
            self.wear("outfits", outfit, spec.get("outfit_colour"))
        covers = list(spec.get("covers", []))
        areas = {c.get("area") for c in covers}
        if not outfits:
            if not areas & {"trousers", "shorts"}:
                covers.append({"area": "trousers", "colour": "dark", "surface": "cloth"})
            if not areas & {"shirt", "chest", "vest"} and not (self.male >= 0.5 and self.age >= 18):
                covers.append({"area": "shirt", "colour": "main", "surface": "cloth"})
        for cover in covers:
            if cover.get("area") == "boots" and not spec.get("shoes"):
                self.wear("shoes", BOOT, cover.get("colour", "dark"))
        self.band = None
        for kind, key in (("shoes", "shoes"), ("hats", "hat")):
            if spec.get(key):
                self.wear(kind, spec[key], spec.get(f"{key}_colour"))
        if spec.get("hair") and "helmet" not in areas:
            self.wear("hair", spec["hair"], spec.get("hair_colour"))
        if spec.get("brows", True):
            years = "eyebrow001" if self.male >= 0.5 else "eyebrow006"
            self.wear("eyebrows", years if spec.get("brows", True) is True else spec["brows"],
                      spec.get("brow_colour"), blend=True)
        if spec.get("lashes", True):
            self.wear("eyelashes", "eyelashes01" if self.male >= 0.5 else "eyelashes02",
                      blend=True)
        self.eyes()
        for cover in covers:
            self.cover(cover)
        self.sew()
        self.skin()
        if spec.get("gear"):
            self.gear(spec["gear"])

    def clips(self, wanted) -> dict:
        rig = self.rig
        unknown = [c for c in wanted if c not in MOTIONS and c != "jump"]
        if unknown:
            raise InputError(f"no clip {', '.join(unknown)}; there are {', '.join(MOTIONS)}, jump")
        bones = {"hips": "Body", "spine": "Abdomen", "chest": "Torso", "neck": "Neck",
                 "head": "Head"}
        limbs = {}
        for s in "LR":
            bones.update({f"clavicle_{s}": f"Shoulder.{s}", f"upperarm_{s}": f"UpperArm.{s}",
                          f"forearm_{s}": f"LowerArm.{s}", f"hand_{s}": f"Wrist.{s}",
                          f"thigh_{s}": f"UpperLeg.{s}", f"shin_{s}": f"LowerLeg.{s}",
                          f"foot_{s}": f"Foot.{s}"})
            limbs.update({f"upperarm_{s}": (f"forearm_{s}", f"LowerArm.{s}"),
                          f"forearm_{s}": (f"hand_{s}", f"Wrist.{s}"),
                          f"hand_{s}": (f"middle1_{s}", f"Middle2.{s}"),
                          f"thigh_{s}": (f"shin_{s}", f"LowerLeg.{s}"),
                          f"shin_{s}": (f"foot_{s}", f"Foot.{s}")})
            for ours, theirs in (("index", "Index"), ("middle", "Middle"), ("ring", "Ring"),
                                 ("little", "Pinky")):
                for k in (1, 2, 3):
                    bones[f"{ours}{k}_{s}"] = f"{theirs}{k + 1}.{s}"
                for k in (1, 2):
                    limbs[f"{ours}{k}_{s}"] = (f"{ours}{k + 1}_{s}", f"{theirs}{k + 2}.{s}")
                limbs[f"{ours}3_{s}"] = limbs[f"{ours}2_{s}"]
            for k in (1, 2, 3):
                bones[f"thumb{k}_{s}"] = f"Thumb{k}.{s}"
        player = model_skin.Player(packs.Glb(packs.ensure("creatures") / ACTOR))
        feet = ["foot_L", "foot_R"]
        out = {}
        for name in wanted:
            if name == "jump":
                out[name] = self.own_jump()
            else:
                out[name] = model_skin.retarget(player, MOTIONS[name][0], rig, bones, limbs,
                                                "thigh_L", feet)
        for joint, degrees in self.spec.get("posture", {}).items():
            if joint not in rig.names:
                raise InputError(f"posture: no joint {joint!r}")
            lean = model_clips.quat(kit_spec.vector(degrees, f"posture {joint}"))
            for clip in out.values():
                rows = clip["rot"].get(rig[joint], [model_skin.STILL] * clip["keys"])
                clip["rot"][rig[joint]] = [model_clips.qmul(row, lean) for row in rows]
        return out

    def own_jump(self) -> dict:
        """make_model.py's jump, made for arms that hang, on a body whose arms stand out."""
        rig = self.rig
        clip = model_clips.presets("biped", rig)["jump"]
        straight = {}
        for s, x in (("L", 1), ("R", -1)):
            for joint, following in (("upperarm", "forearm"), ("forearm", "hand")):
                way = sub(rig.world[rig[f"{following}_{s}"]], rig.world[rig[f"{joint}_{s}"]])
                straight[f"{joint}_{s}"] = model_skin.between(way, (x * 0.06, -1.0, 0.0))
            straight[f"hand_{s}"] = straight[f"forearm_{s}"]
        whole = []
        for j, name in enumerate(rig.names):
            p = rig.parents[j]
            whole.append(straight.get(name, whole[p] if p >= 0 else model_skin.STILL))
        keys, baked = model_clips.KEYS, {"length": clip["length"], "keys": model_clips.KEYS,
                                         "rot": {}, "move": {}, "scale": {}}
        root, legs = rig.parents.index(-1), []
        for j, name in enumerate(rig.names):
            above = whole[rig.parents[j]] if rig.parents[j] >= 0 else model_skin.STILL
            track = clip["rot"].get(name, [[0, 0, 0, 0]])
            if "arm" in name:  # half as high: raised hands look like a surrender on a real body
                track = [[t, *(a * 0.45 for a in turns)] for t, *turns in track]
            baked["rot"][j] = [model_clips.qmul(model_clips.qmul(model_skin.back(above),
                               model_clips.quat(model_clips.sample(track, k / (keys - 1)))),
                               whole[j]) for k in range(keys)]
        for k in range(keys):
            turns: list = []
            for j, p in enumerate(rig.parents):
                turns.append(model_clips.qmul(turns[p], baked["rot"][j][k]) if p >= 0
                             else baked["rot"][j][k])
            legs.append(model_skin.low_point(rig, turns, ["toe_L", "toe_R", "foot_L", "foot_R"],
                                             root))
        baked["move"][root] = [(0.0, -low, 0.0) for low in legs]
        return baked
