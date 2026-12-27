# The rule in the look

Contents: what it is for, before drawing, proving it with captures, how shipped games did it, sources.

## What it is for

A look chosen by genre or fashion fits any game of that genre. A look that has to show this game's
rule fits this game only. This page gives the questions; the answers come from the rule, the seed
and the style bible. It never says which style, colours or shapes to use.

## Before drawing

Answer these in `docs/art-direction.md`, under `## What the look must show`:

1. **What must the player know** at the moment of the `decision`, and how fast? List the states of
   the rule, whoever can use it and whatever it can be used on.
2. **What carries each of them?** Hue, value, silhouette, line, material, motion, scale, empty
   space, or a change in the whole picture. Two things the player must tell apart never share all
   their carriers, and hue is never the only one (`accessibility`).
3. **What stays quiet** so that those are seen? A carrier that means something in one place and
   decorates in another means nothing.
4. **What does the rule ask of the hero's body, the places and the materials?** Write the needs
   first and look for the form after.
5. **What does the chosen style hide?** Each style family makes something hard to read (depth, size,
   small motion). Say what this game needs from that, and where it leaves the style to get it.

Then try the exchange: put another game of the genre under this art direction. When nothing in it
would have to change, go back to question 1.

## Proving it with captures

1. The worker takes the same place in two or more states of the rule, without HUD, text or icons
   that explain it, at the size it is played. In the art direction it is the style test; later,
   captures of the built levels. Files are named by number.
2. The worker copies `assets/rule-seen.json` to `.forjia/soul/rule-seen.json` and fills `capture`
   and `shows`. `forjia run signature-rule/signature.py seen docs/signature-rule.json
   .forjia/soul/rule-seen.json`.
3. The judge did not make them. It runs the command with `--blind`, which lists the captures only,
   opens each and writes what is going on, what the player could do and which part of the picture
   says so. Only then it opens the file, copies its words to `read` and `told_by`, and compares
   the meaning with `shows`: `same` is true or false.
4. The same command with `--judged` passes when every capture was read right. A wrong reading is
   fixed in the picture. Never add an arrow or a text, or touch what the judge wrote.

A judge that already knows the rule reads it more easily than a player will. A subagent that gets
nothing but the pictures is a better one, when the tool has them. A rule that only shows in motion
gets two or three frames of it side by side in one capture.

## How shipped games did it

Learn how they decided. Their looks are taken.

| Game | What play asked for | What its makers did with the look |
|---|---|---|
| *Splatoon* (2015) | Whoever is in ink of their own colour cannot be seen. That worked while the players were plain blocks | A human figure stayed vaguely visible on the map, and the hiding lost its point [1]. They tried rabbits: white, so ink shows, with ears that tell from above where they face [1]. Nobody could say why a rabbit shoots ink. A list of the forms and functions the character needed led to one that changes between a person and a squid [2] |
| *SUPERHOT* (2016) | Time answers to the player's movement, so a glance has to be enough | Three colours since the first version, to send "a clear, simple message": enemies are red, the world is white and grey, and what the player can use is black [3] |
| *Return of the Obra Dinn* (2018) | Reading a 3D place and its people closely, with two colours and no greys | It began from nostalgia for old screens, and then put "legibility above all else": outlines on the geometry, and as little dithering as possible. Seen late at full screen it was tiring for long play, so its author changed the technique and the resolution, not the idea [4] |
| *Pentiment* (2022) | Knowing where one can walk | It follows prints of the time, down to the pigments. Those are flat on purpose and nobody can tell the depth in them, so the team pulled away from the model there [5] |
| *LIMBO* (2010) | A chase that frightens | The spider was a red box until late in production, and the chase was already scary [6] |

What they share: play said what had to be seen, the look answered, and where the style got in the
way of reading the game, the style gave way.

## Sources

1. Nintendo, "Iwata Asks: Splatoon", part 2:
   https://www.nintendo.com/en-gb/Iwata-Asks/Iwata-Asks-Splatoon/Splatoon/2-Then-Rabbits/2-Then-Rabbits-1021367.html
2. The same, part 3:
   https://www.nintendo.com/en-gb/Iwata-Asks/Iwata-Asks-Splatoon/Splatoon/3-Got-to-be-Squids/3-Got-to-be-Squids-1021369.html
3. Fast Company, with its art director Marcin Surma:
   https://www.fastcompany.com/3057098/superhot-is-a-video-game-stripped-down-to-nothing-but-violence
4. Lucas Pope, PlayStation Blog:
   https://blog.playstation.com/archive/2019/10/17/lucas-pope-on-return-of-the-obra-dinns-art-style/
5. Gamereactor, with its art director Hannah Kennedy:
   https://www.gamereactor.eu/how-obsidan-brought-the-past-to-life-in-pentiment-1221583/
6. Game Developer, "Hanging in Limbo":
   https://www.gamedeveloper.com/business/hanging-in-limbo
