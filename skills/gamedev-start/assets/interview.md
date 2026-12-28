# New game interview

Contents: rules, one-shot round, questions 0–11, closing summary.

## Rules

- Ask each topic as a decision card (`decision-cards`): one question in the person's language
  (every answer is written to `game.yaml` and the brief in English),
  two to four options with an example game for each, the recommended option first with its
  reason ("(recommended): cheapest to make alone"; the idea card recommends none), and always a last free option ("Other:
  describe what you want in your own words"). Use the AI tool's built-in choice prompt when it
  has one; otherwise print the text card.
- One card per message (up to three related cards when the tool shows several at once).
- Build the options from the person's pitch: three genres or styles that fit *their* idea, not
  a fixed list.
- "You decide" is a valid answer: take the recommended option and say so.
- A free answer is restated as a concrete choice in one sentence and confirmed.
- Never ask about engine versions, file formats, folders, renderers or programming languages here;
  the engine skills ask the few visible trade-offs later, in plain words.
- **Read the opening message first** ([reading the prompt](reading-the-prompt.md)). Only the
  cards in its "Asked" group are shown, up to four per prompt, until no doubt is left or the
  person says "you decide the rest"; answers it
  infers or decides are recorded with `"inferred": true` and a quoting `reason`, and read back
  on the start card. The order below is the order of the record and the read-back, not a list
  of cards to show.
- **Answers already in the opening message.** When the person's first message already answers a
  card clearly (a mode, a seed, a size, "you may install free tools"), do not ask that card:
  record the answer in their words with `"kickoff": true` and `"from_prompt": true`, and read it
  back in the start card. When it answers only in part or could mean two things ("small",
  "retro"), the card goes to the plan's "Asked" group with their answer as the recommended option. Never skip the start card,
  and never treat silence on a permission (tools, paid services, keys, computer use) as yes.
- Write each answer into `.forjia/answers.json` (see `references/answers-format.md`) and the
  decision log `.forjia/decisions.json` as you go.

## One-shot round

Every card below has a place in the round, but only the cards in the card plan's "Asked"
group are shown ([reading the prompt](reading-the-prompt.md)): every open doubt about the game. The rest
are already answered or inferred, or are how the work is done, and are read back on the start card. The mode card is first: "How do you want to build it?" When
nothing in the message hints at it, decide one shot and read it back. Options: "One shot (recommended): you
answer everything now and I build the whole game, start to finish, without stopping to ask" /
"By phases: I build each phase on my own and, at its end, show you what I made and ask only the
key choices (about four stops: design, first playable, whole game, polish)" / "Step by step: I ask
you at each creative choice" / Other. Store as `collaboration.mode: oneshot`, `phased` or
`guided`, and as the brief's `mode`.

Then, in one shot or by phases, the reach card: "How much should I build first?" Options: "The
whole game (recommended): every level, start to finish" / "One test level: a single level,
finished with art, music and polish, so you can see if it convinces you before the rest" / "A few
levels: the first three, to show how the game grows" / Other. Say plainly that with a test the
whole game is still designed, and that "extend to the full game" later continues from there
without redoing anything. Store as the brief's `reach`: `full`, `one-level` or `few-levels`.

The deliverable comes from the person's words (`game-completion`): a full game unless they ask
for something else. When it is open ("a demo"), the card: "What do you want to have at the end?"
Options: "A full game (recommended): it starts, grows and ends, even if it is small" / "A demo:
one polished part that closes by inviting people to the rest" / "A tech demo: one technical thing
shown working, with no story or levels" / "A prototype: a rough test of whether the idea works" /
Other. Store as `deliverable` and quote their words in `deliverable_asked`. A tech demo or a
prototype skips the soul, look, polish and store cards and asks instead what must be seen
working. The start card names it: "a full game with an ending", "a tech demo of the water".

In one shot or by phases, settle everything in this order before building anything: ask the
open cards in prompts of up to four, and record the rest. Skip question 0
and 10. Phased mode asks the same round; its only later cards are the phase stops' key ones.

1. The idea (question 1), then the soul (11: seed, idea card), then 2D or 3D, genre
   and look (2–4), references (5). Build the genre, look and content options from the soul.
2. Size (6), then the AAA look card when they asked for AAA (4, AAA look), the references card
   (4, style target), device, screens and stores (7), playing together (8), money (9).
3. Engine and tools card (gamedev-start steps 4–5): for a prototype the engine is three.js,
   said on the start card and not asked. For a finished game (full game, demo, tech demo) with no
   engine named, propose the first two that fit (ForjIA Engine first when it covers the game; when it
   does not, say what it lacks), saying which are already installed here, which need
   an account, and that "Other" may be any engine, three.js included. The tools answer becomes
   `allowed.install_tools`; money becomes `allowed.paid_tools`. Then these four, each when its row in
   gamedev-start's Decision points says so:
   - Online asset services: "Free sources with no account only (recommended): Poly Haven,
     ambientCG, Kenney" / "Also services that need your free key, set now as environment
     variables" (Freesound: `FREESOUND_API_KEY`) / "Also recommended services with your own
     account (3D, sound, pixel art), up to an amount you give" / Other. `forjia services list` names
     them; `account-services` connects each one and records the cap before the run. Keys are never
     written to any file.
   - AI-made sound: "No (recommended): free recordings and ForjIA's own generators, nothing to
     declare" / "Yes: free AI models on this computer for realistic music, places and voices;
     several GB to download, and the store page must say it" / Other.
   - Steps with no command line: "Turn them into steps for you, listed in the report
     (recommended)" / "Let me do them on your screen with computer use, only in the engine
     editor and Blender" / Other.
   - One-time account steps (Unreal, Unity): "Done now, before the run (recommended)": an Epic
     Games account and Unreal installed, or a Unity licence activated, as `forjia setup plan`
     lists them / "Choose an engine that needs no account" / Other.
4. Content card: "What should the game have?" It covers only what the message left open: levels,
   story, cinematics, voices, combat, enemies, shop or upgrades, playing together, music, sound
   effects, languages, store pages. Build complete sets from the pitch and the size, for example
   "5 levels, a short story with a brief intro and ending, enemies, no shop (recommended)" /
   "fewer levels, no story, done sooner" / "more levels and a full story with cinematics, takes
   longer" / Other; or a list to tick when the tool takes several answers. Any size may have any
   part. With a story, at any size, recommend a short intro and ending
   (`content.cinematics: short`); `full` adds scenes at the key moments, `none` tells it all in
   play. Say what each set leaves out, so nothing is missing by surprise.
5. Polish card: "When do I polish it?" "First a complete game you can play, then polish rounds
   whenever you ask (recommended)" (`polish: later`) / "Polish it before delivering; takes much
   longer" (`polish: now`, with the effort for the scope: jam arcade, indie overdrive, aa insane,
   aaa ultra) / Other. Say plainly that both are finished games, from the title to the ending.
