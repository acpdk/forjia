# Interactive Blender and MCP bridges

Headless scripts are the default because they are reproducible and cheap. Use an interactive
session when a person must see the model while it changes, for sculpting, or for artistic
tweaks that are faster by hand.

## Options

| Route | What it is | Use when | Notes |
|---|---|---|---|
| `forjia blender run` | Headless script, JSON result | Always first | No UI; reproducible |
| blender-mcp (community) | Add-on plus `uvx blender-mcp` server; the agent inspects the open scene and runs Python in it | The user wants to watch, or iterate on a scene that is open | Install: `forjia setup plan` lists the steps from `env/tools.yaml`; N panel > BlenderMCP > Connect |
| Blender Lab MCP server (official) | Lightweight MCP server from the Blender Lab; add-on from the Blender Lab repository | Blender 5.1 or newer, and the user prefers the official route | Blender's own page warns it runs LLM-generated code without guards and recommends a virtual machine or a system without sensitive data |
| Manual GUI | The person clicks | Sculpting, painting weights by hand | Give numbered steps, each followed by a check |

## Rules for an MCP session

1. Before editing, ask the bridge for the scene summary (objects, modes, active object) and save
   a copy: `bpy.ops.wm.save_as_mainfile(filepath=..., copy=True)`.
2. Send small Python snippets that follow the same patterns as headless scripts: data API,
   names, no `.001` duplicates. Prefer sending the generator script itself so the result stays
   reproducible.
3. After each visible change, take a viewport screenshot through the bridge if it offers one;
   otherwise render with `contact_sheet.py` headless on the saved file.
4. End the session by saving and running the headless gate (`apply_transforms.py`,
   `forjia review mesh`, `contact_sheet.py`). An MCP edit is not done until the headless gate
   passes on the saved file.

## Security

Both bridges execute arbitrary Python inside Blender with the user's permissions. Do not
download and run scripts from the web through them. Keep the bridge disconnected when not in use.

## Manual steps template (when no automation exists)

1. Open `FILE.blend` in Blender. Check: the title bar shows the file name.
2. Select the object `NAME` in the Outliner. Check: it is highlighted orange in the viewport.
3. ... one action per step, each with a visible check.
4. File > Save. Check: the title bar no longer shows an asterisk.
5. Tell the agent you are done; it reruns the headless gate.
