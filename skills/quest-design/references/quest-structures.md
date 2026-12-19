# Quest structures

Contents: base structures · twists that add interest · chains · repeatable quests · state ·
before and after

## Base structures

| Structure | Player does | Makes it good | Watch out for |
|---|---|---|---|
| Fetch / gather | Bring items back | A reason the giver cannot go; the path itself is interesting | Pure collection with no story |
| Kill / hunt | Defeat a target | A target with a behaviour or a story; tracking before fighting | Generic enemy counts |
| Escort | Keep someone alive on a route | Companion who helps, matches speed, comments on the world | Fragile, slow companions |
| Investigate | Gather clues, conclude | Clues the player interprets; more than one valid lead | Pixel hunting |
| Defend | Hold a place for a time | Preparation phase, readable waves | Unclear fail state |
| Deliver | Carry something somewhere | A complication on the way | Travel with nothing to do |
| Choice / dilemma | Decide between parties | Both sides sympathetic; consequences shown later | One obviously right answer |
| Infiltrate | Reach a goal unseen | Several routes, readable guards | Instant fail on detection |

## Twists that add interest (one per quest, common practice)

- The giver lied or was mistaken.
- The target is sympathetic once you meet them.
- A rule changes mid-quest (time limit, weather, lost ability).
- The reward is something else than expected.
- Another faction wants the same thing.

## Chains

- 3–5 quests per chain, each with its own small resolution (common practice).
- Escalate the stakes and the player's knowledge along the chain.
- End the chain with a change the player can see in the world.

## Repeatable (radiant) quests

- Use for activities, not for story; give each instance a small variation (place, target,
  modifier).
- Mark them `kind: repeatable` in the sheet; they do not need a theme.

## State

- Every quest has states: unavailable, available, active (per objective), completed, failed.
- Save each state change; test load at every objective (`save-systems`).
- Failed quests need an explicit outcome: retry, alternative path or consequence in the story.

## Before and after

Before (a chore: no want, no why, nothing remembered):

> Hook: "Bring me 10 wolf pelts." Objective: "Collect wolf pelts (0/10)". Reward: 50 gold.

After (a person with a want, a reason now, a twist and a callback):

> Hook: the tanner's daughter wants pelts to buy passage on the stalled ferry before the fog
> closes the harbour. Objective: "Hunt wolves on the north ridge (0/3)". Twist: the ridge wolves
> are fleeing something in the fog. Reward: her lantern charm; later, if the ferry runs, she
> waves from the deck (callback).

