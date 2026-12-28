---
name: web-multiplayer
description: >
  Builds online play for a game that runs in the browser: picks the library by what the game sends
  (Colyseus for live rooms, PartyServer for turns and light rooms, Trystero for friends with no
  server), puts the server outside the page, joins by link, survives a reload, a hidden tab and a
  lost connection, and tests two browsers under delay. Use for "make my web game multiplayer",
  "play with friends by a link", Colyseus, PartyKit, boardgame.io, WebSocket or WebRTC. Not for
  who owns each system (use multiplayer-design) or netcode theory (use netcode-authoritative).
---

# Online play in the browser

Delivers online play for a web game: one library chosen for a stated reason, a server that lives
outside the page, one rules module that client and server share, rooms joined by a link, and a
recorded run of two browsers under delay. The library carries messages; it decides nothing about
what the game is.

## When to use

- `game.yaml` has `multiplayer: online` and the game runs in a browser (three.js or any other
  JavaScript engine).
- "Play with friends by a link", "add rooms", "which library for multiplayer?".
- Colyseus, PartyKit, PartyServer, boardgame.io, Trystero, WebSocket, WebRTC or WebTransport is
  named, or the project already has one of them.
- It works on this computer and fails once published.

**Not this skill:** session type, authority per system, chat and safety (`multiplayer-design`,
first); prediction, rewind and bandwidth in general (`netcode-authoritative`); frame-exact
peer-to-peer play (`rollback-netcode`); lockstep (`deterministic-simulation`); Godot's own
network nodes (`godot-multiplayer`).

## Inputs

- `docs/multiplayer.md` and `docs/net-systems.csv` (`multiplayer-design`): players per room, who
  decides each system, and whether the person pays for a server.
- `package.json`: keep a network library the project already has, unless a row of
  [the library notes](references/libraries.md) says to leave it.
- `.forjia/decisions.json`. Choose library, transport, folders and rates yourself and say why in
  one sentence.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person. Whether to pay for a server is a card of `multiplayer-design`.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How do players get into the same game? | A link or short code to send to friends (nobody waits for strangers) / a button that joins any open game (needs enough people online at once) / both | At step 4, when the design does not say it |
| Someone loses the connection in the middle of a game: what happens? | Their place is kept for a short time and the game goes on / the game pauses for everyone until they return / they are out at once | At step 5 |

## Pick the library

Take the first row that is true. Versions, licences, costs and what was tested are in
[the library notes](references/libraries.md).

| The game | Library | What you take on |
|---|---|---|
| Things move live and a server must decide | Colyseus | A Node.js process that is always on |
| Turns, or a few messages per second, and a server must decide | PartyServer on Cloudflare Durable Objects; Colyseus if the project already has a Node.js server | A Cloudflare account; rules, checks and saved state are your code |
| Friends only, cheating does not matter, no server wanted | Trystero (WebRTC between browsers) | Some pairs cannot connect without a TURN relay; one browser is the host |
| Frame-exact duel | A WebRTC data channel under `rollback-netcode` | Matchmaking, and TURN for the pairs that need it |

- **Not the `partykit` package** in a new project: development moved to `partyserver`.
- **Not `boardgame.io`** in a new project until npm has a release newer than 0.50.2 (November
  2022). A project that already uses it can stay; the notes say what to check.
- Scores or ghosts of other players, with nobody online at the same time, need an HTTP service
  and none of these.

## Workflow

1. **Check the versions** in the registry (`npm view <package> version time.modified license`)
   against the library notes. A new minor version of a 0.x library can break its API: read its
   migration page and pin with `~`.
2. **Separate the rules from the picture.** One module with no DOM, no renderer and no clock takes
   `(state, input, dt)`. The browser and the server import the same file. With no such module,
   write it first: every later step depends on it.
3. **Put the server in `server/`, outside `src/`**, with its own `package.json`. `src/` is the
   page: one import from it is enough to publish a server file, with its secrets, to every player.
   The shared rules stay in `src/net/`; bundle the server so that it
   carries them.
4. **Join by link.** Put the room id in the page address and read it on load. The entry card
   decides what the first screen offers. A room that is full, finished or unknown shows a message
   and a way out, never an endless wait.
