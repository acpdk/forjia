---
name: signature-rule
description: >
  Turns the one new rule of a game into play, so it is not a known game with another theme: writes
  the decision the rule creates, its consequences, the moment it turns around, and what levels,
  camera, story and sound do for it; then proves with a bot that the game changes when the rule is
  taken out. Use for "it feels like a copy", "a rehash of another game", "it has no idea of its
  own", "surprise the player" or "wow effect". Not for finding the idea (use game-soul) or writing
  all the mechanics (use mechanics-design).
---

# Signature rule

A game can have a new sentence in its pitch and the same hands as every other game of its genre.
This skill carries the rule of the idea to the hands of the player: first on paper, where a judge
takes it out and looks at what is left, then in every level and domain, and at last in play, where
a bot plays the same routes with and without it. The outcome is `docs/signature-rule.json`, its
consequences placed in the levels, and `signature.py play` passing.

## When to use

- The `pillars` task of a run (`mechanics` in a prototype): write the file before the pillars, the
  mechanics sheet and the core-loop card.
- Building a level, scene, camera, HUD, sound or text of a game that has the file: read it first
  and do what `serves` asks of your domain.
- A game that exists and feels like a copy: find where the rule stopped (step 7).
- A prototype of an original idea: steps 1 to 3 on paper, before code.

**Not this skill:** searching and choosing the idea (`game-soul`, finding the idea reference); the
other mechanics and their numbers (`mechanics-design`); whether the loop is fun (`find-the-fun`,
`fun-review`).

## Inputs

- `.forjia/soul/ideas.json`: the idea chosen, its `habit`, `decision`, `turns` and `without`; the
  brief's `pitch` and `soul.odd_rule`.
- `game.yaml`: `scope`, `genre`. `docs/design.md`, when it exists: pillars. `.forjia/decisions.json`.
- When the brief's `odd_rule` is `none`, or the person asked for a known game as it is, write
  `{"none": "<their words>"}`: a plain genre game is a choice, and every check passes. Never decide
  that for them.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person.

