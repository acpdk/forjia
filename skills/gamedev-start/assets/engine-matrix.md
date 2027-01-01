# Engine matrix

**ForjIA Engine is the default for everything: prototypes, demos and full games of any size. Another
engine is used only when the person asks for it.** An existing project stays on its engine. ForjIA
never changes the engine by itself.

## What the default lacks

| The game asks for | What to do |
|---|---|
| Saved progress, characters that find their own way, ragdolls, a streamed world, finding players for online play (`--needs`) | `default_engine.missing` names it. Say it in one sentence before anything is created, and program that part in the game (`engine-forjia`, What the engine lacks) |
| aa or aaa size (`--scope`) | Say that no game of that size has been made with it; build and measure one full level first |
| A web game (`--targets web`) | It makes one, for browsers with WebGPU. `default_engine.missing` says what is not proved: say it, and open the first playable on the person's device |
| Android, iPhone, consoles or VR (`--targets`) | It cannot make a build for their stores, only packages for tests on phones, and no code of the game changes it. `ask_person` has the two ways: ForjIA Engine for computers and browsers, or the first engine below that reaches the platform. The person chooses |

The rest of this page orders the other engines: for that choice, and for a person who asks which one
to use instead.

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
| three.js | yes | yes | yes | No editor: Bun and a browser; any code editor |
| ForjIA Engine | yes | yes | yes | No editor: Rust, CMake and a C compiler. Only tried on Linux through forjia |

## Hardware rule (common practice)

- Unreal and CryEngine are deprioritised when `forjia env detect` finds no dedicated GPU or
  under 16 GB RAM. Epic recommends 32 GB RAM, 8 GB VRAM and a DirectX 12 GPU for the Unreal
  Editor on Windows (Unreal 5.9 page, verified 2026-12).
- Godot runs on integrated graphics and modest laptops; it is the safe choice among the engines with an editor.

## Installed software (common practice)

- `forjia env detect` lists the engines found on this computer. An installed engine gets a bonus:
  it needs no download, and its account and licence are usually ready. It wins over a close
  alternative, never over a blocker, the person's named engine or a much better fit (a 2D game
  stays in Godot when only Unreal is installed).
- Unity Hub without an editor does not count as Unity installed.
- CryEngine is not detected: ask when the person mentions it.

## Team (common practice)

- The engine the person or the team already works in gets a larger bonus (`--knows`): what they
  know is worth more than a small advantage of another engine. Take it from their own words ("I
  know Unity", "we work in Unreal"). It never beats a blocker, nor turns a 2D game to Unreal.
- When nobody will open the editor and the agent does all the work, prefer the engine with more of
  its operations automated (last section).

## Targets (where the game can ship)

| Target | Godot | Unity | Unreal | O3DE | CryEngine | three.js | ForjIA Engine |
|---|---|---|---|---|---|---|---|
| Windows / Linux / macOS | yes | yes | yes | Windows, Linux | Windows | yes, inside Electron | yes, each built on itself |
| Web browser | yes, in GDScript; C# projects cannot export to the web in Godot 4 | yes, on desktop browsers, iOS Safari 15+ and Chrome for Android | no official export | no | no | yes, natively | yes, with WebGPU; only tried in Chrome |
| Android / iOS | yes | yes | yes | check current docs | no | yes, inside Capacitor | no, only packages for tests |
| Consoles | through third-party porting partners | through the platform holder's developer program | through the platform holder's developer program | check current docs | through the platform holder's developer program | no | no |

Console development always requires an approved developer account with Sony, Microsoft or
Nintendo and their own tools under NDA; no engine removes that step.

## Fit by project

| Situation | First choice | Why |
|---|---|---|
| Anything, with no other engine asked for | ForjIA Engine | The project owner's rule. Made for agents: levels are text, and a game is played and checked with no window |
| Instead of it, a prototype that opens in a browser | three.js | No editor or account. When it is a keep and they want another engine: [from prototype to engine](../references/prototype-to-engine.md) |
| Instead of it, 2D | Godot | Dedicated 2D engine, pixel-perfect tools, light |
| Instead of it, 3D jam, indie or aa | Godot | Free, fast iteration, full CLI for forjia |
| Instead of it, 3D aaa with strong hardware | Unreal | High-end rendering, animation and world tools built in |
| Instead of it, 3D aaa without a dedicated GPU or 16 GB RAM | Godot | The editor of a high-end engine would crawl; the look stays the goal, with baked light and captures on the target machine |
| Instead of it, realistic 3D (`--style realistic`) at aa or aaa with strong hardware | Unreal | Lumen GI, Nanite geometry and scanned libraries; without the hardware, the same realistic goal in the first engine with baked light |
| A style that takes extra work in the engine (pixel art in Unreal, realistic in three.js) | The same engine | The look does not depend on the engine: `art-style-profiles` says how to reach it there |
| The team already works in Unity (or C#) and wants another engine | Unity | Mature mobile, web and console exports, large asset store; Godot in C# cannot export to the web |
| The team already works in Unreal, 3D, and wants another engine | Unreal | On a computer that runs it, and with no web target |
| Consoles, when the person prefers them to the default | The engine the other rows give, with its console route said on the card | Unity and Unreal ship through the platform holder's program; Godot needs a porting partner |
| Person asks only for open-source tools | ForjIA Engine; instead of it, Godot (O3DE for large 3D on Windows/Linux) | Open licences |
| Person names an engine | That engine, three.js included | Unless blocked on their OS or by a target; then explain |

## Cost (no numbers here on purpose)

| Engine | Licence model | Where to check |
|---|---|---|
| Godot | MIT, free | https://godotengine.org/license |
| O3DE | Apache-2.0 or MIT, free | https://o3de.org |
| Unity | Free tier up to a revenue limit, paid plans above | https://unity.com/products/compare-plans |
| Unreal | Free to use; royalty above a revenue threshold | https://www.unrealengine.com/license |
| CryEngine | Free to use; royalty model | https://www.cryengine.com |
| ForjIA Engine | Apache-2.0, free | https://github.com/acpdk/forjia-engine/blob/main/LICENSE |
| three.js | MIT, free | https://github.com/mrdoob/three.js/blob/dev/LICENSE |

## ForjIA access per engine

From `docs/ENGINE-CONTRACT.md`: Godot and three.js have a CLI for every operation. Unity and
Unreal use the CLI plus their official MCP servers; both work on a par with Godot in the maintainer's
own use. O3DE has CLI for most operations and is experimental; CryEngine is experimental and mostly
manual steps. ForjIA Engine has a CLI for every operation and is made for agents, but it is early: no
whole game has been made with it, and its builds are for computers and browsers. Say so on the start card.
