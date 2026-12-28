# Browser and hosting

Contents: hidden tab; reload; changed network; server restart; transports; publishing; testing.

## Hidden tab

- `requestAnimationFrame` stops in a hidden tab. Chrome checks timers once per second, and once per
  minute after five minutes hidden and silent, unless the page has an open WebRTC connection.
- Never let a tab's loop be the only clock of the game. A server keeps time. Where a browser is the
  host, listen to `visibilitychange`, tell the others and choose: pause, or pass the host role.
- On return, take the newest state and drop the old steps: do not simulate minutes in one frame.
- Release held keys when the page is hidden or loses focus, or the player keeps walking.

## Reload

- Keep the reconnection token in `sessionStorage`: it survives a reload and belongs to one tab, so
  two tabs do not fight for one seat. A closed tab loses it, and a duplicated tab copies it: when the
  server refuses the token, join as a new player.
- The room id in the address brings the player back to the room even when the seat has expired.

## Changed network

- A phone that locks or goes from Wi-Fi to mobile data loses the socket, often without a close event.
  Trust the heartbeat, not the event.
- Retry with growing waits and a little randomness, so that all the players do not return at once
  after a failure. Show the state of the connection, and stop after a limit with a button.
- After a reconnect ask for the full state, not for the missed messages.

## Server restart

- Rooms in memory end. On the stop signal: refuse new rooms, tell the players, wait for the short
  ones, then exit. Save what must survive.
- Publish the server first, then the page. For a while old pages talk to the new server: that is why
  the version is checked on joining.

## Transports

| Transport | Good for | Limits |
|---|---|---|
| WebSocket | The default: turns, rooms, most live games | Ordered and complete, so one lost packet delays the ones behind it |
| WebRTC data channel | Browser to browser; `{ ordered: false, maxRetransmits: 0 }` drops late packets | Needs signalling, and TURN for some pairs |
| WebTransport | Packets without order to a server | Safari only since 26.4 (March 2026); needs HTTP/3 on the server; keep WebSocket as a fallback |

## Publishing

- **The page and the server are two things.** itch.io, GitHub Pages and other file hosts serve the
  page only. The server needs a host that runs a program (Colyseus) or Durable Objects (PartyServer).
- **A page on `https` can only open `wss`.** Behind a reverse proxy, pass the `Upgrade` and
  `Connection` headers, or the socket never opens.
- **Check the `Origin`** on the server against the addresses where the page is published. A portal can
  serve the game from another domain inside a frame: read the real origin there and add it. This stops
  other sites, not a program that writes its own headers.
- **Region:** put the server near the players and write its place in `docs/multiplayer.md`.
- **Money:** find the free allowance and what happens when it ends, set a spending limit where the
  host has one, and tell the person both in one sentence.

## Testing

- Use two browser contexts, not two tabs of one: contexts do not share storage.
- Give the server a port of its own in the test, start it there and stop it at the end.
- Add delay in the server or its library. Playwright's network emulation is not proof for sockets:
  measure the round trip in the test.
- To test a drop, close the socket from the page or stop the server; to test a hidden tab, open the
  game on a real browser and change tab, because headless pages stay visible.
- Rules are tested without a network: the shared module with a list of inputs, on both sides.
