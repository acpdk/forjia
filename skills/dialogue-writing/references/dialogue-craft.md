# Dialogue craft

Contents: saying it aloud · how each one talks · subtext techniques · scene shapes · bark sets · barks in context · conversations
during play · choices that are remembered · humour · localisation notes · voice recording notes

## Saying it aloud

A line can be understood, correct and still be a sentence of a letter. Take the plain draft line by line
and ask, for the language and the region of the game and the age and schooling of the speaker:

- **Tense and mood**: which one do people there use in talk for what has just happened, for what they are
  about to do, for a wish or an order? Written narration often uses another.
- **What the line before supplies**: after a question or a remark, which words does nobody repeat? Leave
  out those and no others: a word that only the writer can supply is a gap.
- **Names of things**: the full name once, when it is new; then the short word, the pronoun or the
  gesture two people looking at it would use.
- **How sentences are joined**: speech has its own words to add, to object, to go back to something, to
  ask for agreement or to win time. Take those of this language and region, where the talk turns, not
  one per line. A row of closed sentences with nothing between them reads as a report.
- **Order**: what matters most to the speaker often comes first, if the language lets it.
- **Contractions, particles and dropped pronouns**: as that language does them, not as English does.

Then read the exchange as one piece, both sides. The meaning of each line is still the one in `meaning`.
Slang is not speech: use it only for somebody who would, and spell words as the language spells them.

## How each one talks

Two people are told apart by what they do to each other before any favourite word. For each speaker
decide: do they ask, order, suggest or wait? Do they answer what was asked, or what they would rather
have been asked? Do they finish, or let the other finish? Do they name the other, and how? What changes
in all this when they are afraid, in a hurry or among friends? One may be formal to another who is not
formal back, when their relation is so.

A scene is not a deal of question and answer. What else a turn can do: cut in; answer another question;
take it in another sense; go back to what was said before; agree too fast; change the subject; do
something and say nothing. Two rules keep it clear: the player can tell that it happened, from the next
line or from the screen; and what the player needs is still said by the end of the scene.

Test: cover the names. A line that anybody in the scene could say in the same words is either a plain
fact, which is fine, or a line still to be written.

## Subtext techniques

Subtext is two meanings at once: the literal conversation is complete and makes sense to somebody who
knows nothing, and under it lies what the speaker does not say. Write the literal one first. A line
whose only meaning is the hidden one is not subtext, it is a gap. Use one of these where a character
has a reason not to speak, not in every line:

- **Deflection**: the character answers a nearby question. The player can tell it was dodged: the other
  notices, insists or lets it go in a way that shows.
- **Action over statement**: they do something that shows the feeling, and the player sees it on
  screen; the line beside it can then be about something ordinary.
- **Understatement**: a small word for a big event the player has just lived through. It works only when
  the event itself was clear.
- **Repetition with a change**: a phrase from earlier returns with new meaning, if the player heard it
  the first time and it was memorable then.
- **Silence**: a pause or an empty choice the player controls, after a question they understood.

A feeling may be said aloud. People do it, and at a turning point the player often needs it. What reads
as false is to announce it with its cause in each line.

## Scene shapes

| Shape | Use |
|---|---|
| Negotiation (each side wants something) | Most quest-giver scenes |
| Interrogation (one side hides something) | Investigation, mystery |
| Confession (a want finally said aloud) | Turning points; use rarely |
| Argument (two values collide) | Faction choices, companion conflict |
| Banter (relationship, no plot) | Travel, idle moments; keep interruptible |

Start late, end early (common screenwriting practice): enter at the first line that matters and leave
when the want is resolved, but never before the player knows who is talking, about what and why now. When
the scene before did not show it, the first two lines do.

## Bark sets

List the situations from the game, not from a list: go through what the player does (its verbs), what the
characters do on their own and what changes in the place, and mark where somebody near would say
something. Common kinds in any genre: the character busy with their own things; noticing the player; the
player doing well, badly, the same thing again or nothing; something starting, ending or going wrong; a
need; a thank-you; coming back after a while. At least three variations each (common practice), from mild
to intense. A bark is also information about the state of the game, so write it to be heard, not read.

## Barks in context

A bark set is a situation plus a condition. Write the condition in the context column, so
`dialogue-systems` can pick the right set:

| Situation | Condition examples | Tells the player |
|---|---|---|
| state_low | something the speaker depends on (time, health, stock, patience) is nearly gone | what is about to fail |
| work_done | something the player started has finished | it can be collected, used or left |
| player_hesitates | the player has not acted for several seconds | a hint, from somebody who would help |
| player_returns | the player comes back after a while | what changed meanwhile |
| player_unseen | the speaker has lost sight of the player | hiding works |
| callback | a flag from an earlier choice is set | the world remembers |
| repeat_fail | the player failed the same thing twice | a hint, never mockery |

- Give every set a priority (what the player must act on first, flavour last) and a cooldown; the runtime never plays
  the same line twice inside a minute and never repeats the last variant (implementation in
  `dialogue-systems`; measured by `narrative-review play`).
- Companion hints after hesitation escalate: a nudge, then a direction, then the answer.
- One speaker barks at a time; overlapping barks cancel each other out.

## Conversations during play

- Prefer walk-and-talk: the conversation plays while the player keeps control.
- Write every line to survive interruption: when play cuts in, the runtime stops
  at the end of the line and resumes with a bridge line that names the topic again.
- Write one or two bridge lines per conversation that can be interrupted.
- Keep the information the player needs for the next action out of interruptible banter; put it
  in the objective or on screen too.
- Many players skim: one idea per line, complete, at most two subtitle lines, the word
  they need near the start when the language allows that order.

## Choices that are remembered

- Each meaningful choice sets a flag; at least one later line, bark or object reads it (a
  callback). A choice with no callback is labelled as flavour or cut.
- Name the callback in the choice line's context ("sets helped_<character>; echoed in
  bark.<character>.callback.*").
- Callbacks are cheap and powerful: one line three hours later proves the game listened.

## Humour

- Humour comes from character (want against obstacle) and situation, not from jokes pasted on. Write the
  plain line first; if the situation is not funny by itself, a joke will not make it so.
- At most one line per scene is there to be funny, and none when most lines are waiting for a laugh. The
  other lines set it up by being plain.
- A joke that costs the sense of the line, or that needs a fact the player has not met, goes.
- Rule of three, understatement and callbacks work across languages better than puns.
- Never undercut a serious beat the bible marks as one; humour after it, as release, is fine.
- Barks can be funny only when they still carry their gameplay information.
- Give translators the intent of every joke in the context column and allow a different joke.

## Choice wording

- Write what the protagonist says or does, not a category: the verb and its object.
- Show tone: icons or short tags help when the line is ambiguous.
- Keep options parallel in length so none looks like the "right" one.
- Mark choices that end the conversation or have lasting effects when the genre expects it.

## Localisation notes

- One complete line per id; no concatenation.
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
