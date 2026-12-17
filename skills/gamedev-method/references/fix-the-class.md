# Fix the class

## Protocol

1. Reproduce on current main with a failing test. No reproducer, no fix.
2. Search PRs, threads and `docs/debt.md` for the same symptom text.
3. Root cause: ask "why" until you reach something changeable. "A missing `if`" is not a cause;
   "every system checks this value by hand" is.
4. Name the class (table below).
5. One line: why the method let it through (which check did not exist or did not run).
6. Class defence, strongest cheap one first: impossible by design → automatic check → mandatory
   pattern the audit checks → written rule. A test of the single case is not a class defence.
7. Search the codebase for the same pattern; fix it or record it.
8. Record the lesson (date, class, cause, defence, where it lives) in the game's lessons file.
9. Apply the same day. Adding rules and checks needs no permission; removing or relaxing one,
   or changing a pillar or format, does.

## Game bug classes

| Class | Typical example | Class defence |
|---|---|---|
| Frame-rate dependence | Jump height changes at 144 Hz | Movement in `_physics_process` / `FixedUpdate` or scaled by delta; test at two tick rates |
| Hostile or broken files | Truncated save crashes the game | Validation at the edge; fuzz the loader with a short timeout per input |
| Lost saves | Crash mid-write wipes the save | Atomic write + backup; interruption test |
| State not reset | Second playthrough keeps old enemies | One owner per state; restart test that plays twice |
| Dangling references | Signal to a freed node, destroyed object accessed | Disconnect on exit; validity checks; lint for direct node paths |
| Unbounded growth | Particles, bullets or log lines grow forever | Declared limits; pooling; soak test |
| Per-frame cost | Allocation or search in Update/Tick | Profiler budget check; audit pattern |
| Thread races | Loading thread touches the scene tree | Main-thread-only API rule; message queue between threads |
| Floating-point drift | Far from origin, physics jitters | Origin shifting or world size limit; test at the far edge |
| Determinism breaks | Same seed, different world on another OS | One seeded RNG per system; cross-OS hash test |
| Input edge cases | Controller disconnect, rebinding to the same key | Input tests with simulated devices |
| Platform assumptions | Paths with backslashes, case-sensitive files | Engine path APIs; CI on two OSs |
| Shared registries | Two PRs edit the same list of levels | One file per entry discovered by the tool |
| Process and tools | A check only runs nightly; cached build hides a failure | Run every check on the PR first; test with empty caches |

Every source of tests finds a different class: do not drop one to save time.
