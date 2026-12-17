"""`forjia env detect`: everything a skill needs to know about the host."""

from __future__ import annotations

from forjia.env import agents, gpu, system, tools
from forjia.envelope import Envelope, ok


def detect() -> Envelope:
    host = system.describe()
    gpus = gpu.detect()
    found_tools = tools.detect_all()
    present = [t["name"] for t in found_tools if t["found"]]
    found_agents = agents.detect()
    warnings = []
    if not gpus:
        warnings.append("No GPU detected; 3D tools may fall back to software rendering.")
    summary = (f"{host['os']} {host['arch']}, {host['cpu_count']} CPUs, {host['ram_gb']} GB RAM; "
               f"{len(present)} tools found; agents: "
               f"{', '.join(a['id'] for a in found_agents) or 'none'}.")
    return ok(summary, {
        "host": {**host, "gpus": gpus},
        "tools": found_tools,
        "package_managers": tools.package_managers(),
        "agents": found_agents,
    }, warnings, next="forjia doctor")
