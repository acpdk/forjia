---
name: playtesting
description: >
  Plans, runs and reports playtests: AI-run checks of a build through the engine (run, capture,
  logs) for crashes, soft-locks and broken flows, then human sessions where testers think aloud,
  get tasks, and are observed without being helped, ending in a prioritised issue log ranked by
  severity and frequency with evidence for every issue. Use for "test my game", "is it fun",
  "what should I fix first", milestone reviews and first-time-player tests. Not for automated
  unit tests (use gamedev-method) or performance measurement (use performance-budgets).
---

# Playtesting

Deliver evidence about how people actually play: an AI smoke pass that catches what a machine can
(crashes, errors, stuck states, blank screens) so humans never waste a session on them, human
sessions run with a written plan, and an issue log where every issue is observed, has evidence,
and is ranked so the team fixes the most harmful problems first.

## When to use

- At every milestone (prototype, vertical slice, alpha, beta) and after any big change.
- When the user asks "is it fun?", "is it too hard?", "what should I fix first?".
- When a design skill's review gate asks for a playtest (level, combat, onboarding, AI).
- Before release, for a final first-time-player session.

**Not this skill:** unit and integration tests (`gamedev-method`, `forjia engine test`); frame-rate
measurement (`performance-budgets`); the shared verification after every change (`verify`); bug
tracking process and audits (`gamedev-method`).

## Inputs

- `game.yaml` (`milestone`, `scope`, `targets`) and the design goals to test: pillars and target
  aesthetics (`design-pillars`), level briefs, onboarding plan.
- The build or project to run.
- `.forjia/decisions.json`: choices already made. Ask only the cards in Decision points that are
  still open. Write the plan, tasks and survey yourself.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Who should play? | People who match your audience and have not seen the game (most useful findings) / Friends and family (easiest to find, kinder answers) / Strangers from an online community (wider mix, harder to watch) | *Always*, before step 3 |
| On which devices? | The main target device (what most players will use) / Every target platform (more setup, catches platform problems) / Only your own computer (fastest) | *Always*, before step 1 |
| What should this round find out? | Can new players learn the game without help? (a good first round) / Do players find their way through the level? / Is the core loop fun to repeat? | Before step 1; adapt the options to the pillars and level briefs |
| How will you watch them play? | In person, sitting beside them (most detail) / Remote, with screen and voice recorded / Unmoderated: they play alone and send the recording and survey (least effort, less insight) | Before step 4 |
| How many rounds? | Several small rounds of about 5 new players, fixing between rounds / One bigger round (one date, no chance to test fixes in between) | Before step 3 |

## Workflow

1. **Write the plan** from [the session plan](assets/session-plan.md): ask the devices and find-out
   cards, then set the goal (one or two research questions, e.g. "do players find the rope?"),
   build, participants, tasks, what to record.
2. **AI smoke pass first** on the same build, so humans never hit a crash:
   - `forjia engine run --scene SCENE --seconds 60` for each scene in the test; any exception fails.
   - `forjia engine capture --scene SCENE --camera CAM --out captures/playtest/SCENE.png` at the
     start view and key moments; open each PNG and describe it in one line.
   - `forjia engine logs --since 30m`: zero errors.
   - Where the engine skill offers scripted input, play the critical path and fail on timeout (a
     soft-lock). See [AI playtests](references/ai-playtests.md).
3. **Recruit 3–5 participants per round** (ask the who and rounds cards) who match the audience and
   have not seen the game. In a one-shot run there are no participants: steps 3–5 become bot
   rounds (scripted and random-with-goal playthroughs logged as in `find-the-fun` bot mode),
   the issue log is filled from bot logs and captures, and the report states that no person
   has played yet.
4. **Run each session** (ask the how-to-watch card) with the
   [observer sheet](assets/observer-sheet.md): give the task, ask them to think aloud, do not explain, do not
   help (except to unblock a crash after noting it), record screen and voice, timestamp every
   hesitation, failure, quote and emotion. See [running sessions](references/running-sessions.md).
