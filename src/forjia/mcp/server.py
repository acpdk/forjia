"""`forjia mcp`: a stdio MCP server exposing the same commands as the CLI, plus the skills.

Every tool returns the forjia envelope as a dict. Engine work is routed to the engines' own MCP
servers or their CLI by `engine_op`, so this server stays small.
"""

from __future__ import annotations

import logging
import sys
from collections.abc import Callable

from forjia.envelope import Envelope, ForjiaError, ToolMissing

SERVER_NAME = "forjia"
MCP_HINT = "uv tool install --force 'forjia[mcp,images]'  (or: pip install mcp)"
INSTRUCTIONS = (
    "Game-development toolkit. Start with skills_list and skill_read('gamedev-router') to pick "
    "the right procedure; every tool returns {ok, summary, data, warnings, next}."
)
log = logging.getLogger("forjia")


def call(function: Callable[..., Envelope], *args, **kwargs) -> dict:
    """Run a forjia function and return its envelope, turning expected errors into envelopes."""
    try:
        return function(*args, **kwargs).to_dict()
    except ForjiaError as exc:
        return exc.envelope().to_dict()
    except Exception as exc:  # the client gets the error instead of a dropped connection
        log.exception("tool failed")
        return Envelope(False, f"Internal error: {type(exc).__name__}: {exc}").to_dict()


def _server_class():
    """MCPServer from the mcp 2.x SDK, or FastMCP from 1.x (same decorator API)."""
    try:
        from mcp.server.mcpserver import MCPServer

        return MCPServer
    except ImportError:
        pass
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise ToolMissing("mcp (Python SDK)", MCP_HINT, "run the MCP server") from exc
    return FastMCP


def build_server():
    from forjia.mcp.tools import register_tools

    server = _server_class()(SERVER_NAME, instructions=INSTRUCTIONS)
    register_tools(server)
    return server


def serve() -> int:
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
    build_server().run("stdio")
    return 0
