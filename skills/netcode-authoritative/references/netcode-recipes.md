# Netcode recipes

Contents: prediction loop, interpolation buffer, lag compensation, snapshot encoding,
bad-network testing per platform, engine notes.

## Prediction and reconciliation (pseudocode)

```text
client tick:
  cmd = {seq: next_seq++, tick: local_tick, buttons, aim}
  pending.push(cmd); apply(local_state, cmd, dt)
  send(last 3 unacknowledged cmds)

on snapshot(server_state, last_seq):
  pending.drop_while(c.seq <= last_seq)
  predicted = server_state.copy()
  for c in pending: apply(predicted, c, dt)
  error = predicted.pos - local_state.pos
  if |error| > SNAP_M: local_state = predicted
  else: local_state = predicted; render_offset += -error   # decays to 0 over ~100 ms
```

`apply` must be the same function on client and server, with the same fixed `dt`.

## Interpolation buffer

- Store snapshots with their server tick. Render time = latest server time estimate minus
  `interp_delay`. Find the two snapshots around it and lerp positions, slerp rotations.
- Keep a clock offset estimate (smoothed) instead of using the arrival time of each packet.
- With no newer snapshot, extrapolate at most one interval, then hold the last pose.

## Lag compensation

1. Each server tick, store every damageable hitbox set in a ring buffer of
   `lag_comp_max_ms / tick_ms` entries.
2. On a fire command: `target_tick = cmd.tick - interp_delay_ticks(client)`; clamp to the
   buffer; move hitboxes to that tick (interpolate between stored ticks); raycast; restore.
3. Never rewind the shooter, terrain or doors; only the targets.
4. Log the rewind amount per hit for disputes.

## Snapshot encoding

- Delta against the newest snapshot the client acknowledged; send a full one when none is.
- Quantise: positions to 1 cm in the play area bounds, yaw and pitch to 16 bits, velocities to
  what the interpolation needs.
- Priority accumulator: each entity gains priority per tick (more when near, visible or
  important); fill the packet by priority, reset the sent ones.
- Bit-pack booleans and small enums; keep the packet under the MTU payload.

## Bad-network testing

| Platform or engine | Tool |
|---|---|
| Linux | `tc qdisc add dev lo root netem delay 75ms 10ms loss 2%` (round trip doubles on loopback) |
| Windows | clumsy (open source) or the engine simulator |
| macOS | Network Link Conditioner (Xcode additional tools) |
| Unreal | `Net PktLag`, `Net PktLagVariance`, `Net PktLoss` console commands or the editor's network emulation settings |
| Unity Netcode for GameObjects | Network Simulator in Multiplayer Tools / Unity Transport simulator pipeline |
| Godot | Use the OS tools above; ENet has no built-in lag simulator |

Run two clients and a server, move in circles and shoot a moving bot; log corrections and hit
rejections.

## Engine notes

- **Unreal**: Character Movement Component already predicts and reconciles; custom moves need
  saved moves and compressed flags. Gameplay Ability System predicts abilities with prediction
  keys. For hits, rewind is not built in: implement it server-side or use server-side
  projectiles.
- **Unity**: Netcode for GameObjects has no built-in prediction (ownership and
  `NetworkTransform` interpolation only); Netcode for Entities includes prediction, rollback
  of predicted ghosts and lag compensation for physics queries.
- **Godot**: `MultiplayerSynchronizer` replicates properties; prediction, reconciliation and
  rewind are your code on a fixed `_physics_process`.
- **Web**: WebSocket is TCP (head-of-line blocking); WebRTC data channels or WebTransport
  allow unreliable messages. Library, hosting and delay in tests: `web-multiplayer`.
