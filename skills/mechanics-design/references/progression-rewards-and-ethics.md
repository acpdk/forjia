# Progression, rewards and ethics

Contents: skill and power progression; unlock pacing; reward schedules; what makes a reward
good; motivation (self-determination theory); player types as a lens; the ethics line;
loot boxes and paid random items; fake urgency; pay-to-win; what to keep from game history;
checks.

## Skill and power progression

| Kind | What grows | Example | Strength | Risk |
|---|---|---|---|---|
| skill | the player | learning routes, timing, matchups | lasting satisfaction, replay | some players stall |
| power | the character | levels, gear, stats | always visible progress | the player can stop improving; grind |

- Most games mix both. Write each track in the sheet with `kind: skill` or `kind: power`.
- Power progression must not erase skill: if later enemies scale with the player, the numbers
  grow but nothing changes. Add new situations, not only bigger numbers.
- Power progression can be an assist: a struggling player can grind a little to get past a
  wall. Say so in the sheet if it is intended.
- A power-only sheet warns: add one skill track (new techniques, new enemy mixes, optional
  hard content).

## Unlock pacing

- Introduce one new thing at a time and let the player use it before the next (common
  practice; `ux-onboarding` owns the first hour).
- Early unlocks come fast to hook; later ones slow as each one carries more depth.
- Unlock verbs and objects that change decisions, not only bigger numbers.
- Never unlock something the player cannot use yet; it is noise.
- Late unlocks should combine with early mechanics, so old skills stay useful.
- Write a table: minute or hour, unlock, what new decision it adds. If the last column is
  empty, the unlock is cosmetic or a number bump.

## Reward schedules

Ferster and Skinner (*Schedules of Reinforcement*, 1957) mapped how reward schedules shape
behaviour: fixed (every N actions or every N minutes) and variable (on average every N,
unpredictable). Psychology textbooks commonly describe variable-ratio schedules as producing
steady repetition that is slow to stop; that is why they are powerful, and why they need care.

Design use (common practice):

- Fixed rewards suit goals: finish the level, get the key. They feel earned.
- Variable rewards suit surprise: a rare drop, a secret. They feel exciting.
- Combine them: guaranteed rewards for progress, variable ones for flavour.
- Use variable rewards for fun, never to keep players compulsively repeating a paid action.

## What makes a reward good

- It is visible as a goal before it is earned.
- It changes how the player plays (a new verb or object beats +5 %).
- It arrives right after the effort, with feedback (`game-feel`).
- It fits the fantasy from `design-pillars`.
- Its value holds: inflation of currency or loot makes rewards meaningless. Numbers and
  simulation belong to `economy-and-balancing`.

## Motivation: self-determination theory

Self-determination theory (Ryan and Deci) names three psychological needs: competence,
autonomy and relatedness. Ryan, Rigby and Przybylski ("The Motivational Pull of Video Games: A
Self-Determination Theory Approach", *Motivation and Emotion* 30, 2006) found that perceived
in-game autonomy and competence were associated with enjoyment and with wanting to play again,
and that in an online multiplayer sample relatedness also predicted enjoyment and future play.

| Need | Design levers |
|---|---|
| competence | clear goals, fair challenge, readable feedback, visible mastery |
| autonomy | real choices, several ways to solve, play style expression, no forced grind |
| relatedness | characters who care, co-op, sharing, community |

Use it as a check per mechanic: which need does it feed? A mechanic that feeds none is likely
filler. `ux-onboarding` applies the same theory to the first hours.

## Player types as a lens

Bartle's 1996 paper "Hearts, Clubs, Diamonds, Spades: Players Who Suit MUDs" sorts players of
multi-user dungeons into achievers, explorers, socialisers and killers along two axes (acting
vs. interacting, players vs. world). Bartle himself says the types describe stereotypes and
players drift between them.

Use types as a lens, not a rule:

- Ask "what does an achiever, an explorer, a socialiser get from this?" to find gaps.
- Do not build a separate system for each type; that is building for the sake of building.
- The types were drawn from text MUDs; single-player and modern online games differ. Prefer
  data from your own playtests.

## The ethics line

ForjIA does not design manipulative monetisation. The checker fails these in the sheet:

- `pay_to_win: true`: selling power over other players, or over the game's challenge.
- `fake_urgency: true`: fake countdowns, false scarcity or login pressure built to push a
  purchase or a habit.
- a reward with `monetised: true` and `random: true` (a paid random item, a loot box) unless
  `allowed_by_owner` records the owner's explicit decision.

Also avoid (common practice, not checked):

- hiding real-money prices behind several currencies;
- punishing players for not playing every day;
- energy systems that block play unless paid;
- designs aimed at children that use any of the above.

Fair alternatives: a one-time price, paid expansions, cosmetics sold directly with a known
item, a battle pass whose contents are shown in full, a tip jar.

## Loot boxes and paid random items

PEGI shows an "Includes Paid Random Items" notice on games with paid random items: offers where
the player does not know what they get before paying, such as loot boxes, card packs or prize
wheels. They count as paid when bought with real money or with in-game currency that can be
bought with real money. The ESRB added a similar "In-Game Purchases (Includes Random Items)"
notice in 2020. Rules differ by country and change; some countries have treated loot boxes as
gambling (unverified for current status; check before release).

If the owner still decides to sell random items:

- record it in `allowed_by_owner` with who decided, the date and the reason;
- show the odds;
- never use them to sell power;
- follow the rating board and store rules for every target country (`release-checklist`).

## Fake urgency

Real urgency comes from the game: a timer in a level, a boss enraging. Fake urgency comes from
the store or the meta-game: "offer ends in 03:59" that resets, "only 2 left" for a digital
item. Fake urgency is a dark pattern; the checker fails it.

## Pay-to-win

Pay-to-win means money buys an advantage in the challenge: stronger items, more lives in
competitive play, skips in ranked progression. In single-player, paid convenience still harms
design when the game is tuned to be tedious so that the skip sells. Tune the free experience
first.

## What to keep from game history

Keep:

- strong single verbs that many objects respond to (jump, portal, swap);
- readable telegraphs and fair, quick retries;
- assists and difficulty options that leave the design intact;
- rewards that change how you play;
- one-time purchases and expansions that respect the player.

Drop:

- paid random items and pay-to-win;
- fake timers and daily-login punishment;
- grind added to stretch play time;
- difficulty that comes from unreadable attacks or long runbacks;
- power-only progression that scales enemies with the player.

## Checks

- Every progression track names `skill` or `power`; at least one skill track.
- Every reward names when and how it is earned and the decision it changes.
- No reward is pay-to-win or fake urgency.
- Any monetised random reward has `allowed_by_owner` and shown odds.
- Each core mechanic feeds competence, autonomy or relatedness.