A row marked *Taste* has no recommended option, whatever its order: take what the seed, the brief
and the style bible ask for, listed or not, and write why in `reason` (`decision-cards`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Taking the rule out changes nothing in play. What now? | make the player need it: a decision only the rule creates / choose another of the ideas already found / keep it as decoration, and say the game is a plain one of its genre | At steps 3 and 7, when the judge or the bot says so |
| Where should the rule surprise the player? | two or three moments drawn from its consequences, each with what the player believes just before | *Taste.* at step 4 |

## Workflow

1. **Start from the habit.** Write what games of this kind do, why they began to do it, and what
   doubting it opens. A rule with no habit behind it is an ornament. Keep two or more things
   players already know: new in everything is not understood.
2. **Write the decision.** At which moment does the rule make the player choose, and between what?
   Each option gives something and costs something. When the answer is "they watch it" or "it
   happens by itself", the rule belongs to the game and not to the player: change it.
3. **Follow the consequences.** Take the rule as a law of that world and ask "then what else is
   true?" again and again: about moving, about whoever opposes the player, about time, about what
   is left behind, about helping and losing. Write each as `because` and `play`. Reason them out;
   do not add features beside them. The scope says how many are needed; if they do not come, the
   rule is too small.
4. **Choose the reversal.** One consequence that the player could have foreseen and did not. It is
   the moment they tell a friend about, so it comes when they trust the rule, and through play.
5. **Say what each domain does for it** in `serves`: how places are built to need it, what the
   camera must show, how its state is seen and heard, what the story says through it without
   stopping the player, which panel it makes unnecessary. A domain with nothing to do says why.
   Then a fresh agent, which did not write the file, plays it in its head without the rule and
   fills `verdict`. `forjia run signature-rule/signature.py card docs/signature-rule.json --judged`; with the
   sheet written, add `--mechanics docs/mechanics.json`. In a run the guardian is that judge, and the
   reviewer when there is none.
   The `look` line is where the art direction starts: what the player must see to decide, before
   any style ([the rule in the look](references/the-rule-in-the-look.md)). It is proven with
   captures that a judge reads before knowing what they show: `forjia run signature-rule/signature.py seen
   docs/signature-rule.json .forjia/soul/rule-seen.json --judged`.
6. **Place it in the levels.** In `docs/levels/progression.json` each level lists in `rule` the
   consequences it plays. A level grows from its consequence: start from what the player will find
   out, and build backwards the place that needs it. `forjia run signature-rule/signature.py levels
   docs/signature-rule.json docs/levels/progression.json`.
7. **Prove it in play.** The game logs `{"event": "rule", "id": <consequence id>}` when each one
   happens because of the player, and has a test start with the rule switched off (`off`), never
   in the shipped menus. Copy the routes of the greybox and of the levels, give each the level
   `off.<level>` and that start, and play them with `forjia play run <routes> --out
   .forjia/rule-off`; one that gets stuck there is the best answer.
   `forjia run signature-rule/signature.py play docs/signature-rule.json --on .forjia/bot-runs --off
   .forjia/rule-off`, with `--greybox` before there are levels (two consequences are enough) and
   `--levels docs/levels/progression.json` once some are built. When the routes go the same, go
   back to step 2. Never write differences into the log to pass: fix the game.

## Defaults

| Item | Default | Source |
|---|---|---|
| New rules | one; the rest known | mostly known with a little new works best (Uzzi 2013, in science papers) |
| Options of the decision | 2 or more, each with a cost | Meier, GDC 2012 (`mechanics-design`) |
| Consequences | jam 3, indie 5, aa 7, aaa 9 | common practice |
| Domains that serve the rule | 3 or more, levels among them | common practice |
| States of the rule told apart in captures | 2 or more | common practice |
| Reversal | in the second half | common practice |
| Routes that must change without the rule | half or more | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | 3 consequences; one level may hold them all; the bot check on the greybox. |
| indie | Full file; the bot check on the greybox and again on the finished levels. |
| aa | As indie, and each area turns one consequence around. |
| aaa | As aa, and a second judge reads the file before production. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| The rule on paper | `forjia run signature-rule/signature.py card docs/signature-rule.json --mechanics docs/mechanics.json --judged` | exit 0 |
| The rule in the levels | `forjia run signature-rule/signature.py levels docs/signature-rule.json docs/levels/progression.json` | exit 0 |
| The rule in the look | `forjia run signature-rule/signature.py seen docs/signature-rule.json .forjia/soul/rule-seen.json --judged` | exit 0 |
| The rule in play | `forjia run signature-rule/signature.py play docs/signature-rule.json --on .forjia/bot-runs --off .forjia/rule-off --levels docs/levels/progression.json` | exit 0 |

No check says that people will be surprised: only people can. Say it so in the report.

## Gotchas

- **The theme is new and the hands are not** → the rule is in the pitch, the story or the sound,
  and what the player does was taken from the genre skill → write the decision before opening the
  genre skill, and use that skill for the rest.
- **The rule happens the same however one plays** → its result was written in advance → it must
  read what the player did.
- **Many odd things and no sense** → parts were added instead of reasoned → one rule; every
  `because` starts from it or from another consequence.
- **Each level adds enemies, size or speed** → the rule was finished in level one → give the level
  a consequence nobody has met yet.
- **The rule is explained in a text** → no place needs it → build a first room that cannot be left
  without it.
- **The art is good and would fit any game of the genre** → the style was chosen before asking what
  the player must see → start from the `look` line and draw what the decision needs.
- **It is a known game after all** → the closest game was not looked for → search the rule itself,
  not the theme ([the rule file](references/the-rule-file.md), What the judge does); keep only what
  the player decides here and cannot decide there.

## Resources

- [the rule file](references/the-rule-file.md): every field, and what a judge asks. Read at steps
  1 to 5.
- [how shipped games got there](references/how-shipped-games-got-there.md): the way of working
  behind known new rules, with sources. Read at steps 1 and 3 when nothing comes; never take their
  rules.
- [the rule in the look](references/the-rule-in-the-look.md): questions for the art direction, the
  blind reading of captures and how shipped games did it. Read when you direct or judge the art.
- [the blank file](assets/signature-rule.json): copy at step 1;
  [the captures' file](assets/rule-seen.json): copy when there are captures of the rule.
- `scripts/known_rules.py`: `search`, for the judge at step 5: the known rules closest in words to
  this one and the games that have them. Never before the rule is written: it is no source of ideas.
- `scripts/signature.py`: `card`, `levels`, `seen`, `play`. `--json`; exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.
