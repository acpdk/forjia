# Measures and questionnaires

Contents: behaviour first · measures that matter · computing them · vanity measures · the
success signal · questionnaires · own Likert items · published questionnaires and licences ·
reading the numbers · common mistakes

## Behaviour first

Players are often unable to explain why they act as they do, and they answer questions
politely. Valve's 2009 GDC playtesting talk notes the limits of Q&A (group pressure, biased
wording, players not knowing why they act). So the gate's required measures are behaviour;
questionnaires add colour, never the verdict.

## Measures that matter

| Measure | Gate key | What it shows |
|---|---|---|
| Voluntary play ("one more go") | `voluntary_replay_rate` | share of testers who start another go without being asked |
| Session length without prompting | `median_minutes_played` | median minutes before they stop on their own |
| Explaining the goal back | `explained_goal` | testers whose own-words goal matches the design |
| Time to first fun moment | `minutes_to_first_fun` | how quickly the loop delivers its promise |
| Asking to play again | `asked_to_play_again` | testers who ask after the session ends |
| Finishing the test | `finished_test` | testers who complete the test level or task |
| Return next day | `return_next_day_rate` | longer tests: share who come back on their own |

Required for a passed verdict: the first three, in the last round.

## Computing them

- **Rates** are counts divided by testers in that round, from 0 to 1. 4 of 6 is 0.67.
- **Median minutes**: sort session lengths, take the middle one (mean of the two middle ones
  for an even count). The median resists one tester who played for an hour.
- **Minutes to first fun**: median of each tester's first observed fun moment; testers with no
  such moment count as their whole session length and are noted in observations.
- **Explained goal**: count only answers that match the design in substance; "collect stuff"
  for a game about rationing time does not count.
- **Return next day**: for tests that span days, send the build and do not remind them; count
  who opened it again.

Round numbers honestly: write 0.67, not "about 0.7"; write what was counted in
`observations`.

## Vanity measures

These look like progress and do not show fun:

- Total hours played by the team.
- Number of features, levels or assets in the prototype.
- "Everyone said they liked it."
- Social media likes on a screenshot or trailer.
- Wishlists before anyone has played (they measure the pitch, not the loop).
- Completion rate of a test level that testers were asked to finish.
- Session length when testers were told how long to play.

Record them elsewhere if useful; never use them for the gate decision.

## The success signal

Pick it with the person (success card) before the round, so the result is not read to fit.

- **People ask to play again or start another go on their own** (recommended): the most
  direct sign of fun. A common starting bar is most testers (above half) replaying without
  prompting (common practice).
- **They finish the test level**: easier to reach; shows clarity and pull, not that they want
  more.
- **They explain the goal**: shows understanding; necessary but not sufficient.

Write the bar as numbers in the gate notes, e.g. "voluntary_replay_rate ≥ 0.6 and median
minutes ≥ 15 for a loop meant to hold a sitting" (illustrative; set your own).

## Questionnaires

Use a short questionnaire after play, never during. Keep it under two minutes.

### Own Likert items

Write 3–5 statements tied to the hypothesis, rated 1 (strongly disagree) to 5 (strongly
agree). For a game of risky choices, for example:

1. I wanted to play another round when I stopped.
2. I understood what I was trying to do.
3. I thought about whether the risk was worth it.
4. I felt clever when a risk paid off.
5. I got bored at some point. (reverse item; note where)

Rules (common practice in survey design):

- One idea per item; no "and".
- Neutral wording; no "How much did you love...".
- Mix in one reverse item to catch people agreeing with everything.
- Report the median and the spread per item; with five testers, never a percentage.

### Published questionnaires and licences

Validated questionnaires measure broader player experience. Check the terms before use and
cite them properly.

- **Game Experience Questionnaire (GEQ)**: IJsselsteijn, W. A., de Kort, Y. A. W., & Poels,
  K. (2013). *The Game Experience Questionnaire*. Technische Universiteit Eindhoven. The
  repository copy states that copyright stays with the authors and allows one copy for private
  study or research, with no further distribution and no use for profit or commercial gain.
  It has a core module, a social presence module, a post-game module and a short in-game
  version. The GEQ was not published with a full peer-reviewed validation, and a 2018 study
  (Johnson, Gardner, Perry) found only partial support for its factor structure. Use it for
  research projects under its terms; for a commercial game, ask the authors first.
- **Player Experience of Need Satisfaction (PENS)**: based on Ryan, R. M., Rigby, C. S., &
  Przybylski, A. K. (2006), "The Motivational Pull of Video Games: A Self-Determination Theory
  Approach", *Motivation and Emotion*. The Center for Self-Determination Theory lists PENS as
  copyrighted: download needs agreement to its terms, academic use is permitted, and commercial
  use needs its permission.

Do not copy items from these questionnaires into the game's own files or skills; link to the
source and follow its terms. For most indie and jam tests, own Likert items are enough.

## Reading the numbers

- Small samples swing: one tester moves a rate by 0.2 in a round of five. Look at the direction
  over rounds and at the observations together.
- Behaviour beats ratings: high Likert scores with no voluntary replay means polite testers.
- A rising time to first fun after a change means the change added friction.
- If explained goal is low, fix clarity before judging fun; confused players cannot enjoy the
  loop's choice.

## Common mistakes

- Choosing the success signal after seeing the results.
- Counting a replay the observer suggested.
- Averaging minutes when one tester played far longer than the rest.
- Using a validated questionnaire without checking its licence.
- Reporting "80% liked it" from five people.
