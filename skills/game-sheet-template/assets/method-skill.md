---
name: GAME-method
description: >
  The working rules for GAME: pillars, guarantees with their tests, zones, reference hardware,
  phases and metrics, read from docs/game-sheet.md. Use before any work on GAME (code, assets,
  design, builds, reviews), together with the gamedev-method skill. Not for other games or for
  general method rules (use gamedev-method).
---

# GAME method

Read `docs/game-sheet.md` in the repository before acting; it overrides the general
`gamedev-method` skill where they differ, and the person's own words override both.

## When to use

- Any task on GAME.

## Workflow

1. Read `docs/status.md` (current state), then the parts of `docs/game-sheet.md` the task touches.
2. Follow `gamedev-method` for the change cycle.
3. Talk to the person in their language; write code, docs, commits and PRs in English, for agents.

## Review gate

- The guarantees in the sheet that the change touches still have passing tests.

## Gotchas

- Sheet and code disagree → the sheet is updated in the same PR or the code is wrong; ask the person if a pillar is involved.
