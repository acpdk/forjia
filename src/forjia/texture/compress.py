"""`forjia texture compress`: GPU formats through toktx, basisu or astcenc."""

from __future__ import annotations

from pathlib import Path

from forjia.env.known_tools import BY_NAME
from forjia.env.tools import locate
from forjia.envelope import BadInput, Envelope, ToolMissing, failed, ok
from forjia.proc import run

COMPRESS_TIMEOUT_S = 600
ASTC_BLOCK = "6x6"
ASTC_QUALITY = "-medium"


Plan = tuple[list[str], Path]


def _ktx2(src: Path, out: Path, normal_map: bool) -> Plan | None:
    out = out.with_suffix(".ktx2")
    toktx = locate("toktx")
    if toktx:
        args = [toktx, "--t2", "--genmipmap", "--encode", "uastc", "--zcmp", "18"]
        args += ["--normal_mode"] if normal_map else ["--assign_oetf", "srgb"]
        return [*args, str(out), str(src)], out
    basisu = locate("basisu")
    if basisu:
        args = [basisu, "-ktx2", "-uastc", "-mipmap", "-output_file", str(out), str(src)]
        return args + (["-normal_map"] if normal_map else []), out
    return None


def _astc(src: Path, out: Path, normal_map: bool) -> Plan | None:
    astcenc = locate("astcenc")
    if not astcenc:
        return None
    out = out.with_suffix(".astc")
    profile = "-cl" if normal_map else "-cs"
    args = [astcenc, profile, str(src), str(out), ASTC_BLOCK, ASTC_QUALITY]
    return args + (["-normal"] if normal_map else []), out


# BC7 is not written directly: UASTC KTX2 is transcoded to BC7 by engines on desktop GPUs.
BUILDERS = {"ktx2": (_ktx2, ("toktx", "basisu")), "bc7": (_ktx2, ("toktx", "basisu")),
            "astc": (_astc, ("astcenc",))}


def compress(source: str, fmt: str, out: str | None, normal_map: bool,
             dry_run: bool = False) -> Envelope:
    src = Path(source)
    if not src.is_file():
        raise BadInput(f"Not found: {source}")
    builder, tools = BUILDERS[fmt]
    plan = builder(src, Path(out) if out else src, normal_map)
    if plan is None:
        hints = "; ".join(f"{t}: {BY_NAME[t].install_hint}" for t in tools)
        raise ToolMissing(" or ".join(tools), hints, f"compress to {fmt}")
    command, target = plan
    warnings = ["BC7 is written as UASTC KTX2, which engines transcode to BC7 on desktop."] \
        if fmt == "bc7" else []
    if dry_run:
        return ok(f"Would compress {src.name} to {target.name}.", {"command": command}, warnings)
    result = run(command, timeout=COMPRESS_TIMEOUT_S)
    if not result.ok or not target.exists():
        return failed(f"{Path(command[0]).name} failed on {src.name}.",
                      {"command": command, "output": result.output[-2000:]}, warnings)
    return ok(f"Compressed {src.name} to {target.name}.",
              {"out": str(target), "bytes": target.stat().st_size, "command": command}, warnings)
