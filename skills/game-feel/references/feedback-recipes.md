# Feedback recipes

Contents: tiers and bundles; the trauma model; easing; the feedback menu; comfort options;
per-engine bindings.

## Tiers and bundles

Every player-facing event gets one tier, and each tier fires one bundle. Keeping a single
`feedback(tier, position)` entry point keeps the whole game proportional: a coin never shakes more
than a boss hit.

| Tier | Trauma | Hit-stop | Particles | Other channels | Example events |
|---|---|---|---|---|---|
| small | 0.1–0.2 | none | 0–4 | tick sound | footstep, coin, UI hover |
| medium | 0.3–0.5 | ~3 steps (≈ 50 ms) | 6–12 | flash, sound, short rumble | normal hit, heavy landing, pickup of value |
| large | 0.7–1.0 | 6–9 steps (100–150 ms) | 20–40 | flash, zoom punch, number pop, strong rumble | crit, boss hit, death, explosion |

Values are starting points from the upstream game-feel skill (common practice). Tune per game, but
keep the ordering. A tiny change in pose (anticipation, squash on landing) often does more for a
jump than any camera effect, so try animation first.

## The trauma model

Keep one `trauma` value in 0..1. Events add to it; it decays linearly each step. The shake applied
is `trauma²` (or `trauma³`), so small events barely move the camera and big ones punch, and shake
always ends.

- Offset and roll are `max_offset × shake × noise(t)`. Sample smooth noise or summed sines at
  unrelated rates; never a new random value per frame.
- Starting values (common practice): max offset 8–16 px horizontally, 6–10 px vertically in 2D;
  max roll 0.05–0.12 rad; decay 1.0–1.5 trauma per second.
- Multiply the final shake by the player's shake setting (0–1).
- Apply the offset to the camera (or a visual-only pivot), never to the body or collider.

## Easing

| Goal | Curve |
|---|---|
| Pop in (UI, pickup) | overshoot: back, ease-out |
| Settle, come to rest | cubic or quad, ease-out |
| Wind-up, anticipation | cubic, ease-in |
| Smooth move both ends | sine, ease-in-out |
| Cartoon bounce | elastic or bounce, ease-out, sparingly |

## The feedback menu

- **Flash**: tint the sprite or material white for 1–3 frames, then back. Cheap and very legible.
- **Squash and stretch**: on a visual child, e.g. scale (1.25, 0.8) on landing, eased back to rest
  in ~0.18 s.
- **Knockback**: a short impulse away from the hit, clamped; brief control lock, not a long one.
- **Number pop**: rises, fades, eases out; random horizontal drift so stacked numbers fan out.
- **Particles**: a short burst at the contact point; pool them if bursts cause frame spikes.
- **Rumble**: short and light for medium, longer and stronger for large; respect the haptics setting.
- **Sound**: every medium and large event has one; vary pitch slightly so repeats do not tire.
- **Zoom punch, vignette, chromatic aberration**: large tier only, brief, off with reduce motion.
- **Anticipation and follow-through**: animation poses before and after an action (`animation`).

## Comfort options

- Screen shake slider 0–1 (default about 0.7), applied to the shake output.
- Reduce flashing: replace white flashes with a steady tint; even with flashing on, keep large
  bright flashes at or under three per second (WCAG 2.3.1, XAG 118).
- Reduce camera motion: remove roll, zoom punches, head bob.
- Rumble on/off or a slider.

## Per-engine bindings

- **Godot 4.x**: tweens with `create_tween().tween_property(...).set_trans(...).set_ease(...)`;
  one-shot `GPUParticles2D/3D`; shake on `Camera2D.offset` or a camera parent; hit-stop by skipping
  the world update for N physics steps or by `Engine.time_scale` with a deadline on real time.
- **Unity 6**: coroutines or a tween package; `ParticleSystem.Play()`; Cinemachine
  `CinemachineBasicMultiChannelPerlin` driven by trauma², or `CinemachineImpulseSource` for one-off
  hits; hit-stop through `Time.timeScale` with `Time.realtimeSinceStartupAsDouble` deadlines, or by
  pausing gameplay systems for N fixed steps.
- **Unreal 5**: camera shake assets for shake, Niagara for bursts, global time dilation or per-actor
  custom time dilation for hit-stop.
- The engine skill owns the exact code; this file owns the numbers and the proportions.
