# Certification tracking

Contents: What goes where · Recording a requirement · Evidence per build · Waivers and
resubmissions

## What goes where

| Material | Where it lives |
|---|---|
| The platform holder's requirement documents | private storage the agreement allows, never the game repository if it is public |
| Requirement IDs and your own short titles | the game sheet's guarantees (`game-sheet-template`) |
| Results per build | `docs/stores/consoles.md`, one table per console |
| Platform tool reports | private build archive next to the build's manifest |

## Recording a requirement

One row per requirement, written in your own words, short enough to reveal nothing confidential:

```markdown
| Console | Req ID | Short title (own words) | Check | Kind |
|---|---|---|---|---|
| Console A | <ID> | Save data survives power loss | tests/test_save_atomic.py | automated |
| Console A | <ID> | Controller disconnect pauses play | manual: unplug during play | manual |
```

Prefer an automated test whenever the behaviour can be reached from code (`verify`,
`forjia play` bot runs, engine tests). Manual checks name the exact steps.

## Evidence per build

For each release candidate, fill a results table:

```markdown
| Build (version, manifest hash) | Req ID | Result | Evidence |
|---|---|---|---|
| 1.0.0-rc2 a1b2c3 | <ID> | pass | test log path / capture path |
```

A requirement without evidence is open. Never mark it passed from memory or from an earlier
build.

## Waivers and resubmissions

- A failed requirement can sometimes be waived by the platform holder; record the waiver's
  reference and scope, and recheck it on the next submission.
- On a failed submission, copy the failed IDs into the debt list (`docs/debt.md`) with the fix
  planned, rebuild, re-run the full checklist, and resubmit.
- Patches: the same checklist, plus the platform holder's patch rules (size, save
  compatibility).
