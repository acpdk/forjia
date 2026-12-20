---
name: find-the-fun
description: >
  Owns the gate between prototype and production: states one fun hypothesis per core loop tied
  to the pillars, builds the smallest playable test with placeholder art, watches first-time
  players without helping, measures voluntary replay and unprompted play, and decides keep,
  change one thing or kill, recorded in .forjia/fun-gate.json that a script checks. Use for "is
  my game fun", "find the fun", "can we start making levels" or a boring prototype. Not for full
  playtests of a finished build (use playtesting) or designing the mechanics (use
  mechanics-design).
---

# Find the fun

Prove the core loop is fun with real first-time players before anyone builds levels, final art,
music or story. Deliver a written fun hypothesis, a tiny playable test, observed rounds with
behavioural measures, and a verdict the person confirms, all in `.forjia/fun-gate.json`. The
router reads that file before content production, so building for the sake of building stops
here: a loop that is not fun yet gets one change and another test, or is killed.

## When to use

- A prototype exists (or is about to) and the next step would be content: levels, art, audio,
  story, more features.
- The person asks "is it fun?", "find the fun", "can we start the real game?", "it's boring".
- `gamedev-router` finds no passed gate and the request is content production.
- The `fun-gate` task of a one-shot run (`game-orchestrator`): bot mode, below.
- A milestone review (`scope-and-milestones`) is about to leave the prototype milestone.

**Not this skill:** inventing or tuning mechanics (`mechanics-design`); building the throwaway
prototype itself (`prototype-fast`, then the engine skill); full playtests of a later build with
an issue log (`playtesting`); juice and feel polish after the gate (`game-feel`); lessons from
past games and post-mortems (`design-lessons`).

## Inputs

- `game.yaml`: `scope`, `milestone`, `genre`, `collaboration.questions`.
- `docs/design.md` from `design-pillars`: pillar ids, target aesthetics, core loop. No pillars
  yet: run `design-pillars` first, because a hypothesis must serve a pillar.
- `prototypes/<idea>/BRIEF.md` from `prototype-fast`, if a prototype exists.
- `.forjia/fun-gate.json` from earlier rounds; `.forjia/decisions.json` for choices already made.
- Decide yourself and say what you chose: build type for the question, questionnaire wording,
  observer sheet layout, measure names, round dates.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always
a free "Other" option.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Who should play the test? | friends or family who have never seen it (easy to find; watch them in person) / strangers from an online community (more honest, harder to watch) / players who match your audience, found through a club or forum (closest to real players, takes longer to arrange) | *Always*, at step 4. Testing alone is not an option: the gate needs first-time testers |
| What counts as success? | people ask to play again or start another go on their own / they finish the test level / they can explain the goal back | At step 3 |
| It is not fun yet. What now? | change one thing and test again (you learn what helped) / try a different core idea (a new hypothesis) / keep going anyway (warning: content on a dull core rarely saves it) | At step 8, after a round that does not meet the success signal |
| When do we stop iterating? | after the planned rounds for this size, then decide (keeps the project moving) / as soon as one round meets the success signal / when it feels right (warning: easy to go round in circles) | At step 3; again at step 8 when the round limit is reached |
| Is the core fun enough to start building the game? | keep: move to the vertical slice (recommended when the last round met the signal) / change one more thing and test again / kill or pivot: stop this idea and record what we learned | *Always*, at step 10 |

In a one-shot run (`collaboration.mode: oneshot` or `phased`) none of these is asked: the gate runs in bot
mode, the success signal is the bot bands, and a fresh reviewer agent gives the verdict, recorded
with `"auto": true` ([bot fun gate](references/bot-fun-gate.md)).

## Workflow

1. **Read the design.** Load pillars and target aesthetics from `docs/design.md`. Copy
   [the example gate](assets/fun-gate.json) to `.forjia/fun-gate.json`; set `game`, `scope`,
   `pillars`, `verdict: "open"`, `owner_confirmed: false`, empty `hypotheses` and `rounds`.
2. **Write the fun hypothesis.** One sentence per core loop: "Players enjoy X because Y", tied
   to at least one pillar id and the target aesthetic. Name the moment you expect to see
   (a laugh, a lean in, an argument about a choice). Read
   [fun hypothesis and prototypes](references/fun-hypothesis-and-prototypes.md).
