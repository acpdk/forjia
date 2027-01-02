# ForjIA Engine: rules and input logs

Contents: a script · what a script may use · menus · the state and the end · saved progress · input logs · a test that keeps the proof

## A script

One file of `src/scripts/` for one part of the game. This one moves the entity `player` with two actions:

```rust
//! Moves the player from side to side.

use forja_core::{Input, World};

use crate::{Action, Rules, State};

/// Metres per second.
const SPEED: f32 = 4.0;

pub fn step(world: &mut World<State>, input: &Input<Rules>) {
    let held = |action| f32::from(u8::from(input.is_held(action)));
    let side = held(Action::Right) - held(Action::Left);
    if let Some(player) = world.bodies.get_mut("player") {
        player.velocity.x = SPEED * side;
    }
}
```

## What a script may use

| Need | Use |
|---|---|
| An entity | `world.bodies.get_mut("id")`; `world.ids_with_tag("coin")` |
| Move it | `body.velocity` when it has `physics`; `body.position` to place it. Without `physics`, add `velocity * Rules::TICK_SECONDS` to the position |
| Remove it | `world.bodies.remove("id")` |
| Collisions | `world.touching("id")`, `world.began_touching()`, `world.cast_ray(&ray, "id")`. A script sees a hit one tick later; `Game::after_physics`, in `src/lib.rs`, sees it in its own tick |
| Someone who walks | `"motion": "character"` climbs steps and slopes. Give its `velocity` along the ground in every tick; to jump, set `velocity.y` when `world.ground_under("id")` finds something |
| Break it | `world.break_apart("id", Some(point))`, for a box, ball or capsule with `breaks` in the scene |
| Change a tile of a map | `world.tile_at("level", place)` finds it and `world.set_tile("level", column, row, '.')` changes what is seen and what collides |
| Another level | `world.enter("cave")`, when the scene has `"levels": ["cave"]`. `State` goes on; the rest starts as in `cave.json` |
| Something happened | `world.emit("coin_collected", "coin_1")`, before removing the entity; `sounds.json` can give it a sound |
| Time | `world.tick()`, which stands still in a menu, and `Rules::TICKS_PER_SECOND` (`use forja_core::Game`); never the clock |
| Chance | `world.random_u32()`; never another source |
| Camera, light, text | `world.camera`, `world.sun`, `world.texts`, `body.animation`, `body.sprite`, `body.paint`, `body.puppet`, `body.label` |

A script never reads files, the clock or the computer: the game would not repeat, and `run` fails. The
only exception is below.

## Menus

The scene describes a menu in `menus`, and the engine draws it, moves in it and stops the game meanwhile.

- `const MENU_CONTROLS: Option<MenuControls<Action>>` in `impl Game` (`src/lib.rs`) names four actions of
  `bindings.json`: `previous`, `next`, `accept` and `back`. Without it, opening a menu ends the game with an
  error.
- `world.open_menu("pause")` opens it. In the first tick after it, `world.menu_choice()` has the menu and the
  entry; without an entry, the player went back.
- Input logs count the ticks of menus too, so a log can choose an entry.

## The state and the end

- What the game remembers, such as points, is a field of `State` in `src/lib.rs`, with its first value in
  `start`. Nothing is kept in a `static`. A type of yours inside it derives
  `Clone, Debug, Deserialize, Serialize`, because a game can be saved and continued.
- A script ends the game with `world.state.status = Status::Won` or `Status::Lost`.
- `check_scene` returns one `Diagnostic` for each thing the scripts need and the scene lacks, so that a
  wrong level is refused before it is played.

## Saved progress

The engine does not keep progress. The game can, in `src/progress.rs` (a module of `src/lib.rs`, not a
script), if only the packed game has a `saves` folder. Logs, tests and the bot have none, so they always
play the same:

```rust
//! Keeps the level reached between plays, only when there is a `saves` folder.
use std::{fs, path::Path};

const FILE: &str = "saves/progress.txt";

pub fn load() -> u32 {
    fs::read_to_string(FILE).ok().and_then(|text| text.trim().parse().ok()).unwrap_or(0)
}

pub fn keep(level: u32) {
    if Path::new("saves").is_dir() {
        let _ = fs::write(FILE, level.to_string());
    }
}
```

