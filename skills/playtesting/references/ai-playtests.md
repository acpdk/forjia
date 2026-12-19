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

Script the critical path of each level as a route and let the bot play it through the game's
own controls (`playthrough-bot`, any engine):

1. `docs/levels/routes/<level id>.json` starts at the level's start with a fixed seed.
2. Its steps are the golden path: `go`, `talk`, `press`, `hold`, `wait`, `expect`, `capture`.
3. `forjia play run ROUTE` fails when the goal is not reached in time, the bot gets stuck (soft
   lock or broken traversal), the player dies, cheats were used or the engine logs an error, and
   saves a capture of the failure with `--render`.
4. `forjia play check .forjia/bot-runs --levels docs/levels/progression.json` proves every level.

Re-run after any geometry or movement change; it complements the level checker, which proves the
graph, by proving the built level.

## Captures to compare

Keep the same camera, seed and resolution between builds; compare the PNGs of the start view and
each fork across builds to spot lost lights, missing landmarks or UI regressions before humans play.

## Reporting

The AI pass produces a short section at the top of the playtest report: scenes run, captures with
one-line descriptions, errors (should be zero), scripted routes passed or failed. Human findings
follow in the ranked issue log.
