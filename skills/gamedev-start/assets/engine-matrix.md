# Engine matrix

**three.js is the engine of every new game.** Another one is used only when the person names it, an
existing project already uses it, or a target blocks three.js (consoles). The rest of this page
orders the other engines for those cases, and tells the person what each one can do.

The criteria `scripts/recommend_engine.py` applies. Facts change with releases: re-check the
linked pages before quoting them to a person, and never quote prices or royalty rates from memory.

## Where the editor runs

| Engine | Windows | macOS | Linux | Notes |
|---|---|---|---|---|
| Godot | yes | yes | yes | Small download, no account needed |
| Unity | yes | yes | yes | Installed through Unity Hub; needs a Unity account |
| Unreal | yes | yes | yes | Windows through the Epic Games Launcher; Linux and macOS have their own setup pages |
| O3DE | yes | no | yes | Builds from source or installers per the O3DE site |
| CryEngine | yes | no | no | Windows only |
| three.js | yes | yes | yes | No editor: Node.js and a browser; any code editor |

## Hardware rule (common practice)

- Unreal and CryEngine are deprioritised when `forjia env detect` finds no dedicated GPU or
  under 16 GB RAM. Epic recommends 32 GB RAM, 8 GB VRAM and a DirectX 12 GPU for the Unreal
  Editor on Windows (Unreal 5.9 page, verified 2026-12).
- Godot runs on integrated graphics and modest laptops; it is the safe choice among the engines with an editor.

## Installed software (common practice)

- `forjia env detect` lists the engines found on this computer. An installed engine gets a bonus:
  it needs no download, and its account and licence are usually ready. It wins over a close
  alternative, never over three.js, a blocker, the person's named engine or a much better fit (a 2D game
  stays in Godot when only Unreal is installed).
- Unity Hub without an editor does not count as Unity installed.
- CryEngine is not detected: ask when the person mentions it.

## Targets (where the game can ship)

| Target | Godot | Unity | Unreal | O3DE | CryEngine | three.js |
|---|---|---|---|---|---|---|
| Windows / Linux / macOS | yes | yes | yes | Windows, Linux | Windows | yes, inside Electron |
| Web browser | yes | yes | no official export | no | no | yes, natively |
| Android / iOS | yes | yes | yes | check current docs | no | yes, inside Capacitor |
| Consoles | through third-party porting partners | through the platform holder's developer program | through the platform holder's developer program | check current docs | through the platform holder's developer program | no |

Console development always requires an approved developer account with Sony, Microsoft or
Nintendo and their own tools under NDA; no engine removes that step.

## Fit by project

The rows after the first apply only when three.js is blocked or the person rules it out.

| Situation | First choice | Why |
|---|---|---|
| No engine named and no console target | three.js | The default: no editor or account, one game for web, PC and phones, and the agent can open, capture and fix it. Very large worlds are limited by browser memory: stream them |
| 2D at any scope | Godot | Dedicated 2D engine, pixel-perfect tools, light |
| 3D jam, indie or aa | Godot | Free, fast iteration, full CLI for forjia |
| 3D aaa with strong hardware | Unreal | High-end rendering, animation and world tools built in |
| 3D aaa without a dedicated GPU or 16 GB RAM | Godot | The editor of a high-end engine would crawl; the look stays the goal, with baked light and captures on the target machine |
| Realistic 3D (`--style realistic`) at aa or aaa with strong hardware | Unreal | Lumen GI, Nanite geometry and scanned libraries; without the hardware, the same realistic goal in the first engine with baked light |
| A style that takes extra work in the engine (pixel art in Unreal, realistic in three.js) | The same engine | The look does not depend on the engine: `art-style-profiles` says how to reach it there |
| Mobile or web first, C# team | Unity | Mature mobile and web exports, large asset store |
| Person asks only for open-source tools | Godot (O3DE for large 3D on Windows/Linux) | Open licences |
| Person names an engine | That engine | Unless blocked on their OS; then explain |

## Cost (no numbers here on purpose)

| Engine | Licence model | Where to check |
|---|---|---|
| Godot | MIT, free | https://godotengine.org/license |
| O3DE | Apache-2.0 or MIT, free | https://o3de.org |
| Unity | Free tier up to a revenue limit, paid plans above | https://unity.com/products/compare-plans |
| Unreal | Free to use; royalty above a revenue threshold | https://www.unrealengine.com/license |
| CryEngine | Free to use; royalty model | https://www.cryengine.com |
| three.js | MIT, free | https://github.com/mrdoob/three.js/blob/dev/LICENSE |

## ForjIA access per engine

From `docs/ENGINE-CONTRACT.md`: Godot and three.js have a working CLI for every operation; Unity and Unreal
use the CLI plus their official MCP servers; O3DE has CLI for most operations; CryEngine is
mostly manual steps. Prefer engines where more of the contract is automated when the person has
no preference, because the agent can then check its own work.
