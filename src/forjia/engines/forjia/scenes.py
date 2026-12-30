"""Scenes and what is in them, as the engine's JSON."""

from __future__ import annotations

from pathlib import Path

from forjia.envelope import BadInput

# scene.add names of shapes, and the size in metres they start with.
SHAPES = {"box": ("box", [1, 1, 1]), "sphere": ("ball", [1, 1, 1]),
          "capsule": ("capsule", [0.6, 1.8, 0.6]), "plane": ("box", [10, 0.1, 10])}
PRIMITIVES = (*SHAPES, "camera", "light")
GREY = [0.6, 0.6, 0.6]
WHITE = [1, 1, 1]
LAMP = {"color": [6, 5.4, 4.5], "reach": 12}


def new_scene(kind: str, version: int) -> dict:
    """A scene that shows something: a floor and, in 3D, a sun. `version` is the format of scenes
    that the engine of the game reads."""
    scene = {"format": version, "seed": 1, "background": [0.5, 0.62, 0.78]}
    if kind == "3d":
        return {**scene,
                "camera": {"position": [0, 4, 10], "target": [0, 1, 0],
                           "projection": {"kind": "perspective", "fov_degrees": 50}},
                "sun": {"direction": [0.6, 0.7, 0.35], "color": [0.8, 0.75, 0.65],
                        "ambient": [0.14, 0.17, 0.22]},
                "physics": {"space": "3d", "gravity": [0, -9.81, 0]},
                "entities": [_floor([20, 1, 20])]}
    scene["camera"] = {"position": [0, 0, 20], "target": [0, 0, 0],
                       "projection": {"kind": "orthographic", "height": 12}}
    if kind == "2d":
        return {**scene, "physics": {"space": "2d", "gravity": [0, -9.81, 0]},
                "entities": [_floor([20, 1, 1])]}
    return {**scene, "background": [0.05, 0.06, 0.09], "entities": []}


def _floor(size: list[float]) -> dict:
    return {"id": "ground", "position": [0, -0.5, 0], "size": size,
            "color": [0.3, 0.32, 0.35], "physics": {"motion": "fixed"}}


def primitive(kind: str, name: str, position: list[float]) -> dict:
    if kind == "light":
        return {"id": name, "position": position, "size": [0.2, 0.2, 0.2], "color": WHITE,
                "lamp": dict(LAMP)}
    shape, size = SHAPES[kind]
    entity = {"id": name, "position": position, "size": size, "color": GREY}
    return entity if shape == "box" else {**entity, "shape": shape}


def add_model(scene: dict, name: str, file: str, position: list[float],
              size: list[float]) -> dict:
    """An entity that shows a model; the name of the model in the scene comes from its file."""
    model = _name_for(scene.setdefault("models", {}), file, file)
    return {"id": name, "position": position, "size": size, "color": WHITE, "model": model}


def add_picture(scene: dict, name: str, file: str, position: list[float],
                pixels: tuple[int, int]) -> dict:
    """An entity that shows a whole PNG, one metre high until somebody chooses its size."""
    entry = {"image": file, "cell": list(pixels), "animations": {"still": {"cells": [0]}}}
    sheet = _name_for(scene.setdefault("sheets", {}), file, entry)
    width = round(pixels[0] / pixels[1], 4)
    return {"id": name, "position": position, "size": [width, 1, 1], "color": WHITE,
            "sprite": {"sheet": sheet, "animation": "still"}}


def _name_for(names: dict, file: str, entry) -> str:
    """The name under which `names` already has the entry, or a new one."""
    known = next((name for name, value in names.items() if value == entry), None)
    if known:
        return known
    base = Path(file).stem
    name = next(n for n in (base, *(f"{base}_{i}" for i in range(2, 10_000))) if n not in names)
    names[name] = entry
    return name


def place(position: list[float] | None) -> list[float]:
    if position is None:
        return [0, 0, 0]
    if len(position) != 3:
        raise BadInput("--position needs x,y,z.")
    return position
