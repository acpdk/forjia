# Budget tables

Contents: frame budgets; splitting the frame; platform memory facts; starting content budgets by
scope; budget keys for game.yaml; replacing estimates with measurements.

## Frame budgets

| Target | Frame budget |
|---|---|
| 30 fps | 33.3 ms |
| 40 fps (handhelds with 40 Hz modes) | 25.0 ms |
| 60 fps | 16.6 ms |
| 90 fps (common VR refresh) | 11.1 ms |
| 120 fps | 8.3 ms |

The frame rate is set by the slower of the CPU frame and the GPU frame; budget both.

## Splitting the frame (example at 60 fps, common practice)

| System | Share |
|---|---|
| Gameplay scripts and AI | ~5 ms |
| Physics | ~2–3 ms |
| Animation | ~1–2 ms |
| Render submission (CPU) | ~4 ms |
| UI | ~1–2 ms |
| Slack for spikes | ~2 ms |

GPU work runs in parallel; give the GPU its own 16.6 ms budget split by pass (shadows, opaque,
transparent and particles, post-processing).

## Platform memory facts

Published totals; the share available to a game is lower (the operating system reserves part) and
is given in each platform's developer documentation.

| Platform | Total memory | Notes |
|---|---|---|
| Steam Deck | 16 GB LPDDR5, shared CPU/GPU | 1280×800 screen |
| Nintendo Switch | 4 GB, shared | |
| Xbox Series S | 10 GB GDDR6 | |
| Xbox Series X | 16 GB GDDR6 | |
| PlayStation 5 | 16 GB GDDR6 | |
| PC | the minimum spec you publish | state RAM and VRAM separately |
| Mobile | the weakest device you support | budget well below its RAM; the OS kills apps |

## Starting content budgets by scope (common practice; measure and replace)

| Budget key | jam | indie | aa | aaa |
|---|---|---|---|---|
| `triangles_hero_character` | 5 000 | 30 000 | 60 000 | 100 000+ with LODs |
| `triangles_scene` (visible) | 100 000 | 1 000 000 | 3 000 000 | per level |
| `draw_calls` (PC/console) | 500 | 2 000 | 3 000 | per level |
| `draw_calls` (mobile) | 100 | 200 | 300 | per level |
| `texture_memory_mb` | 256 | 1 024 | 2 048 | per platform |
| `build_size_mb` | 200 | 2 000 | 20 000 | per platform |

These are orders of magnitude to start a conversation, not published limits. Halve or quarter them
for mobile and the Switch-class hardware, and replace each with what the benchmark route shows on
the reference device.

## Budget keys for game.yaml

`budgets:` accepts any key with a number. Keys read by tools:

| Key | Read by |
|---|---|
| `target_fps`, `frame_ms`, `frame_ms_worst_1pct` | `scripts/frame_stats.py` |
| `triangles_*` | `forjia budget`, `forjia asset check --budget KEY` |
| `texture_memory_mb`, `build_size_mb` | `forjia budget` |
| `memory_mb`, `draw_calls`, `triangles_scene` | recorded for humans and engine reports |

## Replacing estimates with measurements

At the first vertical slice, measure on the reference device: frame times on the route, peak memory
(engine monitor or platform tool), draw calls in the heaviest view. Set each budget to what passes
with 20–30 % headroom; record the date and device in a comment next to the block in `game.yaml`.
