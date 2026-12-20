# Fun rubric

Contents: how to score · the scale · anchors per dimension · lessons to cite · writing scores.

## How to score

- Score the game as a player meets it: from the bot logs, the measures `play` wrote, the
  captures and a run of the build. Never score from the design documents or the task report.
- Score against the anchors below, never against the last round or against "games of this
  budget". A loop that works but that nobody would play twice is a 2.
- `evidence` names a log, a measure, a capture or a timestamp. A score without one is not
  evidence.
- When unsure between two scores, take the lower one and say why in `gap`.
- `n/a` only when the dimension cannot appear (`choices` in a pure reaction game, `rewards` in
  a single-screen toy), with the reason in `evidence`. At most two.
- Read `failed_rules` first. A dimension whose play rule failed scores at most 2 until the rule
  passes, because a measure found a fault anyone can confirm.
- Put the catalogue ids of the lessons behind each score in `lessons`
  (`python <skills>/design-lessons/scripts/lessons.py find --area AREA`).

## The scale

| Score | Meaning |
|---|---|
| 0 | Absent or broken: the player cannot do it, or it blocks play. |
| 1 | Prototype: present but flat; no reason to do it twice. |
| 2 | Competent: works and is clear; nothing about it would make a player tell a friend. |
| 3 | Close to the target: players lean in; one or two visible shortcuts. |
| 4 | Matches the target: players would start another go unprompted because of it. |

## Anchors per dimension

| Dimension | 1 looks like | 2 looks like | 4 looks like |
|---|---|---|---|
| `core_loop` | the loop does not close, or one step is busywork | closes in the planned time; satisfying the first few times | each pass ends with a small payoff that sets up the next decision; the loop is fun with placeholder art |
| `first_minute` | menus, text or a cutscene before the first action | the player acts quickly but the first win comes late or by accident | acting within seconds, a first win inside the minute, the core verb taught by the space |
| `choices` | one option always wins, or choices are blind | trade-offs exist but one option wins most of the time | every option has a situation where it wins; the player can see why before choosing and sees the result after |
| `mastery` | random play does as well as thoughtful play | thinking helps a little; the bot skill gap is just over the band | clear room to get better; experts and beginners play visibly differently |
| `feel` | input answers late, drifts, or is silent | responsive, with feedback on the main verb only | every action answers on the next frame with sound and motion; controls disappear from the player's mind |
| `pacing` | constant pressure or long empty stretches | some rise and fall, but rests come at random | build-up, peak and rest in a planned rhythm; rests feel earned |
| `variety` | the same encounter in the same space again and again | new elements arrive, but slowly or only cosmetically | a new context every few loops that changes what the player decides, not only what they see |
| `fairness` | deaths the player could not see coming; long walks back | failures are readable but restarts are slow or a room spikes | every failure is readable and the player is back in under seconds; difficulty climbs without spikes |
| `rewards` | rewards are numbers only, or come at random times | regular rewards that do not change play | rewards that change how the player plays, at a rhythm the player can feel |
| `respect` | grind, padding, dark patterns or forced waits | no dark patterns, some padding | every minute of play is chosen by the player; no grind, no pressure to return |

## Lessons to cite

| Dimension | Catalogue ids (`design-lessons`) |
|---|---|
| `core_loop` | `vary-the-thirty-seconds`, `undecided-core-until-late` |
| `first_minute` | `teach-through-the-first-level`, `unskippable-tutorial`, `text-wall-tutorial` |
| `choices` | `interesting-decisions`, `obvious-best-choice` |
| `mastery` | `player-chosen-challenge` |
| `feel` | `responsive-controls`, `floaty-or-laggy-controls`, `telegraph-attacks` |
| `pacing` | `peaks-and-valleys`, `flat-intensity` |
| `variety` | `vary-the-thirty-seconds`, `same-loop-same-context`, `four-step-mechanic-arc` |
| `fairness` | `instant-retry`, `cheap-deaths-long-restarts`, `invisible-forgiveness`, `playtest-then-ease` |
| `rewards` | `sources-and-sinks`, `rest-bonus-not-penalty` |
| `respect` | `grind-as-filler`, `manipulative-fomo`, `pay-to-win` |

## Writing scores

Each entry in `scores`:

```json
"pacing": {"score": 3, "evidence": "longest quiet stretch 74 s; capture 05",
           "gap": "floor 2 has two dark rooms in a row with no rest",
           "lessons": ["peaks-and-valleys"]}
```

`gap` is one concrete change a worker can make, not a wish. The three lowest scores become the
next round's single change (one per round, `find-the-fun`) or fix tasks for the owners.
