# Sessions and authority

Contents: session types; topologies; choosing by genre and scope; authority per system;
join-in-progress and disconnects.

## Session types

| Type | What it is | Design needs |
|---|---|---|
| Local (couch) | players share one machine: shared screen or split-screen | camera that fits everyone or split views, UI per player, drop-in controllers |
| Online co-op | friends play together over the internet | invites, join in progress, scaling difficulty by player count, host migration or save ownership |
| Online competitive | matches between strangers or ranked | matchmaking, fairness, anti-cheat, reconnect, short sessions |
| Persistent | a shared world that continues | servers always on, economies, moderation, live operations |
| Asynchronous | players affect each other without playing at the same time | leaderboards, ghosts, messages, turn-based play, trading |

Asynchronous and local multiplayer give a lot of the Fellowship aesthetic for a fraction of the
cost of real-time online play; consider them first at jam and small indie scope.

## Topologies

| Topology | How it works | Strengths | Weaknesses |
|---|---|---|---|
| Dedicated server | a server program owns the game; clients send inputs | fair, hard to cheat, scales to many players | hosting cost and operations |
| Listen server (host) | one player's game is the server | no hosting cost | host advantage, host leaving ends or migrates the session |
| Peer-to-peer lockstep | every machine simulates the same inputs in the same order | tiny bandwidth, many units (strategy games) | waits for the slowest peer; needs a deterministic simulation |
| Rollback | lockstep that predicts remote inputs and re-simulates when they arrive | feels local at moderate latency (fighting games) | deterministic simulation, re-simulation cost |
| Client-authoritative | each client owns its objects | trivial to build | anything competitive is cheatable |

## Choosing by genre and scope (common practice)

| Game | Indie | AA/AAA |
|---|---|---|
| Co-op action/adventure, 2–4 friends | host authority, relay for NAT | dedicated or host with validation |
| Competitive shooter or action | dedicated server (small) | dedicated, lag compensation, anti-cheat |
| Fighting game | rollback peer-to-peer | rollback with relay servers |
| RTS with many units | lockstep | lockstep with replay validation |
| Survival/crafting shared world | host or small dedicated | dedicated, persistent storage |
| Turn-based or card game | server authoritative, asynchronous ok | same, with ranked matchmaking |

## Authority per system

Assign each networked system separately in the table:

- **Movement**: server-authoritative with client prediction (competitive); client may own it in
  casual co-op if the server checks speed limits.
- **Hits and damage**: server decides, with lag compensation for aimed attacks.
- **Inventory, currency, progression**: always server (or host) authoritative; saved server-side for
  persistent games.
- **World state** (doors, pickups): server; clients predict cosmetic responses.
- **Cosmetics** (emotes, skins shown): client may choose, server checks ownership.
- **Chat**: server relays with rate limits and filters.

## Join-in-progress and disconnects

- Decide what a late joiner receives (full state snapshot) and where they spawn.
- On disconnect: pause (co-op), replace with AI, or keep the slot for reconnect for a short window
  (competitive).
- Host leaving: host migration or end the session with progress saved for everyone.
