# Finding the idea

Contents: why, what is needed first, the steps, the idea card, when to skip it, the rules the script checks.

## Why

- A model that is asked for ideas gives everybody the same few. Asking it to be "more creative" or
  "bolder" does not widen them; making it reason from different points does.
- A random theme gives variety and little sense. The ideas grow here from the request itself: from
  what every game of that kind does without asking why. Known new rules were found that way
  (`signature-rule`, how shipped games got there).
- A new theme on the same hands is a copy. An idea counts when the player decides something they
  do not decide in other games.
- Seeing a finished example pulls every idea toward it. So nothing here shows one, and the names
  of shipped games come after the ideas, not before.
- What worked in shipped games is the base: `design-lessons` keeps what was new in games that sold
  and in games that failed, with figures. First you get the principles without names, then the
  games themselves, to learn from what people praised and complained about.
- Models judge creativity badly, and prefer their own. A judge only compares ideas; the person
  chooses.

## What is needed first

Ask the seed question ([interview](../../gamedev-start/assets/interview.md), Soul) before you show
any idea: after an option, people remember in its direction. Everything the person said holds: the
search fills what they left open and never changes what they asked for.

## The steps

1. **The first ideas and the habits.** Start a fresh agent and give it only the person's words:
   "Write the ten ideas anybody would have for this, one sentence each. Then write eight habits:
   things every game of this kind does. For each, why it began (a limit of the machine, a cost, a
   belief about players, a custom) and what it costs the player today." Habits are about what is
   done, shown or told in play, never about themes; with no genre in the words, about games of that
   size and device. Save `.forjia/soul/first-ideas.json`: `{"written_by", "prompt", "ideas",
   "habits": [{"does", "why", "now"}]}`. No subagents in this tool: write them yourself before
   anything else and say so in `written_by`.
2. **Draw.** `forjia run game-soul/ideas.py draw .forjia/soul/first-ideas.json --out
   .forjia/soul/ideas.json` gives twelve starting points: a habit, a question that doubts it and
   something that worked in the market. Never draw again to get nicer ones.
3. **Reason twelve ideas out**, one per point, all in the same turn. Answer the question about the
   habit: if that were so, what would the player do, what would they have to decide, and what kind
   of place and hero would need it? The place and the hero come last and from the rule, so that
   they belong together. What worked is a hint, not a part: use it only when it fits. When a
   question makes no sense for its habit, answer the nearest one that does. What the person asked
   for stays the centre: a racing game is about racing. One rule only, and it must be possible to
   do it with the hands in the first minute. Fill
   `line` (one sentence a stranger understands), `keeps` (their words it holds on to), `verb`,
   `conflict`, `place`. What they already decided goes in `fixed` with their words
   (`{"place": "in my town"}`) and may repeat.
4. **Compare.** Another agent, which did not write them, fills every `nearest`: the first idea
   closest in meaning, whether the player would do the same thing (`same`), and what is
   different. Other words for the same thing are `same: true`.
5. **Take three** that are not `same` and differ in verb, conflict and place. Choose by how much
   the player decides because of the rule and how much of the person they hold, never by how easy
   they are to build or how strange they sound. Write `first_minute` (what the hands do and what
   answers on the screen; if you cannot, the idea is not clear: take another), the `rule`, the
   `feeling`, the `decision` (`when` the rule makes the player choose, and `between` what), three
   `turns` (situations only this rule can create), why the place and the hero `fits` the rule, what
   is `known` (two or more things) and the one or two `new` ones. Every field answers its own
   question: the script refuses a sentence used twice. Then the judge takes the rule out of each
   and writes in `without` what is `left` to play. When the hands would do the same
   (`same_game`), or the parts do not need each other (`holds_together` false), take another idea.
6. **Look at the market.** For each of the three, find the shipped game closest to it
   (`forjia run design-lessons/market.py games`, then a web search): what people
   praised, what they complained about, and the page that says so. Keep the good part, change the
   part that failed. Search the rule too, without its theme, in the catalogue of known rules
   (`forjia run signature-rule/known_rules.py search "<what the player does>" "<the same in other
   words>"`, in English) and on the web ("game where the player ..."): if a game asks the player for
   the same decision, take another idea, however new its theme is. Nothing found does not prove
   that the rule is new. Never open the catalogue before this step.
7. **Show the card.** `forjia run game-soul/ideas.py card .forjia/soul/ideas.json` checks everything and
   gives the three in a random order.
8. **Record** the answer in `chosen` and run `forjia run game-soul/ideas.py check
   .forjia/soul/ideas.json`. The chosen line becomes the pitch, its feeling `soul.core_emotion`
   and its rule `soul.odd_rule`. `signature-rule` then carries the rule into play: the `pillars`
   task starts from its `decision` and its `turns`.

## The idea card

One card replaces the pitch, the feeling and the odd rule cards. "Which of these would you
play?" Each option is one sentence with what you do, its rule and how it feels, in plain words
and in the person's language, plus the closest real game when it helps ("in the line of ..."). No
option is recommended: this is the one card where a recommendation takes the choice away. Do not
say which is hard to build; look at that after they choose, and tell them then what it costs. The
last option is "Other: mix them or tell me yours".

- They mix two or change one: restate it in one sentence, record `idea: own` with their words.
- "You decide": the judge puts first the idea whose rule gives the player the most different
  decisions and holds together best. Take it, record `by: delegated` with their words and the
  judge's reason in `why`.
- None convinces them: ask what is missing, and write three more from the ideas left. Do not draw
  again unless their answer changes the prompt.

## When to skip it

- Their words already say what you do and the rule that makes it special: write
  `{"prompt": ..., "own_idea": "<their words>"}`. A clear idea is never pushed aside.
- A tech demo or a prototype has no search: it shows what they asked to see.
- A run that got past the kickoff without this file: do the steps in `soul-bible` as the person
  would want from the brief, with `by: delegated`, and say it in the report.

## The rules the script checks

| Rule | Value | Source |
|---|---|---|
| First ideas before the draw | 10 | common practice |
| Habits | 6 or more, each with why it began and what it costs now | common practice |
| Starting points, ideas | 12, one idea each | common practice |
| Spread among the twelve | 8 verbs, 6 conflicts, 6 places, except what the person fixed | common practice |
| Shown | 3, different in verb, conflict and place | common practice |
| First minute | told in a sentence for each shown | common practice |
| Decision, turns | 2 or more things to choose between; 3 situations only the rule creates | common practice |
| Without the rule | the judge says it is not the same game, and that the parts need each other | `signature-rule` |
| Known things | 2 or more | interest needs the new thing to be understood (Silvia 2005) |
| New things | 1 or 2, at least one in play, look, structure or company, not only in the story | `design-lessons` `market.json`, fact `new-in-play` |
