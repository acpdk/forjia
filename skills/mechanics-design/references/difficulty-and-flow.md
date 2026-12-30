# Difficulty, flow and fair failure

Contents: flow; the flow channel for games; difficulty curves; difficulty styles; assists and
options; dynamic difficulty; fair failure; telegraphing; restart speed; how close it
was; checkpoints and saves; measuring difficulty; examples.

## Flow

Csikszentmihalyi (*Flow: The Psychology of Optimal Experience*, 1990) describes flow as deep,
enjoyable absorption in an activity. Three conditions are commonly listed from his work:

- clear goals;
- immediate feedback;
- a balance between the challenge and the person's skill.

Too much challenge for the skill brings anxiety; too little brings boredom. Map the conditions
onto the sheet: goals come from loops, feedback from each mechanic's `feedback`, balance from
the difficulty curve.

## The flow channel for games

Jenova Chen ("Flow in Games (and Everything Else)", *Communications of the ACM* 50(4), 2007)
applies flow to games:

- Players differ in skill, so one fixed difficulty fits only the typical player.
- Each player has their own flow zone.
- Offer adaptive choices so each player can find their zone, and build those choices into the
  core activity so they do not break play.

Use this as the default stance: let players steer challenge through choices inside the game
(an optional harder route, a riskier upgrade) before reaching for menus or hidden adjustment.

## Difficulty curves

- **Rising with rests** (common practice): challenge climbs, then drops after a peak (a boss,
  a set piece) so the player can enjoy new power before the next climb. A sawtooth, not a
  straight line.
- **Teach, test, twist** (common practice): introduce a mechanic safely, test it alone, then
  combine it with earlier ones. `level-design` and `ux-onboarding` own the per-level and
  first-hour layout.
- Skill rises faster at first and slower later; the curve should too.
- New mechanics reset difficulty a little: when one appears, lower other pressure.
- The last third is where players are best; it can be hardest without being unfair.

## Difficulty styles

| Style | Example | Who it suits | Risk |
|---|---|---|---|
| fair challenge with assists | *Celeste* | most audiences | assists must be easy to find |
| relaxed | cosy farming games | stress-free play | thin without other goals |
| punishing | *Dark Souls* | players who want mastery as the reward | narrows the audience; needs very fair failure |
| player-chosen modes | easy, normal, hard presets | broad audiences | modes must differ in more than damage numbers |

A punishing game still owes the player clarity: every death must be readable and the restart
quick. "Hard" is not an excuse for unreadable attacks or long walks back.

## Assists and options

*Celeste*'s Assist Mode lets players change game speed, get infinite stamina, add air dashes or
become invincible (Game Accessibility Guidelines case study). Assists like these keep the
intended experience for those who want it and open the game to everyone else.

Common assist options (common practice):

- game speed (for example 50–100 %);
- longer timing windows or input leniency;
- damage taken lowered, or no death;
- skip a section or puzzle after several failures;
- aim assist and lock-on;
- hints on demand;
- separate sliders for combat and puzzles.

Rules (common practice):

- Offer assists from the start and at any time, without shaming text.
- Do not lock achievements or endings behind not using assists unless the owner decides so and
  says it plainly.
- Keep assists separate from accessibility features such as remapping and subtitles; those are
  required regardless (`accessibility`).
- At indie scope and above, the checker fails a sheet with no assist or difficulty option.

## Dynamic difficulty

Dynamic difficulty adjustment (DDA) changes challenge from what the player does: more health
pickups after deaths, fewer enemies after failures.

Use it with care (common practice):

- Prefer player-chosen adjustment (Chen) over hidden adjustment.
- If it is hidden, keep it small and slow, so the player never notices the game "letting them
  win" or "punishing success".
- Never make it exploitable: dying on purpose should not make the next fight trivial.
- Never use it in competitive play.
- Use simple rules on what happened in this attempt. Difficulty set from a prediction of when the
  player will quit, or from a curve per account, is patented (`patent-check`, techniques).
- Log it, so playtests can see when it fired.
- Rubber-banding in races (the leader slowed, the last pushed) is DDA; players often notice and
  dislike it when it is strong.

## Fair failure

Failure is fair when the player can see why they failed and believes they could have avoided
it. Checklist:

- The threat was visible before it hit (telegraph).
- The cause is shown at failure (what hit you, from where).
- The rules were the same as last time.
- The input was read as the player meant it (buffering, coyote time; `game-feel`).
- The player can try again quickly.

## Telegraphing

- Every dangerous action has a warning the player can read: a windup animation, a sound, a
  flash, a ground marker.
- The warning must be longer than the time the player needs to react. `combat-design` owns
  the windup and reaction numbers.
- Use more than one channel (sight and sound) so the warning works for more players.
- Unique warnings per threat let experts read the battle; shared warnings keep it simple.

## Restart speed

- Common practice: the shorter the attempt, the faster the restart. Short, hard challenges
  want an almost instant retry; long levels want checkpoints.
- Remove unskippable cutscenes and long walks before the hard part.
- Keep what the player earned when possible (map knowledge, some currency) so failure still
  moves them forward.

## How close it was

A failure can also say how much was left. *Cuphead* shows no health bar for its bosses during the
fight, and after a defeat it shows how close the player was to the end; one reviewer called it a
motivation to keep trying (Shacknews, 2017).

When an attempt has an end the player can reach, ask:

- What measures the progress of this attempt: distance, phases, time, what is left of the enemy?
- Does the player already see it in play? If so, a screen that repeats it only delays the retry.
- Does it help here? In a calm game, or one where failing is part of the story, it may only hurt.

Errors to avoid (common practice):

- A near miss that did not happen → the player stops trusting the game → show only the real value,
  even when it is low.
- A measure that does not follow the effort (time, in a fight won by damage) → it teaches the wrong
  goal → measure what brings the end closer.
- The information holds the player on a screen → slower than the retry it should invite → let the
  retry input work from its first frame.
- It is used to sell a continue → manipulation → see the ethics line of the progression reference.

## Checkpoints and saves

- Place checkpoints before hard parts, not after.
- Never checkpoint into an unwinnable state (low health before a boss with no recovery).
- Let players quit at any time without losing more than a few minutes (common practice).
- Roguelikes are the exception by design: permadeath is the stake. The `roguelike` skill owns
  run structure and meta-progression.

## Measuring difficulty

- Record deaths, retries and time per section in playtests (`playtesting`).
- Watch for spikes: a section where retries jump compared with its neighbours.
- Watch for walls: a section where testers quit.
- Watch for flats: long sections with no failures and no new mechanic (boredom risk).
- Ask after a section: "too easy, about right, too hard?" Compare with the curve you meant.
- Target pass rates and retry counts are common practice per genre, not published figures;
  pick them with the owner and write them in the sheet notes.

## Examples

| Game | Difficulty idea worth keeping | Watch out for |
|---|---|---|
| *Celeste* | granular assists that leave the design intact | none of note |
| *Dark Souls* | readable telegraphs, learnable patterns, death teaches | long runbacks frustrate many players |
| roguelikes | short runs make permadeath bearable | early runs feel hopeless without meta goals |
| racing games | catch-up keeps groups together | strong rubber-banding feels like cheating |
