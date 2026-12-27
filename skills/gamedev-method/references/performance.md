# Performance method

## Measure

1. Fix the conditions: reference machine from the game sheet, release build (not editor), same
   scene, camera path, seed, resolution, quality settings; close other programs; wait for the
   game to warm up (shader caches, streaming) before recording.
2. Record frame times in milliseconds, one per line, for a fixed duration or camera path
   (engine profilers or a small in-game recorder writing to a file).
3. Repeat at least 10 runs. For whole-run metrics (load time, build time), one number per run.
4. Summarise: `forjia run gamedev-method/perf_summary.py run*.txt --budget-ms 16.7 --json`.

## Report

- Per run: mean frame time, 99th percentile, worst 1 % average ("1 % low" in FPS terms).
- Across runs: fastest, mean and slowest of each metric.
- Judge on the slowest run's worst 1 %. An improvement counts only when the worst case improves
  on every reference machine. A regression in the worst case blocks the PR unless the person
  accepts it as debt.
- Compare before and after with the same conditions:
  `forjia run gamedev-method/perf_summary.py --before before*.txt --after after*.txt --budget-ms 16.7`.

## Budgets

| Target | Frame budget |
|---|---|
| 30 fps | 33.3 ms |
| 60 fps | 16.7 ms |
| 90 fps (common VR minimum) | 11.1 ms |
| 120 fps | 8.3 ms |

Split the frame budget among zones in the game sheet (for example rendering 10 ms, gameplay 3 ms,
physics 2 ms, audio and UI 1.7 ms at 60 fps) so each zone owner knows their share.

## Optimise

Profile first; change only the measured bottleneck; record the reason in a comment next to the
optimisation. Typical game hot spots: per-frame allocations and searches, too many draw calls,
overdraw from particles and transparent UI, shader compilation hitches, physics with too many
active bodies, streaming on the main thread.
