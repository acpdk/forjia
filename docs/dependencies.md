# Dependencies

The toolkit has no required runtime dependency: a plain install runs on the Python standard
library alone. Every dependency is locked with hashes in
`uv.lock`, audited by `pip-audit` in `ci-full` and updated by Dependabot.

| Dependency | Used for | Why not the standard library |
|---|---|---|
| Pillow (extra `images`, ≥ 13.0.0) | Texture packing and PNG checks beyond the built-in reader | Image decoding; versions before 13 have critical CVEs |
| mcp (extra `mcp`) | The stdio MCP server | Official MCP Python SDK |
| pytest, ruff, pip-audit (extra `dev`) | Tests, lint, vulnerability audit | Development only |

## Written by hand

| Code | Why |
|---|---|
| YAML subset reader and writer (`src/forjia/yamlio/`) | Keeps installs dependency-free; PyYAML is used for reading when present, and writing is always stable |
| JSON Schema subset validator (`src/forjia/project/schema_check.py`) | Covers only the keywords `game.schema.json` uses |
| PNG and WAV readers (`src/forjia/assets/`) | Basic checks work without Pillow or ffmpeg installed |
| TOML upsert for Codex config (`src/forjia/install/config_files.py`) | `tomllib` reads but cannot write; edits keep the user's comments |
| Godot `project.godot` / `.tscn` text editing (`src/forjia/engines/godot/`) | No maintained Python library; edits stay minimal and are verified by opening the project in Godot |

## External tools (installed on demand, never bundled)

Engines, Blender, ffmpeg, Material Maker, ImageMagick and the other content tools are found on the
user's computer; `forjia setup plan` lists install commands from `env/tools.yaml`.
