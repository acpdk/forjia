"""Create Godot .tscn scenes and add nodes to them by editing the text format (format=3)."""

from __future__ import annotations

import re
from pathlib import Path

from forjia.envelope import BadInput

ROOT_TYPES = {"3d": "Node3D", "2d": "Node2D", "ui": "Control"}
PRIMITIVE_MESHES = {"box": "BoxMesh", "sphere": "SphereMesh", "capsule": "CapsuleMesh",
                    "cylinder": "CylinderMesh", "plane": "PlaneMesh"}
NODE_PRIMITIVES = {"camera": "Camera3D", "light": "DirectionalLight3D"}
SCENE_EXTENSIONS = {".tscn", ".scn", ".glb", ".gltf", ".blend", ".fbx", ".obj"}
TEXTURE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".svg"}
SECTION_RE = re.compile(r"^\[(\w+)([^\]]*)\]", re.MULTILINE)
ATTR_RE = re.compile(r'(\w+)=("[^"]*"|\S+)')


def new_scene(root_name: str, kind: str) -> str:
    if kind not in ROOT_TYPES:
        raise BadInput(f"Scene kind must be one of {sorted(ROOT_TYPES)}.")
    return f'[gd_scene format=3]\n\n[node name="{root_name}" type="{ROOT_TYPES[kind]}"]\n'


def _blocks(text: str) -> list[str]:
    starts = [m.start() for m in SECTION_RE.finditer(text)]
    return [text[a:b].strip("\n") for a, b in zip(starts, [*starts[1:], len(text)])]


def _attrs(block: str) -> dict[str, str]:
    header = block.splitlines()[0]
    return {k: v.strip('"') for k, v in ATTR_RE.findall(header)}


def _kind(block: str) -> str:
    return SECTION_RE.match(block).group(1)


class Scene:
    def __init__(self, text: str):
        self.blocks = _blocks(text)
        if not self.blocks or _kind(self.blocks[0]) != "gd_scene":
            raise BadInput("Not a Godot text scene (.tscn).")

    def root(self) -> dict[str, str]:
        node = next((b for b in self.blocks if _kind(b) == "node"), None)
        if node is None:
            raise BadInput("Scene has no root node.")
        return _attrs(node)

    def is_2d(self) -> bool:
        root_type = self.root().get("type", "")
        return root_type.endswith("2D") or root_type in ("Control", "CanvasLayer")

    def node_names(self, parent: str) -> set[str]:
        return {_attrs(b)["name"] for b in self.blocks
                if _kind(b) == "node" and _attrs(b).get("parent") == parent}

    def _new_id(self, prefix: str) -> str:
        used = {_attrs(b).get("id") for b in self.blocks}
        index = 1
        while f"{prefix}_forjia{index}" in used:
            index += 1
        return f"{prefix}_forjia{index}"

    def _insert_after(self, kinds: tuple[str, ...], block: str) -> None:
        last = max((i for i, b in enumerate(self.blocks) if _kind(b) in kinds), default=0)
        self.blocks.insert(last + 1, block)

    def add_ext_resource(self, res_type: str, path: str) -> str:
        for block in self.blocks:
            attrs = _attrs(block)
            if _kind(block) == "ext_resource" and attrs.get("path") == path:
                return attrs["id"]
        rid = self._new_id("ext")
        self._insert_after(("gd_scene", "ext_resource"),
                           f'[ext_resource type="{res_type}" path="{path}" id="{rid}"]')
        return rid

    def add_sub_resource(self, res_type: str) -> str:
        rid = self._new_id(res_type)
        self._insert_after(("gd_scene", "ext_resource", "sub_resource"),
                           f'[sub_resource type="{res_type}" id="{rid}"]')
        return rid

    def add_node(self, header: str, properties: list[str]) -> None:
        block = "\n".join([header, *properties])
        index = next((i for i, b in enumerate(self.blocks) if _kind(b) == "connection"),
                     len(self.blocks))
        self.blocks.insert(index, block)

    def render(self) -> str:
        return "\n\n".join(self.blocks) + "\n"


def unique_name(scene: Scene, wanted: str, parent: str) -> str:
    names, candidate, index = scene.node_names(parent), wanted, 2
    while candidate in names:
        candidate, index = f"{wanted}{index}", index + 1
    return candidate


def transform_props(scene: Scene, position: list[float]) -> list[str]:
    position = [float(v) for v in position]
    if scene.is_2d():
        return [f"position = Vector2({position[0]}, {position[1]})"]
    x, y, z = [*position, 0.0, 0.0, 0.0][:3]
    return [f"transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, {x}, {y}, {z})"]


def add_to_scene(scene_path: Path, asset: str | None, primitive: str | None, name: str | None,
                 parent: str, position: list[float]) -> str:
    """Edit the scene file in memory and return the new text; the caller writes it."""
    scene = Scene(scene_path.read_text(encoding="utf-8"))
    props = transform_props(scene, position)
    if primitive in NODE_PRIMITIVES and not scene.is_2d():
        node = unique_name(scene, name or primitive.capitalize(), parent)
        scene.add_node(f'[node name="{node}" type="{NODE_PRIMITIVES[primitive]}" '
                       f'parent="{parent}"]', props)
        return scene.render()
    if primitive:
        if primitive not in PRIMITIVE_MESHES or scene.is_2d():
            raise BadInput(f"3D primitives: {sorted([*PRIMITIVE_MESHES, *NODE_PRIMITIVES])}.")
        node = unique_name(scene, name or primitive.capitalize(), parent)
        mesh = scene.add_sub_resource(PRIMITIVE_MESHES[primitive])
        scene.add_node(f'[node name="{node}" type="MeshInstance3D" parent="{parent}"]',
                       [*props, f'mesh = SubResource("{mesh}")'])
        return scene.render()
    if not asset or not asset.startswith("res://"):
        raise BadInput("--asset must be a res:// path (import it first with asset.import).")
    suffix = Path(asset).suffix.lower()
    node = unique_name(scene, name or Path(asset).stem, parent)
    if suffix in SCENE_EXTENSIONS:
        rid = scene.add_ext_resource("PackedScene", asset)
        scene.add_node(f'[node name="{node}" parent="{parent}" instance=ExtResource("{rid}")]',
                       props)
    elif suffix in TEXTURE_EXTENSIONS:
        rid = scene.add_ext_resource("Texture2D", asset)
        sprite = "Sprite2D" if scene.is_2d() else "Sprite3D"
        scene.add_node(f'[node name="{node}" type="{sprite}" parent="{parent}"]',
                       [*props, f'texture = ExtResource("{rid}")'])
    else:
        raise BadInput(f"Cannot place {suffix} files in a scene.")
    return scene.render()


def attach_script(scene_path: Path, script_res: str) -> str:
    """Attach a script to the scene's root node; return the new text."""
    scene = Scene(scene_path.read_text(encoding="utf-8"))
    rid = scene.add_ext_resource("Script", script_res)
    index = next(i for i, b in enumerate(scene.blocks) if _kind(b) == "node")
    lines = [ln for ln in scene.blocks[index].splitlines() if not ln.startswith("script = ")]
    scene.blocks[index] = "\n".join([*lines, f'script = ExtResource("{rid}")'])
    return scene.render()