5. **Ask afterwards**, not during: open questions ("What was going through your mind at the
   bridge?"), then a short survey tied to the target aesthetics.
6. **Log every issue** in [the issue log](assets/issue-log.csv) as an observation with evidence
   (recording timestamp, capture, log, quote), count how many participants hit it, assign severity.
7. **Rank**: `python scripts/check_report.py docs/playtests/ROUND/issues.csv`. Priority = severity ×
   share of participants affected.
8. **Report to the user**: top five issues with evidence, what worked (with evidence too), and the
   proposed fixes. Fix, then test again with new participants.

## Defaults

| Item | Default | Source |
|---|---|---|
| Participants per round | 5 (3 minimum), new each round; several small rounds beat one big one | Nielsen 2000 |
| Session length | 30–60 minutes of play plus 10 minutes of questions | common practice |
| Method | think-aloud, task-based, no help | common usability practice (Nielsen; Hodent) |
| Severity | 4 blocker, 3 major, 2 moderate, 1 minor | common practice |
| Priority | severity × share of participants affected | common practice |
| Evidence | every issue has a timestamp, capture, log or quote | common practice |
| AI smoke pass | run, capture, logs on every scene in the test before humans play | ForjIA `verify` loop |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | AI smoke pass; 2–3 people play while you watch silently; a short issue list. |
| indie | Plan, AI smoke pass, 5 new participants per milestone, recorded sessions, ranked issue log. |
| aa | Rounds every few weeks, surveys tied to aesthetics, telemetry (deaths, quits, time per level), disabled participants included, external testers. |
| aaa | Dedicated user research: lab sessions, eye tracking, large-scale telemetry and surveys, competitive benchmarks, separate QA for bugs. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Build is testable | `forjia engine run` and `forjia engine logs` envelopes in `.forjia/verify/` | exit 0, zero errors |
| Key views render | captures in `captures/playtest/` | non-blank; one-line description each |
| Issue log valid and ranked | `python scripts/check_report.py docs/playtests/ROUND/issues.csv --json` | exit 0; every issue has evidence |
| Enough participants | same envelope | no "only N participant(s)" warning (or the user accepted fewer) |

## Gotchas

- **Explaining the game to testers** → you test your explanation, not the game → say only the task.
- **Helping when they are stuck** → the problem disappears from the data → note the time, wait,
  unblock only after a few minutes and log it as severity 3 or 4.
- **Asking "did you like it?"** → polite answers → watch behaviour; ask what they were thinking.
- **Logging solutions instead of problems** ("add an arrow") → the real cause is lost → log what
  happened; decide fixes after ranking.
- **Testing with the same people** → they learned the game → new participants each round.
- **Humans testing a build that crashes** → wasted session → AI smoke pass first.
- **Treating the loudest opinion as the priority** → rank by severity and frequency.
- **Asking "who should test?" openly** → a non-expert stalls → ask the who card with concrete
  groups, plus "Other".
- **AI pass called a playtest** → a machine cannot tell confusion or fun → AI checks function;
  humans check experience.

## Explain to the user

"Before anyone played, I ran the game automatically to make sure nothing crashes and every scene
shows correctly. Then a few people who had never seen the game played while we watched without
helping, because that's the only way to see where real players get stuck. Here are the five most
important problems, each with a recording timestamp, ranked by how badly and how often they
happened."

## Resources

- [Running sessions](references/running-sessions.md): read at steps 3–6 for recruiting, the
  session script, think-aloud, observation, questions, surveys and metrics.
- [AI playtests](references/ai-playtests.md): read at step 2 for what the engine contract can check
  automatically and how to script a critical-path run.
- [Session plan](assets/session-plan.md), [observer sheet](assets/observer-sheet.md),
  [issue log](assets/issue-log.csv): copy per round to `docs/playtests/ROUND/`.
- `scripts/check_report.py`: run at step 7. `--help`, `--json`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `find-the-fun`: early prototype fun tests and the keep, change or kill gate.
- `verify`: the run/capture/logs loop the AI smoke pass reuses.
- `design-pillars`, `level-design`, `combat-design`, `ux-onboarding`, `ai-behavior-design`: the
  questions each session answers.
- `accessibility`: include players with impairments; collect accessibility feedback.
- `performance-budgets`: frame-time captures during the same build.
- `gamedev-method`: bug tracking and fixing process.
- `decision-cards`: how every question here is asked.

## Sources

- Nielsen, J. "Why You Only Need to Test with 5 Users", 2000:
  https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/
- Hodent, C. *The Gamer's Brain*, CRC Press, 2017 (user research in games).
- Drachen, A., Mirza-Babaei, P., Nacke, L. (eds.) *Games User Research*, Oxford University Press, 2018.
- Last verified: 2026-12-17.
