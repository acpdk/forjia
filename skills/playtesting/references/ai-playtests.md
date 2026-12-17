# AI playtests

Contents: what a machine can and cannot check; the smoke pass; scripted critical-path runs;
captures to compare; reporting.

## What a machine can and cannot check

| AI can check | Only humans can tell |
|---|---|
| The build starts, scenes load, no exceptions | whether it is fun |
| Every scene renders a non-blank frame | whether guidance reads |
| A scripted route reaches the goal (no soft-lock) | whether players feel lost or clever |
| Logs stay free of errors during a long run | whether difficulty feels fair |
| Frame time over a route (`performance-budgets`) | which moment they remember |

Never report an AI pass as evidence of experience goals.

## The smoke pass

For each scene in the playtest build:

```bash
forjia engine run --scene SCENE --seconds 60 > .forjia/verify/run-SCENE.json
forjia engine capture --scene SCENE --camera CAMERA --out captures/playtest/SCENE.png
forjia engine logs --since 30m > .forjia/verify/logs.json
```

Pass: every run exits 0, every PNG is non-blank and shows what the scene should show (one line per
image), the logs have zero errors.

## Scripted critical-path runs

Where the engine skill supports injected input (a test scene that presses actions on a schedule,
or the engine's automation framework), script the critical path of each level:

1. Load the level at the start point with a fixed seed.
2. Feed the input sequence for the golden path (move, jump, interact) step by step.
3. Fail if the goal is not reached within a time limit (soft-lock or broken traversal) or any
   error is logged.
4. Capture at each checkpoint.

Run it through `forjia engine test --suite playthrough` so it returns the standard envelope. Re-run
after any geometry or movement change; it complements the level checker, which proves the graph,
by proving the built level.

## Captures to compare

Keep the same camera, seed and resolution between builds; compare the PNGs of the start view and
each fork across builds to spot lost lights, missing landmarks or UI regressions before humans play.

## Reporting

The AI pass produces a short section at the top of the playtest report: scenes run, captures with
one-line descriptions, errors (should be zero), scripted routes passed or failed. Human findings
follow in the ranked issue log.
