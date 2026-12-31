# How characters with a life are built

Contents: what shipped games did; three ways to decide where to be; off screen; memory;
choosing what to say; interruptions; talk between characters; what a save holds; what to log.

## What shipped games did

These are facts about each game, not models to copy: each fits what its own game is about.

| Game | What it did | What it teaches |
|---|---|---|
| *Stardew Valley* (2016) | Each character has several day plans in a data file, with names for a date, a weekday, rain, a season or a level of friendship. The game takes the first that fits. An entry can say the time to *arrive*, and the game works out when to leave | Variety comes from which plan applies, not from logic inside one |
| *The Sims* (2000) | In early versions, "almost anything the player did was worse than the Sims running on autopilot". It was changed to choose at random among the top wants | A character that lives perfectly leaves the player nothing to do |
| *The Sims 4* (2014) | Planning ahead was tried and left out. Its lead AI programmer: "you have to telegraph it", or a sensible plan looks like a bug | Intelligence nobody can read is worth less than a simple act with a visible reason |
| *Oblivion* (2006) | In testing, characters who lacked a drug killed the merchant that a quest needed. The team toned some behaviour down | Free wants and fixed quests collide; decide which one wins |
| *Rain World* (2017) | Creatures hunt, fight over territory and go home outside the screen too. They exist "for themselves" | A world where the player is not the centre, and the price: it must be simulated everywhere |
| *Watch Dogs: Legion* (2020) | People are made when needed; the one who catches the player's attention gets a home, a job and relations, and so do their family and friends. An injury changes the schedule | Depth can be paid for only where the player looks |
| *Red Dead Redemption 2* (2018) | It began with the gang: members had to be "smarter and equipped with better memories" for the player's company to feel real. Then it was taken to the whole world | Start with the few characters who are always near |
| *Left 4 Dead* (2008) and later Valve games | Each remark is a rule with conditions over everything known at that moment; the most specific one that fits is said, and it may leave a fact behind or make another character answer | Writers add rules, not code, and rare situations get their own words |

## Three ways to decide where to be

| Way | How | Costs | Breaks when |
|---|---|---|---|
| Fixed | A place, an idle activity, reactions | Almost nothing | The player waits to see a change that never comes |
| Day plan | A list of times and places; conditions choose the list | Writing one plan per special case; checking distances | The clock runs fast, a door closes or the map changes |
| Needs | Numbers that fall with time; objects and places offer to raise them; the character weighs offer, distance and urgency | Tuning; tests over many days | It optimises, dithers between two offers or starves behind a closed door |

They mix: a plan for the day with needs in its free hours, or needs with a few fixed appointments.

For needs, let the *object* say what it offers and how it is used. A new object then works for every
character with no change in them. Weigh with a curve, not a line: the difference between hungry and
starving matters more than the one between full and nearly full.

## Off screen

Three levels are enough for most games. Name the event that moves a character between them.

1. **Near**: walks, collides, animates.
2. **Loaded but unseen**: moves along its route at its speed, with no physics or animation.
3. **Elsewhere**: a function of the plan and the clock: `where(character, time)`. Between two places it
   gives a point of the route by the share of time spent.

Write level 3 first. It answers "where is everyone at 15:40?" for tests, for a save and for a player
who enters a new area. A character with needs has no such function: step its numbers coarsely (once
for each game hour is common practice) and apply the result.

When a character goes from 3 to 1 in view of the player, bring it in through a door or from outside the
picture.

## Memory

- Store facts, not feelings: *who, what, where, when, how it was learnt*. A feeling is worked out from
  them, so it can be explained, and changed in one place.
- Give each fact an end: a time, an event or never. With no end, everyone is angry at everything by
  the tenth hour.
- A character learns by seeing, hearing or being told. Being told takes time and a meeting, which the
  player can see, race or prevent.
- Keep only facts that something reads. The check script lists those that nothing shows.

## Choosing what to say or do

1. Put what is known now in one flat table: place, time, weather, mood, facts, who is near.
2. Each candidate has conditions. Drop those with a condition that fails.
3. Take the one with the most conditions; draw among equals.
4. Mark it as used. Something said once is not repeated until everything else that fits is spent.
5. Write back what follows: a fact, or a prompt for another character.

There must always be a candidate with no conditions, and it must be able to be silence.

## Interruptions

Order what can interrupt: danger, the player, another character, the plan. A higher one suspends the
lower. When it ends, ask the plan for the present moment instead of going back to a stored step: time has
passed. If the present activity is nearly over, go straight to the next.

Release what was reserved (a seat, a tool, a place in a queue) when suspended for long, when the route
fails and when the character is removed.

## Talk between characters

- One of them owns the exchange: it picks the subject, gives turns and ends it.
- Each reply is chosen when its turn comes, not at the start, so the talk ends by itself if somebody
  leaves or something happens.
- It needs both free, near and facing; check it again at each turn.
- The player who arrives in the middle should understand something from any single line.

## What a save holds

The clock, each character's facts and needs, the plan chosen today, the present activity with the time
it began, and reservations. Not the route or the animation: work them out on load. Then test the
awkward moments: in a doorway, in a conversation, on a lift, at midnight.

## What to log

While the bot plays, log one `npc` event for each character several times per second of game time, in the format of
`ai-behavior-design` (reference: checking in the game). It shows who got stuck, who changed its mind
all the time and who was never seen. For days and weeks, run the same rules with a fast clock and no
rendering.
