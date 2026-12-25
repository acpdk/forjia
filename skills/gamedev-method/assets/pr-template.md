## What and why

One goal. What changes for the player or the team, and why now.

## How it was checked

- [ ] One goal; docs updated in this PR
- [ ] Fast CI passes locally (command: `...`)
- [ ] Tests added for the change and its limits (bug fixes: the test failed before)
- [ ] Visual change: before/after captures attached (same seed, camera, resolution)
- [ ] Performance change: `perf_summary.py` before/after, worst case not worse
- [ ] Input, main loop, camera or audio changed: a `response` route passes and frames stay even
- [ ] Saves, files, threads or netcode touched: attacker review done, reproducers kept as tests
- [ ] Debt added is recorded in `docs/debt.md`
- [ ] Engine version unchanged (or this PR is only the upgrade)

## Audit

Neutral summary from the fresh-agent audit, grouped by heading.

## Decisions for the person

Pillar, save or network format, controls, public interface or anything irreversible: list here,
or "None".

## AI use

Which parts were written by a model and which model.
