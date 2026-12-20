# Anti-patterns by area

Contents: how to read a row; one section per area; trigger tags in one list; what to do
when the person keeps an anti-pattern.

## How to read a row

Each row names an anti-pattern from `assets/lessons.json`, why it fails in one line, and
the trigger tags that `python scripts/lessons.py review DESIGN.json` matches. The fix is
in the entry's `how_to_avoid`. The example games are the case the source describes or,
when marked "the fix" in the catalogue, a game that avoided the problem.

## Core loop

| Id | Why it fails | Trigger tags |
|---|---|---|
| `same-loop-same-context` | A loop already solved asks for no new decision; it turns into a chore. | `repeated-encounter-without-variation`, `same-loop-no-new-context`, `copy-paste-rooms` |
| `obvious-best-choice` | Players pick by habit or at random, so the thinking leaves the loop. | `dominant-option`, `choice-without-tradeoff`, `choice-without-information`, `choice-without-feedback` |

## Game feel

| Id | Why it fails | Trigger tags |
|---|---|---|
| `floaty-or-laggy-controls` (unverified) | The player blames the game for every mistake and never reaches the fun. | `input-delay`, `floaty-controls`, `action-without-feedback`, `long-windup-core-verb` |

## Pacing

| Id | Why it fails | Trigger tags |
|---|---|---|
| `flat-intensity` | Without contrast nothing feels like a peak: constant action numbs, long lulls lose the player. | `constant-combat`, `long-inactivity`, `flat-intensity`, `no-rest-after-peak` |

## Onboarding and teaching

| Id | Why it fails | Trigger tags |
|---|---|---|
| `unskippable-tutorial` | Experienced players resent re-learning what they know and quit or rush; people who need the tutorial get no more from it being mandatory. Guidelines ask that non-core elements can be bypassed and text read at the player's own pace. | `unskippable-tutorial`, `forced-tutorial-every-save`, `timed-text-prompts` |
| `text-wall-tutorial` (unverified) | Attention and working memory are limited; information given before it is needed is not retained, and players skim or skip long text. | `text-heavy-tutorial`, `front-loaded-tutorial`, `all-systems-at-start` |

## Level design

| Id | Why it fails | Trigger tags |
|---|---|---|
| `backtracking-without-new-abilities` (unverified) | The player has already seen everything on the way back, so the walk is pure cost; it reads as padding and drains pacing. | `backtracking-no-new-ability`, `empty-backtrack`, `padding-travel` |
| `invisible-walls-without-cues` (unverified) | It breaks the player's trust in what the level shows them; they stop exploring because any path might be fake. | `invisible-wall`, `uncued-boundary` |
| `escort-with-weak-ai` | Success depends on an AI the player cannot control, so failure feels like someone else's fault; speed mismatch turns the mission into waiting. | `escort-mission`, `weak-companion-ai`, `fail-if-npc-dies`, `npc-speed-mismatch` |

## Combat

| Id | Why it fails | Trigger tags |
|---|---|---|
| `untelegraphed-damage` | Without a tell the player cannot avoid the hit, so the loss teaches nothing and reads as cheating. | `no-telegraph`, `instant-unavoidable-attack`, `offscreen-damage` |

## Progression and economy

| Id | Why it fails | Trigger tags |
|---|---|---|
| `grind-as-filler` | It stretches play time without new decisions; players feel their time is taken, not used, and the grind often exists to sell a skip. | `grind-filler`, `xp-wall`, `repeat-to-progress`, `pay-to-skip-grind` |
| `too-many-currencies` (unverified) | Players cannot judge value or plan purchases; premium currencies also hide the real-money price of items. | `many-currencies`, `currency-conversion-obfuscation`, `premium-currency-pricing` |

## Difficulty and fairness

