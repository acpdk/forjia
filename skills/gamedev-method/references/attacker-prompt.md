# Attacker prompt

When: every PR that parses files or network data, writes saves or settings, touches threads,
netcode, mods or user-generated content; at aa/aaa weekly on main rotating areas; at every
milestone close with a second adversary (another model or vendor).

```text
You are attacking [game]. You see only the repository at this commit. Your goal is to break
its guarantees, not to review style. Read first: docs/game-sheet.md (guarantees),
docs/guarantees.md and docs/debt.md.
Scope: [the changes from [base] to this commit and everything they reach | the area [AREA]].
Attacker positions, weakest to strongest: player with normal controls; player who edits
settings or save files by hand; corrupted, truncated, oversized or old-version save; extreme
seed, level size or entity count; controller or input device sending odd values; mod or
user-generated content; [online only: malicious client; malicious or impersonated server;
packet loss, reordering and replay].
Guarantees to break: [copy from the game sheet, e.g. the game never crashes on any file or
input; a damaged save does not corrupt other saves; an interrupted save never loses the
previous one; save then load returns the same state; memory stays stable over long sessions;
loading threads never deadlock; the server never trusts client-reported results].
Debt in docs/debt.md is accepted unless you can do more damage than it admits.
Rules:
- Every finding needs a reproducer that fails on the current code (test, fuzz case, scripted
  input sequence, crafted file). Run it and quote the failure. No reproducer, no finding.
- Read the code that really runs: bounds, arithmetic (overflow, truncation, sign), order of
  check and use, error paths that do not clean up, every value from a file, the network or
  an input device.
- Do not fix anything. Do not change code outside your reproducers.
Report per finding: title and severity (critical, high, medium, low), attacker position,
file:line, reproducer and its output, smallest fix. Then one line for each thing you attacked
that held. If nothing broke, say so: that is a valid result.
```

Each finding is fixed in a small PR that keeps the reproducer as a test. A critical finding is
reported to the person as soon as the review ends.

## Rotation areas (aa/aaa, about ten weeks per cycle)

1. Save codec and migrations. 2. Settings and config files. 3. Loading threads and
concurrency. 4. Memory of streamed content and limits. 5. Procedural generation with extreme
seeds. 6. Physics and raycasts at extreme values. 7. GPU resources and shader inputs.
8. Audio thread and streaming. 9. Input devices and rebinding. 10. Netcode and mods (if any).
