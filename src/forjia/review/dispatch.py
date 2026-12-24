"""Run a review gate by name (shared by the CLI and the MCP server)."""

from __future__ import annotations

from forjia.envelope import BadInput, Envelope
from forjia.review import asset_gates, loudness_gate, narrative, palette, silhouettes, visual

GATES = ("loudness", "mesh", "texture", "narrative-graph", "silhouettes", "palette", "visual",
         "visual-verdict")


def _single(gate: str, paths: list[str]) -> str:
    if len(paths) != 1:
        raise BadInput(f"The {gate} gate takes one path.")
    return paths[0]


def run_gate(gate: str, paths: list[str], options: dict) -> Envelope:
    if gate == "loudness":
        return loudness_gate.gate(paths, options.get("platform"))
    if gate == "mesh":
        return asset_gates.mesh_gate(_single(gate, paths), options.get("budget"),
                                     options.get("collection"))
    if gate == "texture":
        return asset_gates.texture_gate(
            paths, options.get("max_px") or asset_gates.DEFAULT_MAX_TEXTURE_PX)
    if gate == "narrative-graph":
        return narrative.gate(_single(gate, paths))
    if gate == "silhouettes":
        return silhouettes.gate(_single(gate, paths), options.get("collection"),
                                options.get("threshold") or silhouettes.SIMILAR_IOU,
                                options.get("top", 1.0))
    if gate == "palette":
        return palette.gate(paths, options.get("bible"),
                            options.get("near") or palette.NEAR_DELTA_E)
    if gate == "visual":
        return visual.prepare(paths, options.get("concept"), options.get("bible"),
                              options.get("out"), options.get("target"),
                              options.get("references"))
    if gate == "visual-verdict":
        return visual.verdict(_single(gate, paths))
    raise BadInput(f"Unknown gate '{gate}'.", {"gates": list(GATES)})