| Id | Why it fails | Trigger tags |
|---|---|---|
| `unfair-hitboxes` | The player judges by what they see; when the hitbox disagrees, deaths feel cheap and the game seems to cheat. | `unfair-hitbox`, `hitbox-larger-than-sprite`, `pixel-perfect-required` |
| `cheap-deaths-long-restarts` | Repeating already-mastered content after a death the player did not earn is pure cost; Team Meat removed lives and cut respawn time to keep frustration down. | `long-respawn`, `lives-game-over`, `far-checkpoint`, `cheap-death` |

## Randomness

| Id | Why it fails | Trigger tags |
|---|---|---|
| `punishing-output-randomness` | When a big loss follows a correct choice, the player learns nothing and blames the game; people do not perceive probabilities the way the maths does. | `output-randomness-punishing`, `high-stakes-dice-roll`, `all-or-nothing-hit-chance` |

## Narrative delivery

| Id | Why it fails | Trigger tags |
|---|---|---|
| `overlong-unskippable-cutscenes` | Players replaying a hard section rewatch the same scene; guidelines ask that non-core elements can be bypassed and text read at the player's own pace. | `unskippable-cutscene`, `cutscene-before-boss-retry`, `cutscene-no-pause` |

## UI and UX

| Id | Why it fails | Trigger tags |
|---|---|---|
| `colour-only-information` | A large share of players cannot separate some colour pairs; guidelines list this in the basic tier. | `colour-only-information` |
| `audio-only-cues` | Guidelines list this in the basic tier: the player cannot react to what they cannot perceive. | `audio-only-cue` |
| `deceptive-purchase-buttons` | Accidental purchases destroy trust and, in the FTC case, led to $245 million in refunds. | `one-press-purchase`, `purchase-on-common-button`, `no-purchase-confirmation` |

## Multiplayer and social

| Id | Why it fails | Trigger tags |
|---|---|---|
| `social-obligation-pressure` | Players feel used as advertising and pressured by obligation instead of enjoying shared play. | `forced-friend-invites`, `social-gating`, `neighbour-requirement` |

## Monetisation ethics

| Id | Why it fails | Trigger tags |
|---|---|---|
| `paid-loot-boxes` | Selling chance for money mixes play with gambling, exposes minors, and is illegal or restricted in some countries; app stores require odds disclosure. | `loot-box`, `paid-random-reward`, `gacha`, `undisclosed-odds` |
| `pay-to-win` | Paid power makes competitive results depend on spending and tells non-payers their skill does not matter. | `pay-to-win`, `paid-power`, `paid-stat-boost` |
| `purchases-by-minors-without-consent` | Unauthorised charges hurt families and invite regulator action. | `child-purchases-without-consent`, `no-spending-controls` |
| `locking-accounts-over-disputes` | Holding purchased content hostage to stop disputes is coercive and drew regulator action. | `lock-account-on-dispute` |

## Session design and respect for player time

| Id | Why it fails | Trigger tags |
|---|---|---|
| `manipulative-fomo` | It turns play into an obligation; players who miss a window lose progress or items and resent the game instead of choosing it. | `fomo-timer`, `limited-time-pressure`, `daily-streak-loss`, `play-by-appointment`, `crops-wither` |
| `saves-that-lose-progress` | Losing play the player already earned is the harshest punishment a game can give and the one they least deserve; guidelines ask for autosave and manual save. | `no-autosave`, `rare-save-points`, `save-on-quit-only`, `single-save-slot` |

## Accessibility

| Id | Why it fails | Trigger tags |
|---|---|---|
| `fixed-controls` | Remapping is a basic-tier guideline; without it some players cannot play at all. | `no-remap`, `fixed-controls` |
| `missing-or-unreadable-subtitles` | Deaf and hard-of-hearing players, and players in noisy places, lose the story and the instructions; both are basic-tier guidelines. | `no-subtitles`, `small-subtitles` |

## Production

