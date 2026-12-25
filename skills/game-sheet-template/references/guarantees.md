# Guarantee catalogue

Pick the rows that apply; rewrite each in the game's own words. Every guarantee names the
failure that must never happen and the test that tries to cause it.

## Every game

| Guarantee | Test that proves it |
|---|---|
| The game never crashes on any input sequence from supported devices | Scripted random input soak (seeded) for N minutes; exit code and log clean |
| Settings files that are missing, empty or edited by hand never crash the game; defaults are restored | Fixture corpus of broken settings loaded headless |
| Starting a new game after finishing or quitting one leaves no state behind | Test that plays, returns to menu, starts again and compares state |
| The game runs the same at 30, 60 and 144 fps (jump height, speeds, timers) | Gameplay test run at two fixed tick rates comparing results |

## Games with saves

| Guarantee | Test |
|---|---|
| No crash on tampered, truncated, empty or future-version saves | Corpus + fuzzing of the loader with a short timeout per input |
| An interrupted save never loses the previous save | Failure injected after each write step, then load |
| Save then load returns the same state | Round-trip property test over generated states |
| Every released save version still loads | One fixture per version, migrated in CI |
| A damaged save never affects other save slots | Corrupt one slot, load the others |

## Long sessions and open worlds

| Guarantee | Test |
|---|---|
| Memory stays within a declared margin after warm-up | Soak run with scene changes; memory sampled at start and end |
| Streaming never blocks the main thread longer than one frame budget | Frame-time capture along a traversal path; worst frame below budget |
| Loading threads never deadlock | Stress test loading and unloading the same cells repeatedly |
| Far from the origin, physics and rendering stay stable | Test at the world edge comparing results to the origin |

## Procedural generation

| Guarantee | Test |
|---|---|
| The same seed produces the same world on every supported OS | Hash of generated data compared across OSs in full CI |
| Extreme seeds (0, maximum, negative) generate a valid, completable world | Generator test over extreme seeds plus a reachability check |

## Online multiplayer

| Guarantee | Test |
|---|---|
| The server never trusts client-reported results (damage, position jumps, inventory) | Forged-message tests expecting rejection |
| Malformed or oversized packets never crash server or client | Packet fuzzing with limits |
| A disconnect at any moment never duplicates or loses items | Disconnect injected during trades and saves |
| Players on 150 ms latency and 2 % loss can still complete the core loop | Network simulation test (common practice values; set the game's own) |

## Mods and user content

| Guarantee | Test |
|---|---|
| A broken mod or level never prevents the base game from starting | Corrupt mod fixtures loaded at startup |
| User content cannot run code outside the sandbox the game allows | Attacker review plus fixtures embedding scripts |

## Performance and platforms

| Guarantee | Test |
|---|---|
| Worst 1 % frame time within budget on reference hardware in the benchmark scene | `perf_summary.py` over 10 runs on each reference machine |
| Every action answers within 3 frames of the press | A bot route with a `response` step per action (`forjia play run`) |
| Build size within `budgets.build_size_mb` | `forjia budget --build PATH` |
| Suspend and resume (handhelds, consoles, mobile) never loses progress | Manual test on device with numbered steps until automated |
