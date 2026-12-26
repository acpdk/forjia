"""Route contract operations to an engine's MCP server when game.yaml asks for it.

forjia does not implement an MCP client: it tells the agent which server to use and what to ask.
Tool names differ between server versions, so the agent lists the server's tools and picks the
one matching `intent`.
"""

from __future__ import annotations

from forjia.envelope import Envelope, ok

MCP_SERVERS = {
    "unity": {
        "server": "Unity MCP (com.unity.ai.assistant) or MCP for Unity (com.coplaydev.unity-mcp)",
        "operations": ("asset.import", "scene.create", "scene.add", "script.add", "capture",
                       "logs"),
    },
    "unreal": {
        "server": "Unreal Engine MCP (built in from 5.9, with the All Toolsets plugin enabled) "
                  "or EngineWire (community, 5.0 to 5.8)",
        "operations": ("asset.import", "scene.create", "scene.add", "script.add", "capture",
                       "logs"),
    },
}
INTENTS = {
    "asset.import": "import a file into the project's content/assets folder",
    "scene.create": "create and save a new level/scene",
    "scene.add": "spawn an actor/game object (asset or primitive) with a transform",
    "script.add": "create a script/class and attach it, then compile",
    "capture": "take a screenshot of the viewport or a camera to a PNG",
    "logs": "read the editor console/log errors and warnings",
}


def mcp_route(engine: str, op: str, params: dict) -> Envelope | None:
    entry = MCP_SERVERS.get(engine)
    if not entry or op not in entry["operations"]:
        return None
    return ok(f"Route {op} to the engine's MCP server: {entry['server']}.",
              {"access": "mcp", "route": "mcp", "engine": engine, "operation": op,
               "server": entry["server"], "intent": INTENTS[op], "params": params,
               "tool": None},
              ["forjia does not call MCP servers itself: list the server's tools and use the one "
               "that matches data.intent."],
              next=f"forjia engine {op} --access cli  (if the MCP server is not connected)")