| Id | Why it fails | Trigger tags |
|---|---|---|
| `crunch-as-a-plan` | Crunch hides planning failures, burns out the team, and late heroics cannot fix a design that was never settled. | `crunch`, `overtime-plan`, `built-in-final-months` |
| `feature-creep` | Each addition looks small; together they overrun time, budget or platform limits. | `feature-creep`, `scope-growth-without-cuts`, `unbounded-content` |
| `undecided-core-until-late` | Without a proven core, all other work is rework; decisions stall and quality drops. | `late-core-prototype`, `undecided-core-loop`, `no-creative-owner` |
| `blaming-the-playtester` | The team ignores the only evidence it has and ships the confusion to every player. | `ignore-playtest-results`, `blame-the-player` |

## Trigger tags in one list

Use these exact tags in a design description's `features` list. Tags outside this list
are allowed but match nothing, and `review` warns about them.

- `all-or-nothing-hit-chance`, `all-systems-at-start`, `audio-only-cue`, `backtracking-no-new-ability`
- `blame-the-player`, `built-in-final-months`, `cheap-death`, `child-purchases-without-consent`
- `colour-only-information`, `crops-wither`, `crunch`, `currency-conversion-obfuscation`
- `cutscene-before-boss-retry`, `cutscene-no-pause`, `daily-streak-loss`, `empty-backtrack`
- `escort-mission`, `fail-if-npc-dies`, `far-checkpoint`, `feature-creep`
- `fixed-controls`, `fomo-timer`, `forced-friend-invites`, `forced-tutorial-every-save`
- `front-loaded-tutorial`, `gacha`, `grind-filler`, `high-stakes-dice-roll`
- `hitbox-larger-than-sprite`, `ignore-playtest-results`, `instant-unavoidable-attack`, `invisible-wall`
- `late-core-prototype`, `limited-time-pressure`, `lives-game-over`, `lock-account-on-dispute`
- `long-respawn`, `loot-box`, `many-currencies`, `neighbour-requirement`
- `no-autosave`, `no-creative-owner`, `no-purchase-confirmation`, `no-remap`
- `no-spending-controls`, `no-subtitles`, `no-telegraph`, `npc-speed-mismatch`
- `offscreen-damage`, `one-press-purchase`, `output-randomness-punishing`, `overtime-plan`
- `padding-travel`, `paid-power`, `paid-random-reward`, `paid-stat-boost`
- `pay-to-skip-grind`, `pay-to-win`, `pixel-perfect-required`, `play-by-appointment`
- `premium-currency-pricing`, `purchase-on-common-button`, `rare-save-points`, `repeat-to-progress`
- `save-on-quit-only`, `scope-growth-without-cuts`, `single-save-slot`, `small-subtitles`
- `social-gating`, `text-heavy-tutorial`, `timed-text-prompts`, `unbounded-content`
- `uncued-boundary`, `undecided-core-loop`, `undisclosed-odds`, `unfair-hitbox`
- `unskippable-cutscene`, `unskippable-tutorial`, `weak-companion-ai`, `xp-wall`
- New in the core loop, game feel and pacing areas: `action-without-feedback`, `choice-without-feedback`,
  `choice-without-information`, `choice-without-tradeoff`, `constant-combat`, `copy-paste-rooms`,
  `dominant-option`, `flat-intensity`, `floaty-controls`, `input-delay`, `long-inactivity`,
  `long-windup-core-verb`, `no-rest-after-peak`, `repeated-encounter-without-variation`,
  `same-loop-no-new-context`

## When the person keeps an anti-pattern

Some anti-patterns are deliberate: a survival game may want lives, a horror game may want
rare saves, a jam game may skip remapping. Record the exception instead of arguing:

```json
{"features": ["rare-save-points"],
 "accepted": [{"id": "saves-that-lose-progress",
               "reason": "tension by design; autosave on quit and crash recovery kept"}]}
```

`review` then reports it as a warning with the reason, and exits 0 if nothing else is
triggered. An accepted entry without a reason is still a problem. Never accept
`paid-loot-boxes`, `purchases-by-minors-without-consent`, `deceptive-purchase-buttons` or
`locking-accounts-over-disputes` without showing the person the regulator source first,
because these carry legal risk, not only design risk.
