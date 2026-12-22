# Sources of netcode-authoritative

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Valve, "Source Multiplayer Networking" (tick, snapshots, 100 ms interpolation, lag
  compensation, `sv_maxunlag`): https://developer.valvesoftware.com/wiki/Source_Multiplayer_Networking
- Gabriel Gambetta, "Fast-Paced Multiplayer" (prediction, reconciliation, interpolation, lag
  compensation): https://www.gabrielgambetta.com/client-server-game-architecture.html
- Glenn Fiedler, "Networked Physics" and "Snapshot Compression": https://gafferongames.com/
- Yahn Bernier, "Latency Compensating Methods in Client/Server In-game Protocol Design and
  Optimization", GDC 2001.
- Tick, redundancy, payload and test numbers marked common practice have no single source.
- Last verified: 2026-12-19. `net_budget.py` is tested on fixtures.
