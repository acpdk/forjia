"""Helpers shared by the bundled Blender scripts (imported inside Blender, not by forjia).

Scripts print one line `FORJIA_RESULT {json}` that `forjia blender run` extracts.
"""

import argparse
import json
import sys

import bpy

RESULT_PREFIX = "FORJIA_RESULT "


def script_args(parser: argparse.ArgumentParser) -> argparse.Namespace:
    """Parse the arguments Blender passes after `--`."""
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    return parser.parse_args(argv)


def emit(payload: dict) -> None:
    print(RESULT_PREFIX + json.dumps(payload, default=str), flush=True)


def fail(summary: str, **data) -> None:
    emit({"ok": False, "summary": summary, **data})
    sys.exit(1)


def objects_in(collection_name: str | None, types=("MESH",)) -> list:
    """Objects of the given types in a collection (recursively), or in the whole scene."""
    if collection_name:
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            fail(f"Collection '{collection_name}' not found.",
                 collections=[c.name for c in bpy.data.collections])
        pool = collection.all_objects
    else:
        pool = bpy.context.scene.objects
    return [obj for obj in pool if obj.type in types]


def has_unapplied_scale(obj, tolerance: float = 1e-4) -> bool:
    return any(abs(s - 1.0) > tolerance for s in obj.scale)
