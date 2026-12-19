---
name: netcode-authoritative
description: >
  Builds server-authoritative netcode for action games: fixed server tick, input commands with
  sequence numbers, client-side prediction with server reconciliation, entity interpolation
  from a snapshot buffer, lag compensation by rewinding hitboxes, delta and priority snapshots
  within the MTU and bandwidth. Checks the tick, buffer and bandwidth plan with a script. Use
  for "movement rubber-bands", "shots don't register", "players teleport", dedicated servers
  or anti-cheat by authority. Not for choosing the session and authority model (use
  multiplayer-design) or peer-to-peer rollback (use rollback-netcode).
---

# Server-authoritative netcode

Delivers the netcode plan and its implementation for a game where the server owns the truth:
`docs/netcode.json` checked by `scripts/net_budget.py`, a prediction and reconciliation loop
for the local player, an interpolation buffer for everyone else, rewind-based hit checks, and a
test run under simulated latency and loss. The player should feel no delay on their own moves
and see others move smoothly, while the server stays the only judge.

## When to use

- `docs/multiplayer.md` (`multiplayer-design`) gives a system to a dedicated server or host.
- "My character snaps back", "other players stutter or teleport", "I hit him on my screen but
  it didn't count", "the server can't keep up", "it uses too much bandwidth".
- Moving a working LAN prototype to the internet.

**Not this skill:** session type, authority per system and the cheating surface
(`multiplayer-design`); peer-to-peer rollback for fighting and sports games (`rollback-netcode`);
lockstep and bit-exact simulation (`deterministic-simulation`); engine replication APIs
(`godot-multiplayer`, `roblox-networking`, `engine-unity`, `engine-unreal`).

## Inputs

1. `docs/multiplayer.md` and `.forjia/decisions.json`: which systems the server owns, player
   count, PvP or co-op.
2. `game.yaml`: engine, platforms (phones mean mobile networks: more jitter and loss).
3. The movement and combat code: what the player controls and what can hit.
4. Decide tick rate, buffer sizes, serialisation and the test setup yourself and say what you
   chose. Ask only the cards below.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and
always a free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the
recommended option, record it with `"auto": true`, and have a bot client run the latency test
in step 9 instead of a person.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Who gets the benefit of the doubt on a close hit? | The shooter, within a rewind limit (hits feel fair to the attacker) / The target (fewer "shot behind cover" deaths, harder to hit) / Projectiles only, no rewind (simplest, needs leading) | At step 6, PvP with hitscan or fast melee |
| Players far away: how far do we support? | Same region, up to about 150 ms round trip / Worldwide, up to about 250 ms with a visible ping warning / LAN and local only | At step 1, when the server region plan is not recorded |

## Workflow

1. **Write `docs/netcode.json`** from `assets/netcode.json`: tick, snapshot and input rates,
   worst round trip, jitter and loss, interpolation delay, rewind limit, entities in view,
   bytes per entity, MTU and the per-client bandwidth budget.
2. **Check the plan**: `python scripts/net_budget.py docs/netcode.json`. Fix every problem
   before writing code; numbers that fail here fail on the internet.
3. **Fixed tick on the server.** Simulation runs at `tick_hz` with an accumulator, never at
   frame rate. The client runs the same step for its own player.
4. **Inputs, not positions.** The client sends input commands (buttons, aim, the tick they are
   for, a sequence number) and repeats the last 2 to 3 unacknowledged ones in every packet so
   a lost packet loses nothing. The server validates each command (rate, ranges, cooldowns).
5. **Predict and reconcile** the local player: apply each input locally at once and keep it
   in a ring buffer; when a snapshot arrives with the last processed sequence number, reset to
   the server state, drop acknowledged inputs and re-apply the rest. Smooth small corrections
   over 100 ms instead of snapping; snap above a threshold (teleports).
6. **Interpolate everyone else** between the two snapshots around `now - interp_delay`; keep
   at least three snapshots buffered. Extrapolate at most one snapshot interval, then hold.
7. **Lag compensation** for hitscan and fast melee: keep a history of hitbox positions per
   tick for `lag_comp_max_ms`; for a shot, rewind to the tick the shooter saw (their command
   tick minus their interpolation delay), test, restore. Clamp to the limit.
8. **Snapshots within budget**: delta against the last acknowledged snapshot, quantise
   (positions to centimetres, angles to 16 bits), send near and relevant entities more often
   (priority accumulator), stay under the MTU.
