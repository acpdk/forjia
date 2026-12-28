# Engine matrix

**three.js is for quick prototypes. A finished game (full game, demo or tech demo) goes in an
engine: ForjIA Engine by default, and another one when the person asks for it or the game needs
something ForjIA Engine does not cover yet.** It is advice, not a ban: an engine the person names,
three.js included, wins unless it is blocked, and an existing project stays on its engine.

Why: a prototype answers one question and is thrown away, so the best tool is the one that is
playable soonest. A finished game needs what an engine already has and three.js leaves to the
project, such as physics, animation, sound and a build for each platform.

## What the default does not cover yet

`recommend_engine.py` lists it in `default_engine.missing` and recommends another engine. Tell the
person before anything is created: what is missing, in one sentence, and the engine that has it.
Never start in ForjIA Engine a game that it cannot finish.

| The game asks for | How the script knows |
|---|---|
| Web, Android, iPhone, consoles or VR | `--targets`. The engine has a script for Android, but its package is not for stores |
| aa or aaa size | `--scope` |
| Progress kept after the game closes | `--needs saves` |
| Characters that find their own way, ragdolls, a streamed world, online play | `--needs pathfinding`, `ragdolls`, `streamed-world`, `server-netcode`, `rollback` |

A person who hears this and still wants ForjIA Engine gets it (`--prefer forjia`), except on a target it
cannot reach. One level at a time is loaded and a game runs one scene until it closes: that has a way
round (`engine-forjia`, Gotchas), so it does not change the engine.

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

This and the next section order the engines after the default.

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
| Web browser | yes, in GDScript; C# projects cannot export to the web in Godot 4 | yes, on desktop browsers, iOS Safari 15+ and Chrome for Android | no official export | no | no | yes, natively | no |
| Android / iOS | yes | yes | yes | check current docs | no | yes, inside Capacitor | Android by hand; no iOS |
| Consoles | through third-party porting partners | through the platform holder's developer program | through the platform holder's developer program | check current docs | through the platform holder's developer program | no | no |

Console development always requires an approved developer account with Sony, Microsoft or
Nintendo and their own tools under NDA; no engine removes that step.

## Fit by project

| Situation | First choice | Why |
|---|---|---|
| A prototype, at any size, look or device | three.js | No editor or account and it opens in a browser, so the question is answered soonest. When it is a keep, the finished game goes to the engine this table gives ([from prototype to engine](../references/prototype-to-engine.md)) |
| A finished 2D or 3D game, jam or indie, for computers | ForjIA Engine | The project owner's rule. Made for agents: levels are text, and a game is played and checked with no window |
| 2D, when the default does not cover it | Godot | Dedicated 2D engine, pixel-perfect tools, light |
| 3D jam, indie or aa, when the default does not cover it | Godot | Free, fast iteration, full CLI for forjia |
| 3D aaa with strong hardware | Unreal | High-end rendering, animation and world tools built in |
| 3D aaa without a dedicated GPU or 16 GB RAM | Godot | The editor of a high-end engine would crawl; the look stays the goal, with baked light and captures on the target machine |
| Realistic 3D (`--style realistic`) at aa or aaa with strong hardware | Unreal | Lumen GI, Nanite geometry and scanned libraries; without the hardware, the same realistic goal in the first engine with baked light |
| A style that takes extra work in the engine (pixel art in Unreal, realistic in three.js) | The same engine | The look does not depend on the engine: `art-style-profiles` says how to reach it there |
| The team already works in Unity (or C#), and the default does not cover the game or they ask for it | Unity | Mature mobile, web and console exports, large asset store; Godot in C# cannot export to the web |
| The team already works in Unreal, 3D, in the same two cases | Unreal | On a computer that runs it, and with no web target |
| Consoles | The engine the other rows give, with its console route said on the card | Unity and Unreal ship through the platform holder's program; Godot needs a porting partner |
| Person asks only for open-source tools | ForjIA Engine, or Godot when it does not cover the game (O3DE for large 3D on Windows/Linux) | Open licences |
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
whole game has been made with it, and its builds are for computers. Say so on the engine card.
