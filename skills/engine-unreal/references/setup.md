# Unreal Engine 5: install, plugins, MCP and settings for AI work

Contents: install · plugins · Unreal MCP · client configuration · EngineWire (5.0 to 5.8) ·
MCP security · project settings · CI machine · checks

## Install

- Windows: `winget install -e --id EpicGames.EpicGamesLauncher`, then Launcher > Unreal Engine >
  Library > + > the version in `game.yaml` (new projects: 5.9). Add target platforms in the
  version's Options.
- macOS: Epic Games Launcher from https://www.unrealengine.com/download (manual).
- Linux: the Linux binary release from the Unreal Engine download page (Epic account; manual), or
  a source build.
- C++ projects also need the compiler toolchain listed in the version's release notes (Visual
  Studio with the game-development C++ workload on Windows, Xcode on macOS, the bundled clang
  toolchain on Linux).
- `forjia env detect` must find `UnrealEditor-Cmd`. If several versions exist, forjia uses the one
  it finds first; set `engine.path` or keep only the pinned version on `PATH`.

## Plugins

Enable in Edit > Plugins, restart the editor, commit the `.uproject` change.

| Plugin | When | Purpose |
|---|---|---|
| Python Editor Script Plugin | always | `-run=pythonscript`, `asset.import`, batch edits |
| Editor Scripting Utilities | always | helpers used by Python scripts; needed for `-ExecutePythonScript` |
| Unreal MCP | when `engine.access` lists `mcp` (enabled by default in 5.9) | the MCP server |
| All Toolsets | with Unreal MCP | exposes the toolsets (Toolset Registry is enabled automatically) |
| Terminal | optional | terminal toolset for the agent |

## Unreal MCP

Experimental in 5.9: tool names and formats can change between versions.

- Server: `http://127.0.0.1:8000/mcp`, Streamable HTTP or SSE (no stdio, no WebSocket).
- Auto Start Server is on by default. Console commands: `ModelContextProtocol.StartServer [port]`,
  `ModelContextProtocol.StopServer`.
- Command-line flags: `-ModelContextProtocolStartServer`, `-ModelContextProtocolPort=N`.
  Commandlets do not start the server unless the flag is given.
- Toolsets cover actors, Blueprints, materials, MetaSounds, PCG, Niagara, Sequencer, Slate,
  profiling and automation tests; GAS toolsets exist for attribute sets.

## Client configuration

Generate a config from Editor Preferences > Agentic Workflows > Model Context Protocol, or run in
the editor console:

```text
ModelContextProtocol.GenerateClientConfig ClaudeCode
```

(`Cursor`, `VSCode`, `Gemini`, `Codex` or `All` for other clients). The resulting entry:

```json
{"mcpServers": {"unreal-mcp": {"type": "http", "url": "http://127.0.0.1:8000/mcp"}}}
```

Clients that only speak stdio need a local stdio-to-HTTP bridge; keep it on the same machine.

## EngineWire (5.0 to 5.8)

The built-in server starts at 5.9. For a project that stays on an older engine, EngineWire (MIT, by
the community, not by Epic) gives the same access. Its authors test 5.0 to 5.8 on Linux only, and
its Beta releases move fast: take the stable release (0.6.0 on 2026-12-26). On 5.9 use Epic's, and do not
upgrade a project only to get a server.

1. Install it from Fab (Install to Engine, nothing to compile), or unpack the release zip in
   `Plugins/EngineWire` of a project with C++ modules and build it.
2. Enable the plugin, restart the editor, and tick Project Settings > EngineWire > Enable Native
   MCP Server.
3. Connect the client in one of two ways:
   - stdio, needs Node.js; it finds the port and the token by itself: command `npx`, arguments
     `-y unreal-engine-mcp-server@0.6.0`, environment `UE_PROJECT_PATH` with the project folder;
   - HTTP: `http://127.0.0.1:3000/mcp` with the header `X-MCP-Capability-Token`, whose value is in
     `Saved/MCP/capability-token`.
4. `npx unreal-engine-mcp-server@beta doctor` checks the token, the editor and the versions.

The token gives control of the editor. Keep `Saved/` out of Git, and never put the value in a
committed client file, a log or a message. Leave Remote Access off and token authentication on.

It shows a few tools and finds the rest by search: search for `data.intent`, `describe` the
capability, then execute it. Deletes, moves and renames ask for consent; show the person what will
change before giving it, and never answer it on your own in guided mode.

## MCP security

These points are about Epic's server; EngineWire's are in its section.

- The server has no authentication layer: any local process, or a browser page from an allowed
  origin, can call it.
- Keep the default loopback bind; never set `DefaultBindAddress` to `any`.
- Do not add entries to Additional Allowed Origins; each one widens DNS-rebinding exposure.
- Never forward port 8000 through tunnels, containers or firewall rules.
- Stop the server (`ModelContextProtocol.StopServer`) when no agent is working, and do not browse
  untrusted sites while it runs.

## Project settings for AI work

| Setting | Value | Why |
|---|---|---|
| Editor Preferences > Source Control | Git (with LFS) when the Git plugin is used, or none | locks visible in the editor |
| Project Settings > Editor > Python > Developer Mode | on while writing scripts | stubs for autocompletion (`Intermediate/PythonStub`) |
| World Settings > Enable World Partition | on for open worlds | streaming, One File Per Actor |
| Level > Use External Actors (One File Per Actor) | on for shared levels | one file per actor, fewer locks |
| Editor Preferences > Loading & Saving > Auto Save | on, short interval | protects work during agent sessions |
| Project Settings > Packaging > List of maps to include | every shipped map | maps missing from builds |

## CI machine

- Installed build or source build of the pinned version; `UnrealEditor-Cmd` for tests, RunUAT for
  builds.
- Tests with `-nullrhi` need no GPU; rendered captures do.
- Cache Derived Data (a shared DDC) between runs to cut cook time.

## Checks

- `forjia env detect` lists Unreal and the version.
- `forjia engine project.info` returns version, maps, plugins, C++ modules.
- In a terminal: `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/mcp` answers when the
  server runs (any HTTP status means it listens).
