# ForjIA Engine: rules and input logs

Contents: a script · what a script may use · the state and the end · input logs · a test that keeps the proof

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
| Collisions | `world.touching("id")`, `world.began_touching()`, `world.cast_ray(&ray, "id")` |
| Another level | `world.enter("cave")`, when the scene has `"levels": ["cave"]`. `State` goes on; the rest starts as in `cave.json` |
| Something happened | `world.emit("coin_collected", "coin_1")`, before removing the entity; `sounds.json` can give it a sound |
| Time | `world.tick()` and `Rules::TICKS_PER_SECOND` (`use forja_core::Game`); never the clock |
| Chance | `world.random_u32()`; never another source |
| Camera, light, text | `world.camera`, `world.sun`, `world.texts`, `body.animation`, `body.sprite`, `body.label` |

A script never reads files, the clock or the computer: the game would not repeat, and `run` fails.

## The state and the end

- What the game remembers, such as points, is a field of `State` in `src/lib.rs`, with its first value in
  `start`. Nothing is kept in a `static`. A type of yours inside it derives
  `Clone, Debug, Deserialize, Serialize`, because a game can be saved and continued.
- A script ends the game with `world.state.status = Status::Won` or `Status::Lost`.
- `check_scene` returns one `Diagnostic` for each thing the scripts need and the scene lacks, so that a
  wrong level is refused before it is played.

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
