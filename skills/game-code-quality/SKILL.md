---
name: game-code-quality
description: >
  Keeps game code maintainable, minimal and fast as the project grows: small files and
  functions, pure testable logic outside the engine, tuning values in data, no god
  GameManager, no per-frame allocations, plus per-engine rules for Godot (scene composition,
  signals up and calls down, Resources, few autoloads), Unity (ScriptableObjects, assembly
  definitions, no singleton sprawl), Unreal (C++ systems, Blueprint content, no Tick abuse,
  data assets) and three.js (small modules, rules without three, dispose). Use when writing, reviewing or refactoring game code. Not for the PR and audit
  process (use gamedev-method) or engine API how-to (use the engine skill).
---

# Game code quality

Write game code that a person who did not write it can read, change and extend without fear,
and that stays within the frame budget. The outcome is code that passes the size check and the
audit checklist, with logic covered by headless tests.

## When to use

- Writing any gameplay, UI, tool or system code.
- Reviewing a PR (the audit prompt in `gamedev-method` points here for item 4).
- A file or class has grown huge, a "manager" knows everything, or a change in one system breaks
  another.
- Frame time spikes caused by code in per-frame functions.

**Not this skill:** the PR cycle, audits and CI (`gamedev-method`), how to call a specific engine
API (`engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`, `engine-cryengine`,
`engine-threejs` and the upstream engine coding skills), frame budgets per platform
(`performance-budgets`).

## Inputs

- `game.yaml` (`engine.name`, `engine.language`) and the game sheet's zones.
- The files the change touches and their neighbours; the project's existing patterns win over
  this skill when they are consistent and documented.
- `.forjia/decisions.json`: choices already taken. Decide code structure yourself; ask only the
  cards in Decision points.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| A maintained plugin already does this: add it or write our own? | Add the plugin (recommended: less code to maintain, already tested by others) / write our own (full control, more work and more tests) | At step 1 when a plugin fits; nothing is installed before a yes |
| The existing code has very large files: when do we clean them up? | Little by little: old files may only shrink as we touch them (recommended: no time lost) / spend the next change splitting the worst file / leave them as they are and record them as debt | At step 6 on the first run in an existing project |

## Workflow

1. **Look before writing.** Does the engine, the project or a maintained plugin already do this?
   Reuse it; if that means adding a plugin, ask the plugin card first. Find the zone the code
   belongs to.
2. **Split logic from the engine.** Rules, maths, state machines, inventory, damage, save
   encoding: plain classes or functions with no scene, node or actor dependency, so they run in
   headless unit tests. Engine scripts only connect input, rendering, audio and physics to them.
3. **Put tuning in data.** Speeds, damage, costs, timings, spawn tables live in data files the
   engine edits (Godot `Resource`, Unity `ScriptableObject`, Unreal `UDataAsset` / Data Table),
   not in code. Designers and the agent change balance without touching logic.
4. **Apply the engine rules** in [engine rules](references/engine-rules.md) for the engine in
   `game.yaml`.
5. **Write the tests** with the change (see `gamedev-method`), including limits: empty, one,
   maximum, maximum + 1.
6. **Run the size check:** `python scripts/check_code_size.py SRC_DIRS --baseline .forjia/code-size-baseline.json`.
   It fails on a file over 500 lines or a function over 120: split it now, by responsibility
   (cheapest while the code is fresh), never by moving lines to a `utils` file. In a one-shot or
   phased run the plan runs this check itself and keeps the task out of review until it passes.
   First run on a project whose code is older than ForjIA: ask the old-code card; on the
   recommended option add `--write-baseline` once, so old large files may only shrink. Never
   write or raise a baseline to let new code pass.
7. **Fix a bug from its cause.** Reproduce it with a failing test, ask "why" until the answer is
   something you can change, make that class of error impossible or caught by a check, then
   search the code for the same pattern (`gamedev-method`, fix the class). A guard that hides the
   symptom is not a fix.
8. **Walk the [audit checklist](assets/audit-checklist.md)** before handing to the audit.
9. **Verify** with `verify` (run, logs, tests).

## Rules everywhere

| Rule | Limit or default | Why |
|---|---|---|
| One responsibility per file | guide < 300 lines; the check fails above 500; old files may only shrink (baseline) | common practice |
| Functions do one thing | guide < 40 lines, the check fails above 120; ≤ 3 parameters, early returns over nesting | common practice |
| Names say what it is | no abbreviations; one word per concept across the project | readability |
| Structure by feature | `player/`, `inventory/`, `enemies/`, not `scripts/`, `managers/`, `utils/` | features move and die as a unit |
| Dependencies one way | gameplay core knows nothing of UI, rendering, audio, network | swap or test each layer alone |
| No god object | no `GameManager` that owns everything; one owner per state | changes stay local |
| Events up, calls down | a child never reaches into its parent; parents call children, children emit events | loose coupling |
| Named constants | no magic numbers; tuning in data assets | one place to change |
| No per-frame allocations or searches in hot paths | cache references at start; pool bullets, particles, enemies | garbage collection spikes and frame-time hitches |
| Frame-rate independence | movement and timers scaled by delta or in fixed-step physics | same feel at 30 and 144 fps |
| Bounded growth | every list, pool, queue, log declares its limit | no slow memory leaks over long sessions |
| Errors never silent | handle or propagate with context; a failed load shows a message, not a crash | safe saves pillar |
| Comments explain why | public API docs, non-obvious reasons, invariants of risky code; no commented-out code | git keeps history |
| A TODO has a debt row | `TODO(D-012): reason` or it is not written | nothing forgotten |
| Dependencies earn their place | maintained, widely used, compatible licence, pinned; large ones wrapped behind an interface | each is code you maintain |

