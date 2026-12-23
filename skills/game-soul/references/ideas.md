# Finding the idea

Contents: why, what is needed first, the steps, the idea card, when to skip it, the rules the script checks.

## Why

- A model that is asked for ideas gives everybody the same few. Different points to start from
  widen them; asking it to be "more creative" or "bolder" does not.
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

1. **The first ideas.** Start a fresh agent and give it only the person's words: "Write the
   ten ideas anybody would have for this, one sentence each." Save
   `.forjia/soul/first-ideas.json`: `{"written_by", "prompt", "ideas"}`. No subagents in this
   tool: write them yourself before anything else and say so in `written_by`.
2. **Draw.** `python scripts/ideas.py draw .forjia/soul/first-ideas.json --out
   .forjia/soul/ideas.json` gives twelve starting points. Never draw again to get nicer ones.
3. **Write twelve ideas**, one per point, all in the same turn. A point is a spark, not a list of
   parts: take the one part of it that makes you see somebody playing, and drop the other two. An
   idea that holds all three is a riddle. The eyes are a way to look, so the hero is seldom
   somebody with that job. What the person asked for stays the centre: a racing game is about
   racing. One rule only, and it must be possible to do it with the hands in the first minute. Fill
   `line` (one sentence a stranger understands), `keeps` (their words it holds on to), `verb`,
   `conflict`, `place`. What they already decided goes in `fixed` with their words
   (`{"place": "in my town"}`) and may repeat.
4. **Compare.** Another agent, which did not write them, fills every `nearest`: the first idea
   closest in meaning, whether the player would do the same thing (`same`), and what is
   different. Other words for the same thing are `same: true`.
5. **Take three** that are not `same` and differ in verb, conflict and place. Choose by how
   clearly you can picture playing them and how much of the person they hold, never by how easy
   they are to build or how strange they sound. Write `first_minute` (what the hands do and what
   answers on the screen; if you cannot, the idea is not clear: take another), the `rule`, the
   `feeling`, what is `known` (two or more things) and
   the one or two `new` ones.
6. **Look at the market.** For each of the three, find the shipped game closest to it
   (`python <skills>/design-lessons/scripts/market.py games`, then a web search): what people
   praised, what they complained about, and the page that says so. Keep the good part, change the
   part that failed. If that game is the same idea, take another idea.
7. **Show the card.** `python scripts/ideas.py card .forjia/soul/ideas.json` checks everything and
   gives the three in a random order.
8. **Record** the answer in `chosen` and run `python scripts/ideas.py check
   .forjia/soul/ideas.json`. The chosen line becomes the pitch, its feeling `soul.core_emotion`
   and its rule `soul.odd_rule`.

## The idea card

One card replaces the pitch, the feeling and the odd rule cards. "Which of these would you
play?" Each option is one sentence with what you do, its rule and how it feels, in plain words
and in the person's language, plus the closest real game when it helps ("in the line of ..."). No
option is recommended: this is the one card where a recommendation takes the choice away. Do not
say which is hard to build; look at that after they choose, and tell them then what it costs. The
last option is "Other: mix them or tell me yours".

- They mix two or change one: restate it in one sentence, record `idea: own` with their words.
- "You decide": take the first of the card, record `by: delegated` with their words.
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
| Starting points, ideas | 12, one idea each | common practice |
| Spread among the twelve | 8 verbs, 6 conflicts, 6 places, except what the person fixed | common practice |
| Shown | 3, different in verb, conflict and place | common practice |
| First minute | told in a sentence for each shown | common practice |
| Known things | 2 or more | interest needs the new thing to be understood (Silvia 2005) |
| New things | 1 or 2, at least one in play, look, structure or company, not only in the story | `design-lessons` `market.json`, fact `new-in-play` |
