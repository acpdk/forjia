# One-shot eval briefs

Briefs for testing one-shot runs (`game-orchestrator`). Each is a `.forjia/brief.json` as
`gamedev-start` writes it after the kickoff round, from a jam web game to an AAA online game.

- In CI, `tests/skills/test_game_orchestrator.py` checks each brief, plans it, and drives the
  plan through the whole state machine to release, so the plan, batches, milestones and report
  are proven for every size.
- By hand, an end-to-end run: copy a brief to `.forjia/brief.json` in an empty folder, write the
  matching `game.yaml` with `collaboration.mode: oneshot`, and ask the agent to continue the run.
  It passes when the decision log has no entry after the kickoff that is not `auto`
  (`check_decisions.py --oneshot-since DATE`), the plan is complete, the builds start, and
  `docs/final-review.md` shows evidence for every acceptance criterion.

The games are fictional.
