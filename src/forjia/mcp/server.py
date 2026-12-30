"""`forjia mcp`: a stdio MCP server exposing the same commands as the CLI, plus the skills.

Every tool returns the forjia envelope as a dict. Engine work is routed to the engines' own MCP
servers or their CLI by `engine_op`, so this server stays small.
"""

from __future__ import annotations

import inspect
import logging
import sys
from collections.abc import Callable

from forjia import __version__
from forjia.envelope import Envelope, ForjiaError, ToolMissing

SERVER_NAME = "forjia"
MCP_HINT = "uv tool install --force 'forjia[mcp,images,land]'  (or: pip install mcp)"
INSTRUCTIONS = (
    "ForjIA game-development skills and toolkit. When the person wants to make a new game, "
    "load the gamedev-start skill first; for any request about an existing game (game.yaml or "
    ".forjia/ in the folder), load gamedev-router first, which names the next skills. If your "
    "skill tool does not list a skill, read it with skill_read(name). Follow a loaded skill's "
    "workflow step by step. Answer the person briefly and precisely, result first, and never "
    "leave out a failure, a limit, a cost or a step that is theirs. "
    "This server runs on the computer of the agent's program, usually outside the sandbox of its "
    "terminal: when a command there cannot reach the network or the graphics card, call the tool "
    "of the same name here. When something is missing, graphics_test and network_test say why. "
    "Every tool returns {ok, summary, data, warnings, next}."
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

    kind = _server_class()
    takes_version = "version" in inspect.signature(kind).parameters  # not in the 1.x SDK
    server = kind(SERVER_NAME, instructions=INSTRUCTIONS,
                  **({"version": __version__} if takes_version else {}))
    register_tools(server)
    return server


def serve() -> int:
    logging.basicConfig(stream=sys.stderr, level=logging.WARNING)
    build_server().run("stdio")
    return 0
