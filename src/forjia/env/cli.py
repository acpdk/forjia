"""CLI for env detect and doctor."""

from __future__ import annotations

from forjia.cli_common import group, leaf
from forjia.env.detect import detect
from forjia.env.doctor import doctor


def register(sub) -> None:
    env = group(sub, "env", "Information about this computer.")
    leaf(env, "detect", "OS, hardware, tools, package managers, agents and MCP servers.",
         lambda args: detect())
    leaf(sub, "doctor", "Check that forjia, skills, MCP registration and project tools respond.",
         lambda args: doctor())
