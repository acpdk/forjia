---
name: multiplayer-design
description: >
  Designs the player-facing side of multiplayer before any netcode: session type (local,
  co-op, competitive, persistent, asynchronous), the authority model per system (dedicated
  server, host, client, lockstep, rollback), latency hiding as a design tool (prediction,
  interpolation, lag compensation, windups that mask delay), the cheating surface and social
  safety. Writes a per-system table a script checks, then hands netcode to the engine skills.
  Use for co-op, PvP, "how do we add online", lag complaints or cheating. Not for implementing
  replication or RPCs (use the engine skill).
---

# Multiplayer design

Deliver a multiplayer design that the netcode can implement without guessing: the session
structure, who is authoritative for each system, how each latency-sensitive action hides delay,
what the client is trusted with and how that trust is checked, and how players are protected from
each other. A script checks the per-system table; the engine skill builds it.

## When to use

- `game.yaml` has `multiplayer: local` or `online`, or the user wants to add co-op or PvP.
- Choosing between dedicated servers, player hosting, peer-to-peer, lockstep or rollback.
- Players report lag, rubber-banding, "I hit him on my screen", desync or cheating.
- Designing matchmaking, parties, voice and text chat, reporting.

**Not this skill:** replication, RPCs, network APIs and transport (`godot-multiplayer`,
`roblox-networking`, or the engine skill in `game.yaml` such as `engine-unity`); server hosting and
operations; shared economies' numbers (`economy-and-balancing`, using the authority chosen here);
split-screen camera rigs (`camera-systems` upstream).

## Inputs

- `game.yaml` (`multiplayer`, `genre`, `scope`, `targets`) and `docs/design.md` (Fellowship
  aesthetic, pillars).
- `.forjia/decisions.json`: read it first; ask only the cards in Decision points not recorded
  there. Decide topology, authority and latency techniques yourself and explain the trade-off in
  one sentence.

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
| Who plays together? | friends on one screen (couch, cheapest) / friends online / strangers online through matchmaking (needs servers and moderation) | *Always*, before step 1 |
| Together or against each other? | cooperative: one team against the game / competitive: players against players (needs fairness and anti-cheat) / both modes (twice the design and testing) | *Always*, before step 1 |
| How many players in one game? | 2–4 / 2 (simplest) / more than 4 (more server and testing cost) | before step 1 |
| Will you pay for servers? | no: one player hosts (free, the host has an edge, fine among friends) / yes, monthly cost for fair matches with strangers | *Always*, before step 2, for online play |
| How can players talk to each other? | text and quick chat, with mute, block and report / voice optional plus text / no chat, only emotes or pings (safest for children) | before step 6, for online play |

## Workflow

1. **Choose the session type** from the who, together and how-many cards (Decision points): local
   (couch, split-screen or shared screen), online co-op, online competitive (matches), persistent
   (shared world), asynchronous (turns, ghosts, leaderboards). See [sessions and
   authority](references/sessions-and-authority.md).
2. **Choose the topology** from session type, the servers card and genre: dedicated server, listen
   server (one player hosts), peer-to-peer lockstep, or rollback (fighting games). Prefer the
   simplest that meets fairness needs: co-op among friends tolerates host authority; ranked play
   needs a server.
3. **List every networked system** (movement, combat hits, inventory, economy, doors and world
   state, chat, cosmetics) and give each an authority.
4. **Design latency hiding per latency-sensitive system**: client-side prediction for the player's
   own movement, interpolation for others, lag compensation for hits, rollback for frame-exact
   games, and design tools such as windups, cosmetic-first effects and animations that cover a
   round trip. See [latency and cheating](references/latency-and-cheating.md).
5. **Map the cheating surface**: everything the client sends and everything the client can see.
   Trust inputs, not outcomes; never send hidden information (enemy positions behind walls) the
   player should not have.
6. **Design social safety** with the chat card: mute, block, report, text chat with filters, voice
   optional, party with friends, no forced voice; for children's audiences, stricter defaults.
7. **Write the table** from [the template](assets/net-systems.csv) to `docs/net-systems.csv` and run
   `python scripts/check_net_design.py docs/net-systems.csv`.
8. **Hand off** to the engine's networking skill with the table and the session design; ask for a
   lag simulator (100–200 ms, packet loss) in the test build.
9. **Test under bad conditions**: two clients with simulated latency and loss
   (`forjia engine run` on both, `forjia engine logs`), then `playtesting` with remote players.

## Defaults

