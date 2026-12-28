# Techniques that ForjIA teaches, and patents near them

Contents: how to use this page; mechanics, tools and sound; graphics, vehicles, camera and dialogue;
ended or free; what was not searched.

Read it when the game builds one of these by hand. The claims were read on Justia Patents and the dates
on Google Patents, which says that its status is an assumption. Read on 2026-12-28; read both again
before you decide. "Free of it" means that a part of every independent claim read is missing, not
that the technique is free of every patent. This page is not legal advice.

## Mechanics, tools and sound

| Technique | Patent, owner, listed until | What every claim read asks | Free of it | Too close: do it another way |
|---|---|---|---|---|
| A bot that plays the game to test it (`playthrough-bot`) | US 11,241,622, Electronic Arts, 2040 (claim 16) | an online game started with a bot to test a feature; the bot's controller inputs come from the game state | a game with no online play has no "online game"; the text also speaks of offline use, so ask a lawyer when it matters | an online game played by a bot that reads the state: prove the levels in a start with no network, and the online part with clients that send a fixed script of messages, whatever the state says |
| Bots that fill a match or replace who leaves (`multiplayer-design`) | the same (claims 1 and 9) | fewer players than a threshold, or one who drops out; a bot added; controller inputs from the game state | a match that starts with fewer players, or scales to them | characters that play as one more player with a controller |
| Test scripts generated from the game (`feature-qa`, `find-the-fun`) | US 10,282,280, Electronic Arts, 2038 | source code read, a graph of actions weighted with the frequencies of test logs, scripts made from it | routes written from the design files, and players with fixed rules | weights learned from logs of earlier runs |
| Hidden or adaptive difficulty (`mechanics-design`) | US 9,919,217, Electronic Arts, 2036; US 11,413,539, Electronic Arts, 2037 | a prediction of when the player will stop playing; or a curve per account, read from a server, with the challenge predicted for each level | simple rules on what happened in this attempt, or a difficulty the player chooses | difficulty set to keep people playing |
| Aim help that moves the aim (`platform-profile`, `fps-shooter`) | US 9,295,912, Sony, 2030; US 12,151,161, Garena, 2042 | Sony: a target chosen by its distance to the centre of a zone smaller than the screen, marked, and the aim moved to it. Garena: firing inside an area around the target moves the crosshair with it | larger hit areas with the aim left alone; a slower stick near a target; aiming at a target the player picked | a crosshair that jumps to the target nearest to the centre, or follows it when firing |
| Virtual stick (`platform-profile`, `input-systems`) | US 10,646,779, individuals, 2030 | directions split in three kinds of range that fill the circle: snapped, free and dead | a free stick with a dead zone in the middle, or one with only fixed directions | free directions mixed with snapped and dead sectors |
| Sound through doors (`spatial-audio`) | US 10,251,013, Microsoft, 2037 | a virtual source as far as the shortest path through a portal, in the portal's direction; or, on voxels, straight and walked path compared to lower the volume | muffling by rays; a room's sound played from its door at the real distance | writing the portal path by hand: use the engine's or the middleware's, and read its licence |
| Newer motion matching (`motion-matching`) | US 11,562,523, Electronic Arts, 2041; US 12,403,400, Electronic Arts, 2042 | a separate search per bone phase or phase channel, and a pose joined from the results | one search over the whole pose and path | a search per body part led by its phase |
| Full-body IK (`inverse-kinematics`) | US 9,959,655, Autodesk, 2035 | a creature diagram of chains and sections, a solver type per chain, mapped to the model | two-bone, FABRIK or CCD on a limb | an editor of creature diagrams like it |
| Enemies that change because of what the player did to another (`ai-behavior-design`, `stealth`) | US 10,926,179, Warner Bros., 2036 | an event between the player and one enemy changes the stored parameters of a second enemy, and the game shows the change | the same enemy changes; or the place changes, and each enemy reacts to the place | promotions, grudges and ranks that pass from one enemy to another and are shown. The claim is written in wide words: a lawyer should read it before a game is built on this |

## Graphics, vehicles, camera and dialogue

