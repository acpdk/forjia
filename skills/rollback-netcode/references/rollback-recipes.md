# Rollback recipes

## Libraries

| Library | Language and engines | Notes |
|---|---|---|
| GGPO | C++, any engine with a native plugin | MIT licence; callbacks: save, load, free, advance frame, on event |
| GGRS | Rust; `bevy_ggrs` for Bevy | Same model as GGPO; P2P, spectator and synctest sessions |
| Backroll, community ports | C#, Godot or Unity bindings | Check maintenance before adopting |
| Own loop | Any | Small games with a flat state struct; follow the session loop below |

Unity's Netcode for Entities and Unreal's networking are server-authoritative; for rollback in
those engines keep the rolled-back simulation in your own code and use the engine for
presentation.

## Session loop

```text
each tick:
  poll network; record confirmed remote inputs
  if frames_ahead > max_prediction: skip this tick (stall)
  if earliest_changed_frame < current:
      load(earliest_changed_frame)
      for f in earliest_changed_frame .. current-1:
          step(inputs_for(f)); save(f+1)          # no rendering
  add_local_input(current + input_delay)
  step(inputs_for(current)); save(current+1)
  render(state)
```

`inputs_for(f)` uses confirmed input when present, else the remote player's last known input.

## Save and load

- Keep state in flat, fixed-size arrays (structs of numbers, no pointers); a save is one memory
  copy into a ring buffer.
- Include the RNG state, frame counter, timers, hitstop counters, projectile pools and their
  free lists.
- Never include presentation: sounds, particles, camera, UI.
- Synctest: a mode that rolls back 1 to N frames every frame and compares checksums with the
  non-rolled-back run; GGPO and GGRS both offer it. Run it in CI.

## Latency test

| Platform | Tool |
|---|---|
| Linux | `tc netem delay 100ms 10ms` on the interface |
| Windows | clumsy |
| macOS | Network Link Conditioner |
| Library | GGRS and GGPO can add simulated delay in test sessions |

Record per session: rollbacks per second, longest rollback, stalls, checksum mismatches.
