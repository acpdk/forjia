# Choices, randomness and dominance

Contents: interesting decisions; kinds of trade-off; risk and reward; keep or risk; one
resource, two uses; information; input and output randomness; making randomness feel fair; depth
and complexity; the mastery curve;
dominant strategies; degenerate loops; checks to run.

## Interesting decisions

Sid Meier, in his GDC 2012 lecture "Interesting Decisions", described games as a series of
interesting decisions (reported by Game Developer, 7 March 2012). The traits he gave, in
paraphrase:

- the decision involves a trade-off;
- it depends on the situation, so the best answer changes;
- it lets players express a style (careful or bold);
- it lasts: the result affects the game for a while;
- it is informed: the player knows enough to choose and sees the result after.

He also said a decision is not interesting when one option is always right, or when the
player is effectively picking at random. Use these traits as a checklist per choice.

Schell (*The Art of Game Design*) offers many lenses, short question sets to look at a design
from one angle. Use the lens idea here: ask one sharp question per choice ("What does the
player give up?") instead of a general "is this fun?".

## Kinds of trade-off

| Trade-off | Example |
|---|---|
| now vs. later | spend the potion now or save it for the next room |
| safe vs. risky | take the lit path or the shortcut through the dark |
| power vs. speed | heavy attack with a long windup or a fast jab |
| breadth vs. depth | upgrade three towers a little or one a lot |
| resource A vs. B | pay with health or with time |
| self vs. team | revive a teammate or finish the objective |

Every option in a numbered choice needs at least one cost. The checker fails an option table
entry without a `trade_off`.

## Risk and reward

- The reward should grow with the risk, and the player should see both before choosing.
- Risk must be readable: a telegraphed attack, a visible drop, shown odds.
- Players are usually more sensitive to losses than gains (loss aversion, a finding from
  behavioural economics; Kahneman and Tversky's prospect theory). Common practice: make risky
  options pay clearly more than they appear to cost, or players avoid them.
- A risk with no recovery path ends runs and teaches little. Offer a way back (a retreat, a
  smaller loss, a second chance) unless the pillars want hard stakes.

## Keep or risk

Some games let the player build up a gain that is not safe yet, and choose when to make it safe. In
*Tony Hawk's Pro Skater 2* each trick added to a combo raises its multiplier, and a skater who falls
before landing earns nothing for it: every extra trick puts the whole combo at stake.

This is one kind of decision, not a part every game needs. When a gain in the design can be lost,
ask:

- What does the player hold that is not safe yet, and can they see how much it is?
- What makes it safe, and does the player choose the moment?
- What makes the next step worth more than stopping now, and what makes it more dangerous?
- Is stopping sometimes right and going on sometimes right? If one always wins, there is no choice.

Errors to avoid (common practice):

- The game makes the gain safe by itself → the decision is gone → the player acts to keep it.
- The loss arrives with no sign of danger → it reads as bad luck, not as a bet → show the danger
  before the step.
- The loss reaches what was already safe → players stop trying → only the part at stake is lost.

## One resource, two uses

A resource with one use is spent when it is needed. When two needs draw on it, each use has a cost
the player feels: the other use. In *Hollow Knight* the same Soul heals the Knight or casts a spell,
and hitting enemies with the nail gives it back.

When the design has two resources, or one with a single use, ask:

- Would one resource for both needs create a choice, or only take away something the player likes?
- Are both uses wanted at the same moment? If they never compete, sharing it changes nothing.
- How does it come back, and does that way of playing fit the pillars?

Errors to avoid (common practice):

- It refills by waiting → the best play is to hide and wait → tie the refill to what the game wants
  the player to do. Waiting is right only when patience is the point.
- There is always enough for both → no choice → tune income against both uses together
  (`economy-and-balancing`).
- One use is better in every situation → the other is decoration → see Dominant strategies.
- An empty resource leaves no way to earn more → the player is stuck → keep one way that costs none.

## Information

| Information | Example | Feels like |
|---|---|---|
| perfect | chess, *Into the Breach* enemy intents | planning, puzzle |
| hidden but knowable | fog of war, an unscouted room | exploring, scouting |
| hidden from the player only | an opponent's hand | reading people, bluffing |
| hidden and unknowable | a future random draw | gambling, adapting |

- Show the information the decision depends on. If players must guess, they are not deciding.
- Hidden information is fair when there is a verb to reveal it (scout, peek, listen).
- Perfect information suits puzzle and tactics; hidden information suits tension and bluffing.
  Pick per pillar.

## Input and output randomness

Keith Burgun popularised the split in his 2014 Game Developer article "Randomness and Game
Design" (who first coined the terms is unverified):

- **Input randomness** happens before the decision: a generated map, a dealt hand, which shop
  items appear. The player sees it and plans around it.
- **Output randomness** happens after the decision, between action and result: a hit roll, a
  critical chance, a random drop.

Burgun treats them as ends of a continuum, and warns that input randomness used carelessly can
cause the same problems as output randomness. Geoff Engelstein's GameTek also discusses the
split.

When each feels fair (common practice):

- Input randomness feels fair when the player has enough tools to respond to most draws.
- Output randomness feels fair when swings are small, odds are shown, results average out over
  many rolls, or the player can prepare for a bad roll.
- Output randomness feels unfair on rare, high-stakes moments: a 95 % shot that misses at the
  end of a long mission.

## Making randomness feel fair

Mitigations for output randomness (the checker requires one per output entry):

- **Bad-luck protection**: a guaranteed result after N misses (pity timer).
- **Shuffle bags**: draw without replacement so streaks cannot happen.
- **Small swings**: damage 9–11 instead of 0–20.
- **Shown odds**: show the chance before the player commits.
- **Recovery**: a bad roll costs a little and leaves options.
- **Seeded runs**: the same seed gives the same results, for practice and fairness in races.

Players often judge probability poorly (people tend to see streaks where there are none). Some
games quietly bend displayed odds in the player's favour; if you do, write it in the sheet so
the decision is deliberate (common practice; disclose it if odds are shown).

## Depth and complexity

- **Complexity**: how much the player must learn (rules, exceptions, UI).
- **Depth**: how many meaningfully different situations and strategies the rules produce.
- Aim for high depth per rule. Go and chess have few rules and great depth; a game with 200
  item effects can still be shallow if one build wins.
- Every new rule costs learning time for every player. Add one only if it adds decisions.
- Prefer rules that combine with all existing rules over special cases.

## The mastery curve

- **Floor**: how hard it is to do something satisfying in the first minute.
- **Ceiling**: how far skill can keep improving results.
- Common practice: a low floor and a high ceiling ("easy to learn, hard to master").
- Skill ceilings come from execution (timing, aim), knowledge (matchups, routes) and judgment
  (reading situations). Name which ones the game has.
- If the ceiling is reached in an hour, players stop learning and, by Koster's argument, stop
  having fun. Add depth by combining existing mechanics before adding new ones.

## Dominant strategies

A dominant strategy is one that is best in every situation. It removes the decision.

- **Strict dominance**: option A is as good or better than B on every stat and better on one.
  B is never worth picking. The checker finds this in option tables.
- **Practical dominance**: A is not better on paper but wins in nearly every real situation
  (for example, range when no enemy can close the gap). Only playtests and data find it.

Fixes, best first (common practice):

1. Give the weaker option a unique strength (orthogonality) instead of buffing a number.
2. Add a cost to the dominant option: price, cooldown, risk, opportunity cost.
3. Add counters: situations or enemies where the dominant option fails.
4. Cut the weaker option if it adds nothing.

Rock-paper-scissors (intransitive) relations prevent a single best choice, but pure
rock-paper-scissors is a guess; add information (seeing the opponent's choice) to make it a
read.

## Degenerate loops

A degenerate loop is a repeatable action that gains more than it costs with no risk:
farming a respawning enemy, buy-sell arbitrage, a save-scum. Signs:

- players do the same thing for long stretches and say it is boring but "optimal";
- a resource grows without limit;
- one tactic appears in every playtest video.

Fixes: diminishing returns, a cap per time, a rising cost, a risk, or removing the source. Hand
resource flows to `economy-and-balancing`, which simulates sources and sinks.

## Checks to run

- For each choice: name the trade-off, the situation where each option wins, and what the
  player knows when deciding.
- For each option table: run the checker; fix every strict dominance.
- For each random element: input or output? If output, which mitigation?
- For each loop: can it run forever with no risk? If yes, it is degenerate.
- In playtests: count which options players pick. An option picked under 5 % or over 80 % of
  the time is suspect (common practice, not a published threshold).
