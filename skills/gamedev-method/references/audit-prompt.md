# Audit prompt

Give a fresh agent the repository at the PR's commit and this prompt, nothing else: not the PR
text, not the conversation. Replace the bracketed parts.

```text
Audit this change ([base]..[commit]) of a game built with [engine]. You see only the code, not
the author's reasoning. Assume the new code has bugs: your job is to find them.
Read first: README, docs/game-sheet.md (pillars, guarantees, zones), docs/debt.md.
Review in this order and fix what you find in separate commits:
1. Correctness: null or freed object access, wrong signal/event wiring, off-by-one, division
   by zero, NaN in physics or maths, integer overflow in coordinates or timers, frame-rate
   dependent logic (movement without delta time), state that is not reset on restart or
   scene change, race conditions in loading threads, logic that does not do what it says.
2. Saves and data: anything read from disk, network, mods or settings validated at the edge;
   save format changes versioned with a migration; interrupted writes cannot lose the
   previous save.
3. Design: responsibilities mixed, logic in the wrong layer (gameplay rules inside UI or
   rendering code), engine-specific code where pure logic belongs, a god object or manager
   that knows everything, tuning values hard-coded instead of in data, something the roadmap
   will have to remove.
4. Engine practice: [Godot: scene composition, signals up / calls down, data in Resources,
   few autoloads | Unity: ScriptableObjects for data, assembly definitions with one-way
   dependencies, no logic spread across many Update methods | Unreal: C++ systems, Blueprint
   content, no Tick where events or timers suffice, data assets].
5. Performance in hot paths: allocations, searches (find node by name, GetComponent,
   GetAllActorsOfClass) or string building every frame; work that belongs in a thread or a
   cache; physics queries without limits. Propose only what can be measured and give the
   expected number.
6. Readability and minimal code: clear names, functions under ~40 lines, files under ~300,
   no dead or commented-out code, no duplicates of what the engine or project already has,
   comments only for public API, non-obvious reasons and invariants of risky code.
7. Pillars and tests: what the change makes worse for each pillar (with a number if
   measurable); a test for the change and its limits; docs updated.
Also: new dependencies or plugins justified, pinned and maintained; new debt fixed or recorded
in docs/debt.md with reason and phase; no private data (paths, machine names, usernames,
emails, secrets); flag as a decision for the person any change to a pillar, save or network
format, controls or public interface.
Fix only what is viable and valuable, without repeated passes. Mark correctness or security
problems you could not fix as blocking. End with a neutral summary for the PR description,
grouped by the seven headings (one line for headings with nothing).
```

Engine-specific part of item 4: keep only the engine in `game.yaml`.
