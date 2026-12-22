---
name: threejs-physics
description: >
  Adds physics and navigation to a three.js game: Rapier with a fixed step and smooth motion, a
  character that walks slopes and steps, falling objects, trigger zones, vehicles, exact picking
  with three-mesh-bvh and enemy paths with recast-navigation. Ships two tested modules to copy.
  Use for a jump, collision, shooting, "the player falls through the floor", "enemies walk into
  walls" or a car in three.js. Not for tuning values (use physics-tuning), jump feel (use
  platformer) or path strategy (use pathfinding).
---

# three.js physics and navigation

Delivers bodies that fall and collide, a player character that moves on real level geometry,
trigger zones, ray hits and walkable paths in a three.js game, with the libraries ForjIA picks by
default. Two modules hold the parts every game needs, so the game's scripts only say what happens.

## When to use

- A three.js game needs collision, gravity, a moving character, projectiles, trigger zones or a
  vehicle.
- Enemies or allies have to walk around walls in a 3D level.
- A click or a shot must hit the exact triangle of a detailed mesh.

**Not this skill:** gravity, mass and tick values (`physics-tuning`), coyote time and jump arcs
(`platformer`, `game-feel`), which path strategy or how units avoid each other (`pathfinding`,
`crowd-simulation`), car handling (`vehicle-physics`), aiming maths (`game-math`).

## Inputs

- `game.yaml` (`game.dims`, `game.genre`) and `package.json`: keep a physics library the project
  already uses.
- `docs/mechanics.json` when it exists: speeds, jump height and sizes come from there.
- `.forjia/decisions.json`: choices already taken. Library and version are yours to decide.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Can the player push and knock over loose objects? | Only the ones the game marks as movable: tidy levels, fewer surprises / everything loose moves: livelier, but the player can block a path / nothing moves: simplest | At step 3, when the design does not say it |

## Pick only what the game needs

| The game | Install | Module |
|---|---|---|
| Puzzle, cards, menus, 2D on a grid | nothing | plain code: compare cells or rectangles |
| 2D with free movement | `@dimforge/rapier2d-compat@~0.21.0` | same calls as the 3D one, with x and y only; write the module from `physics-world.js` |
| 3D platformer, adventure, physics puzzle | `@dimforge/rapier3d-compat@~0.21.0 three-mesh-bvh@~0.10.1` | [physics-world.js](assets/physics-world.js) |
| Action, shooter, stealth, RPG | the 3D row, plus `recast-navigation@~0.44.0 @recast-navigation/three@~0.44.0` | both modules |
| Racing | the 3D row | `physics-world.js` and Rapier's vehicle controller |

Download cost, compressed with gzip in a Vite build: Rapier 3D 1.7 MB, recast-navigation 0.2 MB.
ForjIA scripts load as separate files, so the first screen does not wait for them when the title
scene has no physics.

## Workflow

1. **Install** the row that fits and copy its modules to `src/lib/`.
2. **Create the world once per scene** in a script attached to the scene. `createPhysics()` is
   asynchronous, so `update` returns until it is ready.
3. **Give collision to the level** with `physics.addLevel(root)`: exact triangles for everything
   that never moves. Moving objects use simple shapes (`addBox`, `addCharacter`), never triangles.
4. **Move the player in `onStep`**, which runs at 1/60 s. Read input in `update`, because a frame
   can hold no step or several, and keep a jump press until a step uses it.
5. **Add zones** with `addTrigger(position, half, onTouch)` for goals, pick-ups and damage.
6. **Add paths** when characters walk alone: `createNavMap(root)` after the level is built, then
   `path(from, to)` when the goal moves, a few times per second at most, not every frame.
7. **Verify** as in the review gate, with positions on `game.state`.

```js
import { createPhysics } from '../lib/physics-world.js';

export default function (scene, game) {
  let physics = null, jump = false;
  createPhysics().then((made) => {
    made.addLevel(game.find('level'));
    const hero = made.addCharacter(game.find('hero'));
    made.onStep((dt) => {
      hero.velocity.x = game.input.axis('left', 'right') * 5;
      hero.velocity.y = hero.grounded ? -1 : hero.velocity.y - 20 * dt; // -1 keeps it on slopes
      if (jump && hero.grounded) hero.velocity.y = 8;
      jump = false;
      hero.move(dt);
      game.state.grounded = hero.grounded;
    });
    physics = made;
  }).catch((error) => console.error(error)); // forjia engine run reports it
  return {
    update(dt) {
      if (!physics) return;
      if (game.input.justPressed('jump')) jump = true;
      physics.update(dt);
    },
    dispose() { physics?.dispose(); },
  };
}
```

## Defaults

| Item | Default | Source |
|---|---|---|
| Physics | Rapier 0.21, the `-compat` package (WebAssembly inside the file, no bundler plugin) | npm registry, 2026-12-22; Rapier JavaScript guide |
| Step | 1/60 s, at most 6 per frame, drawn between the last two steps | common practice |
| Character | capsule 0.35 m by 1.8 m, slopes to 50 degrees, steps to 0.35 m, gap 0.02 m | common practice |
| Small fast bodies | `ccd: true` | Rapier guide, continuous collision detection |
| Exact picking | three-mesh-bvh 0.10, static meshes | its README |
| Paths | recast-navigation 0.44, cell 0.15 m, sized for the largest walker | its README; common practice |
| Soft bodies, cloth | Not in Rapier: `jolt-physics` only when the game is about them | common practice |

## Review gate

| Check | How | Pass |
|---|---|---|
| Runs clean | `forjia engine run --scene NAME --seconds 5` | `ok: true`, no problems |
| The player stands and moves | position and `grounded` on `game.state`, read in `data.state` | height matches the floor; the player goes up a step and a slope and stops at a wall |
| Nothing tunnels | launch the fastest body at the thinnest wall in a test scene | it stays on its side |
| Enemies arrive | path length and final distance on `game.state` | path not empty, distance under 1 m |
| Frame time | the browser's performance panel on the weakest target | physics under 4 ms per frame (common practice) |

## Gotchas

- **The player falls through the floor on the first frames** → the level was added before its
  models loaded, or after the player → add the level first, inside `createPhysics().then`.
- **A child mesh jumps away when physics starts** → linked objects are placed in world space →
  put moving objects directly under the scene root.
- **Movement speed changes with the frame rate** → velocity set in `update` → set it in `onStep`.
- **A jump press is lost sometimes** → `justPressed` read in `onStep`, which some frames skip →
  read it in `update` and keep it.
- **A zone never fires for the player** → by default Rapier ignores kinematic against fixed →
  `addTrigger` already turns that pair on; do the same for sensors made by hand.
- **`path` returns an empty list** → the goal is off the mesh or the gap is narrower than twice
  the walker's radius → draw it with `NavMeshHelper` from `@recast-navigation/three`.
- **A respawn smears across the level** → the mesh is drawn between two steps → use
  `physics.teleport(body, position)`.
- **Memory grows on each scene change** → WebAssembly memory is not freed by JavaScript → call
  `dispose()` on the world and on the navigation map.

## Resources

- [physics-world.js](assets/physics-world.js): world, level, boxes, character, zones, casts and
  exact picking. Copy it to `src/lib/`.
- [nav-map.js](assets/nav-map.js): navigation mesh and paths. Copy it to `src/lib/`.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.
