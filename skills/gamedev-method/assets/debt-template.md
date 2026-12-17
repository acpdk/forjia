# Known debt

Every shortcut, fixed limit, missing test or incomplete guarantee, with the reason and the
milestone that removes it. A PR that adds debt adds its row here or does not merge.
Checked by `check_debt.py` from the gamedev-method skill.

Severity: `critical` (breaks a guarantee or pillar: blocks closing any milestone), `high`,
`medium`, `low`. Phase: `concept`, `prototype`, `vertical-slice`, `alpha`, `beta`, `release`,
or `post-release`.

| ID | What | Reason | Severity | Phase |
|---|---|---|---|---|
| D-001 | Save files are not fuzzed yet | Fuzz harness needs the save codec split from the scene code | high | vertical-slice |
| D-002 | No Linux CI runner for the full suite | Runner minutes not set up yet | medium | alpha |
