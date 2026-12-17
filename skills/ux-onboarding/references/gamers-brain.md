# The gamer's brain

Contents: perception; attention; memory; learning; motivation; emotion and flow; usability
pillars; engage-ability pillars; prompt patterns.

Based on Celia Hodent's *The Gamer's Brain* (2017) and the cognitive psychology it draws on.

## Perception

- Perception is subjective: the brain predicts from prior knowledge, so players read new things
  through the conventions they know (a red barrel explodes, a glowing ledge is climbable).
- Use genre conventions unless breaking them is the point; when you break one, teach it.
- Shapes and silhouettes are read before details; colour and contrast decide what pops out.
- Check perception with captures and with new players, never with the team, who already know.

## Attention

- Attention is limited and selective; multitasking costs performance.
- Players attend to what moves, what is bright or high-contrast, what is near where they look, and
  what they expect matters. Everything else is easy to miss (inattentional blindness).
- Never show an important instruction while the player is busy (mid-combat, mid-jump). Pause the
  pressure or wait for a calm moment.
- One message at a time; a second message hides the first.

## Memory

- Working memory holds about four new items at once (Cowan 2001); every new control, icon or rule
  uses a slot until it is learned.
- Forgetting is the default: an instruction shown once is gone a few minutes later.
- Spacing helps: practice spread over time beats one long lesson. Bring each mechanic back after
  some minutes, then later in a new context.
- Recognition is easier than recall: show the options (radial menu with icons) rather than asking
  players to remember a combination.

## Learning

- Learning by doing beats reading: design the space so the action is the only way forward.
- Teach in context, when the mechanic is needed, not in a separate menu at the start.
- Give immediate, clear feedback on success and failure so the player can correct.
- Failure in a safe space is part of learning; a punishing first attempt teaches fear, not the
  mechanic.

## Motivation

Self-determination theory (Ryan & Deci) names three needs; intrinsic motivation grows when the game
satisfies them:

- **Competence**: the player feels they are getting better. Clear goals, readable feedback, early
  wins, difficulty that rises with skill, visible mastery.
- **Autonomy**: the player feels their choices matter. Meaningful options, more than one way to
  solve problems, optional depth, no forced grind.
- **Relatedness**: the player feels connected. Characters who react, other players, a world that
  remembers what the player did.

Extrinsic rewards (points, loot) support these but can crowd out intrinsic motivation when they
become the only reason to play.

## Emotion and flow

- Emotions guide attention and memory: surprise and curiosity make moments memorable.
- Game flow: challenge matched to skill, rising as skill rises; clear goals and immediate feedback.
  Too hard causes anxiety, too easy causes boredom.

## Usability pillars

Hodent groups usability into pillars that map well onto checklists:

1. **Signs and feedback**: every action has a clear response; interactive things look interactive.
2. **Clarity**: information is easy to perceive and understand (icons, wording, contrast).
3. **Form follows function**: the look of an element tells what it does.
4. **Consistency**: the same thing looks and behaves the same everywhere, including conventions of
   the platform and genre.
5. **Minimum workload**: few steps, little to remember, no unnecessary reading.
6. **Error prevention and recovery**: confirm destructive actions, allow undo, make mistakes cheap.
7. **Flexibility**: remapping, options, accessibility; different players play differently.

## Engage-ability pillars

1. **Motivation**: competence, autonomy, relatedness, plus meaningful rewards.
2. **Emotion**: the game feel, the presentation and surprises that make players care.
3. **Game flow**: difficulty curve and learning curve tuned together.

## Prompt patterns

- Verb first, at most about 12 words: "{jump} to climb onto the crate".
- Show it in the world near the object, not in a corner.
- Dismiss it by doing the action, not by pressing OK.
- Show it again if the player has not done the action after a while (context-sensitive hints).
- Let the player recall controls and the current objective at any time.
- Use input tokens resolved at runtime to the current device's glyph; never write key names.
