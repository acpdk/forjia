# The 12 principles in games

Contents: principle table · move list template · review checklist

Applications summarise Jonathan Cooper's chapter in "Game Anim" (excerpted by Game Developer,
2019). Fixes are common practice.

## Principle table

| Principle | In games | Common fix when it fails |
|---|---|---|
| Squash and stretch | Stretch during fast motion, squash at apex and landing. Many engines do not scale bones, so use limb extension and pose instead | Extend limbs on the fast frames; compress on contact |
| Staging | Mostly cinematics; in play it comes from level layout, lighting and camera | Hand to `cinematics-and-camera`, `lighting-and-mood` |
| Anticipation | Player: short for responsiveness. Enemy: longer telegraph so players can react. Longer anticipation means bigger payoff and more risk | Shorten player startup; lengthen and exaggerate enemy wind-ups |
| Straight ahead and pose to pose | Pose to pose preferred: animations are changed or cut often; mocap supplies in-betweens | Block key poses, review timing, then refine |
| Follow-through and overlapping action | Parts settle at different rates; physics handles cloth and hair; set a frame where the player regains control before the end | Add overlap on secondary parts; mark control_return |
| Slow in and slow out | Gives weight; an instant swing reads light, the slow-out adds weight | Ease into and out of key poses; keep the impact sharp |
| Arcs | Limbs travel on arcs; break the arc on purpose for impacts (a head snapping after a punch) | Track hand and head paths; fix unwanted breaks from mocap |
| Secondary action | Faces, breathing, tiredness layered with additive or partial animation; must not muddy the primary action | Layer additively; reduce if the main read suffers |
| Appeal | Readable, expressive poses and clear silhouettes, enemies included | Check key poses in silhouette (`character-design`) |
| Timing | Speed is distance over time; fewer frames read faster and lighter | Retime in the frame-data table first |
| Exaggeration | Push beyond real so it reads from any camera angle; keep the level consistent across the project | Write the level in the style guide |
| Solid drawing | Understanding of body mechanics and volume, since the camera sees every angle | Review from several angles, including the gameplay camera |

## Move list template

| Action | Character | Gameplay critical | Loop | Root motion | Frame data row | Notes |
|---|---|---|---|---|---|---|
| idle | player | no | yes | no | – | breathing additive |
| run | player | yes | yes | yes/no | – | speed must match movement code |
| light_attack | player | yes | no | no | light_attack | cancel into dodge from control_return |

## Review checklist

- [ ] Every gameplay-critical action has a frame-data row and passes the script.
- [ ] Enemy telegraphs readable at gameplay camera distance (pose, sound, VFX).
- [ ] Loops are seamless (first and last pose match, velocity continuous).
- [ ] Locomotion speed matches the movement code (no foot sliding).
- [ ] Transitions blend without pops; cancel windows feel intentional.
- [ ] Exaggeration consistent with the rest of the cast.
