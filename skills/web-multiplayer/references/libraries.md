# Library notes

State on 2026-12-28. Check the registry again before installing: these projects move fast.

Contents: summary; Colyseus; PartyServer; Trystero; boardgame.io; own WebSocket server.

## Summary

| Library | Version, date | Licence | State |
|---|---|---|---|
| `colyseus`, `@colyseus/sdk` | 0.18.12 (2026-11-07), 0.18.11 (2026-12-27) | MIT | Active; its author calls 0.18 the last release before 1.0 |
| `partyserver`, `partysocket` | 0.5.10 (2026-08-03), 1.3.0 (2026-06-23) | ISC, MIT | Active, in Cloudflare's repository |
| `partykit` | 0.0.115 (2025-05-21) | MIT | Its README sends development to `cloudflare/partykit`, where PartyServer lives |
| `trystero` | 0.27.0 (2026-11-11) | MIT | Active; 0.27 changed the API |
| `boardgame.io` | 0.50.2 (2022-11-10) | MIT | New maintainers since July 2026, no npm release from them yet |

## Colyseus

- **Gives:** rooms, matchmaking, state sent as differences, reconnection, and since 0.18 input
  handling, prediction, interpolation and rewind for hits.
- **Needs:** Node.js 22 or newer on a host that keeps a process running. Self-hosting is free;
  Colyseus Cloud is the paid option.
- **Size:** a page with the SDK, prediction and the state definitions was 71 KB with gzip in a
  Vite build.
- **Names in 0.18:** server `defineServer`, `defineRoom`, `Room`; state `schema` and `t` from
  `@colyseus/schema`; client `Client` and `Predict` from `@colyseus/sdk`.
- **Live movement:** the server declares `this.defineInput(<schema>, { sanitize })` and
  `this.setFixedTimestep(step, 30)`. The client uses `room.input()`, one `predict.tick(now)` per
  frame, one `input.send()` for each step it returns, and `predict.reconciler` with the shared rule
  and `ctx.dt`. Read the exact signatures in the
  [netcode documentation](https://docs.colyseus.io/netcode) of the installed version.
- **`sanitize` clamps ranges; it does not reject and it does not limit frequency.** Rules of the
  game (whose turn, enough ammunition) are your code. `maxMessagesPerSecond` limits frequency.
- **Hidden data:** mark the field with `.view()` and give each client a `StateView`. A client
  without a view receives everything, so set `client.view` in `onJoin` for every client.
- **Reconnection:** `allowReconnection(client, seconds)` in `onDrop` keeps the seat. The SDK
  retries by itself only when the room has been up for 5 s. After a page reload it does not: keep
  `room.reconnectionToken` in `sessionStorage`, renew it after each reconnect and call
  `client.reconnect(token)`.
- **Delay in tests:** `COLYSEUS_LATENCY=150` (round trip, in ms) or `server.simulateLatency(150)`,
  never in production.
- **Limits:** 63 fields per schema; client messages over 4 KB are refused by default.
- **Several processes** need a shared presence and driver (Redis). Do not use PM2's cluster mode.

## PartyServer

- **Gives:** one named object per room, connection hooks, `broadcast` and a client that reconnects
  (`partysocket`). It has no state sync, prediction or rules for turns: that is your code.
- **Needs:** a Cloudflare account to publish. `wrangler dev` runs it on the computer without one.
  The Durable Object binding and its migration (`new_sqlite_classes`) are written by hand in
  `wrangler.jsonc`.
- **Address:** `/parties/<binding in kebab-case>/<room>`, answered by `routePartykitRequest`.
- **Hibernation:** `static options = { hibernate: true }`. A quiet room then costs no time, and its
  class fields are lost: save with `this.ctx.storage`, load in `onStart`. A connection's own state
  holds up to 2 KB.
- **Free plan of Durable Objects, per day:** 100,000 requests, where 20 incoming messages count as
  one, and 13,000 GB-s. That is 2 million messages: about 18 hours of one player who sends 30 per
  second, which is why live movement goes to Colyseus. At 128 MB per object, the time is about 28
  hours of one room that never sleeps. Outgoing messages are free.

## Trystero

- **Gives:** browsers that find each other through public relays and then talk directly over WebRTC,
  encrypted. No server of your own.
- **Costs:** its documentation says that 10 to 15 % of connections block a direct path; those need
  a TURN relay (`turnConfig`), which is a service with short-lived credentials made on a server.
- **One browser is the host** and decides; if it leaves, the game ends or another one takes the full
  state. The host can cheat, and players can learn each other's IP address: friends only.
- **Public relays can be slow or down.** Show "looking for players" with a time limit.

## boardgame.io

- **Gives:** turns, phases, hidden state (`playerView`), a lobby and a server for board and card
  games. Its design fits them well; the release is the problem.
- **State:** `npm audit` of a clean install of 0.50.2 on 2026-12-28 reported 11 vulnerabilities, 5
  of them high, in old server packages. In the repository, two maintainers joined in July 2026 and
  want a beta.
- **A fork**, `@lean-poker/boardgame.io` 0.50.4 (2026-05-17, MIT), has updated packages and no
  known vulnerability on that date. One of the new maintainers publishes it. It is a stopgap.
- **In a project that has it:** keep it, run `npm audit`, and move the server to the fork or to the
  next official release. Do not rewrite a working game only because of its age.

## Own WebSocket server

Use `ws` or Socket.IO only when the project already has such a server or needs one kind of message.
Rooms, reconnection, limits and state differences are then your code and your tests.