3. **Set success and limits.** Ask the success card and the stop card. Write the success signal
   and the round limit in the gate `notes` and the prototype brief.
4. **Build the smallest playable test.** Pick paper, greybox or an engine prototype with
   placeholder art only; hand the build to `prototype-fast` and the engine skill. No final art,
   music, levels or story before the gate passes. Ask the who-plays card.
5. **AI checks first.** Run the build so testers never hit a crash:
   `forjia engine run --scene <scene> --seconds 60`, `forjia engine logs --since 30m`. Paper
   tests skip this. AI checks catch breakage, never fun.
6. **Run the round.** At least the scope minimum of testers (see Defaults), at least one who has
   never seen the game. Say only the task. Watch, do not help, do not explain. Record time to
   first fun moment, voluntary replays, where they quit, what they talk about. Ask the short
   questionnaire after play. Read [running fun tests](references/running-fun-tests.md).
7. **Compute the measures.** Voluntary replay rate, median minutes played without prompting,
   testers who explained the goal back, minutes to first fun moment; next-day return for longer
   tests. Ignore vanity measures. Read
   [measures and questionnaires](references/measures-and-questionnaires.md).
8. **Decide the round.** Compare with the success signal. Keep, change exactly one thing, or
   kill; write `decision`, `reason` and for a change the one `change`. If it is not fun yet ask
   the not-fun card; at the round limit ask the stop card again. Read
   [deciding keep, change, kill](references/deciding-keep-change-kill.md).
   In every round, also run `fun-review` steps 5–7 on the same build: its play rules and a fresh
   reviewer's scores name the weakest dimension, which is the best candidate for the one change.
9. **Run the checker:** `python scripts/check_fun_gate.py .forjia/fun-gate.json`. Fix every
   problem; read every warning. Change rounds loop back to step 4 with new first-time testers.
10. **Ask the verdict card.** Show the hypothesis, the last round's measures and one quote per
    finding. Write `verdict` (`passed` or `killed`), `verdict_reason` and `owner_confirmed: true`
    only after the person chose. Record the card in `.forjia/decisions.json`.
11. **One-shot runs: bot mode instead of steps 4, 6, 7 and 10, with no cards at steps 3 and
    8.** Set `"mode": "bot"` in the gate. The success signal is the bot bands and the round
    limit is the scope's; at step 8 the reviewer's `round_decision` (keep, change, kill) is the
    decision, and at the round limit without a keep it is kill. Each round: the bot plays the greybox at least the scope minimum of times, then
    `python scripts/summarize_bot_runs.py .forjia/bot-runs/<round>/ --json` gives the measures,
    and one change per round as usual. The task runs alone in the plan, so a change may edit the
    core code and must update `docs/mechanics.json` (and rerun its checker) in the same round.
    The verdict comes from a fresh reviewer agent:
    `reviewer_confirmed: true`, `owner_confirmed` stays false. Example:
    [bot gate](assets/fun-gate-bot.json).
12. **Confirm the gate:** `python scripts/check_fun_gate.py .forjia/fun-gate.json
    --require-passed`. Exit 0 lets `scope-and-milestones` move to the vertical slice. A kill
    goes back to `design-pillars` or `mechanics-design` with the lesson.

## Defaults