9. **Test under bad networks**: two clients and a server with simulated 100 to 200 ms round
   trip, 20 ms jitter and 2 % loss (`references/netcode-recipes.md` lists the tools per
   platform and engine). Record corrections per minute and rejected hits in `docs/netcode.md`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Server tick | 30 Hz co-op, 60 Hz competitive shooters | Common practice; Source engine games ship 64 ticks |
| Snapshot rate | Half the tick or equal | Common practice |
| Interpolation delay | At least two snapshot intervals plus jitter (100 ms at 20 snapshots/s) | Valve, Source Multiplayer Networking |
| Lag compensation cap | 200 to 250 ms of rewind; Source caps at 1 s | Common practice; Valve `sv_maxunlag` |
| Redundant inputs per packet | Last 3 commands | Common practice (Gambetta, Fiedler) |
| Payload size | 1,200 bytes or less per packet | Common practice: below typical internet path MTU |
| Correction smoothing | Blend over about 100 ms; snap above 2 m | Common practice |
| Test network | 150 ms RTT, 20 ms jitter, 2 % loss | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Engine replication with client-predicted movement only; tested once at 100 ms. |
| indie | Prediction and reconciliation, interpolation buffer, checked plan, bad-network test per release. |
| aa | Lag compensation, delta snapshots with priorities, server validation of every command, bot clients in CI under simulated loss. |
| aaa | Per-region capacity tests, interest management, replay of server ticks for disputes, telemetry on corrections and rejected hits. |

## Review gate

- **Plan** (always): `python scripts/net_budget.py docs/netcode.json --json` exits 0.
- **Bad network** (indie and up): a log from the step 9 run with two clients shows no
  correction larger than the snap threshold during normal movement and fewer than one visible
  correction per minute; the run's settings are named in `docs/netcode.md`.
- **Authority** (always): a test client that sends an illegal command (too fast, out of
  range, cooldown ignored) is rejected by the server; the test is in the repository.
- **Hits** (PvP): with the rewind on, a scripted shot at a moving target at 150 ms round trip
  registers; with it off, the same shot misses.

## Gotchas

- Local player snaps back every few seconds → client and server step differ (frame-rate
  movement, different delta, unsynced physics) → run the same fixed step on both; compare
  the predicted and server state in a log.
- Remote players stutter → interpolation delay shorter than two snapshot intervals, or
  rendering at the latest snapshot → buffer three, render at `now - interp_delay`.
- "I got shot behind the wall" → rewind window too long → cap it, and prefer the target
  above the cap.
- Bandwidth explodes with players → full state to everyone every tick → delta compression,
  quantisation and relevance.
- Trusting client positions or hit claims → teleport and aimbot hacks → send inputs; the
  server simulates and judges.
- Physics objects predicted on clients fight the server → only predict what the local player
  controls; interpolate the rest.
- Testing only on localhost → every bug hides at 0 ms → always test with simulated latency.

## Explain to the user

"Your game now trusts only the server, so cheaters can't move faster or claim fake hits. Your
own character still responds instantly because your computer predicts the move and quietly
corrects it, and other players move smoothly because we show them a tenth of a second in the
past. I tested it with a simulated slow connection."

## Resources

- `assets/netcode.json`: the plan file to copy to `docs/netcode.json`.
- `scripts/net_budget.py`: checks interpolation, rewind, packet size and bandwidth; run after
  every change to the plan.
- `references/netcode-recipes.md`: read when writing the prediction loop, the rewind, the
  snapshot encoder or setting up the bad-network test per engine.

## Related skills

- `multiplayer-design`: session type, authority per system, cheating surface.
- `rollback-netcode`: peer-to-peer rollback for fighting and sports games.
- `deterministic-simulation`: lockstep and checksums.
- `godot-multiplayer`, `roblox-networking`, `engine-unity`, `engine-unreal`: replication APIs.
- `fps-shooter`, `combat-design`: hit rules that the rewind serves.
- `decision-cards`: how every question here is asked.

## Sources

- Valve, "Source Multiplayer Networking" (tick, snapshots, 100 ms interpolation, lag
  compensation, `sv_maxunlag`): https://developer.valvesoftware.com/wiki/Source_Multiplayer_Networking
- Gabriel Gambetta, "Fast-Paced Multiplayer" (prediction, reconciliation, interpolation, lag
  compensation): https://www.gabrielgambetta.com/client-server-game-architecture.html
- Glenn Fiedler, "Networked Physics" and "Snapshot Compression": https://gafferongames.com/
- Yahn Bernier, "Latency Compensating Methods in Client/Server In-game Protocol Design and
  Optimization", GDC 2001.
- Tick, redundancy, payload and test numbers marked common practice have no single source.
- Last verified: 2026-12-19. `net_budget.py` is tested on fixtures.
