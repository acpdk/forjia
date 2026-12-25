# Measuring

Contents: the ten-run protocol; capturing frame times per engine; file formats the script reads;
reading the results; soak tests.

## The ten-run protocol

1. Release-like build (not the editor, not a debug build) on the reference hardware.
2. Close other programs; plug in laptops and handhelds; note the power mode.
3. Same benchmark route, same seed, same settings preset, same resolution every run.
4. Skip loading and the first seconds (`--warmup N` frames in the script).
5. Record frame times in milliseconds for the whole route, one file per run.
6. Ten runs or more. Report fastest, median and slowest run, and the median worst 1 %.
7. Measure with vsync off to diagnose; confirm at the shipping setting.

## Capturing frame times per engine

- **Godot 4**: a small autoload that appends `delta * 1000` (or the measured process time) every
  frame to a list and writes it to `user://frames_RUN.txt` at the end of the route; run it with
  `forjia engine run --scene res://bench/route.tscn --seconds 90`. The engine skill holds the
  script. `Performance.get_monitor(Performance.TIME_PROCESS)` is a per-second worst value, so it
  is not enough for per-frame statistics.
- **Unity 6**: record `FrameTimingManager` or `ProfilerRecorder` ("Main Thread", "GPU Frame Time")
  each frame in a development build and write a CSV; release players need frame timing stats
  enabled in Player Settings.
- **Unreal 5**: `csvprofile start` / `csvprofile stop` (or `-csvprofile` on the command line)
  writes a CSV with a `FrameTime` column under `Saved/Profiling/CSV`.
- **three.js**: `forjia engine measure --scene bench --seconds 60 --frames run-01.csv` on the real
  graphics card. Its frame limit stays on, so judge the headroom by `data.gpu_ms` and `data.cpu_ms`.
- **Any engine**: the platform's frame-time overlay or capture tool (PresentMon on Windows,
  MangoHud logging on Linux and Steam Deck) writes CSVs; pass the column with `--column`.

## File formats the script reads

- CSV with a column named `frame_ms`, `frametime_ms`, `frame_time_ms`, `ms`, `frametime` or
  `FrameTime` (or any name via `--column`).
- Plain text, one millisecond value per line.
- JSON: a list of numbers, or `{"frames_ms": [...]}`.

## Reading the results

- **Median mean over budget** → the game is too slow overall → profile the heaviest system
  (`performance-optimization`).
- **Mean fine, worst 1 % over budget** → stutter: shader compilation, loading in the middle of play,
  garbage collection, spikes from spawning → look at the frames above budget and what happens then.
- **Spread over 10 %** → measurement noise; fix the setup before drawing conclusions.
- **Slowest run far from the rest** → a one-off (background task, thermal); rerun, but note it.

## Soak tests

At aa and above, run the route in a loop for 30–60 minutes on handhelds and consoles: frame time
should not drift upward (thermal throttling) and memory should not grow (leaks).