| Item | Default | Source |
|---|---|---|
| Hypothesis | one sentence per core loop, "players enjoy X because Y", tied to a pillar | common practice; playcentric goals (Fullerton) |
| Build | paper or greybox first; engine prototype only when feel or timing is the question | Fullerton; GDC Europe 2011 (Davis) |
| Art and content before the gate | placeholder only | common practice |
| Testers per round | jam 3, indie 5, aa 8, aaa 12, at least one first-time | common practice; Nielsen 2000 is about usability problems, not fun |
| Bot runs per round (bot mode) | jam 20, indie 50, aa 100, aaa 200 | common practice |
| Bot bands for a pass | completion 0.2–0.95, stuck at most 0.1, action variety at least 0.5, skill gap at least 0.1, single-action wins at most 0.1, no unbalanced choice | common practice |
| Rounds before re-deciding | jam 2, indie 4, aa 6, aaa 6 | common practice |
| Changes per round | one | common practice; RITE fixes as soon as a problem is clear (Medlock et al. 2002) |
| Session | 15–30 min of play, then 5 min of questions | common practice |
| Questionnaire | 3–5 own Likert items, 1–5 scale, after play | common practice |
| Success signal | most testers start another go unprompted | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Paper or a 1–2 hour greybox; 3 testers per round, 1–2 rounds; replay and explain-back only. |
| indie | Up to 4 rounds of 5 testers; full measures; next-day return for loops meant to bring players back. |
| aa | Up to 6 rounds of 8+; several hypotheses (core and session loop); recorded sessions; a second reviewer reads the gate. |
| aaa | Dedicated user research; 12+ per round across player segments; validated questionnaires used under their licence terms; gate per feature team. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Gate file valid | `python scripts/check_fun_gate.py .forjia/fun-gate.json --json` | exit 0 |
| Build runs (digital tests) | `forjia engine run` and `forjia engine logs` envelopes | exit 0, zero errors |
| Evidence per round | observer notes or recordings in `docs/fun-tests/ROUND/` | every measure traces to notes |
| Person confirmed (people mode) | `.forjia/decisions.json` entry for the verdict card | choice matches `verdict` |
| Reviewer confirmed (bot mode) | `reviewer_confirmed: true` and an `auto` entry in `.forjia/decisions.json` | verdict matches the reviewer's |
| Ready for production | `python scripts/check_fun_gate.py .forjia/fun-gate.json --require-passed` | exit 0 |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| Beautiful prototype, nobody replays | Polish before the loop works | Back to greybox; test the verb alone |
| Feature list grows each round | Adding features to fix a boring core | One change per round; if three changes fail, ask the not-fun card |
| "Everyone loved it" | Only friends or yourself tested | First-time testers who owe you nothing; watch behaviour |
| All answers are "yes, fun!" | Asked "is it fun?" directly | Watch replay and quit points; ask what they were thinking |
| Round 7 of the same idea | Sunk-cost continuation | Respect the round limit; ask the stop card |
| Testers stuck on controls | Usability noise hides the fun question | Fix the blocker, note it, retest |
| Gate passes on a crash-free build alone | AI checks treated as a fun test | AI checks function; only people show fun |
| Several changes, measures improve | Cannot tell what helped | Test one change per round |
| Verdict written by the AI | Skipped the card | Ask the verdict card; `owner_confirmed` stays false until they choose |
| Bot gate passes, people find it dull | Bots measure learnability, not fun | Report says so; watch people play after the run |
| Bot always wins | Bot reads state a player cannot see, or the loop is trivial | Random-with-goal policy; completion band tops at 0.95 |
| Bot bands pass, the loop is shallow | Only learnability was measured | Skill gap (greedy vs random), single-action wins and choice balance are required too |

## Explain to the user

"Before we make levels, art or music, I checked that the core of your game is fun on its own.
New players tried a rough version while we watched without helping, and we counted who wanted
another go. That tells us whether to build on this idea, change one thing, or try another,
before time goes into content."

## Resources

- [Fun hypothesis and prototypes](references/fun-hypothesis-and-prototypes.md): read at steps
  2 and 4 for hypothesis sentences, pillar links and choosing paper, greybox or engine.
- [Running fun tests](references/running-fun-tests.md): read at steps 5–6 for recruiting,
  the session script, what to watch and the observer notes.
- [Measures and questionnaires](references/measures-and-questionnaires.md): read at steps 3,
  6 and 7 for behaviour measures, vanity measures, Likert items and licensed questionnaires.
- [Deciding keep, change, kill](references/deciding-keep-change-kill.md): read at steps 8
  and 10 for decision rules, time-boxes, pivots and the verdict card.
- [Example gate](assets/fun-gate.json) and [format guide](assets/fun-gate-format.md): copy at
  step 1; read the format when a check fails.
- [Bot fun gate](references/bot-fun-gate.md) and [bot example](assets/fun-gate-bot.json): read
  at step 11 in a one-shot run for the harness, the log format and the bands.
- `scripts/summarize_bot_runs.py`: turns `.forjia/bot-runs/` JSONL logs into a bot round's
  measures. Run at step 11. `--json`; exit 0 ok, 1 no complete run, 2 bad input.
- `scripts/check_fun_gate.py`: run at steps 9 and 12, and from the router before content work.
  `--json`, `--require-passed`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `design-pillars`: pillars and target aesthetics each hypothesis serves.