6. Token card: "How many tokens should I spend?" (`budget`). "Balanced (recommended): a
   stronger model where a mistake costs most (design, code, the soul check), a faster one for
   the rest" / "Maximum: the best models and more review rounds everywhere; costs about twice
   as much" / "Minimum: faster and cheaper models, fewer review rounds; costs about half, with
   more small flaws left" / Other (cost estimates from Claude list prices). Say plainly that
   polish (card 5) sets when the improvement passes run and this card how much each step may spend, and name
   the model the orchestrator should run on for the choice (`game-orchestrator`, roles
   reference, Models).
7. Finished card: "When is it finished?" Propose three checks from the pitch, each measurable:
   "plays from the title screen to the ending", "a first session lasts about N minutes",
   "runs smoothly at 60 frames per second on this computer". Build them for the device: on a
   phone, "one session fits a short break (under 10 minutes)" and "holds 30 (or 60) frames per
   second after 15 minutes on a mid-range phone"; with both devices, one line per device. Options: "These three
   (recommended)" / "Add one of mine" / Other.
8. Store card: "Should I prepare store pages?" "Yes, for itch.io (free, easiest)" / "Yes, for
   Steam (you pay Valve's fee and upload yourself)" / "No, just the builds" / Other.
9. Start card (closing summary): read back the answers in one short paragraph, starting with
   the seed in their words, the feeling and the odd rule, then the mode, the reach and the
   token budget, naming
   the device and screens ("for PC at 1920x1080"), then "Start now (recommended)", worded for
   the answers ("I build the whole game and won't ask anything else", "I build the test level
   and won't ask anything else", "I build the design and show it to you") / "Change an answer"
   / Other.

After the start card nothing else is asked in one shot: every later choice is taken by
`game-orchestrator` and listed in its final report. By phases, the only later questions are the
key cards at the end of each phase.

## 0. How involved to be (collaboration.questions)

Step-by-step (`guided`) mode only.

Card: "How often should I ask you to choose?" Options: "At each creative choice
(recommended): you shape how the game looks, sounds and plays" / "Also the details: colours,
timings, names and visible trade-offs" / "Only the big choices: I decide the rest and tell you" /
Other. Store as `normal`, `many` or `few`.

## 1. The idea (game.pitch, game.name)

"Describe your game in one or two sentences, as if you were telling a friend."
Then propose a short project name in lowercase with hyphens and confirm it.

## 2. 2D or 3D (game.dims)

"Should the game look flat like a drawing (2D, like *Celeste* or *Stardew Valley*), fully
three-dimensional (3D, like *Zelda: Breath of the Wild*), or 3D models seen from a fixed angle
(2.5D, like *Hades*)?" Default: 2D for a first game, because art and levels are much cheaper.

## 3. Genre (game.genre)

"What kind of game is it? For example: platformer, puzzle, action-adventure, shooter, racing,
strategy, role-playing, simulation, horror, visual novel." Accept a mix ("puzzle platformer").

## 4. Look and feel (game.art_style)

"How should it look? For example: pixel art, hand-drawn, cartoon, low poly, anime,
watercolour, paper diorama, black and white noir, stylised or full realism. Name two or three films, paintings, photos, places or objects you love the look of,
and any game too." Offer three style families from `art-style-profiles` that fit the idea
(`forjia run art-style-profiles/style_profile.py list`: pixel art, faithful 8 or 16-bit,
HD-2D, vector and flat, illustrated 2D, silhouette, low poly, colourful cartoon, toon, anime 3D,
hand-painted, painterly 3D, papercraft, noir, voxel, retro 3D, stylised realism, realistic), none the
genre's default look, each with a reference from outside games (a film, a painter, a craft) and one
sentence of traits ("bright saturated colours, soft round shapes, everything readable at a glance"), never
another game's characters or art. Store their words as `game.art_style` and the family as
`game.style_family`. If they ask for realistic, say plainly what a run can reach (one small,
dense space at indie or aa quality, not a large studio's open world). Record the references in
the game sheet; they guide every art decision later.

**AAA look.** When the person says AAA, triple A, "like a big-studio game", or picks realistic at
aaa size, ask: "You asked for a AAA look. Should I aim at it?" Options: "Aim at the full AAA
target (recommended): realistic 3D with dense, worn, layered scenes, volumetric light and fog,
plants, a lit sky, wet surfaces and particles, framed like a film; every level is scored against
it and I tell you honestly how far it gets" / "Realistic without that target: lighter scenes,
done sooner" / Other. Describe the target in those words, never by naming games. Say plainly that
it is the goal, not a promise: a run usually reaches part of it, and the report shows the gap per
level. Yes sets the brief's `visual_target: aaa`, `dims: 3d` and `style_family: realistic`.

**Style target and their own captures.** Every family has a quality target (six pillars in
`art-style-profiles`' `style-targets.md`), and every level is scored against it. Say it in one
line with the card, then ask: "Do you have screenshots or images of the look you want? They set
the goal I aim at." Options: "Yes: I'll put three to eight in `docs/style-references/`
(recommended when they named games or art they love)" / "No: aim at the style's typical best" /
Other. Their captures are measured and replace the target's default thresholds; they are
described as traits in the art direction and never copied. When they say "retro", "8-bit" or
"16-bit" in 2D, also ask whether they want free pixel art or a real console's limits
(`retro-console`).

References from outside games keep the look from copying the genre; the games named
become the style bible's neighbours, the games we must not be mistaken for (`game-soul`).

## 5. References they love

"Which games do you love that feel close to yours, and what exactly do you love about each?"
Ask for the feeling ("the jump feels light", "the world feels lonely"), not features.
These become candidate pillars in the game sheet.

## 6. Size of the project (game.scope)

Explain with this table, then ask which row fits:

| Size | In plain words | Typical team and time |
|---|---|---|
| jam | A tiny game made in a weekend or a week, one idea, rough edges are fine | 1 person, days |
| indie | A complete small game you could sell or share proudly | 1–5 people, months |
| aa | A larger commercial game with several levels, story and polish | 5–50 people, 1–2 years |
| aaa | A big-studio scale game; built milestone by milestone over years | 50+ people, years |

Say clearly: "The AI does the technical work. A bigger size means many more tasks, so it takes
much longer, and some things only you can do (store accounts, voice actors, paid assets)."
Default: indie, or jam for a first game.

## 7. Device, screens and stores (game.platform, game.targets)

Five cards, in this order, because the device changes the whole design, not only the build:
controls, how the rules work, the size of buttons and text, how long a session and a level last,
and what the game can afford to draw (`platform-profile`).

1. Device: "What will people play it on?" Options: "A computer (PC) (recommended): a 1920x1080
   screen, keyboard and mouse, and a gamepad, like *Hades*" / "Phones and tablets, by touch,
   like *Mini Metro* or *Alto's Odyssey*" / "Both, each designed for its own device: two control
   schemes, two UI sizes, shorter levels on the phone; more work" / Other. Recommend phones
   first only when the pitch names phones, touch or playing on the go. Say plainly that a phone
   game is not the computer game made smaller: it is played with thumbs, in short breaks, often
   with the sound off.
2. Screens: for PC, "Which screens must it look right on?" "1920x1080, the most common
   (recommended)" / "Also 1440p, 4K and ultrawide" / Other: the sizes they need (Steam Deck
   1280x800, a TV). For phones, "Tall phones and tablets (recommended)" / "Phones only" / Other.
   The first size is the base the UI is laid out at.
3. Orientation, phones only: "How do people hold the phone?" "Upright, one hand (recommended
   for puzzle and casual games)" / "Sideways, two thumbs (recommended for action, racing and
   platformers)" / Other. It stays locked for the whole game.
4. Stores: "Where will people get it?" PC: "Windows and your own system (recommended)" / "Also
   in a web browser" / "Also Steam Deck"; phones: "Android and iPhone (recommended)" / "Android
   only" (an iPhone build needs a Mac and an Apple developer account). Explain that consoles need
   approval from the console maker, which takes time and a company account.

Ask the device card alone in its prompt, then build the other three from its answer, so each
card names the device it is about. With "both", ask the screens and stores cards once per
device ("Screens on PC?", "Screens on phones?") and the orientation card for the phones.

5. Weakest machine: "What is the most modest machine it must run well on?" PC: "A normal laptop
   with no graphics card (recommended: most people can play)" / "This computer: <what `env detect`
   found>" / "A gaming PC" / Other. Phones: "A mid-range phone a few years old (recommended)" /
   "Recent phones only" / Other. Recommend what the look and size can really reach, and say what a
   weaker machine costs in detail. Never assume this computer.

Store them as `game.platform.profiles` (one per device: `device` `pc` or `mobile`,
`orientation`, `resolutions`, `lowest_hardware`) and `game.targets`; the brief gets the same `platform`. "You
decide" gives one PC profile, landscape, `1920x1080`.

## 8. Playing together (game.multiplayer)

"Is it single-player, several people on one screen or couch (local), or people playing over the
internet (online)?" Explain that online play adds servers, cheating and testing work, so it is a
big decision. Default: none.

## 9. Money (paid-ok for the engine choice)

"Are you happy to use tools that are free to start but take a share or a subscription if the game
earns money (Unity, Unreal), or do you prefer only fully free and open tools (ForjIA Engine, Godot, Blender)?"
Default: free and open first. Do not quote prices; point to each engine's current licence page.

## 10. Team and time (game sheet, not game.yaml)

"Is anyone else working with you (artists, musicians, programmers)? Roughly how many hours a
week can you spend?" Use it to size milestones in `scope-and-milestones`.

## 11. Soul (game-soul)

Asked in every mode, right after the idea, because every later option is built from it. These
answers are what makes the game theirs and not the genre's average. Read
`game-soul` (methods reference) for how each answer is used.

1. **Seed** (open, in their words, `soul.seed`), before any idea, genre or look is shown: "Which
   moment of this game would you tell a friend about?" If nothing comes: "Tell me one true thing
   of yours it could grow from: something that happened to you, something you are obsessed with,
   or a real place you know well." Then: "Is there a detail only you would put in, like a name,
   an object or a phrase?" (`soul.personal_details`, optional). If they say "you decide", ask
   once: "A place you have been a hundred times?" If they still decline, write a seed from the
   pitch and store `soul.seed_source: agent`.
2. **Idea** (card): search as `game-soul` says (finding the idea reference), then "Which of these
   would you play?" with the three ideas of `ideas.py card`, in its order, each one sentence with
   what you do, what you have to decide because of its rule and how it feels. None is recommended, and nothing is said about how hard
   it is. Other: "mix them or tell me yours". Store the line as the pitch, its feeling as
   `soul.core_emotion` and its rule as `soul.odd_rule` (`"none"` when they want it closer to its
   genre). Skip the card when their own words already hold the idea and its rule.
3. **Clichés to ban** (open, optional, `soul.banned`): "Is there anything you are tired of
   seeing in games like this?" Store each as the words that would appear in the game
   ("sea monster", not "no sea monster").

In guided mode, record the answers in `.forjia/decisions.json` and hand them to `game-soul`
before `design-pillars`.

## Closing summary

Read back the answers as a short paragraph, the engine with one reason, and the
tools to install. Mark each inferred answer "I assumed ..., because you said ..." and each
decided one "I chose ...", and say what the game includes and what it leaves out, so the person sees what they did not say and can change it. Close with a card: "Start with this plan (recommended)" / "Change an answer" /
"Other: tell me what to adjust". Nothing is installed before that yes.
