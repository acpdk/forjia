---
name: decision-cards
description: >
  Asks the person every decision that shapes their game as a decision card: one question, two to
  four concrete options with what each means for the game, one recommended with its reason, and
  always a last free option to describe what they want in their own words. Works in any AI tool:
  uses the tool's built-in choice prompt when it has one, otherwise a numbered text card. Use
  whenever a skill reaches a decision point, or the person says "ask me more" or "let me choose".
  Not for technical internals the person never sees (decide those and say what you chose).
---

# Decision cards

Turn every choice that belongs to the person into a short card they can answer with one tap or one
number, and that always leaves room to say exactly what they want. People using ForjIA usually do
not know the tools, so a card gives them real options with plain consequences instead of an open
question they cannot answer, and the free option keeps their own ideas in charge.

## When to use

- A skill reaches one of its `## Decision points`.
- Two or more reasonable paths change what the player sees, hears, feels or pays, or change the
  project's size, time or money.
- The person says "ask me", "let me choose", "give me options" or seems unsure.

**Not this skill:** engine versions, file formats, folder layout, code structure and other
internals the person never sees: decide those yourself with the skill's defaults and say what you
chose in one line. Final approval of installs or anything that cannot be undone still needs an
explicit yes (`gamedev-start`, `tool-setup`, `release-checklist`).

## Inputs

- The decision point and its options from the skill you are running.
- `game.yaml`: `game.scope`, `game.art_style`, `game.genre`, `collaboration.mode` (`oneshot`,
  `phased` or `guided`; missing means `guided`) and `collaboration.questions` (`few`, `normal` or `many`;
  missing means `normal`).
- `.forjia/brief.json` in a one-shot run: the kickoff answers that settle most later choices.
- `.forjia/decisions.json`: decisions already taken; `forjia project context` gives those in
  force, without the replaced ones. Never ask again what is recorded there unless
  the person reopens it.

## Decision points

This skill (`decision-cards`) is the format. Its own choice is how many cards to show:

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How involved do you want to be? | normal: I ask at each creative choice / many: also ask about details and technical trade-offs / few: only the big choices, you decide the rest | *Always* in guided mode, at the start of a new game (`gamedev-start`), or when the person says "ask me more" or "ask me less". In one shot the kickoff round replaces it |

## Workflow

