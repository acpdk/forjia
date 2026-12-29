# The rule file

Contents: fields, how to follow consequences, what the judge does, the level field, the events.

## Fields of docs/signature-rule.json

| Field | What to write |
|---|---|
| `scope` | as in `game.yaml` |
| `rule` | one sentence, as the player would tell it; what they do, not how the system works |
| `habit` | `does`: what games of this kind do instead; `why`: the limit, cost or custom it began from; `now`: what doubting it opens |
| `keeps` | two or more things players already know and that stay as they are |
| `decision` | `when` the rule makes the player choose, and two or more `options`: what they `do`, what it `gives`, what it `costs` |
| `consequences` | each with `id`, `because` (the rule, or another consequence, and what follows from it) and `play` (what the player does about it) |
| `reversal` | the id of one `consequence` and the `moment`: what the player believes just before, and what happens |
| `mechanics` | ids of `docs/mechanics.json` that are this rule; one of them at least is core |
| `serves` | a sentence per domain (`levels`, `camera`, `look`, `sound`, `story`, `ui`), or `{"unused": "<reason>"}` |
| `off` | how a test starts the game without the rule |
| `author`, `judge` | two different agents |
| `verdict` | the judge's: `left`, `same_game`, `holds_together`, `closest_game`, `only_here`, `source` |

Each field answers its own question. A sentence copied from one field to another means that nobody
thought about the second one, and the script refuses it.

## Following the consequences

Write the rule as a law and ask, one at a time:

1. What can the player do now that they could not? What can they no longer do?
2. What does whoever opposes them know about the rule? Can they use it too?
3. What stays behind after using it, and who finds it?
4. What happens when it is used twice, too late, by mistake, or not at all?
5. Which known thing of the genre stops making sense, and what takes its place?
6. When does the rule work against the player who trusts it most?
7. What does it mean for the hero, that the world works like this?

Keep the answers that change what the player does. Two answers that end in the same action are one.
An answer that needs a second new rule is another game: leave it out.

## What the judge does

The judge did not write the file and reads only it, the brief's words and the pitch.

1. Cross out the rule, and write in `left` what the player would do from minute to minute. When
   it is the same with other words, `same_game` is true and the rule goes back.
2. Ask whether another place and another hero would carry the rule as well. When any would,
   `holds_together` is false: say which part does not belong.
3. Look for the rule, without the theme, first in a catalogue of known rules and then on the web:
   - `forjia run signature-rule/known_rules.py search "<what the player does>" "<the same in other
     words>"`, in English. It compares words, not meanings: read the page of each result that may ask
     for the same decision, and check the sources of one marked `unverified`. It uses the network;
     exit 1 means that nothing was searched.
   - The web: "game where <what the player does>". Always, also when the catalogue has nothing: it
     holds a few hundred rules, so a rule that is not there is not proven new.

   Name the closest game and its page, and what the player decides only here. When it is the same
   decision, the rule goes back: a known rule in a new dress is what this file is here to avoid. A
   catalogue rule that only shares a part is no reason to drop the idea, and its games are never
   parts to add to it.

## In the levels

Each level of `docs/levels/progression.json` has `"rule": ["<consequence id>", ...]`. A `rest` or
`story` level may leave it out. Two levels in a row do not play the same list.

## In the log

The game's `forjia_events()` hook adds `{"event": "rule", "id": "<consequence id>"}` when a
consequence happens because of something the player did. With the rule off it logs none. The rest
of the events stay as they are, so the two runs can be compared: what succeeded, failed, was chosen
and reached, in order, and how the run ended.

Where the routes with the rule off start:

| Engine | Start of the rule-off routes |
|---|---|
| Browser | the same page with a parameter only the test build reads |
| Godot, Unity, Unreal | a test scene or map that sets the switch and loads the level |