| Item | Default | Source |
|---|---|---|
| Authority | server-authoritative for anything that affects other players or progression | Gambetta, Fast-Paced Multiplayer |
| Own movement | client-side prediction with server reconciliation | Gambetta |
| Other players | entity interpolation (shown slightly in the past) | Gambetta |
| Hits in shooters | server-side lag compensation, with a capped rewind window | Gambetta; Valve developer wiki |
| Fighting games | rollback netcode with small input delay | GGPO; common practice |
| Client trust | inputs, never results (damage, position, currency) | common practice |
| Hidden information | never sent to clients that should not see it | common practice |
| Test conditions | simulated 100–200 ms round trip and packet loss | common practice |
| Couch co-op | shared screen or split-screen first; online added later only if scope allows | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Local multiplayer only (shared screen); online only with an engine template and two players. |
| indie | Co-op with host authority or a small dedicated server; table checked; lag simulator in tests; friends-only matchmaking via the platform. |
| aa | Dedicated servers for competitive modes, lag compensation, anti-cheat basics (server validation, rate limits), reporting tools, telemetry of latency and desync. |
| aaa | Network team, server fleet, anti-cheat service, replay and spectator systems, matchmaking by skill and region, live operations and moderation. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Design consistent | `python scripts/check_net_design.py docs/net-systems.csv --json` | exit 0: authority set, delay hidden where sensitive, every trusted value checked |
| Works under lag | two-client run with a lag simulator, `forjia engine logs` | no desync errors; captures of both clients show consistent state |
| Feels fair under lag | `playtesting` issue log from remote sessions | no open severity 3–4 issue of type "hit on my screen didn't count" or rubber-banding |

## Gotchas

- **Client says "I hit" or "I have 500 gold"** → trivially cheated → client sends inputs; the server
  decides outcomes.
- **Adding online late** → every system must be rewritten → decide authority before gameplay code.
- **Lockstep for an action game over the internet** → everyone waits for the slowest → prediction
  and interpolation, or rollback for frame-exact genres.
- **Sending all enemy positions** → wallhacks read them → send only what the player may perceive.
- **Testing on localhost only** → zero latency hides every problem → always test with simulated lag.
- **Host advantage in ranked play** → the host has zero latency and full control → dedicated server.
- **Hit-stop that freezes the shared simulation** → everyone stutters → local presentation only (`game-feel`).
- **Voice chat required** → excludes and exposes players → text and quick chat alternatives, mute,
  report (`accessibility`).
- **"What kind of multiplayer?" as an open question** → a non-expert stalls → ask a card with
  concrete options and what each costs, plus "Other".
- **Rewinding too far for lag compensation** → victims die behind cover → cap the rewind window.

## Explain to the user

"I decided who is in charge of each part of the game online: the server decides anything that
affects other players, so cheating is hard, while your own movement responds instantly on your
screen and is corrected quietly if needed. Attacks have short wind-ups that also hide network delay.
We'll test with fake lag from the start, because problems that only appear online are expensive to
fix late."

## Resources

- [Sessions and authority](references/sessions-and-authority.md): read at steps 1–3 for session
  types, topologies and a choice table by genre and scope.
- [Latency and cheating](references/latency-and-cheating.md): read at steps 4–6 for the hiding
  techniques, design tricks that mask delay, the cheating surface and social safety.
- [Net systems table](assets/net-systems.csv): copy at step 7.
- `scripts/check_net_design.py`: run at step 7. `--help`, `--json`; exit 0 pass, 1 problems,
  2 bad input.

## Related skills

- Engine networking skills (`godot-multiplayer`, `roblox-networking` upstream; Unity and Unreal
  networking through `engine-unity` and `engine-unreal`): implementation.
- `combat-design`: windups that double as latency masks; lag-compensated hits.
- `economy-and-balancing`: server-authoritative economies and trading.
- `game-feel`: local-only hit-stop and cosmetic-first feedback.
- `accessibility`: chat alternatives and communication options.
- `playtesting`: remote sessions under real latency.
- `netcode-authoritative`, `rollback-netcode`, `deterministic-simulation`: building the model
  chosen here (server authority with prediction, rollback, or lockstep).
- `decision-cards`: how every question here is asked.

## Sources

- Gambetta, G. "Fast-Paced Multiplayer" (client-server architecture, client-side prediction and
  server reconciliation, entity interpolation, lag compensation):
  https://www.gabrielgambetta.com/client-server-game-architecture.html
- Valve Developer Community, "Source Multiplayer Networking":
  https://developer.valvesoftware.com/wiki/Source_Multiplayer_Networking
- GGPO rollback networking SDK: https://www.ggpo.net/
- Last verified: 2026-12-17 (the Valve page could not be fetched on that date; cited for concepts only).
