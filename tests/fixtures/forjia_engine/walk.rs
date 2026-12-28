//! The player walks, talks to the guide and goes out with the key, to the cave and
//! then to the end. A pit ends the game.

use forja_core::{Game, Input, Status, Vec3, World};

use crate::{Action, Rules, State};

/// Metres per second.
const SPEED: f32 = 4.0;
/// Metres to what the player can use.
const NEAR: f32 = 1.8;

pub fn step(world: &mut World<State>, input: &Input<Rules>) {
    let held = |action| f32::from(u8::from(input.is_held(action)));
    let across = held(Action::Right) - held(Action::Left);
    let along = held(Action::Down) - held(Action::Up);
    let talks = input.is_held(Action::Interact);
    let presses = talks && !world.state.talked;
    world.state.talked = talks;
    if presses && (world.state.dialogue.open || is_near(world, "guide")) {
        world.state.dialogue.open = !world.state.dialogue.open;
    }
    if world.state.dialogue.open {
        return;
    }
    if let Some(player) = world.bodies.get_mut("player") {
        player.position += Vec3::new(across, 0.0, along) * SPEED * Rules::TICK_SECONDS;
    }
    if is_near(world, "key") {
        world.emit("success", "key");
        world.bodies.remove("key");
        world.state.has_key = true;
    }
    if is_near(world, "pit") {
        world.state.status = Status::Lost;
    } else if world.state.has_key && is_near(world, "door") {
        if world.level().is_none() {
            world.enter("cave");
        } else {
            world.state.status = Status::Won;
        }
    }
}

fn is_near(world: &World<State>, id: &str) -> bool {
    let place = |id| world.bodies.get(id).map(|body| body.position);
    place("player").zip(place(id)).is_some_and(|(a, b)| (a - b).length() < NEAR)
}
