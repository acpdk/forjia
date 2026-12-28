# Your first prompt

One sentence is enough to start:

```text
I want to make a game about ...
```

The agent reads it, asks about whatever you left open and reads everything back before it builds, so
nothing is lost by writing little. Say "you decide" on any question, or "you decide the rest" to end
them. Write in any language.

**No idea yet?** Say "make me a game". The agent asks for a moment you would like the game to have, or
something true of yours, and proposes three ideas to choose from.

**Just testing an idea?** Say "prototype ... quickly". You get one mechanic to try in the browser, not
a whole game.

**Know what you want?** A longer message saves questions and gives a game closer to what you have in
mind. The rest of this page is for that: [what to put in it](#what-to-put-in-it), [a template to
copy](#template) and [what to leave out](#what-to-leave-out).

**Asking for a lot?** Ask for it. The agent tells you before it builds what cannot be done, what needs
something you do not have and what nobody can know without a test, with another way to get what you
want. You decide; only what is impossible is off the table.

## What to put in it

Nothing here is required. Start with the soul, the idea and the size, which change the game the most.
The last column is the name each answer gets in `.forjia/brief.json`, the file every task and review
is judged against; you do not need to write it.

| Part | What to say | Field |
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
  the flow ([USAGE.md](USAGE.md#11-mistakes-to-avoid)).
