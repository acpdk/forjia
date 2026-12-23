#!/usr/bin/env python3
"""Scan a three.js project for mistakes when moving shaders to TSL and WebGPURenderer.

    tsl_check.py src/ [more files or folders] [--json]

Reads .js, .mjs, .ts, .jsx and .tsx files (skipping node_modules, dist and build). The scan
fails when:
- the project creates a WebGPURenderer and also uses GLSL materials (ShaderMaterial,
  RawShaderMaterial or onBeforeCompile): WebGPURenderer runs node materials only, on its WebGPU
  and its WebGL 2 backend alike, so those meshes do not render;
- node material slots (colorNode, positionNode, normalNode, opacityNode, emissiveNode,
  fragmentNode, vertexNode, outputNode) or `renderer.compute` appear in a project with no
  WebGPURenderer: WebGLRenderer ignores them;
- TSL is imported from an old path (`three/nodes`, `three/examples/jsm/nodes`); current
  releases export it from `three/tsl`, and the renderer from `three/webgpu`.

Warnings: a WebGPURenderer whose project never awaits `renderer.init()` and never uses
`setAnimationLoop` (rendering before the backend is ready draws nothing); `renderAsync()`,
deprecated in r181 for `render()` after `await renderer.init()`; and `PostProcessing`, renamed
`RenderPipeline` in r183.
Static text scan only: a capture in the browser stays the proof that the scene renders.
Exit codes: 0 pass, 1 problems found, 2 bad input. Python 3.10+, standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import traceback
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

SUFFIXES = {".js", ".mjs", ".ts", ".jsx", ".tsx"}
SKIP = {"node_modules", "dist", "build", ".git"}
GLSL = re.compile(r"\b(RawShaderMaterial|ShaderMaterial|onBeforeCompile)\b")
NODE_SLOTS = re.compile(r"\.(colorNode|positionNode|normalNode|opacityNode|emissiveNode|"
                        r"fragmentNode|vertexNode|outputNode)\s*=|\.compute(?:Async)?\s*\(")
OLD_PATH = re.compile(r"""from\s+['"](three/nodes|three/examples/jsm/nodes[^'"]*)['"]""")
WEBGPU = re.compile(r"\bWebGPURenderer\b")
READY = re.compile(r"await\s+\w+(?:\.\w+)*\.init\s*\(|setAnimationLoop\s*\(")
DEPRECATED = {re.compile(r"\.renderAsync\s*\("): "renderAsync() is deprecated (r181); call "
              "render() after await renderer.init()",
              re.compile(r"\bnew\s+(?:THREE\.)?PostProcessing\s*\("): "PostProcessing was "
              "renamed RenderPipeline (r183)"}


class InputError(Exception):
    pass


def collect(paths: list[str]) -> list[Path]:
    files: list[Path] = []
    for raw in paths:
        p = Path(raw)
        if p.is_dir():
            files += sorted(f for f in p.rglob("*") if f.suffix in SUFFIXES
                            and not SKIP & set(f.relative_to(p).parts))
        elif p.is_file():
            files.append(p)
        else:
            raise InputError(f"Not found: {p}")
    if not files:
        raise InputError("no JavaScript or TypeScript files found")
    return files


def strip_comments(text: str) -> str:
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return re.sub(r"(?m)(^|[^:])//[^\n]*", r"\1", text)


def scan(files: list[Path]) -> tuple[dict, list[str], list[str]]:
    texts = {str(f): strip_comments(f.read_text(encoding="utf-8", errors="replace"))
             for f in files}
    webgpu = [f for f, t in texts.items() if WEBGPU.search(t)]
    problems, warnings = [], []
    for name, text in texts.items():
        for m in OLD_PATH.finditer(text):
            problems.append(f"{name}: imports TSL from '{m.group(1)}'; use 'three/tsl' and "
                            "'three/webgpu'")
        if webgpu:
            for m in sorted(set(GLSL.findall(text))):
                problems.append(f"{name}: {m} under WebGPURenderer renders nothing; port it "
                                "to a node material")
        for pattern, message in DEPRECATED.items():
            if pattern.search(text):
                warnings.append(f"{name}: {message}")
        if not webgpu and NODE_SLOTS.search(text):
            problems.append(f"{name}: node material slots or compute without a "
                            "WebGPURenderer; WebGLRenderer ignores them")
    if webgpu and not any(READY.search(t) for t in texts.values()):
        warnings.append("WebGPURenderer is never awaited with init() and no setAnimationLoop "
                        "is used; frames rendered before the backend is ready are blank")
    return {"files": len(texts), "webgpu_renderer_in": webgpu}, problems, warnings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TSL and WebGPURenderer migration scan.",
                                     epilog="Exit codes: 0 pass, 1 problems found, 2 bad input.")
    parser.add_argument("paths", nargs="+", help="source files or folders")
    parser.add_argument("--json", action="store_true", help="print one JSON object")
    args = parser.parse_args(argv)
    try:
        data, problems, warnings = scan(collect(args.paths))
    except (InputError, OSError) as exc:
        ok, code, summary, data, problems, warnings = False, 2, str(exc), {}, [], []
    else:
        ok = not problems
        code = 0 if ok else 1
        summary = (f"{data['files']} file(s): materials match the renderer." if ok
                   else f"{len(problems)} TSL problem(s).")
    if args.json:
        print(json.dumps({"ok": ok, "summary": summary, "data": {**data, "problems": problems},
                          "warnings": warnings, "next": None}))
    else:
        print(("PASS " if ok else "FAIL ") + summary)
        for line in problems + [f"warning: {w}" for w in warnings]:
            print(f"  - {line}")
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ArithmeticError, AttributeError, LookupError, RecursionError, TypeError,
            ValueError) as exc:  # a value of the wrong type, or a file that is not UTF-8
        line = traceback.extract_tb(exc.__traceback__)[-1].lineno
        said = f"bad input: {type(exc).__name__}: {exc} (line {line} of the script)"
        print(json.dumps({"ok": False, "summary": said}) if "--json" in sys.argv else said)
        sys.exit(2)
