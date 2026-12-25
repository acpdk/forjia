# One-shot eval briefs

Briefs for testing one-shot runs (`game-orchestrator`). Each is a `.forjia/brief.json` as
`gamedev-start` writes it after the kickoff round, from a jam web game to an AAA online game,
and a phone-only game (`indie-2d-mobile`).

- In CI, `tests/skills/test_game_orchestrator.py` checks each brief, plans it, and drives the
  plan through the whole state machine to release, so the plan, batches, milestones and report
  are proven for every size.
- By hand, an end-to-end run: copy a brief to `.forjia/brief.json` in an empty folder, write the
  matching `game.yaml` with `collaboration.mode: oneshot`, and ask the agent to continue the run.
  It passes when the decision log has no entry after the kickoff that is not `auto`
  (`check_decisions.py --oneshot-since DATE`), the plan is complete, the builds start, and
  `docs/final-review.md` shows evidence for every acceptance criterion.

For example, to check and plan the jam web brief (`<skills>` is the folder that holds the
skills, or `skills` in this repository):

```sh
python <skills>/game-orchestrator/scripts/orchestrate.py check-brief evals/one-shot/jam-3d-web.json
# Brief passes.
python <skills>/game-orchestrator/scripts/orchestrate.py init --brief evals/one-shot/jam-3d-web.json --out /tmp/plan.json
# Plan with 18 tasks across 8 phases written to /tmp/plan.json.
python <skills>/game-orchestrator/scripts/orchestrate.py next /tmp/plan.json --max 4
# 2 task(s) ready to start together.
```

The briefs are also good examples of kickoff answers: each has a specific `soul.seed`, a
measurable `acceptance` list and the content the person asked for.

To try a phased run or a trial, add `"mode": "phased"` or `"reach": "one-level"` to a copy of a
brief: the plan gets the four phase stops, or builds level 1 only, and `orchestrate.py extend`
grows the finished trial into the full game.

The games are fictional.
