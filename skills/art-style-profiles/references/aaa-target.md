# The AAA visual target

Contents: what the target is · the six reference scenes · eight pillars with rules · how far a
run gets · scoring.

## What the target is

When the person asks for a AAA game, a "triple A look" or "like a big-studio game", the frame
to aim at is the one described here: a realistic image where every square of the screen holds
something made on purpose, light has a source and a volume, and the world goes on past the
horizon. A run will usually not reach it. It is still the goal: every art, lighting and post
task names which pillar it moves forward, and every review says how far the capture is from it
(`visual-review` with `--target aaa`). Never lower the target to what was reached; report the
gap instead.

The target is written as traits. Never name, copy or recreate another game's characters,
places, logos, HUD or art; the person's own references stay in the style bible as neighbours.

## The six reference scenes

Captures of current realistic games that the person chose as the goal, described in words
(the images themselves are copyrighted and are not kept in the repository):

1. **Gothic fortress in ruins, armoured knight from behind.** Low camera behind a lone figure
   on a broken cobbled path. Crumbling walls frame both sides; a towering castle of spires,
   scaffolding and arches fills the middle; small fires glow orange inside it against a cold
   blue-grey haze. Moss and weeds in every crack, a bare tree silhouetted against bright,
   torn clouds. Steel armour with scratched highlights.
2. **Autumn marsh, first person with a bolt-action rifle.** Tall wet grass in the foreground,
   yellow and orange birches, still water reflecting the trees, mist over far hills, broken
   wooden boats and rotten posts. Big cumulus clouds with sun breaking through; leaves drift in
   the air. The rifle's worn wood and blued metal fill the right third.
3. **Frozen post-apocalyptic city, first person with a battered rifle.** Snow-buried cars,
   rusted shells, collapsed blocks with icicles, bent street lamps and sagging wires leading
   to a far vanishing point. A low sun burns through grey overcast; snowflakes fall and water
   drops sit on the lens. A distant figure gives scale. Desaturated palette, cold blue shadows.
4. **Jungle ruin, third person explorer on a path.** A stone temple swallowed by vines and roots,
   palms and ferns in several layers, a huge mossy trunk framing the right side, sun patches on
   the dirt path, misty mountains far away in aerial blue. Saturated greens held back by haze.
5. **1930s city street after rain, man in a long coat and hat.** Wet asphalt mirrors the sky,
   cars and neon; period cabs and cars with chrome, white-wall tyres and reflections; brick
   facades, fire escapes, painted signs and billboards; fallen leaves stuck to the road; warm
   low sun against cool shade, depth haze toward the skyline.
6. **Off-road rally on dirt, third person behind the truck.** Rutted, tyre-marked mud and gravel
   that reads as soft; spectators and banners along the barrier; pine trees and a striped
   lighthouse as landmark; a clear blue sky with soft clouds; dust behind the cars.

## Eight pillars with rules

Each pillar is a dimension of the AAA rubric (`visual-review`, `forjia review visual --target
aaa`). The rules are where to start; `docs/art-direction.md` keeps them in the game's own terms.

### 1. Detail density and set dressing

- Three layers in every frame: foreground props within 2 m, a dressed middle ground, a skyline
  or landmark. No empty floor or bare wall wider than a quarter of the frame (common practice).
- Dress with story: debris where something fell, footpaths worn into grass, clutter near
  doors, wreckage that shows what happened (`level-design`, environmental storytelling).
- Break every repeat: rotate, scale and tint copies; decals (cracks, stains, leaves, tyre marks)
  over tiled surfaces; no tile visible twice in one view.
- Kits: modular walls and floors with variants and broken pieces, not one block repeated.

### 2. PBR materials with wear

- Metal/roughness PBR with base colour inside measured ranges (`materials-procedural`); no light
  baked into base colour.
- Roughness carries most of the realism: vary it inside each material (worn paths polished,
  crevices dull), at two scales (macro patches and micro detail).
- Wear where hands, feet and weather put it: edge chipping, rust from bolts down, grime in
  cavities from an AO or curvature mask, moss on the side facing the damp.
- Layered materials: a base plus blend layers (dirt, wet, snow, moss) painted by vertex colour or
  a mask, so the same rock reads as dry, wet or snowed-in.

