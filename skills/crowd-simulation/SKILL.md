---
name: crowd-simulation
description: >
  Simulates crowds and large groups: local avoidance (boids, RVO and ORCA), flow fields for
  shared goals, spatial hashing for neighbour queries, formations, density limits from
  pedestrian research, level of detail for agents and animation, and instanced rendering, with
  Godot avoidance, Unreal Mass and Detour Crowd, and Unity Entities mappings. A script checks
  density, fit and the per-frame cost of neighbour queries. Use for crowds, armies, swarms,
  "agents bump into each other", "1000 units", city pedestrians. Not for single-agent paths
  (use pathfinding) or individual NPC decisions (use game-ai).
---

# Crowd simulation

Delivers many agents moving together without overlaps or frame drops: a crowd plan in
`docs/crowd.json` checked by `scripts/crowd_budget.py`, the avoidance model, a neighbour grid,
agent and animation LOD, and a stress test at the largest crowd.

## When to use

- Hundreds or thousands of moving agents: armies, zombie hordes, city pedestrians, stadiums,
  swarms of creatures, fish and birds.
- "Units push through each other", "they jam in doorways", "it slows down with 500 enemies",
  "formations break".

**Not this skill:** planning one agent's route (`pathfinding`); what each agent decides
(`game-ai`, `ai-behavior-trees-utility-ai`); Unity NavMesh agents (`unity-navmesh`); ECS
architecture itself (`ecs-architecture`).

## Inputs

1. Agent counts per scene, play area sizes, agent radius and speeds.
2. Goals: shared (all to the gate) or individual (wander the city).
3. `docs/performance.md`: CPU budget for AI and movement; `docs/platform.json`: weakest device.
4. `.forjia/decisions.json`. Choose the avoidance model and LOD tiers yourself and say what you
   chose; ask only the card below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and run the stress test of step 8 as a bot
scene instead of a person's playtest.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How should the crowd move? | Smooth flowing groups that never overlap (RVO-style) / Loose swarms that flock (boids, cheap) / Tight formations that hold shape (armies) | *Always*, at step 1 |

## Workflow

1. **Write `docs/crowd.json`** from `assets/crowd.json`: agents, play area, agent and
   neighbour radius, update rate tiers, measured nanoseconds per neighbour test, budget.
2. **Check**: `python scripts/crowd_budget.py docs/crowd.json`. Fix fit, density and cost
   problems before building.
3. **Neighbours**: uniform grid or spatial hash with cells about the neighbour radius; rebuild
   or update each tick; query only the 9 (2D) cells around an agent; cap neighbours at 6 to 10.
4. **Global direction**: flow field when many share a goal (`pathfinding`), otherwise each
   agent's path; agents steer toward the next point.
5. **Local avoidance**: boids (separation, alignment, cohesion) for swarms; RVO or ORCA velocity
   obstacles for pedestrians and units that must not overlap; formation slots with offsets
   for armies.
6. **LOD**: full update near the camera, every 2nd or 4th tick farther, simplified movement on
   the flow field only beyond that; animation LOD (lower rate, vertex animation textures,
   impostors).
7. **Render** with instancing (GPU instancing, multimesh, instanced static meshes) and
   vertex-animated crowds far away.
8. **Stress test** with the largest crowd through the narrowest choke point; log frame time,
   overlaps and stuck agents.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Pedestrian radius | 0.25 to 0.3 m | Common practice (shoulder width about 0.5 m) |
| Walking speed | 1.2 to 1.4 m/s | Fruin, *Pedestrian Planning and Design* |
| Comfortable density | Under 0.7 people/m² (Level of Service C or better) | Fruin walkway levels of service |
| Crush risk | Over 4 to 5 people/m² | Still, crowd safety research |
| Neighbours considered | 6 to 10 nearest | Common practice (RVO2 defaults use a max neighbour count) |
| Avoidance horizon | 1 to 2 s | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Boids or engine avoidance for up to about 100 agents. |
| indie | Checked plan, spatial hash, flow field for shared goals, simple LOD. |
| aa | RVO or ORCA, formations, animation LOD and vertex-animated crowds, jobs or ECS. |
| aaa | Engine crowd frameworks (Mass, Entities), thousands of agents with streaming, crowd reactions to events. |

## Review gate

- **Plan** (always): `python scripts/crowd_budget.py docs/crowd.json --json` exits 0.
- **Stress test** (indie and up): log from step 8 on the weakest device holds the frame budget,
  shows overlaps under 5 % of agents at any time, and no agent stuck for over 3 s.

## Gotchas

- Agents vibrate in a jam → avoidance fights the goal force each tick → RVO with a longer time
  horizon, or reduce goal force when blocked.
- Doors jam forever → symmetric avoidance (everyone yields) → a small side bias (keep right)
  and priority by distance to the goal.
- Frame drops with crowd size → all-pairs neighbour checks → spatial hash and a neighbour cap.
- Formation collapses on turns → slots fixed in world space → slots relative to the leader's
  facing, with catch-up speed.
- Crowd looks like clones → same speed and animation phase → vary speed by ±10 %, offset
  animation start, mix two or three meshes.
- Physics bodies for every agent → expensive and unstable → kinematic agents; physics only for
  a few near the player.

## Explain to the user

"Large groups now move as a crowd: each one keeps a little space, flows around the others
and shares one map of directions toward the goal. Far-away people are updated less often and
drawn cheaply, and a script plus a stress test proved the biggest crowd fits the frame."

## Resources

- `assets/crowd.json`: example crowd plan.
- `scripts/crowd_budget.py`: density, fit and neighbour-query cost with LOD tiers; run after
  changing counts, areas or tiers.
- `references/crowd-recipes.md`: read when writing boids, RVO or a spatial hash, or using
  Godot avoidance, Unreal Mass and Detour Crowd, or Unity Entities.

## Related skills

- `pathfinding`: routes and flow fields the crowd follows.
- `game-ai`: per-agent decisions.
- `ecs-architecture`: data layouts for thousands of agents.
- `strategy-rts`: armies and formations.
- `lod-hlod`, `performance-budgets`: rendering and CPU budgets.
- `decision-cards`: how every question here is asked.

## Sources

- Craig Reynolds, "Flocks, Herds, and Schools: A Distributed Behavioral Model", SIGGRAPH 1987.
- Jur van den Berg, Stephen Guy, Ming Lin, Dinesh Manocha, "Reciprocal n-Body Collision
  Avoidance" (ORCA), 2011; RVO2 library: https://gamma.cs.unc.edu/RVO2/
- John J. Fruin, *Pedestrian Planning and Design*, 1971 (walkway levels of service, speeds).
- G. Keith Still, *Introduction to Crowd Science*, CRC Press, 2014 (critical densities).
- Unreal Engine documentation, "MassEntity" and "Mass Avoidance"; Godot documentation, "Using
  NavigationAgents" (RVO avoidance).
- Last verified: 2026-12-19. `crowd_budget.py` is tested on fixtures.