## Defaults

| Item | Default | Source |
|---|---|---|
| GDScript | Static typing on (`var speed: float`), style per the official guide, gdtoolkit lint | Godot docs, GDScript style guide and static typing |
| C# (Unity) | One class per file, assembly definition per feature, nullable checks on serialised references in `OnValidate` | Unity manual |
| C++ (Unreal) | Epic coding standard; `UPROPERTY` for every UObject reference held | Epic coding standard |
| Data | Godot `Resource` (`.tres`), Unity `ScriptableObject`, Unreal `UPrimaryDataAsset` or Data Table | engine docs |
| Global state | Godot ≤ 3 autoloads (save, settings, events bus); Unity no singleton beyond a bootstrap; Unreal subsystems instead of singletons | common practice; Godot docs on autoloads |
| Pooling | Any object spawned more than ~10 times per second | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | The size check, named constants and one responsibility per file; tests only for rules a bot run does not cover. |
| indie | All rules; size check in the plan and in fast CI when the project has one; pure logic tested headless. |
| aa | As indie, plus code ownership per zone, warnings as errors, a profiler pass per milestone on hot paths. |
| aaa | As aa, plus architecture review before each new system, static analysis in CI, performance budgets per system enforced by automated captures. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Size and hot paths | `python scripts/check_code_size.py SRC --baseline .forjia/code-size-baseline.json` | exit 0; every warning fixed or explained in the PR |
| Logic tested | `forjia engine test` | new tests run, failed = 0 |
| Checklist | [audit checklist](assets/audit-checklist.md) answered in the PR | every item yes or a debt row |
| Lint | GDScript `gdlint`, C# analyzers, C++ compile with warnings as errors | zero errors |

## Gotchas

- **GameManager grows to 3,000 lines** → every system reports to one object → split by owner;
  communicate through events or a small service interface.
- **`get_node("../../Player")` / `GameObject.Find` everywhere** → brittle paths, slow searches →
  inject references or export them; cache in `_ready` / `Awake`.
- **Logic only testable by playing** → rules live in node or MonoBehaviour code → move them into
  plain classes the engine calls.
- **Balance changes need a programmer** → numbers in code → data assets.
- **Hitches every few seconds in Unity** → per-frame allocations trigger garbage collection →
  profile allocations, reuse buffers, avoid LINQ and string building in `Update`.
- **Unreal frame time grows with actor count** → every actor ticks → disable tick by default, use
  timers and events, set tick intervals.
- **Autoload or singleton holds scene objects** → dangling references after scene change → keep
  only data and services in globals.
- **Blueprint spaghetti in core systems** → hard to diff, review and test → systems in C++,
  Blueprints for content and tuning.
- **Refactor and feature in one PR** → unreviewable → separate PRs (see `gamedev-method`).

## Explain to the user

"I kept the game's rules separate from the engine so they can be tested automatically, and put
numbers like speed and damage in data files you can tweak without touching code. Small files and
clear names mean any person or AI can pick the project up later without breaking things."

## Resources

- [engine rules](references/engine-rules.md): Godot, Unity, Unreal, three.js and O3DE specifics. Read at step 4.
- [audit checklist](assets/audit-checklist.md): copy into the PR at step 8.
- `scripts/check_code_size.py`: file and function size, ratchet baseline, per-frame smells in
  GDScript, JavaScript, TypeScript, C# and C++ (`js_functions.py` is its JavaScript and
  TypeScript reader). `--help`, `--json`, `--strict`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `gamedev-method`: PR cycle, audits, CI, fix the class.
- `performance-budgets`: budgets per platform and profiling.
- `multiplayer-design`: authority and netcode architecture.
- Engine skills: API details for each engine.
- `decision-cards`: how every question here is asked.

## Sources

- Godot best practices (scene organization, autoloads versus regular nodes, data preferences): https://docs.godotengine.org/en/stable/tutorials/best_practices/index.html
- Godot GDScript style guide and static typing: https://docs.godotengine.org/en/stable/tutorials/scripting/gdscript/gdscript_styleguide.html
- Unity ScriptableObject: https://docs.unity3d.com/Manual/class-ScriptableObject.html
- Unity assembly definitions: https://docs.unity3d.com/Manual/ScriptCompilationAssemblyDefinitionFiles.html
- Unity garbage collection best practices: https://docs.unity3d.com/Manual/performance-garbage-collection-best-practices.html
- Unity blog, "10000 Update() calls": https://unity.com/blog/engine-platform/10000-update-calls
- Epic C++ coding standard: https://dev.epicgames.com/documentation/en-us/unreal-engine/epic-cplusplus-coding-standard-for-unreal-engine
- Epic, balancing Blueprint and C++: https://dev.epicgames.com/documentation/en-us/unreal-engine/balancing-blueprint-and-cplusplus-in-unreal-engine
- gdtoolkit (GDScript linter and formatter): https://github.com/Scony/godot-gdscript-toolkit
- three.js manual, how to dispose of objects: https://threejs.org/manual/#en/how-to-dispose-of-objects
- Last verified: 2026-12.
