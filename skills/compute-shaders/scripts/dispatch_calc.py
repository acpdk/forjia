#!/usr/bin/env python3
"""Work out a compute dispatch and check it against an API's guaranteed limits.

    dispatch_calc.py --items 1920x1080 --group 8x8 --api webgpu [--shared-bytes 4096]

`--items` is the number of work items per axis (pixels, particles: `100000`, voxels:
`64x64x64`); `--group` is the workgroup (thread group) size the shader declares. The script
prints the group count per axis, rounded up, and fails when:
- the group exceeds the API's guaranteed per-axis size or total invocations;
- the group count on an axis exceeds the API's guaranteed maximum (split the work or use a
  second axis);
- `--shared-bytes` exceeds the guaranteed workgroup shared memory.

It warns when the items do not divide evenly (the shader needs a bounds check, or the extra
invocations write out of range) and when the group size is not a multiple of 32 or 64
(hardware runs invocations in waves of 32 or 64; a group of 50 wastes lanes, common practice).

Guaranteed minimums (a device may offer more; query it before going past them):
- webgpu: 256 invocations, 256 x 256 x 64, 65535 groups per axis, 16384 shared bytes
  (WebGPU spec defaults, MDN GPUSupportedLimits).
- vulkan and gles31 (Godot's RenderingDevice uses Vulkan, Metal or D3D12): 128 invocations,
  128 x 128 x 64, 65535 groups, 16384 shared bytes (Vulkan required limits; OpenGL ES 3.1).
- d3d11 / cs_5_0 (Unity and Unreal on Windows): 1024 invocations, 1024 x 1024 x 64, 65535
  groups, 32768 shared bytes (Microsoft numthreads and Direct3D 11 resource limits).

Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import math
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

LIMITS = {
    "webgpu": {"invocations": 256, "size": (256, 256, 64), "groups": 65535, "shared": 16384},
    "vulkan": {"invocations": 128, "size": (128, 128, 64), "groups": 65535, "shared": 16384},
    "gles31": {"invocations": 128, "size": (128, 128, 64), "groups": 65535, "shared": 16384},
    "d3d11": {"invocations": 1024, "size": (1024, 1024, 64), "groups": 65535, "shared": 32768},
}


class InputError(Exception):
    pass


def parse_axes(text: str, name: str) -> tuple[int, int, int]:
    try:
        parts = [int(p) for p in text.lower().split("x")]
    except ValueError as exc:
        raise InputError(f"--{name} takes whole numbers like 1920x1080") from exc
    if not 1 <= len(parts) <= 3 or any(p < 1 for p in parts):
        raise InputError(f"--{name} takes one to three positive numbers like 64x64x1")
    return tuple(parts + [1] * (3 - len(parts)))  # type: ignore[return-value]


def plan(items, group, api: str, shared: int) -> tuple[dict, list[str], list[str]]:
    limit = LIMITS[api]
    problems, warnings = [], []
    groups = tuple(math.ceil(i / g) for i, g in zip(items, group))
    invocations = group[0] * group[1] * group[2]
    if invocations > limit["invocations"]:
        problems.append(f"group of {invocations} invocations exceeds {api}'s guaranteed "
                        f"{limit['invocations']}")
    for axis, size, cap in zip("xyz", group, limit["size"]):
        if size > cap:
            problems.append(f"group size {axis} = {size} exceeds {api}'s guaranteed {cap}")
    for axis, count in zip("xyz", groups):
        if count > limit["groups"]:
            problems.append(f"{count} groups on {axis} exceeds {limit['groups']}; spread the "
                            "work over a second axis or several dispatches")
    if shared > limit["shared"]:
        problems.append(f"{shared} shared bytes exceeds {api}'s guaranteed {limit['shared']}")
    if any(i % g for i, g in zip(items, group)):
        warnings.append("items do not divide evenly by the group: return early when the "
                        "invocation id is past the item count")
    if invocations % 32:
        warnings.append(f"group of {invocations} is not a multiple of 32; lanes sit idle")
    dispatched = invocations * groups[0] * groups[1] * groups[2]
    total = items[0] * items[1] * items[2]
    data = {"api": api, "items": list(items), "group": list(group), "groups": list(groups),
            "invocations_per_group": invocations, "invocations_total": dispatched,
            "idle_share": round(1 - total / dispatched, 4)}
    return data, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compute dispatch sizes and API limit checks.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("--items", required=True, help="work items per axis, e.g. 1920x1080")
    parser.add_argument("--group", required=True, help="workgroup size, e.g. 8x8 or 64")
    parser.add_argument("--api", choices=sorted(LIMITS), default="webgpu")
    parser.add_argument("--shared-bytes", type=int, default=0)
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = plan(parse_axes(args.items, "items"),
                                        parse_axes(args.group, "group"), args.api,
                                        args.shared_bytes)
    except InputError as exc:
        data, problems, warnings, ok, code, summary = {}, [], [], False, 2, str(exc)
    else:
        ok = not problems
        code = 0 if ok else 1
        g = data["groups"]
        summary = (f"Dispatch {g[0]} x {g[1]} x {g[2]} groups on {args.api}." if ok
                   else f"{len(problems)} dispatch problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    sys.exit(main())
