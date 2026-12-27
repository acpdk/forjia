# Code audit checklist

Answer each item in the PR: yes, not applicable, or a debt row ID.

## Structure
- [ ] The change lives in the right zone and feature folder.
- [ ] `check_code_size.py` exits 0 with no new baseline entry (500 lines per file, 120 per
      function); no file over 300 lines or function over 40 without a reason.
- [ ] Rules and maths are in pure code with headless tests; engine scripts only connect.
- [ ] No new global state (autoload, singleton, static mutable field) without a reason.
- [ ] Dependencies point one way; no child reaching into its parent.

## Data
- [ ] Tuning values in data assets; no magic numbers in code.
- [ ] Shared data assets are not mutated at runtime (or are duplicated first).

## Runtime
- [ ] No lookups, loads or allocations in per-frame functions (`check_code_size.py` clean).
- [ ] Frame-rate independent (delta or fixed step).
- [ ] Every growing collection has a limit; spawned objects are pooled when frequent.
- [ ] References to objects that can be destroyed are checked or released on exit.
- [ ] Threads do not touch engine objects that are main-thread only.

## Safety
- [ ] Files, settings, saves and network data validated at the edge; failures show a message.
- [ ] Save or network format changes are versioned with a migration (decision for the person).
- [ ] Errors are handled or propagated, never ignored.

## Readability
- [ ] Names say what things are; one word per concept.
- [ ] Comments explain why, not what; no commented-out or dead code.
- [ ] Nothing duplicated that the engine or project already provides, and nothing added "just in
      case": every option, layer and parameter is used today.

## Tests and docs
- [ ] Tests for the change and its limits; a fixed bug has the test that failed before, its root
      cause named, and the same pattern searched for in the rest of the code.
- [ ] README or docs updated in the same PR.