| Technique | Patent, owner, listed until | What every claim read asks | Free of it | Too close: do it another way |
|---|---|---|---|---|
| Temporal anti-aliasing written by hand or taken from a library (`threejs-tsl`) | US 10,116,916, NVIDIA, 2037 | the old colour limited by the average and the standard deviation of the pixels around it, then blended; or limited only on one layer of a composed image; or in a stereo pair whose two eyes are blended | the old colour limited to the lowest and highest colour around it (`threejs-tsl`'s `steady-antialiasing.js`), MSAA, FXAA, SMAA | the average with the standard deviation ("variance clipping"). `traa()` of three.js r187 limits the colour that way, and its MIT licence says nothing of patents |
| Anti-aliasing that repairs what the temporal one misses | US 11,113,790, NVIDIA, 2039; US 12,141,946 and US 12,444,026, NVIDIA (dates not read) | the first: pixels where the temporal one fails are found, then smoothed with ray tracing and FXAA together. The other two: a method picked among several for some pixels, because the miscoloured ones lie on edges or because more than one triangle falls in them | one method for the whole image | a second method chosen pixel by pixel, such as smoothing only what was just uncovered |
| Cleaning ray-traced noise over time | US 11,216,916, NVIDIA, 2040, and US 11,783,455 (date not read) | two histories, a fast and a slow one; the fast one limits the slow one or decides how much to blur | one history; the engine's or the maker's denoiser, under its licence | a second, faster history that limits the first |
| Ambient occlusion from the screen | US 8,878,849, NVIDIA, 2032; US 8,698,805, Disney, 2032 | NVIDIA: a term from the horizon height and a second term from the normal, combined. Disney: a sphere round the point, distances from the depths to its edge, weighted and added up | the engine's; occlusion baked in Blender; one term with no second one | writing a horizon-split or a volume-in-a-sphere version by hand |
| Shadows on and in water (`water-shaders`) | US 10,290,142, Wargaming.net, 2037 | from a shadow map, one shadow for the surface and another through several depths of the water, each changing its own effects | the engine's shadow on the surface alone, with depth colour from thickness | two separate shadows, surface and volume, in a hand-written shader |
| Detailed waves simulated on a grid (`water-shaders`, `compute-shaders`) | US 11,010,509, NVIDIA, 2039; US 8,204,725, NVIDIA, 2030 | wave profiles worked out before and kept in a buffer or a one-dimensional texture, from which the heights come; or a shallow-water grid that finds waves about to break and builds a sheet between two wave lines | a sum of Gerstner waves worked out in the shader; foam where crests pinch | wave profiles in a table; a sheet of water built for each breaking wave |
| Upscaling with a neural network | US 12,033,301, NVIDIA, 2042; US 11,544,815, AMD, 2039 | NVIDIA: a network makes the larger image from enlarged frames blended with the ones it made before. AMD: a linear and a non-linear network whose results are woven together | the upscaler of the engine or of the maker of the card, under its licence; a fixed filter with no network | training or writing a network for it |
| Compressing textures with your own code (`textures-to-engine`) | US 9,524,535, 2032, and US 9,582,845, 2033, Arm; US 10,075,716, Samsung, 2037; US 10,930,020, Electronic Arts, 2038; US 12,008,732, Sony, 2042 | Arm: numbers in a base above two read from the block; or a partition pattern worked out by a function, tried and chosen. Samsung: ASTC weights next to each other refined at once. Electronic Arts: a network that picks how to compress each block. Sony: a network that enlarges a texture while compressed | the engine's importer, or Arm's own `astcenc`, whose Apache-2.0 licence carries the patents its contributors needed; the card reads the block | an ASTC encoder or decoder written for the game; networks that pick the blocks |
| Repeated parts packed in one file | US 8,625,911, InterDigital, 2030 | a decoder for shapes stored once, with groups of scales or turns and the difference of each copy | instances with their own full transform; Draco or meshoptimizer | a format that groups the turns and scales of the copies |
| Very dense meshes drawn by compute shaders | US 11,004,255, Microsoft, 2039 | a tree of triangles loaded once and drawn for each eye of a headset | drawing for one screen; the engine's (Nanite) | the same for virtual reality, by hand |
| Far versions of a mesh (`lod-hlod`) | US 12,008,716, Electronic Arts, 2042 | simple shapes fitted to each part, and for each part the choice between that shape and a simplified mesh | the engine's far versions; parts merged and simplified; impostors | a tool that fits boxes and cylinders and chooses part by part |
| Simplified meshes made on the graphics card | US 8,760,450, AMD, 2031 | three passes with a probabilistic octree | meshes simplified before the game ships, with Blender or meshoptimizer | that octree in the running game |
| Drift that holds by itself (`vehicle-physics`) | US 11,344,810, Tencent, 2039 | a control on the screen starts the drift, and after it is released the ground friction is changed to keep drifting while the angle between nose and travel is over a threshold | a drift that comes from the tyre curve; one that lasts while the button is held; help through the steering | friction switched by that angle once the player lets go of a touch button |
| Seeing the character behind things (`camera-systems`) | US 8,602,888, Nintendo, 2030 (claims 1 and 11) | a mask centred on the character makes what covers it transparent, with a gradual edge | the camera comes closer; the whole object fades; an outline drawn through the wall | a soft round hole that follows the character |
| Cameras for spectators (`cinematography`, `multiplayer-design`) | US 11,305,191, Activision, 2039; US 10,967,266, Roblox, 2038 | Activision: a server ranks the players' stories by relation, direction and clear view, and sends the camera to the first. Roblox: a person moves a camera that the players see in the match, and its hand shake is filtered out | the spectator picks whom to follow; a free camera that players do not see | an automatic director with that ranking; a visible camera operator with smoothing |
| Ghosts of other players (`racing`) | US 9,533,230, Disney, 2031 | what a player added after the run, tied to a moment of it, shown to another player with the ghost at that moment | a ghost with only its movement | notes or messages pinned to moments of a ghost |
| Bots that learn from players (`multiplayer-design`, `ai-behavior-design`) | US 11,679,330, Activision, 2039; US 11,763,143 (date not read) | Activision: matches watched, weapon and distance habits fed to a trained model that moves the bots' level to the player's. The other: a network trained on data made from a written behaviour, given to types of characters in a class tree | behaviour trees, utility scores, planners and levels set by hand | bots trained on the habits of players in shooters |
| Characters that talk through a language model (`local-ai-runtime`) | US 12,033,265, Theai, 2043 | a goal for the character in a series of scenes; the model answers; the story's progress gives trigger words, and the answer is changed with them to push the player to the goal | the model's reply shown as it comes, or a written line in its place; the goal and the story kept in the game's code | a second step that rewrites the reply to steer the player |
| Stories rewritten by a model (`local-ai-runtime`) | US 12,589,308, Microsoft, 2043 | a graph of the story, how engaged the player is at each node and in all, and a model that changes the graph because of it | a story written before; a model that only words the lines | measuring engagement to have a model rewrite the story |

Engines and drivers bring their own anti-aliasing, occlusion and denoisers. Using them is not writing
them, but it moves no risk by itself: their licence says what it gives.

## Ended or free

- Levels generated and scored by trained models (`procedural-gen`): US 10,272,341 (Amazon) is listed as
  expired for unpaid fees. An owner can sometimes pay late, so read its status again.
- The same is listed for: streaming virtual textures, US 9,734,598 (Microsoft); the camera of a squad
  shooter that comes closer to aim, US 7,470,195 (Microsoft); characters that leave the navigation graph
  for a shortcut, US 8,257,173; joining the replay of a match, US 9,393,486 (Amazon).
- Listed as at the end of their life: ghosts that change speed to a target time, US 6,488,505 (Midway,
  2020); a steering wheel drawn on a touch screen, US 8,202,163 (Nintendo, August 2026), whose later
  relatives were not read.
- Listed as expired for unpaid fees too: high dynamic range textures over DXT1, US 8,165,393 and
  US 8,498,476 (Microsoft); upscaling from features of several frames, US 11,367,165 (Facebook, claims
  not read).
- KTX2 with Basis Universal: Khronos says that its text grants no patent licence, and that only those who
  pass its adopters programme get the one of its members. The code of Basis Universal, Draco and
  Arm's `astcenc` is Apache-2.0; meshoptimizer is MIT.
- S3TC, the base of BC1 to BC3 texture compression: its last patent ended in March 2018 (Wikipedia).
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
compensation, flow fields, destruction, ragdolls, wave function collapse, lip sync, impostors,
screen-space reflections, volumetric fog, ray-cast suspension and tyre curves, behaviour trees, utility
scores and planners, BC7 and BC6H, ETC2, Draco's method and clusters of triangles like Nanite's for one
screen. Not searched: all the rest. Prefer the engine's version, and search before writing one by hand.