### 3. Volumetric light and atmospheric fog

- One motivated key: sun or moon, or a strong practical (fire, lamp); fill from the sky.
- Volumetric fog on in every outdoor scene, with height fog thicker in low ground; light shafts
  through gaps (trees, windows, cloud breaks).
- Aerial perspective: far objects lose contrast and take the sky's colour; the farthest layer
  is at most half the contrast of the nearest (common practice).
- Warm practicals against cool ambient (fires in a blue dusk, a low warm sun against blue
  shadows) for colour depth.
- Real-time global illumination or baked GI with probes, so colour bounces and corners darken
  with contact shadows and ambient occlusion.

### 4. Dense vegetation

- Ground cover everywhere that is not a path: grass, weeds, ferns, leaves; scattered by rules
  (slope, height, wetness), denser at edges and in cracks (`vegetation-foliage`).
- Layers: ground cover, shrubs, young trees, canopy; at least three in any natural frame.
- Plants grow into structures: ivy on walls, roots over steps, weeds between cobbles.
- Wind on everything that grows, at a common direction and strength; subsurface light on leaves.
- Seasonal and colour variation per instance so a forest is never one tint.

### 5. Dynamic sky

- Volumetric or layered clouds with shape and light: bright edges, dark bellies, sun breaking
  through gaps; never a flat gradient or a static photo with no relation to the light.
- The sky lights the scene: sun direction, sky colour and cloud cover drive the key, fill and
  fog colour (one time of day, one weather state).
- Weather that agrees across the frame: overcast sky with soft shadows, wet ground after rain,
  snow on top surfaces under snowfall.
- Slow cloud movement and, where the game allows, a time-of-day cycle.

### 6. Depth and scale

- A landmark on the horizon in every outdoor view (tower, mountain, lighthouse, skyline).
- Scale cues next to big things: a person, a door, a car; real-world units throughout
  (`asset-conventions`).
- Overlapping silhouettes from near to far; leading lines (roads, walls, wires, rivers) toward
  the landmark or goal.
- Distance handled by LOD, impostors and streaming so the far layer is full, not cut by a fog
  wall (`lod-hlod`, `open-world-streaming`).

### 7. Wet surfaces and particles

- Wet means lower roughness and darker base colour, puddles with reflections, and drips;
  screen-space plus probe or ray-traced reflections so they hold when the camera turns.
- Ambient particles in almost every frame: dust motes, leaves, pollen, snow, rain, embers,
  ash, insects; few, slow and lit by the scene (`vfx`).
- Gameplay particles that touch the world: dust and mud behind wheels, splashes, sparks that
  bounce, snow kicked up by feet.
- Lens effects as options: drops or frost on the lens, subtle dirt in bloom.

### 8. Cinematic composition

- Frame like a film: the subject on a third, a foreground element framing an edge, a clear
  read in grayscale (`composition-and-framing`, `cinematography`).
- Third person: camera low and behind the shoulder, the character small enough to show the
  world. First person: the weapon or hands as a big, detailed foreground shape on one side.
- Lens: 35 to 50 mm equivalent for third person, 70 to 90 degrees horizontal field of view in
  first person (common practice); depth of field only in cutscenes and photo mode.
- The goal is the brightest or most contrasted shape in the frame; HUD minimal and out of the
  image's centre.

## How far a run gets

Say it at the kickoff and in every report, without softening: a run with AI tools reaches one
or a few dense spaces with CC0 scans, procedural materials and real-time GI, usually scoring 1
or 2 on most pillars and 3 on the cheapest (sky, fog, composition). A 4 on detail, materials or
vegetation needs hand-dressed spaces and scanned or sculpted assets in volume. The report shows
the score per pillar and what would close each gap (more assets, hand dressing, a stronger GPU,
a person's art pass), so the person decides where to invest.

## Scoring

Each capture of a level is scored 0 to 4 per pillar by a fresh reviewer with vision
(`visual-review`, AAA rubric). The script caps detail at 2 when under 18 % of pixels sit on a
strong edge, and fog and light at 2 when the value spread is under 0.55; the six reference
scenes measure 21 to 31 % and 0.58 to 0.89.
