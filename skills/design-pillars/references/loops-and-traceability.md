# Loops and traceability

Contents: the three loops; loop shapes by genre; testing a loop; traceability and priorities;
cutting features.

## The three loops

- **Core loop** (seconds to a few minutes): the actions repeated most. If this is not satisfying
  on its own with grey boxes, nothing built on top will save it.
- **Session loop** (one sitting, 10–60 minutes): a goal that gives a natural stopping point and a
  reason to return (a run, a mission, a night, a match).
- **Meta loop** (across sessions): what persists (unlocks, story, base, rank) and why the player
  comes back tomorrow.

Write each loop as verbs the player performs, not features: "explore → gather → craft → defend",
not "exploration system, inventory system".

## Loop shapes by genre (common practice)

| Genre | Core loop | Session | Meta |
|---|---|---|---|
| Platformer | run → jump → land → reach checkpoint | finish a level | unlock worlds, collectibles |
| Action RPG | fight → loot → equip → fight harder | clear a dungeon | character build, story |
| Roguelike | enter room → fight/choose → upgrade → next room | one run | permanent unlocks |
| Survival-crafting | gather → craft → build → survive the night | a day–night cycle | base and tech tree |
| Puzzle | read the board → try → see result → solve | a level pack | new mechanics introduced |
| Shooter (multiplayer) | find enemy → aim → shoot → reposition | a match | ranks, cosmetics |
| Narrative adventure | explore → talk → choose → see consequence | a chapter | the story's ending |

## Testing a loop

At the prototype milestone, build only the core loop with placeholder art and ask three questions
in a playtest (`playtesting`):

1. Do players repeat the loop without being told to?
2. Can they say what they are trying to do next?
3. Do their words match a target aesthetic ("tense", "I wonder what's over there")?

Two "no" answers mean the loop changes before anything else is built.

## Traceability and priorities

The traceability table is the backlog's filter. Rules:

- Each feature lists the pillar numbers it serves. One is enough; three usually means the feature
  is described too vaguely.
- Priorities use MoSCoW: **must** (the game fails its pillars without it), **should** (clearly
  better with it), **could** (nice if time allows), **cut** (decided not to build; keep the row
  so the decision is not re-argued).
- Every pillar needs at least one must or should feature. A pillar with only could features is a
  promise the game will not keep.

## Cutting features

When time is short, cut in this order:

1. Features that serve no pillar.
2. Could features.
3. Should features that serve a pillar already served by a must.
4. Content quantity (fewer levels, enemies, items) before mechanic quality.

Never cut the feature that delivers the primary aesthetic; cut scope around it instead and say so
to the user.
