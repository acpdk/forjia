"""CLI for `forjia mcp` (stdio server)."""

from __future__ import annotations

from forjia.cli_common import leaf
from forjia.envelope import ForjiaError, emit


def _serve(args) -> int:
    from forjia.mcp.server import serve

    try:
        return serve()
    except ForjiaError as exc:
        return emit(exc.envelope())


def register(sub) -> None:
    parser = leaf(sub, "mcp", "Start the MCP server on stdio (needs the mcp extra).", _serve)
    parser.set_defaults(raw_output=True)