- `mechanics-design`: designs and tunes the mechanics this gate tests; gets killed ideas back.
- `design-lessons`: published lessons and post-mortems to draw hypotheses and pivots from.
- `fun-review`: the core-loop card before code, play rules and a fresh reviewer's scores each round.
- `playtesting`: full sessions, think-aloud and the issue log for later builds.
- `prototype-fast`: builds the throwaway test.
- `game-loop` (upstream): builds a whole small game; run this gate on its core loop first.
- `scope-and-milestones`: milestones; the gate is the prototype milestone's exit criterion.
- `gamedev-router`: runs `--require-passed` before routing content production.
- `game-feel`: juice and polish, only after the gate passes.
- `decision-cards`: how every question here is asked.

## Sources

- Fullerton, T. *Game Design Workshop: A Playcentric Approach to Creating Innovative Games*,
  5th ed., A K Peters/CRC Press, 2024 (experience goals, prototyping, playtesting):
  https://www.routledge.com/link/link/p/book/9781032607016
- Schell, J. *The Art of Game Design: A Book of Lenses*, 3rd ed., A K Peters/CRC Press, 2019;
  Lens of Fun, Lens of the Toy, Lens of Risk Mitigation, Lens of Playtesting (names checked in
  the 2nd edition contents; numbering differs between editions):
  https://www.routledge.com/The-Art-of-Game-Design-A-Book-of-Lenses-Third-Edition/Schell/p/book/9781138632059
- Johnson, S. "Analysis: Sid Meier's Key Design Lessons", Game Developer, 2009 (reports Meier
  calling the prototype-play-adjust loop "finding the fun"; iterate early, make big changes):
  https://www.gamedeveloper.com/game-platforms/analysis-sid-meier-s-key-design-lessons
- Nielsen, J. "Why You Only Need to Test with 5 Users", Nielsen Norman Group, 2000 (usability
  problems; several small rounds; 3–4 per distinct user group):
  https://www.nngroup.com/articles/why-you-only-need-to-test-with-5-users/
- Medlock, M., Wixon, D., Terrano, M., Romero, R., Fulton, B. "Using the RITE method to improve
  products", Usability Professionals Association, 2002: https://en.wikipedia.org/wiki/RITE_Method
- Ambinder, M. "Valve's Approach to Playtesting", GDC 2009 (designs as hypotheses, playtests as
  experiments): https://cdn.fastly.steamstatic.com/apps/valve/2009/GDC2009_ValvesApproachToPlaytesting.pdf
- Davis, R. "Where's the Fun? How to Test Your Game Before You Build a Thing", GDC Europe 2011
  (paper prototypes): https://gdcvault.com/play/1014938/Where-s-the-Fun-How
- Cronin, B. G. "Playtesting Process for Ultra Small Teams", GDC 2026 slides:
  https://media.gdcvault.com/gdc2026/Slides/Cronin_Brian_PlaytestingProcessForUltraSmallTeams.pdf
- Cadwell, T. "Prototype: Building a Game's Substance", Riot Games, 2020 (throwaway prototypes,
  pivot or cancel): https://www.riotgames.com/en/r-and-d-office/prototype-building-a-games-substance
- Supercell, "What We've Learned from Failures", 2026 (killed projects, champagne for the
  courage to try): https://supercell.com/en/news/learning-from-failures/
- IJsselsteijn, W. A., de Kort, Y. A. W., Poels, K. *The Game Experience Questionnaire*,
  Technische Universiteit Eindhoven, 2013 (private study or research; no commercial use):
  https://pure.tue.nl/ws/portalfiles/portal/21666907/Game_Experience_Questionnaire_English.pdf
- Ryan, R. M., Rigby, C. S., Przybylski, A. K. "The Motivational Pull of Video Games: A
  Self-Determination Theory Approach", *Motivation and Emotion*, 2006; PENS terms (academic use;
  commercial use needs permission):
  https://selfdeterminationtheory.org/player-experience-of-needs-satisfaction-pens/
- Last verified: 2026-12-17. Not verified: any attribution of "find the fun" to Will Wright;
  Meier's wording beyond Johnson's report; RITE paper page numbers; PENS full terms page; Schell
  3rd edition lens numbers.
