"""Choose what Cycles renders with, and say it. Imported inside Blender, also by scripts of skills
that find this folder in FORJIA_BLENDER (forjia writes it)."""

import bpy

# https://docs.blender.org/manual/en/latest/render/cycles/gpu_rendering.html , fastest first
KINDS = ("OPTIX", "CUDA", "HIP", "METAL", "ONEAPI")


def use_device(scene, wanted: str = "auto") -> dict:
    """`auto`: a card when Cycles can use one, else the processor. `gpu`: only a card."""
    scene.render.engine = "CYCLES"
    tried = []
    if wanted != "cpu":
        preferences = bpy.context.preferences.addons["cycles"].preferences
        for kind in KINDS:
            try:
                preferences.compute_device_type = kind
            except TypeError:
                continue  # this Blender is built without it
            preferences.get_devices()
            cards = [device for device in preferences.devices if device.type == kind]
            if not cards:
                tried.append(kind)
                continue
            for device in preferences.devices:
                device.use = device.type == kind  # a slow processor beside it makes it wait
            scene.cycles.device = "GPU"
            return {"device": "gpu", "through": kind, "names": [card.name for card in cards]}
    if wanted == "gpu":
        raise RuntimeError("Cycles finds no card it can use here (asked for "
                           f"{', '.join(tried) or 'none, this Blender has no support'}): install "
                           "the driver of its maker, or pass --device cpu")
    scene.cycles.device = "CPU"
    return {"device": "cpu", "through": None, "names": []}
