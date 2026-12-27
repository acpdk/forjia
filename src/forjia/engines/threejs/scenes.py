"""Scene files and the template of a new project."""

from __future__ import annotations

from pathlib import Path

from forjia.engines.threejs.files import DEV_PACKAGES, package_name, read_json, write_json
from forjia.envelope import BadInput
from forjia.setup.repo_files import compose, templates

TEMPLATE = Path(__file__).resolve().parent / "template"


def write_template(target: Path, name: str, three: str, kind: str = "3d") -> None:
    """Write a new project: template files, package.json and the main scene.

    Files that already exist are kept, so a folder with the person's work is never overwritten.
    """
    for source in TEMPLATE.rglob("*"):
        out = target / source.relative_to(TEMPLATE)
        if source.is_dir() or out.exists():
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        text = source.read_text(encoding="utf-8")
        out.write_text(text.replace("{{TITLE}}", name), encoding="utf-8")
    package = {"name": package_name(name), "private": True, "version": "0.1.0",
               "type": "module",
               "scripts": {"dev": "bun x --bun vite", "build": "bun x --bun vite build",
                           "preview": "bun x --bun vite preview", "test": "bun x --bun vitest run"},
               "dependencies": {"three": f"~{three}"}, "devDependencies": DEV_PACKAGES}
    write_json(target / "package.json", package)
    main_scene = target / "src" / "scenes" / "main.json"
    if not main_scene.exists():
        write_json(main_scene, new_scene("main", "2d" if kind == "2d" else "3d"))
    for folder in ("models", "textures", "audio"):
        (target / "src" / "assets" / folder).mkdir(parents=True, exist_ok=True)
        (target / "src" / "assets" / folder / ".gitkeep").touch(exist_ok=True)
    gitignore = target / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text(compose(templates("gitignore", "threejs")), encoding="utf-8")
    (target / "src" / "scripts").mkdir(exist_ok=True)
    (target / "src" / "scripts" / ".gitkeep").touch(exist_ok=True)


def new_scene(name: str, kind: str) -> dict:
    """A scene that renders something visible: a camera, and lights in 3D."""
    if kind == "3d":
        nodes = [{"name": "camera", "type": "camera", "position": [0, 3, 8], "target": [0, 0, 0]},
                 {"name": "sky", "type": "light", "light": "ambient", "intensity": 1},
                 {"name": "sun", "type": "light", "position": [5, 10, 5], "intensity": 2.5},
                 {"name": "ground", "type": "plane", "scale": [20, 1, 20], "color": "#4a5a4a"}]
    else:
        nodes = [{"name": "camera", "type": "camera", "position": [0, 0, 10], "size": 10}]
    return {"name": name, "kind": kind, "background": "#1d2330", "nodes": nodes, "scripts": []}


def attach_script(scene_path: Path, script: str, node_name: str | None) -> str:
    scene = read_json(scene_path)
    if node_name:
        node = next((n for n in scene.get("nodes", []) if n["name"] == node_name), None)
        if not node:
            raise BadInput(f"No node {node_name} in {scene_path.name}.")
        node["script"] = script
        where = f"{node_name} in {scene_path.stem}"
    else:
        scripts = scene.setdefault("scripts", [])
        if script not in scripts:
            scripts.append(script)
        where = f"the {scene_path.stem} scene"
    write_json(scene_path, scene)
    return where
