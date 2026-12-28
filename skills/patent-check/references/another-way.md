# Another way

Contents: start from the purpose; ways to look for it; invent it; what gives permission; video and
audio formats; how real games did it.

## Start from the purpose

Write one line with no mechanism in it: what the player decides, feels or understands thanks to this
part. That line is what must survive. Then look at the parts of the claim and ask which one the
purpose does not need. That is where the change goes: far from what the player loves, inside what the
claim cannot do without.

## Ways to look for it

Go through all of them before choosing; the first one is seldom the best.

1. **Take a part out.** A step the player does not miss is the cleanest change, and often makes the
   game simpler.
2. **Change who or what decides.** The claim fixes who acts, what starts the action, what the game
   looks at and when it answers. A change in what the game computes, or in what the player does, is a
   real change; a change of name, look or button is not.
3. **Go to the older source.** How was this effect reached before the patent was filed? Old games,
   papers and expired patents explain it in full, and nobody can own again what an expired patent
   taught. Compare the older way with the claim all the same: a claim in force can still read on it.
4. **Use what the engine or the platform gives.** Less code and a maintained one. It moves no legal
   risk by itself: read what the engine's licence says of patents.
5. **Do without it.** Ask what the game would do if this mechanism had never existed.

## Invent it

When none of these is good, make a new one from this game, not from the patent: go to
`docs/signature-rule.json` and ask how this world would reach the purpose by its own rule. Write
several ways that differ in what the player does, drop those that match every part of the claim, and
take to the greybox the one that serves the rule best. A way born from the game's own rule tends to
be far from the claim and to make the game less like the one the patent came from. Search it before
building it: new to you is not new to the office.

Keep the dated notes, sketches and versions of what you invent. Publishing it makes it harder for
someone else to patent it later; it also starts or ends the time to patent it yourself, which is a
question for a lawyer and for the person, never something to decide for them.

## What gives permission

| Source | What it gives | What it does not give |
|---|---|---|
| A signed licence from the owner | what its text says | other owners' patents |
| Apache-2.0 code (section 3) | the patents its contributors needed for their contributions | patents of anyone else; it ends if you sue over that code |
| MIT, BSD or CC0 code | nothing written about patents; CC0 says that it gives none | |
| A public pledge | the patents it lists, on its terms | the rest of the owner's patents |

Write in `licence` the link to the text, and read the text itself, not the news about it.

## Video and audio formats

A codec is a bundle of patents of many owners. "Royalty-free" means that its authors do not charge,
not that nobody claims it: AV1 has a free licence from the Alliance for Open Media and at the same
time a paid pool of other owners and lawsuits since 2025. So: draw cutscenes in the engine when the
game allows it, which needs no codec; else play video with the decoder that the engine, the browser
or the system already has instead of shipping one; and read the terms of today before shipping an
encoder or a decoder. For H.264, Cisco pays for its own OpenH264 binaries, not for copies compiled by others.

## How real games did it

Learn the way of working; the solutions belong to those games.

- **Palworld** (Pocketpair), sued in Japan in 2024 while on sale: version 0.5.5 took gliding away from
  the creatures and gave it to a glider in the player's inventory, and kept the creatures useful with
  passive bonuses. The purpose stayed and the mechanism moved. It also shows the price of doing it late:
  players had already learned the old way, and the studio itself called the change a compromise.
- **Doom 3** (id Software): the 2011 source release avoided a patent on its shadow technique by adding
  four lines and changing two. For the 2004 game the other method was too slow, so the studio took a
  licence. The best way depends on the moment: the same patent was licensed once and avoided later.
- **Loading-screen games**: the patent US 5,718,632 ran out in November 2015, and developers held a jam
  to celebrate. A tool of 1987 already did it. Look at the date before giving an idea up.
- **Apex Legends** (EA): its ping system is patented and in EA's accessibility pledge of 2021, free for
  others under the pledge's terms. Look for a pledge before designing around.
- **Middle-earth: Shadow of Mordor** (Warner Bros.): the Nemesis patent, US 10,926,179, is listed as
  active until August 2036. Its first claim is wider than the news says: what happens between the player
  and one enemy changes a second enemy, and the game shows it. An enemy that changes by itself is
  another thing. Only reading the claim tells the two apart.
