# Sources of web-multiplayer

Where the facts in `SKILL.md` and the references come from. Read only to check or update one.

- Versions, dates and licences: npm registry, 2026-12-28.
- Colyseus: https://colyseus.io/blog/colyseus-018-is-here/ (0.18, SDK rename, `client.id`),
  https://docs.colyseus.io/netcode/client-prediction, https://docs.colyseus.io/netcode/server-input,
  https://docs.colyseus.io/room/reconnection, https://docs.colyseus.io/state/view,
  https://docs.colyseus.io/server/transport/ws, https://docs.colyseus.io/deployment
- PartyKit's README note on where development goes: https://github.com/partykit/partykit
- PartyServer: README of the package, https://github.com/cloudflare/partykit
- Durable Objects prices and limits: https://developers.cloudflare.com/durable-objects/platform/pricing
- Trystero: https://github.com/dmotz/trystero and its `docs/troubleshooting.md` (TURN share)
- boardgame.io's change of maintainers: https://github.com/boardgameio/boardgame.io/issues/1236
- Timers in hidden tabs: https://developer.chrome.com/blog/timer-throttling-in-chrome-88
- WebTransport support: https://caniuse.com/webtransport

What was run on 2026-12-28, on one computer:

- Colyseus 0.18.12 with `@colyseus/sdk` 0.18.11: two headless Chromium contexts and a Vite build at
  75 ms round trip. The own move showed on the next frame, the server's answer about 0.17 s
  later, with no step back; an input of 50 was clamped to 1; a `.view()` field reached only its
  owner; a closed socket and a reloaded page returned to their seat. A socket closed in the first 5 s was not retried.
- PartyServer 0.5.10 with `wrangler dev` 4.177: two clients in one room, one broadcast.
- boardgame.io 0.50.2: a match of two over its server; a move out of turn was refused and
  the `secret` field did not reach the clients. `npm audit` on it and on the fork.
- Not run: Trystero, TURN, WebTransport, any public host, and hibernation. Those lines come from the
  documentation.
- Last verified: 2026-12-28.