5. **Handle the browser's four breaks:** a reload, a hidden tab, a changed network and a server
   restart. Read [browser and hosting](references/browser-and-hosting.md) before writing this
   step; it has the rule for each one.
6. **Send inputs, not results**, and check each one on the server: type, range, whose turn it is
   and how often it comes. Send each player only what that player may know: anything in the shared
   state can be read in the browser's tools.
7. **Smooth the motion** in live games: predict the player's own body, show the others slightly
   in the past. Colyseus 0.18 has both; with another library, follow `netcode-authoritative`.
8. **Read the server address from the build** (`import.meta.env.VITE_<name>`), `https` or `wss` in
   production. The client sends its protocol version when it joins; the server refuses another
   version with a message that asks for a reload.
9. **Keep the game open without the server.** The page loads, says that online play is not
   available and still offers whatever works offline.
10. **Test** as in the review gate, then publish the server before the page. Creating a hosting
    account or a paid plan is the person's step (`account-services`); never put its key in the
    page or in the repository.

## Defaults

| Item | Default | Source |
|---|---|---|
| Transport | WebSocket; change only after measuring a problem that lost packets cause | common practice |
| Server step in live games | 30 per second | `netcode-authoritative` |
| Others shown in the past | 100 ms | Colyseus documentation, client prediction |
| Seat kept after a drop | 30 s | Colyseus documentation, reconnection |
| Largest client message | 4 KB (Colyseus's default); set a limit of your own elsewhere | Colyseus documentation, WebSocket transport |
| Delay in tests | 150 ms round trip | `netcode-authoritative` |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One room type, join by link, two players, a reconnect or a clear end. |
| indie | Reload and drop return to the same seat, version check, server tests in CI, one region. |
| aa | Several processes or regions, rate limits, logs of refused inputs, load test with clients that send a fixed script of messages (`playthrough-bot`, Gotchas). |
| aaa | A dedicated team and server fleet; review whether a browser library still fits. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Two browsers share a game | A Playwright test with two browser contexts, one opening the other's link, at 150 ms round trip | Both read the same state after the same inputs; captures of both; no console error |
| Breaks | The same test closes the socket, then reloads one page | The player returns to the same seat, or gets the message the design chose |
| Server decides | A test client sends an input out of range, out of turn and too often | State unchanged or clamped; the server stays up |
| Nothing leaks | The state one client receives, printed by the test; a search of `dist/` for a string that only the server has | No field of another player that should be hidden; no match in `dist/` |
| Published | The test against the public address over `https` | Joins; no mixed-content or origin error |

## Gotchas

- **Works locally, fails when published** → the page is `https` and the server address is `ws://`,
  or the host serves only files → use `wss` and run the server on a host that runs programs.
- **The game freezes for everyone when one player changes tab** → that browser was the host and its
  frame loop stopped → a server decides, or the game says that the host is away.
- **Rooms vanish at each update of the server** → state lives in memory → warn the players and let
  rooms finish, or save the state.
- **A PartyServer room forgets everything after a quiet minute** → it hibernated and class fields
  were lost → write state to `this.ctx.storage` and load it in `onStart`.
- **The player jumps back while moving** → client and server do not run the same step → share the
  rules module and the fixed `dt`.
- **An opponent's hidden information appears in the browser's tools** → the whole state is sent and
  only the drawing hides it → filter on the server.
- **Colyseus code from memory fails** → `colyseus.js` stopped at 0.16 and `client.id` is gone → use
  `@colyseus/sdk` with the same minor version as the server, and `sessionId`.
- **A game loop inside a Durable Object** → it never sleeps and is billed all the time → keep that
  row for turns and light rooms.

## Resources

- [Library notes](references/libraries.md): read at "Pick the library" and step 1, and before
  keeping or leaving a library the project already has.
- [Browser and hosting](references/browser-and-hosting.md): read at steps 5, 8 and 10.
- `references/skill-sources.md`: where the facts come from; only to check or update one.

## Related skills

- `web-game-playtest`: real input in a browser test. `privacy-policy`: names, chat and IP
  addresses are personal data once there is a server.