1. **One shot: answer it yourself.** With `collaboration.mode: oneshot` or `phased`, cards are
   shown only in the kickoff round (`gamedev-start`), and their entries carry `"kickoff": true`
   (plus `"from_prompt": true` when the opening message already answered the card unasked, or
   `"inferred": true` with a quoting `reason` when the card plan inferred or decided it,
   `gamedev-start` reading the prompt);
   a phased run also shows the key cards of each phase stop, asked by `game-orchestrator` alone,
   and their entries carry `"phase_stop": true`. After `.forjia/brief.json` exists, never show a card:
   take the option the brief or the pillars imply, else the recommended one, record it with
   `"auto": true` and a `reason` (step 7), and keep working. A row marked *Taste* never falls back
   on a recommended option: see [Taste](#taste). In a parallel run, workers put the
   decision in their report and the orchestrator records it (`game-orchestrator`).
2. **Decide whether to ask (guided).** Ask when the choice is on the skill's decision list or changes what
   the player experiences, scope, time or money. With `collaboration.questions: few`, ask only the
   decisions marked *Always*; with `many`, also offer cards for detail choices (exact colours,
   timings, names) and visible technical trade-offs (resolution, frame rate target, online service).
3. **Build the card.** One question, verb first, in the person's language (the card is for the
   person; its record in `.forjia/decisions.json` is in English, for agents), no jargon (explain a
   needed term in four words). Two to four options, each with a short label, one plain sentence
   on what it means for the game, and a known example when it helps ("like *Hades*"). Put the
   recommended option first, marked "(recommended)", with a one-line reason tied to their game.
   Options must really differ; never pad to reach four. Every option is one you can deliver: say in
   its consequence what it needs or costs, and leave out what cannot be done (`viability-check`).
   On a *Taste* row the recommendation is worked out for this game ([Taste](#taste)). The idea
   card of the kickoff (`game-soul`) recommends none.
4. **Always offer the free option last:** "Other: describe what you want in your own words."
   In a text card it is the last numbered line. In a built-in choice prompt that already shows its
   own free-text field (Claude Code's `AskUserQuestion` does), that field is the free option; if
   the prompt has no free-text field, make the last choice "Other" and ask for their words after.
5. **Show it.** If the AI tool has a built-in choice prompt, use it: the card question as the
   question, a short header (Claude Code allows 12 characters), options as choices (2–4 each), the
   consequence and reason as each option's description, "(recommended)" in the first label.
   Otherwise print the [text card](assets/card-template.md) exactly. One card per message; a
   prompt that shows several questions at once (Claude Code: up to 4) may take up to three
   related cards. Check a text card with `forjia run decision-cards/check_card.py card.md` when unsure.
6. **Read the answer.** A number or label picks that option. "You decide", "whatever" or no
   preference picks the recommended one; say so. A free answer: restate it as a concrete choice
   in one sentence ("So: pixel art at 32 px, warm palette, like *Eastward*. Right?") and ask one
   follow-up card only if a part that matters is still open.
7. **Record it.** Append to `.forjia/decisions.json` (see [decision log](references/decision-log.md)),
   then run `forjia run decision-cards/check_decisions.py .forjia/decisions.json`. Write the result where the
   skill keeps it too (`game.yaml`, `docs/game-sheet.md`, the design doc).
8. **Keep going.** Continue the work with the choice; do not wait on decisions that are not needed
   yet. Group later decisions into the next card when their turn comes.

## What the person says in the chat

A decision does not need a card. When a message of the person decides, changes or rejects something
of the game, a plain "I don't like this" included, record it before you build on it, in
every mode:

1. `question`: the choice it settles. When the log already holds that question, copy its text and
   add `"reopen": true`: that is what puts the old answer out of force.
2. `choice`: what they want, or what they do not want, concrete enough for an agent that never saw
   the chat. `"said": true`, with their words in `reason`.
3. A wish about one part names it (`task` when the plan has its task); about the whole game, leave
   `task` out.

Then correct each file that still says the old thing (`game.yaml`, the brief, the design doc).
A question, or a fault to repair that settles nothing for later, is not a decision.

## Taste

A row whose "Ask when" starts with *Taste* is about what the game looks, sounds or plays like: no
option is better before you know the game, and the order of the table means nothing. The option
that fits most games is the one that makes this game look like them.

1. Read the seed, the feeling, the odd rule and the pitch (`game.yaml`, the brief), the pillars
   and `docs/style-bible.md`, with the decisions already taken.
2. Say in one sentence what they ask of this choice, before you look at the options.
3. Take the option that does it. When none does, write your own: the options are examples of the
   range, not a list to pick from.
4. Write the `reason` with the words of the game it comes from. "It is the default", "it is
   consistent" or "it is common in the genre" is not a reason. When the game says nothing about
   it, go back to the seed; do not take the first option.

When the card is shown to the person, build its options from step 2 and recommend the one the game
asks for, with that reason. "You decide" gets the same answer.

## Defaults

- 2–4 options plus the free option; 3 is the usual sweet spot (common practice in choice design:
  more options slow people down without better choices).
- Labels at most 5 words; each consequence one sentence, at most about 25 words.
- At most one card per message, three when the tool shows several questions together.
- `collaboration.questions: normal` unless the person chose otherwise.
- Visual and audio choices: show or link a reference (a sketch, a capture, a short sound) when the
  skill can make one cheaply, because people choose looks and sounds by seeing and hearing them.

## Depth by scope

| Scope | Cards |
|---|---|
| jam | Only *always* decisions unless the person chose `many`; time is short, recommended options carry the rest. |
| indie | Every decision point in each skill. |
| aa | Every decision point; record the reason for each choice in the design doc. |
| aaa | Every decision point; decisions that affect other teams go to the milestone review. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Card format (text cards) | `forjia run decision-cards/check_card.py card.md` | exit 0: one question, 2–4 options, one recommended, free option last |
| Decisions recorded | `forjia run decision-cards/check_decisions.py .forjia/decisions.json` | exit 0: every entry has question, choice and source skill |
| No card after the kickoff (one shot) | `forjia run decision-cards/check_decisions.py .forjia/decisions.json --oneshot-since YYYY-MM-DD` with the brief's date, plus `--phased` in a phased run | exit 0: every entry from the kickoff on is `kickoff` or `auto`, or `phase_stop` in a phased run |

## Gotchas

| Symptom | Cause | Fix |
|---|---|---|
| The person answers "I don't know" | Options were technical or abstract | Rewrite as what the player sees or feels, with an example game |
| The person keeps typing long answers | The options missed what they wanted | Use their words to shape the next card's options |
| Cards about engine versions or formats | Asking what the skill should decide | Decide, say what you chose in one line |
| The same question asked twice | Decision not recorded | Read `.forjia/decisions.json` before every card |
| A card appears in the middle of a one-shot run | Guided habit | After the kickoff, decide, record with `"auto": true`, continue |
| Every game ends up with the same look or sound | A *Taste* row was answered with its first option | Follow [Taste](#taste): the reason quotes the game |
| Four options that barely differ | Padding | Drop to two or three real choices |
| Work stops while waiting for an answer | Card asked too early | Ask only when the choice is needed; continue other work meanwhile |
| No free option because "the tool adds one" | The tool did not | Add the "Other" line yourself unless it is visible |

## Explain to the user

"I'll ask you each choice that shapes your game as a short card: a few options with what each
means, my recommendation, and always a last option to tell me exactly what you want in your own
words. If you'd like more or fewer questions, just say so."

## Resources

- [text card](assets/card-template.md): the exact layout for tools without a choice prompt. Read
  before the first text card.
- [decision log](references/decision-log.md): format of `.forjia/decisions.json`. Read before
  recording the first decision.
- `scripts/check_card.py`: checks a text card. Run when writing cards by hand.
- `scripts/check_decisions.py`: checks the decision log. Run after recording.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `gamedev-router`: routes the work; each skill it loads lists its decision points.
- `design-pillars`: pillars are the tie-breaker when recommending an option.
