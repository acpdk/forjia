# Style bible: <game name>

<!-- Copy to docs/style-bible.md in the game project and fill every section from the brief's
soul. Check: python <skills>/game-soul/scripts/check_soul.py bible docs/style-bible.md -->

## Seed

<The person's own truth, in their words, from the brief's soul.seed (English). Do not polish it.>

## Core emotion

<One sentence: what the player feels, from soul.core_emotion, and the one moment where it peaks.>

## Odd rule

<The rule from soul.odd_rule, then three lines: what it does to the mechanics, to the levels and
to the story. If the person chose no odd rule, write "none" and the genre convention it keeps.>

## Tone

- <is: a word and a one-line example>
- <is: ...>
- <is not: a word and what we do instead>

## Palette

<4 to 8 colours as #rrggbb, each with where it comes from in the seed and where it is used.>

- `#rrggbb` <name>: <from the seed ...; used for ...>

## Writing voice

- Clear first: every line is correct <language and regional variety>, as people there say it aloud, and
  a player who knows nothing else understands it. No rule here may ask for less.
- <rule: person, tense, forms of address>
- <rule: words we use and words we never use>
- <rule: how each character treats the others and talks aloud, which is what tells them apart>

> <one plain sample line of this game; other lines are not copies of its shape>

## Sound

- <sources: real instruments, objects or places recorded, from the seed>
- <what is never heard (for example, no epic choir)>
- <how silence is used>

## Music

<One score for the whole game: every cue (title, each level, ending) uses only these, so the
music sounds like one game and not a playlist. Each line comes from the seed.>

- Instruments: <2 to 8, comma-separated, for example nylon guitar, harmonium, fog horn>
- Key and mode: <for example D dorian for play, D minor for the ending>
- Tempo: <a range in BPM, for example 70-96; faster only for named moments>
- Motif: <the short melody or rhythm every cue quotes, as notes or words, and where it comes from>

## Cohesion

<The rules that make every part of the game look and sound like the same game. One row per rule,
at least one for art, scenery, ui, music and sfx; add characters, vfx, voice and writing when the
game has them. A rule is checkable from a capture or a listen. Rules are numbered per domain in
order (art-1, art-2, music-1...) by the cohesion check.>

| Domain | Rule | From the seed |
|---|---|---|
| art | <shape language, line weight, detail density, how the palette is used> | <...> |
| scenery | <how places are built: materials, light, what is always in frame> | <...> |
| ui | <type, frames and icons drawn with the same hand as the world> | <...> |
| music | <instruments, motif and mix shared by every cue> | <...> |
| sfx | <sources and processing shared by every effect, so effects sit in the music's world> | <...> |

## References outside games

| Reference | Medium | What we take |
|---|---|---|
| <work and author> | <film, painting, photography, music, literature, comics, architecture, craft, place, board game...> | <one concrete thing: a framing, a texture, a rhythm> |

## Neighbours

<The best-known games of this genre and look. We must never be mistaken for them.>

- <game>: <what of it we must not copy>

## Seed trace

| System | From the seed |
|---|---|
| Core loop | <how the seed explains it> |
| Protagonist | <...> |
| Art | <...> |
| Sound and music | <...> |
| Writing | <...> |

## Allowed on purpose

<Cliché ids from assets/cliches.json used on purpose, one per line as `id: reason`, for example
`hurry-urgency: the radio warning is a real broadcast phrase`. Leave empty when none.>

## Banned

<The person's own banned clichés from soul.banned, one phrase per line as it would appear in the
game's text, for example `sea monster`.>
