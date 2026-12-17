# Readability and fairness

Contents: the awareness ladder; perception the player can predict; cues and barks; attacks;
groups and attack tokens; companions and neutral NPCs; debugging what the AI sees.

## The awareness ladder

| State | What the AI does | What the player must perceive |
|---|---|---|
| Unaware (idle, patrol, work) | routine on a readable route | the route repeats; ambient animation |
| Suspicious / investigate | stops, looks, walks to the last noise or glimpse | a bark ("Who's there?"), a head turn, a "?" icon or rising meter |
| Combat | attacks, takes cover, calls allies | a sting or bark, combat music, weapon drawn |
| Search | checks last known position, sweeps nearby | bark ("He's around here"), flashlight, slower pace |
| Return | goes back to routine, maybe more alert | bark ("Must've been the wind"), route resumes |

A player who hides during "suspicious" should be able to stay hidden; that tension is the point of
the middle step.

## Perception the player can predict

- **Sight**: a cone (90–120° common practice) and a range, blocked by geometry; distance and light
  slow the notice meter. Never let enemies see through walls or foliage the player believes hides them.
- **Notice meter**: fills over 0.5–1.5 s in plain sight at mid range (common practice), faster close
  up, slower in shadow; shown as an icon or sound cue rising in pitch.
- **Hearing**: noises have a radius by type (footsteps on metal louder than grass); walls reduce it.
  Show it in the game's language (sound rings, a teaching moment early on).
- **Memory**: the AI remembers the last known position, not the player's live position.
- **Consistency**: the same conditions always produce the same result. Random detection rolls feel
  unfair.

## Cues and barks

- Every state has a cue on at least one channel; combat entry always has a sound.
- Barks are short, distinct lines tied to states and group actions: "I heard something", "There
  he is!", "Reloading!", "Flanking left!", "Lost him". They tell the player what the AI is about to
  do, which makes the AI look smarter than it is.
- Barks need subtitles with speaker names (accessibility) and priority in the mix (`audio-mix`).
- Rate-limit barks so the same line does not repeat within a short window.

## Attacks

Repeat in the AI spec the telegraph for every attack the AI chooses, using the combat table's
floor. AI decides *when* to attack; the telegraph rule decides *how fairly*. Ranged attackers
show their line (laser, glint, aim pose) before firing a heavy shot.

## Groups and attack tokens

- Roles: melee pressure, ranged suppression, support (heals, buffs, summons), leader (gives orders;
  killing it causes confusion, a visible reward).
- Attack tokens: an enemy must hold a token to start an attack. 1–2 melee tokens is common
  practice; ranged attackers may share a separate small pool. Waiting enemies circle, reposition,
  take cover or taunt, so the crowd feels active.
- Give tokens preferentially to enemies the player is looking at; attacks from behind with no
  warning feel unfair.
- Announce group intent with barks; a flanking manoeuvre the player hears about is a tactic, one
  they do not is a cheap shot.

## Companions and neutral NPCs

- Companions help, never compete: they do not take the final hit on bosses, block doors or lines of
  fire, or solve puzzles for the player.
- They cannot fail a mission alone; make them downable rather than killable, or invulnerable outside
  scripted moments.
- Neutral NPCs follow readable routines (schedules) and react to the player believably (flee from
  combat, comment on events), which sells the world more than complex logic.

## Debugging what the AI sees

Ask the implementation to draw, behind a debug flag: the vision cone, the notice meter, the last
known position, the current state and who holds attack tokens. Captures with the overlay on make
playtest reports ("it saw me through the crate") easy to confirm or refute.
