# Dialogue craft

Contents: subtext techniques · scene shapes · bark sets · choice wording · localisation notes ·
voice recording notes

## Subtext techniques

- **Deflection**: the character answers a different question.
- **Action over statement**: they do something that shows the feeling (put the gun down, keep
  polishing the glass).
- **Understatement**: a small word for a big event ("Bit of a mess.").
- **Repetition with a change**: a phrase from earlier returns with new meaning.
- **Silence**: an empty choice or a pause the player controls.

## Scene shapes

| Shape | Use |
|---|---|
| Negotiation (each side wants something) | Most quest-giver scenes |
| Interrogation (one side hides something) | Investigation, mystery |
| Confession (a want finally said aloud) | Turning points; use rarely |
| Argument (two values collide) | Faction choices, companion conflict |
| Banter (relationship, no plot) | Travel, idle moments; keep interruptible |

Start late, end early: enter the conversation at the first line that matters and leave as soon as
the want is resolved (common screenwriting practice).

## Bark sets

Per enemy or NPC type, write sets for: idle, notice (suspicious), spotted, lost target, search,
hurt, ally down, reloading or recovering, victory, flee. At least three variations each (common
practice), from mild to intense. Barks double as gameplay information: "Reloading!" tells the
player there is an opening, so write them to be heard, not read.

## Choice wording

- Write what the protagonist says or does, not a summary ("Lie about the map", not "Deception").
- Show tone: icons or short tags (`[Lie]`, `[Threaten]`) help when the line is ambiguous.
- Keep options parallel in length so none looks like the "right" one.
- Mark choices that end the conversation or have lasting effects when the genre expects it.

## Localisation notes

- One full sentence per id; no concatenation.
- Named placeholders with a comment saying what they contain and an example value.
- Context column for every ambiguous line: who speaks to whom, tone, whether it is a question.
- Separate lines for gender and plural variants when target languages need them.
- Avoid puns and idioms that the plot depends on; if needed, explain them in context for
  translators.
- Expect expansion: many languages run longer than English, so leave space in UI and avoid
  tight character limits on story text (common practice).

## Voice recording notes

- Script export by character, in scene order, with context and the previous line.
- Mark efforts (grunts, breaths) as their own ids.
- Record barks with several intensities.
- Keep ids identical between script, audio files and subtitles.
