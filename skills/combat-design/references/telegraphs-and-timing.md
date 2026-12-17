# Telegraphs and timing

Contents: attack phases; the readable floor; telegraph channels; risk and reward; parry and
dodge windows; frame data from animation.

## Attack phases

Every attack, player or enemy, has three phases, written in milliseconds that are whole steps
(at 60 Hz, multiples of 16.7 ms):

- **Windup (anticipation)**: the attack is committed but cannot hit. For enemies, this is the
  telegraph. For the player, keep it short so the game feels responsive.
- **Active**: the hitbox is live.
- **Recovery**: the attacker is vulnerable and cannot act. This is the punish window.

The asymmetry is the core rule: the player's windups are short (responsive), enemy windups are
long (readable). The player must always have more time to read an enemy than the enemy gives the
player.

## The readable floor

An enemy windup must give the player time to see it, decide and act:

`floor = reaction + latency + fastest defensive startup`

- Reaction: 250 ms is a common planning value for a simple visual cue; choices between several
  responses take longer.
- Latency: press-to-pixel delay of the game on the target (67 ms default; measure it, see
  `game-feel`).
- Fastest defensive startup: the windup of the player's quickest dodge, block or parry.

With the template numbers (250 + 67 + 50 ms dodge) the floor is 367 ms. Attacks meant to be dodged
on reaction sit above it; attacks meant to be read from a pattern (the third hit of a known combo)
may sit below it only if the pattern itself is telegraphed.

## Telegraph channels

- **Pose**: a distinct silhouette held during the windup (raised weapon, crouch, glow).
- **Sound**: a wind-up sound that is unique per attack type; essential for off-screen attackers.
- **VFX**: a flash, glint or ground marker at the start of the windup.
- **Voice**: a bark ("Now!") for human enemies; also serves as a caption for deaf players.
- **Light**: the enemy or the ground lights up (works in dark scenes).

Heavy attacks (25 % or more of the player's health, common practice) use two channels or more.
Unblockable or grab attacks use a channel reserved for them alone (a red flash used for nothing
else).

## Risk and reward

Every option the player has should be the best choice somewhere:

| Option | Risk | Reward |
|---|---|---|
| Light attack | low (short windup and recovery) | low damage, combos |
| Heavy attack | long windup, long recovery | high damage, stagger, breaks guard |
| Dodge | invulnerability window must be timed | full avoidance, repositioning |
| Block | chip damage, stamina | safe, no timing |
| Parry | tight window, punishable on miss | counter-attack window, big reward |

The checker warns when an attack commits longer than another for the same or less damage, because
players will never use it.

## Parry and dodge windows (common practice)

- Dodge invulnerability covers the active frames of the enemy attack it is meant to avoid, with a
  few steps of margin.
- Parry windows: shorter for experts, longer on lower difficulties; express them in steps and
  expose them as difficulty multipliers.
- Buffer defensive inputs through the player's own recovery (see `game-feel`), or the window
  feels smaller than it is.

## Frame data from animation

Windup, active and recovery come from the animation: the frame where the hitbox turns on, the frame
it turns off, and the frame the character can act again. Keep the CSV and the animation events in
sync: at AA and above, export the event frames from the animation tool and compare them with the
table in CI.
