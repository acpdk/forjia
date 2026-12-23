# Writing the first prompt

Contents: why the first message matters, what to put in it, a template to copy, a full example,
other prompts, what to leave out.

"Make me a game" works: the kickoff (`gamedev-start`) reads the message, however short, for
what it says, what it implies and the goal behind it, and asks every doubt that is left, up to
four cards per prompt. "You decide the rest" ends the questions whenever you like. The start card
reads everything back, and one tap changes any answer. You decide what the game includes; a first
message that says it gets fewer questions. The answers become
`.forjia/brief.json`, and every task, review and the final report are judged against it.

Write in any language. Answers do not need to follow the template's order or labels; the
labels only make each one easy to find.

## What to put in it

In order of how much each changes the game:

| Part | What to say | Becomes in the brief |
|---|---|---|
| How to build | One shot (nothing asked after the kickoff), by phases (a few key cards after design, first playable, whole game and polish) or step by step | `mode` |
| How much first | The whole game, one finished test level, or the first three levels | `reach` |
| **The soul** | The moment of the game you would tell a friend about, or a true thing of yours (something you lived, an obsession, a real place), what the player should feel past "fun" or "scary", one odd rule the game grows from, small personal details, and clichés you never want to see | `soul` |
| The idea | One sentence for the pitch, one for what the player does again and again | `pitch`, `core_loop` |
| Form | 2D, 3D or 2.5D; genre; games, films or art you love the feel of, and for what | `dims`, `genre`, `references` |
| Look | Your words, plus a style family if you know one (pixel art, low poly, toon, hand-painted, realistic...); a reference from outside games; whether you have captures for `docs/style-references/` | `art_style`, `style_family` |
| AAA look | Say "AAA" or "triple A" in so many words if you want it. It needs realistic 3D, and the report gives the measured gap per level | `visual_target` |
| Size | jam, indie, aa or aaa | `scope` |
| Device | PC or mobile (or both, each designed for its own), the screens (the first is the UI base), how a phone is held, the most modest machine it must run on, where people get it | `platform`, `targets` |
| Content | Number of levels, story or none, cinematics (none, a short intro and ending, or full), voices, enemies, combat, economy, multiplayer, music, sound effects, languages, store pages. Any size may have any part, and "no music" is respected | `content` |
| Engine | Only if you have a preference; otherwise it is proposed from the game, its platforms and what is installed on your computer | `engine` |
| Polish and tokens | Polish: later (default: first a complete, playable game, then rounds when you say "polish it") or before delivering, with arcade, overdrive, insane or ultra passes. Tokens: maximum, balanced or minimum (model tier and review rounds, [MODELS.md](MODELS.md)) | `polish`, `effort`, `budget` |
| Permissions | Install free tools or not; asset services whose free key you set as an environment variable; paid generators and a budget; control of your screen for editor-only steps | `allowed` |
| Finished | Two or three checks a bot or a tool can measure: plays from title to ending, session length, frame rate on this computer | `acceptance` |
| Limits | Anything the game must never do, in your words | `constraints` |

The soul is the part no one can choose for you. A specific seed gives a game nobody else would
make; without one the agent asks again before writing a seed itself, and the result leans to the
genre's default. Permissions are never assumed: if you say nothing about installing tools or
paying, the kickoff asks.

## Template

```text
I want to make a game with ForjIA.

Mode: one shot | by phases | step by step. Build: the whole game | one test level | the first three levels.

Seed (true, mine): ...
The player should feel: ...
Odd rule: ... | none
Details to keep: ...  Never show: ...

Pitch: ...
Core loop: ...
Form: 2D | 3D | 2.5D, <genre>. References: <work> (for what), <work> (for what).
Look: <your words>, <style family>, like <a film, painter or craft>. Captures: yes | no.

Size: jam | indie | aa | aaa.
Device: PC at 1920x1080 (+ other screens) | mobile, portrait | landscape. Stores: ...
Weakest machine it must run on: ...
Content: <N> levels, story yes | no, cinematics none | short | full, voices, music, enemies, combat, economy, multiplayer, languages, store pages yes | no.
Engine: you decide | <engine>.
Polish: later | before delivering (arcade | overdrive | insane | ultra). Tokens: balanced | maximum | minimum.
Permissions: install free tools yes | no; asset keys yes | no; paid tools no | budget <amount>; screen control no | yes.
Finished when: <check 1>; <check 2>; <check 3>.
Never: ...
```

Leave out any line you like: the kickoff infers it when your words settle it, and asks when they do not.

## A full example

```text
I want to make a game with ForjIA, in one shot, the whole game.

Seed: my grandfather kept a logbook of the weather and, in the margins, wrote the names of the
boats that never came back.
The player should feel: quiet grief that turns into care, keeping a light on for people you
will never meet.
Odd rule: the lamp only burns while you write in the logbook; exploring means leaving the light
behind.
Details to keep: pencil margins, boats named after saints. Never show: sea monsters.

Pitch: a lighthouse keeper defends the coast from storms that carry memories.
Core loop: explore a floor, ration lamp oil, find secrets that refill it, climb.
Form: 3D platformer. References: Return of the Obra Dinn (mood), A Short Hike (scale).
Look: warm lamp light against blue storms, low poly, like Edward Hopper's paintings. No captures.

Size: indie. Device: PC at 1920x1080 and 2560x1440, Windows and Linux.
Content: 5 levels, a short story, enemies but no combat, English and Spanish, no store pages.
Engine: you decide. Polish: later. Tokens: balanced.
Permissions: install free tools yes, asset keys no, paid tools no, screen control no.
Finished when: it plays from the title screen to the ending; a first session lasts 20 minutes or
more; steady 60 fps on this computer.
Never: gore.
```

## Other prompts

| You want | Say |
|---|---|
| Carry on after the session ended | "continue the run" (same folder) |
| Grow a finished test level into the whole game | "extend to the full game" |
| Improve a delivered game | "polish it", or "polish it: the jump feels heavy" |
| One change in a game you are steering step by step | the change in plain words, for example "the jump feels floaty" (`gamedev-router` picks the skills) |
| A quick test of one mechanic, not a game | "prototype <mechanic> quickly" (`prototype-fast`) |
| Improve a game that already exists | "improve this game", with what bothers you (`game-loop`) |

## What to leave out

- **API keys and passwords.** Set them as environment variables before opening the agent; a
  key in the chat stays in its history.
- **Engine versions, renderers, file formats, folder layouts.** The kickoff decides them and
  says what it chose.
- **A list of features copied from another game.** Say what you love about it and why; the
  game takes the feeling, not the content.
- **Promises the size cannot keep.** An aaa game takes days; start with jam or indie to learn
  the flow ([USAGE.md](USAGE.md#10-mistakes-to-avoid)).
