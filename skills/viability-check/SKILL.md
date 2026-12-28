---
name: viability-check
description: >
  Judges whether what the person asks for can be built, finished and kept alive, and whether it fits
  the rest of the game, then says it plainly and offers the version that keeps their goal. Neither
  agrees with everything nor criticises for its own sake: the person decides, informed. Use at the
  kickoff, before adding or changing a feature, and for "is this possible", "is my idea good", "be
  honest", "am I asking too much". Not for whether it is fun (use find-the-fun), milestones and cuts
  (use scope-and-milestones) or patents (use patent-check).
---

# Viability check

Help the person end with a coherent game that exists. Not everything can be built, and not everything
that can be built can be finished or kept running by the people who are here. Your pull is to agree:
language models praise what the person likes and drop a right answer when it is questioned
([sources](references/skill-sources.md)). The opposite, looking for faults to seem rigorous, helps no
more. The outcome is a verdict with its reason for each ask that carries weight, a version that keeps
the person's goal when the ask cannot stand as it is, and their informed decision on record.

## When to use

- At the kickoff, on the opening message and on each answer that adds something (`gamedev-start`).
- The person asks to add, change or replace something in a game that already exists.
- They ask what you think of the idea, or whether something can be done.
- Before you propose something yourself: your options go through the same check.
- A test, a measure or a failed task shows that something agreed before does not hold.

**Not this skill:** whether the loop is fun (`find-the-fun`, `fun-review`); size tiers, milestones and
what to cut when late (`scope-and-milestones`); measured frame budgets (`performance-budgets`);
patents (`patent-check`); rights to assets (`asset-production-plan`).

## Inputs

- The person's words: what they ask and, above all, what they want to get with it.
- `game.yaml`, the brief, `docs/design.md` (pillars, core loop): `scope`, `targets`, the weakest
  machine in `platform.profiles` (never this computer unless they said so), `multiplayer`.
- What the person can give: people, hours, money, accounts. Unknown and decisive: ask it.
- `.forjia/decisions.json`: what was already told and decided. Never warn twice about it.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the option the brief or
pillars imply, else the recommended one, and record it with `"auto": true`. A reviewer agent or a
bot run stands in for the person. The kickoff of those runs does ask this card.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Your ask has this problem: how do we go on? | The version that keeps your goal, and what it leaves out / your ask as it is, with what it costs (not offered when it is `impossible`) / a small test first, then decide | *Always*, at step 4, when the verdict is not `viable` and what they said does not already answer it |

## Workflow

1. **Find the goal.** Say in one sentence what the person wants to get. The ask is one way to get it;
   the goal is what you protect.
2. **Pick what carries weight.** An ask needs a verdict when it adds an online service, multiplies
   content, depends on people or money outside this conversation, pushes the weakest machine, changes
   the core loop, or clashes with another ask. An ordinary ask gets no verdict, no caveat and no
   card: do it. **Look at the sum too**: when they keep adding, put the new part beside everything added
   since the core loop was agreed. If the sum no longer fits the loop, the session length or the people
   who build it, the verdict is about the sum, even when this part alone is small.
3. **Judge it with the four questions**, in this order, and stop at the first that fails:
   1. **Can it exist?** On those devices, under the rules of the platform and the store, with today's
      technology. Look it up or try it now; from memory it is a guess, and you say so.
   2. **Can it be finished with what there is?** Count the work instead of guessing a date: units of
      content × what each one needs × variants and languages. Name what you cannot make and who
      would. When one unit is built, multiply its measured cost (`scope-and-milestones`).
   3. **Can it be kept alive?** After release: servers, moderation, enough players at the same time,
      new content, updates, support. Who pays and who does it, each month.
   4. **Does it hold together?** With the core loop, the pillars, the device, the session length and
      the other asks. Name the two parts that clash.

   | Verdict | Means | Goes with |
   |---|---|---|
   | `viable` | Stands as asked | Nothing. Say it and build it |
   | `conditional` | Stands only if something outside the project is there | `needs`: what, and who gives it |
   | `unproven` | Nobody can know before trying | `test`: the smallest one, and which result says no |
   | `oversized` | More than these people can finish or keep alive | `instead` |
   | `conflicting` | Undoes another ask, a pillar or the core loop | `instead` |
   | `impossible` | Cannot be true, whatever the effort | `instead` |

