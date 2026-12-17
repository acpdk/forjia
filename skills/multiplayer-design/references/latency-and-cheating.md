# Latency and cheating

Contents: latency hiding techniques; design that masks delay; what to test; the cheating
surface; social safety.

## Latency hiding techniques

From Gambetta's "Fast-Paced Multiplayer" series and common practice:

| Technique | What it does | Used for |
|---|---|---|
| Client-side prediction | the client applies its own inputs immediately and keeps them until the server confirms | the local player's movement and actions |
| Server reconciliation | when the server's state arrives, the client rewinds to it and re-applies unconfirmed inputs | correcting prediction without visible snaps |
| Entity interpolation | other players are shown slightly in the past, between two known server states | smooth remote characters |
| Lag compensation | the server rewinds other players to where the shooter saw them when checking a hit | aimed attacks, hitscan |
| Rollback | predict remote inputs, re-simulate when real inputs arrive | fighting games, frame-exact play |
| Input delay | delay local input by a few frames so remote inputs arrive in time | lockstep and rollback, combined |

Every technique moves the error somewhere: prediction can mispredict, interpolation shows others in
the past, lag compensation can hit a player who already reached cover. Choose where the error is
least noticed for each system.

## Design that masks delay

- **Windups**: an attack's anticipation (`combat-design`) gives the network time to agree before
  the hit lands; long enemy windups are both fair and latency-friendly.
- **Cosmetic-first feedback**: play the shot sound, muzzle flash and recoil locally at once; show
  confirmed damage (hit marker, numbers) when the server agrees.
- **Animations that cover a round trip**: opening a chest plays a lid animation while the server
  decides the loot.
- **Generous interaction volumes**: pickups and doors accept a slightly larger area so corrected
  positions still succeed.
- **Avoid designs that need frame-exact simultaneity** between remote players (tight co-op
  synchronised jumps) unless using rollback.

## What to test

- Simulated round trip 100–200 ms and 1–5 % packet loss on every test build (common practice).
- Asymmetric conditions: one player at 20 ms, one at 200 ms.
- Join in progress, disconnect and reconnect, host leaving.
- Clock drift over a long session.

## The cheating surface

List for each system what the client sends and what it receives:

- **Sends**: only inputs and requests ("I want to buy X"). The server validates: rate limits, speed
  and distance limits, cooldowns, ownership, line of sight.
- **Receives**: only what the player may perceive. Interest management stops wallhacks from
  reading positions of hidden enemies.
- **Economy**: duplication through race conditions or reconnects; make transactions atomic on the
  server.
- **Aim assistance and automation**: server-side statistics and replays at AA and above; a
  third-party anti-cheat service at AAA.
- **Local or co-op games**: cheating hurts only the cheater; prefer simplicity over validation.

## Social safety

- Mute and block per player; report with context (recent chat, match id).
- Text chat with filters; quick chat or pings as a non-verbal alternative (also an accessibility
  item).
- Voice chat optional and off by default for strangers in games for younger audiences.
- Party with friends; avoid forcing strangers into voice.
- Moderation process before launch for persistent or competitive games.
