"""`forjia export`: export a .blend with the engine's preset through export_for_engine.py.

For the browser (threejs) the .glb is then shrunk with glTF Transform: meshopt geometry and, when
KTX-Software is installed, KTX2 textures. Node names, meshes, LODs and materials stay as authored
(no flatten, join, simplify or palette), so game code that looks them up by name keeps working.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from forjia.blender.runner import run_script
from forjia.env.tools import locate
from forjia.envelope import BadInput, Envelope, ok
from forjia.proc import run

ENGINES = ("godot", "unity", "unreal", "o3de", "threejs", "forjia")
FORMAT_BY_ENGINE = {"godot": "glb", "o3de": "glb", "threejs": "glb", "forjia": "glb",
                    "unity": "fbx", "unreal": "fbx"}
GLTF_TRANSFORM = "@gltf-transform/cli@4"
OPTIMIZE_TIMEOUT_S = 600
KEEP_AUTHORED = ["--flatten", "false", "--join", "false", "--simplify", "false",
                 "--palette", "false"]


def gltf_transform(project: Path) -> list[str] | None:
    """The project's own glTF Transform run by Bun, or by Node where there is no Bun, else one
    on PATH."""
    runtime = locate("bun") or shutil.which("node")
    for folder in (project, *project.parents):
        local = folder / "node_modules" / "@gltf-transform" / "cli" / "bin" / "cli.js"
        if runtime and local.is_file():
            return [runtime, str(local)]
    found = shutil.which("gltf-transform")
    return [found] if found else None


def web_optimize_command(tool: list[str], target: Path, ktx2: bool) -> list[str]:
    return [*tool, "optimize", str(target), str(target), "--compress", "meshopt",
            "--texture-compress", "ktx2" if ktx2 else "false", *KEEP_AUTHORED]


def optimize_for_web(target: Path, envelope: Envelope) -> None:
    tool = gltf_transform(target.resolve().parent)
    if not tool:
        envelope.warnings.append(
            f"{target.name} is not compressed: install glTF Transform in the game folder "
            f"(bun add -d {GLTF_TRANSFORM}) and export again")
        return
    ktx2 = locate("toktx") is not None
    result = run(web_optimize_command(tool, target, ktx2), timeout=OPTIMIZE_TIMEOUT_S)
    if result.returncode != 0 or result.timed_out:
        envelope.warnings.append(f"glTF Transform failed on {target.name}: "
                                 f"{result.output.strip()[-400:]}")
        return
    envelope.data["web_optimized"] = {"geometry": "meshopt", "textures": "ktx2" if ktx2 else None}
    if not ktx2:
        envelope.warnings.append("textures left as PNG/JPEG: install KTX-Software (toktx) "
                                 "for KTX2 and export again")


def export(asset: str, engine: str, out: str | None, collection: str | None,
           dry_run: bool = False) -> Envelope:
    source = Path(asset)
    if source.suffix.lower() != ".blend" or not source.is_file():
        raise BadInput(f"Expected an existing .blend file, got {asset}")
    out_dir = Path(out) if out else source.parent / "export" / engine
    target = out_dir / f"{source.stem}.{FORMAT_BY_ENGINE[engine]}"
    if dry_run:
        return ok(f"Would export {source.name} to {target}.", {"out": str(target)})
    args = ["--engine", engine, "--out", str(target)]
    if collection:
        args += ["--collection", collection]
    envelope = run_script("export_for_engine", str(source), args)
    if envelope.ok and engine == "threejs":
        optimize_for_web(target, envelope)
    envelope.next = f"forjia asset check {target}" if envelope.ok else None
    return envelope
