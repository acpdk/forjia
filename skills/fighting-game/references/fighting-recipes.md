# Fighting game recipes

Contents: input parser, boxes, combo limits, cancels, training mode, data format.

## Input parser

```text
each simulation frame:
  dir = numpad notation from the stick, mirrored when facing left (6 = forward)
  history.push(frame, dir, buttons_pressed, buttons_released)
  for each move in priority order (supers, specials, then normals):
     if move.motion matches history within move.window frames and its button was pressed
        within the buffer: start it (if the current state can cancel into it)
```

- Quarter circle forward = 2, 3, 6 in order within the window; allow 1 and 4 noise frames
  between (leniency).
- Charge moves: hold back for N frames, then forward + button within a short window.
- Buffer presses for a few frames so a press during recovery comes out on the first free
  frame.
- Negative edge (release) as an option for specials only if the design needs it.

## Boxes

| Box | When | Purpose |
|---|---|---|
| Hurtbox | Always; extends with attacking limbs during active and recovery | Being hit, whiff punishes |
| Hitbox | Active frames only | Hitting |
| Throwbox | Throw active frames | Grabbing (hits only standing or crouching, not airborne unless air throw) |
| Pushbox | Always | Characters cannot overlap |

Store boxes per animation frame in the move data (rectangles in character space for 2D,
capsules or boxes per bone for 3D), not from the animation at runtime.

## Combo limits

- Damage scaling: each hit after the second deals 10 % less, floor 20 to 30 %.
- Hitstun decay: each hit in a combo shortens hitstun by a frame or more after a count.
- Juggle points: each airborne hit costs points; no more hits when spent.
- Same-move limit: the same move cannot hit twice in a combo (simple and readable).

## Cancels

`normal → special → super` on hit or block during the cancel window (often the active frames
and a few after); list allowed targets per move (`cancels: ["special", "super"]`).

## Training mode

- Frame meter: startup, active and recovery coloured per frame for both characters, with the
  advantage shown after each exchange.
- Hitbox view toggles; input history with frame counts; dummy recording up to several slots;
  playback on block or on hit; reversal options.

## Data format

Keep move data in data files (`data-driven-design`) so balance patches change numbers, not
code; generate the frame meter and the move list screen from the same data.
