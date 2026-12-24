# Running fun tests

Contents: how many testers · who to recruit · before the session · AI checks · the session
script · what to watch · not helping · after play · notes per round · remote tests · common
mistakes

## How many testers

Use the scope minimum per round (jam 3, indie 5, aa 8, aaa 12; common practice) with at least
one first-time tester; the checker enforces both.

What the published numbers do and do not say:

- Jakob Nielsen's "Why You Only Need to Test with 5 Users" (Nielsen Norman Group, 2000) is about
  finding **usability problems**: with his model, about five users reveal most of the problems
  in one design, and several small rounds with fixes in between beat one big round. For distinct
  user groups it recommends 3–4 users per group. It says nothing about whether a game is fun.
- What carries over: small rounds, fixing between rounds, and new people each round.
- What does not: a fun verdict is a judgement about behaviour across people, so one round of
  five is weak evidence. That is why the gate asks for the measures to hold in the last round
  after earlier rounds, and why bigger scopes test more people per round.
- Brian Cronin's GDC 2026 talk on playtesting for very small teams reports that, in his
  experience, three testers per round is usually enough to find what matters; that is one
  practitioner's experience, fitting jam scope.

## Who to recruit

1. **People who have never seen the game** and roughly match the audience. They are the only
   ones who can show whether a newcomer finds it fun.
2. **Friends or family who have not seen it**: easy to find; they are kind, so rely on what they
   do, not what they say.
3. **Strangers from an online community** (a forum, a local game-dev meetup, a Discord): more
   honest, harder to watch; prefer a recorded screen and voice.
4. **The author and team**: useful for AI-like checks (does it run, is the loop complete) but
   never count as first-time testers. Mark rounds where only the author played as
   `"tester_sources": ["self"]`; such rounds cannot pass the gate.

New first-time testers every round. A tester from round 1 has learned the game; mark them as
returning (`testers` counts them, `first_time_testers` does not).

## Before the session

- One page: the hypothesis, the expected moment, the success signal, the task.
- A build that starts in one click or a paper kit laid out in order.
- An observer sheet (reuse the one from `playtesting`) with columns: time, what they did, what
  they said, emotion.
- A stopwatch or an in-game log of replay starts, session length and quit points.
- Consent to record, if recording.

## AI checks

For digital builds, before any person plays:

- `forjia engine run --scene <scene> --seconds 60`: no exception.
- `forjia engine logs --since 30m`: zero errors.
- `forjia engine capture` at the start view: the screen is not blank.
- Where the engine skill offers scripted input, play the loop once start to restart.

These catch crashes and soft-locks so a person's session is not wasted. They never answer the
fun question: a machine cannot show delight, boredom or confusion.

## The session script

1. "Thanks for helping. We are testing the game, not you. There are no wrong answers."
2. "Please say what you are thinking as you play, even small things."
3. Give the task only: "Play until you want to stop." Do not explain rules beyond what the
   game shows, unless it is a paper test where the rules sheet is part of the build.
4. Do not mention how long they should play. Session length without prompting is a measure.
5. When they stop, ask: "Would you like to play again?" and record the answer, but only after
   noting whether they already started another go on their own.

## What to watch

Record behaviour with a timestamp:

- **First fun moment**: laugh, lean in, "oh!", a plan said aloud, an immediate restart after
  failure. Note the minute.
- **Voluntary replay**: they start another go without being asked.
- **Quitting points**: the moment attention drops (phone, sigh, looking around) and the moment
  they stop.
- **What they talk about**: the loop's choice (good sign) or the art, the controls, a bug
  (the loop is not yet the focus).
- **Explaining the goal**: at the end, "In your own words, what were you trying to do?" Count
  answers that match the design.
- **Confusion**: where they hesitate or ask. Log it; it may be a usability blocker hiding the
  fun.

## Not helping

- Do not help, hint, or explain. Helping removes the problem from the data.
- If they are stuck for a few minutes on something unrelated to the hypothesis (a control, a
  bug), unblock them, note the time, and record it as a blocker for the next round.
- Keep your face neutral. Testers read the designer's disappointment.

## After play

1. Open questions first: "What was going through your mind when <the moment you saw them
   hesitate>?" "What would
   you do differently next time?"
2. Then the short questionnaire (3–5 Likert items; see the measures reference).
3. Never ask "Is it fun?" or "Did you like it?": people answer politely. Watch behaviour
   instead.

## Notes per round

Save in `docs/fun-tests/ROUND/`: the one-page plan, observer sheets, recordings or links,
questionnaire answers, the engine envelopes. Summarise into the gate's `observations` as
behaviour ("4 of 6 restarted within 5 s"), not fixes ("add more <resource>").

## Remote tests

- Ask for screen and voice recording; unmoderated tests lose the moment-by-moment reactions.
- Send the build and a two-line task; do not send a rules explanation the game does not show.
- Measures still come from behaviour: the recording shows replay, session length and quits.

## Common mistakes

- Testing with the same people every round.
- Explaining the game before play, then counting "explained the goal" as a success.
- Telling testers to play "for about ten minutes", which destroys the session-length measure.
- Letting the author count as a tester.
- Mixing a fun test with a bug hunt; the AI checks and `playtesting` own bugs.
