# Techniques that ForjIA teaches, and patents near them

Contents: how to use this page; the table; ended or free; what was not searched.

Read it when the game builds one of these by hand. The claims were read on Justia Patents and the dates
on Google Patents, which says that its status is an assumption. Read on 2026-12-28; read both again
before you decide. "Free of it" means that a part of every independent claim read is missing, not
that the technique is free of every patent. This page is not legal advice.

## The table

| Technique | Patent, owner, listed until | What every claim read asks | Free of it | Too close: do it another way |
|---|---|---|---|---|
| A bot that plays the game to test it (`playthrough-bot`) | US 11,241,622, Electronic Arts, 2040 (claim 16) | an online game started with a bot to test a feature; the bot's controller inputs come from the game state | a game with no online play has no "online game"; the text also speaks of offline use, so ask a lawyer when it matters | an online game played by a bot that reads the state: prove the levels in a start with no network, and the online part with clients that send a fixed script of messages, whatever the state says |
| Bots that fill a match or replace who leaves (`multiplayer-design`) | the same (claims 1 and 9) | fewer players than a threshold, or one who drops out; a bot added; controller inputs from the game state | a match that starts with fewer players, or scales to them | characters that play as one more player with a controller |
| Test scripts generated from the game (`feature-qa`, `find-the-fun`) | US 10,282,280, Electronic Arts, 2038 | source code read, a graph of actions weighted with the frequencies of test logs, scripts made from it | routes written from the design files, and players with fixed rules | weights learned from logs of earlier runs |
| Levels generated and scored (`procedural-gen`) | US 10,272,341, Amazon (date not read) | trained models that score a level, one of them with data of repeated automatic runs | rules, a path check or one bot run, without a trained model | a model trained to score levels from bot runs |
| Hidden or adaptive difficulty (`mechanics-design`) | US 9,919,217, Electronic Arts, 2036; US 11,413,539, Electronic Arts, 2037 | a prediction of when the player will stop playing; or a curve per account, read from a server, with the challenge predicted for each level | simple rules on what happened in this attempt, or a difficulty the player chooses | difficulty set to keep people playing |
| Aim help that moves the aim (`platform-profile`, `fps-shooter`) | US 9,295,912, Sony, 2030; US 12,151,161, Garena, 2042 | Sony: a target chosen by its distance to the centre of a zone smaller than the screen, marked, and the aim moved to it. Garena: firing inside an area around the target moves the crosshair with it | larger hit areas with the aim left alone; a slower stick near a target; aiming at a target the player picked | a crosshair that jumps to the target nearest to the centre, or follows it when firing |
| Virtual stick (`platform-profile`, `input-systems`) | US 10,646,779, individuals, 2030 | directions split in three kinds of range that fill the circle: snapped, free and dead | a free stick with a dead zone in the middle, or one with only fixed directions | free directions mixed with snapped and dead sectors |
| Sound through doors (`spatial-audio`) | US 10,251,013, Microsoft, 2037 | a virtual source as far as the shortest path through a portal, in the portal's direction; or, on voxels, straight and walked path compared to lower the volume | muffling by rays; a room's sound played from its door at the real distance | writing the portal path by hand: use the engine's or the middleware's, and read its licence |
| Newer motion matching (`motion-matching`) | US 11,562,523, Electronic Arts (date not read); US 12,403,400, Electronic Arts, 2042 | a separate search per bone phase or phase channel, and a pose joined from the results | one search over the whole pose and path | a search per body part led by its phase |
| Full-body IK (`inverse-kinematics`) | US 9,959,655, Autodesk, 2035 | a creature diagram of chains and sections, a solver type per chain, mapped to the model | two-bone, FABRIK or CCD on a limb | an editor of creature diagrams like it |
| Enemies that change because of what the player did to another (`ai-behavior-design`, `stealth`) | US 10,926,179, Warner Bros., 2036 | an event between the player and one enemy changes the stored parameters of a second enemy, and the game shows the change | the same enemy changes; or the place changes, and each enemy reacts to the place | promotions, grudges and ranks that pass from one enemy to another and are shown. The claim is written in wide words: a lawyer should read it before a game is built on this |

## Ended or free

- Simplex noise: US 6,867,776 is listed as expired since January 2022.
- iMUSE, music that changes with the game: US 5,315,057 was granted in 1994, so its term is over.
- Geometry clipmaps: US 7,436,405 (Microsoft) was filed in May 2004, so its 20 years are over; the term
  can be longer by an adjustment, so read its status before writing one by hand.
- RVO2 (crowds): Apache-2.0, with the patent licence of its contributors.
- Gaussian splats: the original code of Inria is not for commercial use; use another implementation
  with its own licence.
- Vibration: the known lawsuits are against makers of consoles, controllers and headsets. Use the
  platform's own vibration calls.

## What was not searched

Searched without finding a near one in a few searches, which proves little: rollback and lag
compensation, flow fields, destruction, ragdolls, wave function collapse, lip sync, impostors.
Not searched: ambient occlusion, reflections, fog, upscaling, virtual textures, texture and mesh
compression, tyres and vehicles, behaviour trees and planners, camera, water, dialogue made by a
language model, and all the rest. Prefer the engine's version, and search before writing one by hand.
