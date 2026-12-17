# Optimisation log format

Keep the log at `docs/perf-log.json`. One entry per change, in the order you tried them,
including the changes you reverted: a reverted entry saves the next person from trying it again.
Copy [the example](perf-log.json) and replace its entries.

## Top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `entries` | list of objects | yes | one entry per measured change; at least one |
| `soak` | object | no | the latest memory soak result (see below) |
| `game`, `budget` | any | no | context for people; the checker ignores them |

## Entry

| Key | Type | Required | Rule |
|---|---|---|---|
| `id` | string | yes | unique, for example `opt-007` |
| `date` | string | yes | `YYYY-MM-DD` |
| `platform` | string | yes | the reference device, for example `steam_deck`, `pc_min`, `android_mid` |
| `bottleneck` | string | yes | one of `cpu_game`, `cpu_render`, `gpu`, `memory`, `io` |
| `tool` | string | yes | the profiler that found it, for example `stat unit + Unreal Insights` |
| `change` | string | yes, unless `changes` holds one item | the single thing that changed |
| `changes` | list of strings | no | allowed for tools that write lists; together with `change`, more than one distinct description fails |
| `before`, `after` | object | yes | measurements, see below |
| `verdict` | string | yes | `keep` or `revert` |
| `notes` | string | no | why; required in practice when you revert an improvement |

## Measurement (`before` and `after`)

| Key | Type | Rule |
|---|---|---|
| `route` | string | benchmark route id from `performance-budgets`; same in before and after |
| `build` | string | `release`, `shipping`, `test`, `profile` or `development`; same in before and after; `debug` and `editor` fail |
| `runs` | whole number | 10 or more; `data.runs` |
| `median_ms` | number > 0 | `data.median_mean_ms`: median of the run means |
| `worst_1pct_ms` | number > 0 | `data.median_worst_1pct_ms`: median worst 1 %; never below `median_ms` |

Copy the three values from `python ../performance-budgets/scripts/frame_stats.py RUNS --json`.
The checker does not recompute them, so there is one frame-statistics implementation.

## Rules the checker enforces

- `verdict: keep` while `after.median_ms` or `after.worst_1pct_ms` is higher than before fails.
- More than one distinct description across `change` and `changes` fails: one change per entry.
- `runs` below 10 on either side fails.
- `debug` or `editor` build type fails; an unknown build type fails.
- Different `route` or `build` between before and after fails.
- A reverted improvement with no `notes` is a warning.

## Soak

| Key | Type | Required | Rule |
|---|---|---|---|
| `duration_minutes` | number > 0 | yes | under 10 is a warning |
| `memory_start_mb` | number > 0 | yes | process memory after the first level load |
| `memory_end_mb` | number ≥ 0 | yes | same measure at the end, after the last unload and reload |
| `allowed_growth_pct` | number ≥ 0 | yes | the project's limit; growth above it fails |
| `platform`, `route`, `build` | string | no | context for people |

Growth is `(end - start) / start × 100`. Measure start and end at the same point of the loop
(for example just after a level loads), never mid-load.