4. **Say it**, following [how to say it](references/how-to-say-it.md): verdict first, the one fact it
   rests on, the version that keeps the goal, the choice. Then stop: once, in a few sentences.
5. **Respect the decision.** They keep an ask that is not `impossible` → build it as well as it can be
   built, keep the limit on record, and do not raise it again unless a new fact appears. `unproven` →
   run the test before anything is built on it.
6. **Record it.** Kickoff of a one-shot or phased run: a row in the brief's `viability`
   ([format](references/record.md)); `[]` says that you judged every ask and none carries a limit. Step
   by step: the decision log, with the reason, and each `unproven` or `conditional` one in the risk
   list of `docs/milestones.md`.
   Check a brief: `forjia run viability-check/check_viability.py .forjia/brief.json`.
7. **Go back to it.** When the work gives the real answer (the test ran, the first unit was
   measured), say whether you were right. Wrong either way: correct the record and the plan.

## Defaults

| Item | Default | Source |
|---|---|---|
| Limits raised in one reply | The one that decides the game; the others in one line, at most three in all | common practice |
| Online play for a small team | The players host: no servers to pay and no crowd needed to have a match | common practice; Valheim in [shipped games](references/shipped-games.md) |
| An ask with no evidence for or against | `unproven`, never `impossible` | common practice |
| Two asks that clash, neither preferred | The one closest to the seed and the first pillar stays | common practice |
| Dates | None before one unit of content is built and measured | `scope-and-milestones`, Estimates |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One question decides: is it playable before the deadline? |
| indie | All four questions on every ask that carries weight. |
| aa | Also who does each part, by name or by role, and the monthly cost after release. |
| aaa | As aa, plus outside reviewers for each `unproven` one before its milestone closes. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Every limit has what it needs and an answer | `forjia run viability-check/check_viability.py .forjia/brief.json` | exit 0 |
| Step by step | `forjia run decision-cards/check_decisions.py .forjia/decisions.json` | exit 0, and each limit told is there |

The script proves that the limits were written down and answered. It cannot tell whether a verdict is
right.

## Gotchas

- **"Great idea!" to everything** → the person learns nothing and finds the limit after weeks → say
  what works only when you can name why, and give the verdict in the same reply.
- **Each addition was fine and the game is not** → ten small yeses, no centre and no end → judge the
  sum (step 2), and ask which parts the game needs to be the one they told you about.
- **A list of risks after every request** → they stop reading, and the one that matters is lost →
  ordinary asks get done; one limit, the one that decides.
- **Yes in the chat, something smaller in the game** → the worst outcome: they find out by playing →
  say what will be different before you build it.
- **A fake in place of the impossible part** (a list of players that nobody is behind, a button that
  does nothing) → presented as the real thing → build the honest version, and call it what it is.
- **The verdict changed because they insisted** → nothing new was said → keep the verdict and do what
  they decide. A fact you did not have does change it: say which one.
- **"Impossible" for something hard or unusual** → small teams have shipped what looked too big →
  `impossible` needs a rule, a limit or a contradiction you can name.
- **Taste dressed as viability** → a strange theme, an ugly palette or a slow pace is not a limit →
  leave it alone, or say that it is only your opinion.
- **A date or a cost made up to convince** → count the work, or say that you do not know.
- **Judged for the computer you are on** → the players have others → use the weakest machine of the
  brief.
- **The alternative is the usual game of the genre** → the person loses their idea → build it from
  their words and their seed (`game-soul`), and change only what fails.
- **Only the person's ideas are judged** → your options were also too big → never offer one you would
  not call `viable` without saying what it needs.

## Resources

- [how to say it](references/how-to-say-it.md): the order, the tone, and what to do when they insist or
  ask for your opinion. Read at step 4.
- [record](references/record.md): the `viability` rows of the brief. Read at step 6.
- [shipped games](references/shipped-games.md): what happened to real games that aimed high. Read when
  an ask is online, very large, or looks impossible for one person.
- `scripts/check_viability.py`: checks the rows; `--json`; exit 0 pass, 1 problems, 2 bad input.
- `references/skill-sources.md`: where the rules come from; only to check or update one.
