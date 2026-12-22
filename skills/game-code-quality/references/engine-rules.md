# Engine rules

Contents: Godot, Unity, Unreal, three.js, O3DE, CryEngine, testing pure logic per engine.

## Godot

- **Composition over inheritance.** Build objects from small scenes (`health.tscn`,
  `hitbox.tscn`) instanced as children; a scene works when run alone (F6) with exported
  dependencies filled in the editor.
- **Signals up, calls down.** A node calls methods on its children and emits signals for its
  parent or siblings to react to. A child never uses `get_parent()` or `../` paths to drive
  others. Connect signals in the parent or the editor.
- **Data in Resources.** Custom `Resource` classes (`class_name EnemyStats extends Resource`)
  saved as `.tres` hold tuning; scripts `@export` them. Do not mutate a shared resource at
  runtime without `duplicate()`, or every instance changes.
- **Few autoloads.** Save system, settings, an event bus at most. Autoloads hold data and
  services, never references to scene nodes that may be freed.
- **Static typing** everywhere (`func move(delta: float) -> void`); it catches errors at parse
  time and lets the engine optimise.
- `_physics_process` for movement and physics; `_process` for visuals; neither for work an
  event or a `Timer` can trigger.
- `@onready var sprite: Sprite2D = $Sprite2D` instead of `$` lookups in per-frame functions.
- Threads must not touch the scene tree; use `call_deferred` or a queue to hand results back.
- Tests: GUT or gdUnit4 on scripts that extend `RefCounted` (pure logic) run headless fastest.

## Unity

- **ScriptableObjects for data**: stats, item definitions, wave tables, audio cue sets. Treat
  them as read-only at runtime; copy before mutating (changes in Play Mode persist in the editor).
- **Assembly definitions** per feature (`Game.Core`, `Game.Combat`, `Game.UI`, `Game.Tests`):
  dependencies point one way (UI → Core, never Core → UI); faster compiles; the compiler
  enforces the layering.
- **Avoid singletons** beyond one bootstrap object; pass references through serialised fields,
  constructors of plain classes, or ScriptableObject-based services.
- **Avoid logic spread across many `Update` methods**: one system updating a list of entities
  is cheaper and easier to reason about than hundreds of MonoBehaviours each with `Update`.
- Cache `GetComponent` results in `Awake`; never call `Find*` in `Update`.
- No LINQ, boxing, string concatenation or `new` collections in per-frame code; reuse buffers
  (non-allocating physics queries such as the `NonAlloc` variants).
- `[SerializeField] private` over public fields; validate references in `OnValidate`.
- Plain C# classes for rules, tested in EditMode tests without scenes.
- Asset serialisation *Force Text* so scenes and prefabs diff and merge.

## Unreal

- **C++ for systems, Blueprints for content.** Core rules, networking, performance-critical
  and shared systems in C++; Blueprints subclass them for content, tuning and level scripting.
  Expose to Blueprints only what designers need (`BlueprintCallable`, `BlueprintReadOnly`).
- **Avoid Tick abuse.** Set `PrimaryActorTick.bCanEverTick = false` unless needed; use timers
  (`FTimerManager`), delegates and events; set tick intervals for slow updates.
- **Data assets**: `UPrimaryDataAsset` for definitions, Data Tables for row-based tuning,
  Curve assets for progression. No hard-coded numbers in Blueprints either.
- Respect the gameplay framework: rules in `GameMode` (server), shared state in `GameState`,
  player state in `PlayerState`, input in `PlayerController`, body in `Pawn`/`Character`.
- **Subsystems** (`UGameInstanceSubsystem`, `UWorldSubsystem`) instead of singletons.
- Every `UObject*` member held across frames is a `UPROPERTY` (or a weak pointer) so the
  garbage collector sees it.
- Avoid hard references that load huge asset chains; use soft references for optional content.
- Automation tests for C++ logic; Functional Tests for in-level behaviour.

## three.js

- **`main.js` only starts the game.** One module per behaviour in `src/scripts/` (see
  `engine-threejs`), grouped by feature (`src/scripts/player/`, `src/scripts/enemies/`). A single
  file with the scene, the input, the enemies and the HUD is this engine's `GameManager`.
- **Rules without three.** Damage, waves, inventory, state machines and saves are modules that do
  not import `three` or touch the page, so Vitest runs them in Node with no browser.
- **Tuning in JSON** or in one `*.config.js` per feature, never as numbers inside `update`.
- **Shaders in their own files** (`src/shaders/water.js`, exporting the GLSL or TSL), not as long
  strings inside game code.
- **No `new` inside `update` or the render loop.** Keep scratch `Vector3`, `Quaternion` and
  `Matrix4` objects at the top of the module and write into them with `set` and `copy`.
- **Free what you create.** three.js does not free GPU memory for you: `dispose()` geometries,
  materials, textures and render targets when their object leaves the game.
- **Talk through events or `game.state`**, not by importing another feature's internals.
- In TypeScript, `strict` on and no `any` at module borders.

## O3DE

- Behaviour in components communicating through EBus or the event system; logic testable in
  plain C++ classes; data in `.setreg` settings and asset files. See `engine-o3de`.

## CryEngine

- Entity components in C++; keep gameplay rules in plain classes so they can be tested outside
  the editor. Most ForjIA operations are manual for this engine; see `engine-cryengine`.

## Testing pure logic per engine

| Engine | Pure logic lives in | Test runner |
|---|---|---|
| Godot | `RefCounted` scripts or static functions | GUT / gdUnit4 headless (`forjia engine test`) |
| Unity | Plain C# classes in a runtime assembly | Unity Test Framework EditMode |
| Unreal | Plain C++ classes or `UObject`s without world | Automation tests (`forjia engine test`) |
| three.js | Modules that do not import `three` | Vitest in Node (`forjia engine test`) |
| O3DE | Plain C++ | The project's CTest suites |
