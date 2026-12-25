# Cutscene forms and pacing

Contents: forms · choosing a form · writing for the camera · pacing · before and after · notes

## Forms

| Form | Player control | Cost | Use for |
|---|---|---|---|
| Walk-and-talk | full or walk: the player moves while characters talk | low: no camera work, lines must survive interruption | most story conversations, travel, banter |
| Playable scene | full, the scene reacts to what the player does | medium: triggers and fallbacks for every action | turning points the player should feel in their hands |
| Interactive cutscene | partial: choices or a single action at key moments | medium: branching lines and camera per branch | confrontations, decisions, a death the player can delay |
| In-engine cutscene | none, short, skippable | medium to high: camera, animation, facial | reveals, scale shots, the opening and the ending |
| Pre-rendered cinematic | none | highest: separate render, cannot reflect player state | trailers and the opening of large productions only |

## Choosing a form

- Start from the most playable form the moment allows, and move down only for a reason the
  script states (a reveal that needs the camera, a scale shot).
- Never take control away to show something the player could do: if the hero climbs the tower in
  a cutscene, ask why the player does not climb it.
- Reflect player state (outfit, companion, past choice) in in-engine scenes. A pre-rendered scene
  that shows the wrong outfit breaks trust.

## Writing for the camera

- Action lines describe what is seen and heard, in present tense, one shot idea per paragraph.
- Leave camera language (angles, lenses) to `storyboard-and-previs` and `cinematics-and-camera`;
  write the beat, not the shot.
- Give each scene a turn: something is different at the end (a fact, a relationship, a goal).

## Pacing

- Start late, end early: enter at the first line that matters, leave as soon as the scene turns
  (common screenwriting practice).
- Keep each stretch without control short and break long scenes with an interactive beat: a
  choice, a walk, a single action (limit in `check_script.py`).
- After a long scene, give the player something to do at once; do not chain two scenes without
  control.
- Put the most important line where the player cannot miss it: not during a jump, not under
  combat music, not as the camera returns control.

## Before and after

Before (control lost, exposition, stated feelings): a cutscene in which a character stands still,
says what everybody in the room knows and names what they feel.

After, *Half-Life 2* (2004), the laboratory scene: the scientist and the guard set up a teleport and
quarrel over the scientist's pet headcrab, and no cutscene takes control from the player
([GamesRadar](https://www.gamesradar.com/shattered-union/)). The history of the invasion hangs on the
wall as newspaper clippings, for whoever looks
([TheGamer](https://www.thegamer.com/half-life-2-hands-off-storytelling/)).

The same three moves in a script, whatever the scene:

- `[[control: walk]]` or `[[control: full]]` before the first line, unless a reveal needs the camera.
- `[[goal: ...]]` says what each speaker wants now, and the lines are about that.
- The past goes in an action line, as an object the player can look at or ignore. What the scene needs
  of it to be understood is said in a line as well.

## Notes

- Every scene gets `[[goal: ...]]` and `[[skip: ...]]`, every line `[[line: id]]`; the same ids
  are in the dialogue line table, so voice, subtitles and translation stay in step.
- Mark playable beats with `[[interactive: ...]]` and changes of control with
  `[[control: none|walk|full]]`.
- Time action beats that matter with `[[hold: 4s]]`; untimed action paragraphs count as about two
  seconds each.
