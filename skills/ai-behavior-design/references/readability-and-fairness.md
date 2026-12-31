# Readability and fairness

Contents: characters the player can hide from; what shipped games did; perception the player can
predict; cues and barks; attacks; groups and attack tokens; companions; debugging what the AI sees.

## Characters the player can hide from

Only these need the following; a creature that always knows, or never lets go, is a valid design when
the player can tell and answer it.

| The player needs | So the character has | It fails when |
|---|---|---|
| To know that it is about to be found | A step between calm and the fight, with its own sign | The sign comes together with the attack |
| Time to do something about it | A sense that builds up, and fades when contact is lost | It is instant at any distance |
| A way back | An end to the search that the player can tell | It walks straight to the player's present place |

A player who hides during the first step should be able to stay hidden: that tension is what it is for.
In the spec, `can_be_avoided` marks these characters, and `is` says which state does each job
(`calm`, `notices`, `fights`, `gives_up`) whatever the state is called.

## What shipped games did

Facts about each game, not models to copy.

| Game | What it did | What it teaches |
|---|---|---|
| *Alien: Isolation* (2014) | A director knows where both are and sends the alien to the *area*; the alien must find the player with its own senses. After enough menace it is made to leave | Pressure and fairness can live in two separate systems |
| the same | Its senses fill up with time and fade; parts of its behaviour open only past a threshold. It remembers the flamethrower | It surprises without rolling dice, and answers what the player relies on |
| *The Last of Us* (2013) | Human enemies get roles (flanker, approacher...) with a limit for each; the player's place travels between those near, with its time | A group looks clever because its members differ and what they know can be old |
| the same | The infected do not talk to each other, unlike the human enemies | Two kinds of enemy differ by how they think, not by their health |
| the same | Ellie stays near, scored by distance, angle and view; enemies do not see her while the player is hidden | A companion's mistake must never be the player's punishment, even if that needs a lie |

## Perception the player can predict

- **Sight**: a cone (90–120° common practice) and a range, blocked by geometry; distance and light
  slow the notice meter. Never let enemies see through walls or foliage the player believes hides them.
- **Time to notice** (when the player can hide): fills over 0.5–1.5 s in plain sight at mid range (common practice), faster close
  up, slower in shadow; shown as an icon or sound cue rising in pitch.
- **Hearing**: noises have a radius by type (footsteps on metal louder than grass); walls reduce it.
  Show it in the game's language (sound rings, a teaching moment early on).
- **Memory**: the AI remembers the last known position, not the player's live position.
- **Consistency**: the same conditions always produce the same result. Random detection rolls feel
  unfair.

## Cues and barks

- Every state has a cue on at least one channel; the start of a fight also reaches a player who is
  looking elsewhere.
- Barks are short, distinct lines tied to states and group actions: noise heard,
  player spotted, reloading, flanking, player lost. They tell the player what the AI is about to
  do, which makes the AI look smarter than it is.
- Barks need subtitles with speaker names (accessibility) and priority in the mix (`audio-mix`).
- Rate-limit barks so the same line does not repeat within a short window.

## Attacks

Repeat in the AI spec the telegraph for every attack the AI chooses, using the combat table's
floor. AI decides *when* to attack; the telegraph rule decides *how fairly*. Ranged attackers
show their line (laser, glint, aim pose) before firing a heavy shot.

## Groups and attack tokens

- A group is read through what makes its members different: what each does that the others do not, and
  what changes when it falls.
- Attack tokens, one way to keep a fight readable: an enemy must hold a token to start an attack. 1–2 melee tokens is common
  practice; ranged attackers may share a separate small pool. Waiting enemies circle, reposition,
  take cover or taunt, so the crowd feels active.
- Give tokens preferentially to enemies the player is looking at; attacks from behind with no
  warning feel unfair.
- Announce group intent with barks; a flanking manoeuvre the player hears about is a tactic, one
  they do not is a cheap shot.

## Companions

- Companions help, never compete: they do not take the final hit on bosses, block doors or lines of
  fire, or solve puzzles for the player.
- They cannot fail a mission alone; make them downable rather than killable, or invulnerable outside
  scripted moments.

## Debugging what the AI sees

Ask the implementation to draw, behind a debug flag: the vision cone, the notice meter, the last
known position, the current state and who holds attack tokens. Captures with the overlay on make
playtest reports of unfair detection easy to confirm or refute.
