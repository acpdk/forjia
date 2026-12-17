# Budgets block for game.yaml

Paste under the root of `game.yaml` and adjust. Values are numbers only (the schema allows any
key with a number). Write the reference device and date in a comment.

## indie, PC and Steam Deck, 60 fps

```yaml
budgets:                       # reference: Steam Deck, measured YYYY-MM-DD
  target_fps: 60
  frame_ms: 16.6
  frame_ms_worst_1pct: 16.6
  memory_mb: 6000
  texture_memory_mb: 1024
  triangles_hero_character: 30000
  triangles_scene: 1000000
  draw_calls: 2000
  build_size_mb: 2000
```

## jam, web or low-end PC, 60 fps

```yaml
budgets:
  target_fps: 60
  frame_ms: 16.6
  texture_memory_mb: 256
  triangles_hero_character: 5000
  build_size_mb: 200
```

## Mobile, 30 fps with headroom

```yaml
budgets:
  target_fps: 30
  frame_ms: 25.0               # 33.3 ms budget minus ~25 % headroom for thermal throttling
  frame_ms_worst_1pct: 33.3
  texture_memory_mb: 512
  triangles_hero_character: 10000
  draw_calls: 200
  build_size_mb: 500
```

The `memory_mb` example is a starting estimate, not a platform limit; replace every value with
measurements on the reference device.