- `start` puts `progress::load()` in a field of `State`; `step` in `src/lib.rs` calls `keep` when something
  worth keeping happens, never in every tick.
- After `forjia engine build`, make an empty `saves` folder beside the program. Never make it in the
  project: `forjia engine test` would fail, because two plays would differ.
- Prove it with the packed game: play, close, open, and the progress is there.

## Several players

- `const PLAYERS: usize` in `impl Game` (`src/lib.rs`) says how many the game can have, up to 64; without it, 1.
- `input.player(N)`, from 0, is what each one does, and `None` when that place is empty. Read it for every
  player in each tick: one may leave and come back. `input` alone is the first player.
- In an input log, `"player": 1` in a span says who holds it; without it, the first one. The bot plays only
  the first player, so prove the others with logs.
- What only one player sees (camera, look, texts) goes in `seen_by` of `impl Game`; `GAME capture --player N`
  shows it. The world is the same for all, so a secret is not safe there.
- From several computers and browsers: add `features = ["online"]` to the `forja-cli` line of `Cargo.toml`.
  `GAME serve scenes/NAME.json --players N` writes its `address` and `fingerprint` in its first line, and keeps the
  game that counts. A person joins with `GAME play ... --join ADDRESS --fingerprint HEX`, and a log with
  `GAME join ADDRESS scenes/NAME.json --fingerprint HEX --inputs LOG`. "Connections" in `docs/network.md` says how
  a browser joins and what a server on the internet needs.
- Prove it with one `serve` and a `join` for each player: without `SIGHT`, all of them end with the same `hash`.
- For hundreds of players, `const SIGHT` gives each one only what is near, and `place_of` says where each one is.
  The rules then run where most things are missing. Read "Hundreds of players" in `docs/network.md` first.
- Rehearse before there is any connection: `GAME network scenes/NAME.json --inputs inputs/NAME.json` plays the
  log of all the players over an invented bad network (`--delay`, `--jitter`, `--loss`). For each player it tells
  how far things were seen from their place, and how long a tick may take at most. Name what each one moves with
  `--entity`, in the order of the players. "Trying it" in `docs/network.md` says how to read the answer.
- Limits: a game whose state cannot be saved cannot be entered once it has begun; without `SIGHT` every copy
  holds the whole game, so a changed one can see what is hidden. Read `docs/network.md` of the engine's version
  before the design depends on it.

## Input logs

`inputs/NAME.json` is what the player does, in ticks (120 in a second):

```json
{"format": 1, "ticks": 360, "spans": [
  {"from": 0, "to": 120, "actions": ["right"]},
  {"from": 120, "to": 130, "actions": ["right", "jump"]},
  {"from": 200, "to": 300, "axes": {"steer": -0.5}}]}
```

- An action is held from `from` until just before `to`.
- Write one log for each thing to prove: it works, it fails when it should, and nothing happens when
  nobody plays.
- Work out the ticks from speeds and distances, run the log, read the positions and correct it.
- When a person finds a fault by playing, `GAME play scenes/NAME.json --bindings bindings.json --save-inputs
  inputs/NAME.json` keeps what they did as a log, and `run` repeats it.

## A test that keeps the proof

```rust
#[test]
fn the_player_reaches_the_door() {
    let scene = parse_scene(include_str!("../scenes/main.json")).unwrap();
    let inputs = include_str!("../inputs/door.json");
    let inputs = parse_input_log(inputs, &controls_of::<Rules>()).unwrap();
    let mut replay = Replay::new(&Rules, &scene, &inputs);
    replay.run_until(u64::MAX);
    assert_eq!(replay.status(), Status::Won);
}
```

It goes in a file of `tests/`, with `use forja_core::{Replay, Status, controls_of};`,
`use forja_schema::{parse_input_log, parse_scene};` and `use rules::Rules;`.
