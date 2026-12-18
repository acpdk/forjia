"""`forjia export`: export a .blend with the engine's preset through export_for_engine.py."""

from __future__ import annotations

from pathlib import Path

from forjia.blender.runner import run_script
from forjia.envelope import BadInput, Envelope, ok

ENGINES = ("godot", "unity", "unreal", "o3de", "threejs")
FORMAT_BY_ENGINE = {"godot": "glb", "o3de": "glb", "threejs": "glb", "unity": "fbx",
                    "unreal": "fbx"}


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
    envelope.next = f"forjia asset check {target}" if envelope.ok else None
    return envelope
