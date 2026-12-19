# Style targets: the quality goal of every style family

Contents: what a target is · your own references · scoring · pixel art · illustrated 2D · low
poly · colourful cartoon · toon and cel shading · hand-painted · voxel · retro 3D · realistic ·
stylised realism · anime 3D · HD-2D · vector and flat · silhouette and minimalist · watercolour
and painterly 3D · papercraft and diorama · noir and high contrast · faithful 8 and 16-bit
console.

## What a target is

Every style family has a target: the frame a top production in that style would show, written
as traits in six pillars. Every art, lighting, shader and post task names the pillar it moves
forward, and every review scores each pillar from 0 to 4 against the target and names the gap
(`visual-review`, `forjia review visual --target FAMILY`). The target is a goal: a run usually
lands at 2 or 3 on most pillars. Never lower it to what was reached; report the gap.

Realistic has two targets: `realistic` (believable, grounded) below, and the full AAA target
in this skill's `aaa-target.md` reference, chosen with the brief's `visual_target: aaa`.

The targets describe traits only. Never name, copy or recreate another game's characters,
places, logos, HUD or art; games the person names stay neighbours in the style bible.

## Your own references

The pillars below are the default, written from the typical traits of each style. When the
person has captures of the look they want (their own art, or screenshots that inspire them):

1. Put them in `docs/style-references/` in the game project, any of png, jpg or webp, three to
   eight images. Screenshots of other games are for this review only: keep them out of the
   build and out of a public repository (they are copyrighted).
2. Describe each in words in the art direction's `## Style target` section, as traits, the way
   `aaa-target.md` describes its six scenes. The reviewer reads the words and the images.
3. Pass the folder to every scored review:
   `forjia review visual CAPTURES --target FAMILY --references docs/style-references`. The
   references are measured (edge share, value spread, mean saturation) and their band replaces
   the default thresholds below, with a 15 % margin, so the caps follow the person's look.
4. Adjust a pillar's rule to the references when they disagree with the default, and record
   the change and the reason in the art direction. The pillar ids stay the same.

## Scoring

Score as in `visual-review`'s style rubric: 0 absent, 1 prototype, 2 competent indie, 3 close
to the target with one or two shortcuts, 4 matches the target. Each pillar below gives what a 4
looks like and what a 2 looks like; 3 sits between them. A capture cannot score 3 or 4 on a
capped pillar when the measure misses the threshold (the profile's capture check, common
practice), unless the person's references set another band:

| Family | Capped pillar: measure and threshold for 3 or 4 |
|---|---|
| `pixel-art` | grid: grid_scale at least 2; palette: colours at most 64 |
| `illustrated-2d` | depth: value_spread at least 0.235 |
| `low-poly` | atmosphere: value_spread at least 0.27 |
| `cartoon` | colour: mean_saturation at least 0.35; readability: value_spread at least 0.31 |
| `toon` | silhouettes: value_spread at least 0.31 |
| `hand-painted` | lighting: value_spread at least 0.27 |
| `voxel` | lighting: value_spread at least 0.27 |
| `retro-3d` | resolution: grid_scale at least 2 |
| `realistic` | lighting: value_spread at least 0.35; dressing: edge_share at least 0.12 |
| `stylized-realism` | colour: mean_saturation at least 0.25; lighting: value_spread at least 0.33; dressing: edge_share at least 0.12 |
| `anime-3d` | colour: mean_saturation at least 0.3 |
| `hd-2d` | lighting: value_spread at least 0.29 |
| `vector-flat` | hierarchy: value_spread at least 0.27; layout: edge_share at most 0.15 |
| `silhouette` | contrast: value_spread at least 0.59; restraint: edge_share at most 0.12 |
| `painterly-3d` | light: value_spread at least 0.235 |
| `papercraft` | lighting: value_spread at least 0.27 |
| `noir` | contrast: value_spread at least 0.67; accent: mean_saturation at most 0.12 |
| `retro-console` | grid: grid_scale at least 2; palette: colours at most 256 |

`colours` and `grid_scale` need a lossless capture (png) at a whole-number scale.

## Pixel art (`pixel-art`)

A frame where every pixel was placed on purpose: one grid, a small palette whose ramps shift
hue, clean clusters, a player and hazards that read at real size, layered backgrounds and
animation with weight.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `grid` | all art, UI and effects on one whole-number grid; camera and sprites snapped; effects stepped | sprites hold the grid, but the UI, a rotated object or a smooth effect breaks it |
| `palette` | one palette of 16 to 32 colours; ramps move toward cool shadows and warm lights; every colour earns its place | limited, but ramps only darken and some colours are near-duplicates |
| `clusters` | clean clusters, selective outlines, anti-aliasing by hand on curves, no orphan pixels | readable, with pillow shading, banding or jaggy curves in places |
| `readability` | every gameplay object reads at once at 1x and in grayscale; the background sits lower in contrast | the player reads; some hazards or pickups blend into the tiles |
| `animation` | idle, run and attacks with anticipation, holds and smears; secondary motion on hair and cloth; steady timing | idle and walk loops; attacks of one or two frames with no anticipation |
| `depth` | three or more parallax layers losing contrast with distance; one light direction; animated tiles or ambient particles | one background layer; light direction differs between assets |

How far a run gets: A run reaches 3 on grid, palette and readability with the Codixel method; 4
on clusters and animation needs a pixel artist's pass.

## Illustrated 2D (`illustrated-2d`)

A frame that looks drawn by one steady hand: line weights that mean something, a clear shape
language, a palette with a visible material such as paper, ink or brush, layers that separate in
value, and animation with life.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `linework` | one weight per depth layer, tapered confident strokes, no stray marks | clean lines, but weights vary at random between assets |
| `shapes` | round, square and spiky shapes carry meaning; every character and prop is recognisable in black fill | shapes are clear but share no language; some silhouettes are generic |
| `colour` | 4 to 8 key colours with tints and one material overlay on the whole frame | a consistent palette, flat, with no material |
| `depth` | foreground framing, a dressed play layer, a soft background; each layer in its own value range | layers present but close in value; the background competes with the play layer |
| `animation` | drawn or rigged motion with arcs, squash and stretch and line boil where the style asks | rigged motion that reads, but parts slide and rotate stiffly |
| `cohesion` | menus, HUD, world and characters share line, palette and material | the UI or one asset family looks taken from another game |

How far a run gets: A run reaches 2 to 3 with vector or generated art cleaned by hand; 4 on
linework and animation needs an illustrator.

## Low poly (`low-poly`)

A designed world of facets: strong silhouettes, one palette atlas, consistent flat shading and
light and fog that give the small set of shapes mood and depth.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `silhouette` | every asset recognisable in black fill; triangles on outlines, none on flat interiors | shapes read, but some assets are blobby or over-detailed inside |
| `faceting` | every asset faceted the same way; colour from the atlas only | mostly consistent; a few smooth-shaded or textured assets stand out |
| `palette` | one atlas for the world, colour harmony per area, gentle gradients for depth | one atlas, but colours clash or are picked at random |
| `atmosphere` | warm key against coloured ambient, distance fog in bands, a sky that matches the light | a key light and flat fog; distance does not change colour |
| `composition` | a landmark in every outdoor view, props grouped with intent, the path leading the eye | props spread evenly; no landmark in some views |
| `dressing` | clusters of props and plants, animals or particles moving, no empty plain | some dressing; large empty areas remain |

How far a run gets: A run reaches 3 on most pillars; low poly is the cheapest family to make well.

## Colourful cartoon (`cartoon`)

A bright, friendly frame: saturated harmonious colour, rounded exaggerated shapes, everything
interactive readable at a glance, warm clear light and a world full of bounce and personality.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `colour` | saturated primaries and secondaries in harmony, interactive things the most saturated, no grey cast | bright but uneven; the grade or fog greys some areas |
| `shapes` | big heads and hands, bevelled edges, round friendly and spiky dangerous shapes everywhere | rounded shapes, but proportions close to realistic and no shape language |
| `readability` | player, hazards, pickups and path separate in value and saturation from the world | the player reads; some hazards blend into the background |
| `animation` | every action with anticipation, overshoot and squash; idle animations with personality | clean loops, little squash or anticipation |
| `lighting` | warm key, soft shadows, rim separating characters, blob shadows for landing | even lighting with no rim and no landing shadow |
| `charm` | props that bounce, plants that wiggle, ambient creatures and sparkles | a correct but still world |

How far a run gets: A run reaches 3 on colour, readability and lighting; 4 on animation and
charm needs an animator's and a designer's pass.

## Toon and cel shading (`toon`)

A frame that looks drawn: two or three clean light bands, outlines of steady width, flat fills
with tinted shadows, strong silhouettes and stylised effects.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `bands` | 2 or 3 bands everywhere, edited normals so shadows fall in clean shapes | banded, but noisy terminators on curved surfaces |
| `outlines` | outline width the same at every distance, inner lines where a drawing would have them | outlines present, but they thin out, break or flicker with distance |
| `colour` | flat fills, shadows shifted in hue, a palette that holds across the frame | flat fills with shadows only darkened |
| `silhouettes` | characters and interactives separated from the world in value and outline | shapes read; the world competes with the characters |
| `effects` | every effect drawn in the same style, with shaped smoke and impact frames | generic soft particles in a drawn world |
| `cohesion` | terrain, props, water and characters share bands, outlines and palette | characters toon-shaded in a standard-lit world |

How far a run gets: A run reaches 3 on bands, outlines and colour with `toon-shading`; 4 on
effects and faces needs hand-made art.

## Hand-painted (`hand-painted`)

A crafted fantasy frame: visible brushwork with light, shade and wear painted into the colour,
chunky exaggerated forms, one light direction for paint and scene, and a dressed world.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `brushwork` | strokes that follow the form, painted light, occlusion and wear on every asset | painted textures, some photographic or blurry assets |
| `lighting` | painted and real light agree; soft key and coloured ambient | painted light and a strong real-time light fight in places |
| `shapes` | every asset exaggerated in the same way, readable from the game camera | shapes close to realistic in places |
| `texel` | the same brush scale on every asset at the play distance | brush scale varies visibly between assets |
| `colour` | warm lights and cool shadows painted on every asset, one palette | harmonious, but ramps only darken |
| `dressing` | clusters of plants and props telling what happened, no bare ground | some dressing; bare ground remains |

How far a run gets: A run reaches 2 to 3 with generated textures painted over; 4 on brushwork
needs a texture artist.

## Voxel (`voxel`)

A world of cubes that feels solid and alive: one grid, a harmonious palette, soft occlusion in
every corner, readable forms and varied places worth exploring.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `grid` | one voxel size everywhere, including characters, props and effects | mostly one size; some props or characters use a finer grid |
| `palette` | materials vary voxel to voxel within one palette | one flat colour per material |
| `lighting` | corner occlusion, sky light and warm torch light; caves dark and readable | directional light only; corners flat |
| `forms` | characters and creatures recognisable in outline and expressive in pose | forms read, but characters are stiff boxes |
| `world` | distinct biomes or areas, landmarks visible from afar, structures with story | terrain varies, few landmarks or structures |
| `effects` | effects made of voxels or matching cubes; destruction breaks on the grid | smooth particles in a voxel world |

How far a run gets: A run reaches 3 on grid, palette and lighting; 4 on world and effects needs
content in volume.

## Retro 3D (`retro-3d`)

A frame from a late-1990s machine that still looks designed: a low internal resolution, small
unfiltered textures, vertex wobble, dithered colour and fog that turns the short draw distance
into mood.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `resolution` | one internal resolution, nearest scaling, wobble and warp on every mesh, an option to turn them off | low resolution, but smooth scaling or some meshes without wobble |
| `textures` | 64 to 256 px textures with nearest filtering and hand-painted tile detail | small textures, some filtered or photographic |
| `fog` | fog colour and distance chosen per area, hiding the far edge and setting the mood | a flat fog that only hides the far edge |
| `models` | every model low and readable, detail painted in | low models; some blobby or over-detailed |
| `palette` | colour reduced in the shader with a dither, one palette per area | full colour with no reduction |
| `lighting` | per-vertex light with coloured practicals and dark corners | flat or modern per-pixel light |

How far a run gets: A run reaches 3 on most pillars; the limits make the look cheap to hit and
hard to keep consistent.

## Realistic (`realistic`)

A believable frame without the full AAA density: measured PBR materials, real-world scale,
global illumination with a motivated key, dressed spaces, atmosphere and a camera that behaves
like a lens. The AAA target goes further.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `materials` | base colour and roughness inside measured ranges with variation and wear | PBR maps present, uniform roughness |
| `lighting` | bounced light, a key with a source, dark contact areas | a key and flat ambient |
| `scale` | doors, steps and props at real sizes; a person or car beside big things | sizes roughly right; some props off scale |
| `dressing` | props, debris and wear where use and weather put them | props in groups; empty patches remain |
| `atmosphere` | height fog, distance fading to the sky colour, sky and light agreeing | fog on, flat distance |
| `camera` | 35 to 50 mm feel, stable exposure, framed subjects | default field of view, exposure jumps |

How far a run gets: A run reaches 2 to 3 in one dense space with scanned assets and real-time GI.

## Stylised realism (`stylized-realism`)

A frame with real light and materials under designed shapes: exaggerated proportions on
believable anatomy, PBR with painted accents and pushed wear, a saturated colour script, a
strong key with a coloured rim, and detail placed where the eye goes.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `shapes` | big hands, heads and gear, wide bevels, each class recognisable in outline | near-realistic proportions with small exaggerations |
| `materials` | edge highlights, chipped edges and clear rough against smooth on every asset | PBR maps with little wear or painted accent |
| `colour` | each area with its palette, saturation kept by the grade | a natural palette, greyed by the tonemapper |
| `lighting` | warm key, cool fill, coloured rim separating characters, bounced light | GI on, flat key, no rim |
| `readability` | player, enemies and pickups always the strongest contrast | characters read, interactives blend in |
| `dressing` | focal areas dressed, rest areas calm; no clutter and no empty patch | detail spread evenly or empty areas |

How far a run gets: A run reaches 2 to 3 with sculpted or sourced models restyled to the
palette; 4 on shapes needs a character artist.

## Anime 3D (`anime-3d`)

A frame that could pass for a drawn anime shot: faces with clean, drawn shadows from any light,
two hue-shifted bands, line art of varying width, expressive eyes and hair, saturated colour,
painted skies and motion with held poses and impact frames.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `face` | face shadow from a shadow map or edited normals, clean from front, side and back light | clean from the front, noisy or patchy from the side |
| `bands` | two bands, shadow colour per material, an anisotropic hair band, a rim | two bands with shadows only darkened |
| `linework` | width tapering at tips, inner lines baked at creases, same look at three distances | even-width outline that thins or breaks with distance |
| `expression` | eye and mouth sets for every emotion, hair in clear locks that move | neutral faces, hair as one mass |
| `colour` | saturated palette, soft painted background, characters crisp in front | saturated, but the background as sharp as the characters |
| `animation` | stepped action, smear and impact frames, timed blinks and mouth shapes | smooth interpolated motion everywhere |

How far a run gets: A run reaches 2 to 3 with `toon-shading`'s face shadow map; 4 on faces and
animation needs a character artist and an animator.

## HD-2D (`hd-2d`)

A lit miniature: pixel sprites with the same pixel size as the pixel-textured 3D world, many
small coloured lights with real shadows, bloom, a tilt-shift focus on the play plane and air
full of particles.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `sprites` | one pixel size for sprites and textures, feet on the ground, sprites casting shadows | sprites and textures at different pixel sizes, or floating sprites |
| `diorama` | every surface pixel-textured, props grouped, layers from foreground to backdrop | pixel textures on a sparse set of models |
| `lighting` | torches, windows and crystals lighting their surroundings, key shadows, bloom | one key light, little colour |
| `focus` | sharp play plane, blurred front and back, a high long-lens camera | no depth of field, or blur over the player |
| `atmosphere` | dust, leaves or embers in every frame, shafts in interiors, reflective water | clean air, no shafts or reflections |
| `palette` | sprites and world share each area's palette | sprites look pasted in |

How far a run gets: A run reaches 3 on lighting and focus with an engine's post stack; 4 on
sprites and the diorama needs pixel art and modelling in volume.

## Vector and flat (`vector-flat`)

A clean, confident frame: geometric shapes with one corner radius and one stroke rule, 4 to 8
flat colours with one kept for interaction, a clear hierarchy, plenty of space and crisp, eased
motion.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `shapes` | every shape from primitives, one radius scale, pixel-sharp edges | clean shapes, radii and strokes vary between assets |
| `colour` | a small bold palette, flat fills, the interaction colour used for nothing else | flat fills, too many colours or no reserved colour |
| `hierarchy` | the eye goes to the next action first; separation by value, size and colour | readable but flat in importance |
| `motion` | every change animated with easing, pops with overshoot, 0.15 to 0.3 s | linear tweens or instant changes |
| `layout` | elements on a grid with generous margins, nothing crowded | aligned, but crowded or unbalanced |
| `consistency` | icons, UI and world drawn by the same rules | the UI uses another icon or stroke style |

How far a run gets: A run reaches 3 on most pillars; this family suits AI-made vector art well.

## Silhouette and minimalist (`silhouette`)

A frame of shape and light: dark forms against a glowing background or the reverse, two to four
colours with gradients, layers of fog for depth, and nothing on screen that does not need to be
there.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `contrast` | foreground near black or near white against a lit background in every frame | contrast clear in places; mid-tones blur the outline elsewhere |
| `shapes` | player, hazards and pickups recognisable as black fills, in motion too | most shapes read; some hazards are ambiguous blobs |
| `palette` | a tight palette per area with gradients carrying mood | a few colours, but gradients and areas clash |
| `depth` | three to six layers losing contrast with distance | a single background plane |
| `light` | a light source behind the action, shafts through gaps, glow on key shapes | even background light, no shafts |
| `restraint` | every element earns its place; HUD almost absent | clutter or a heavy HUD in places |

How far a run gets: A run reaches 3 on most pillars; the look depends on restraint more than on
asset volume.

## Watercolour and painterly 3D (`painterly-3d`)

A 3D frame that looks painted: washes that darken at their edges, granulation and bleeding,
paper that shows through and stays put, strokes that follow the form, and detail that dissolves
away from the focus.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `pigment` | washes darken at edges, pigment granulates in flat areas, colours bleed slightly | soft shading with a paper overlay only |
| `paper` | paper grain across the frame catching the light, anchored so it does not crawl | a static paper overlay that swims with the camera |
| `strokes` | strokes along the surface direction, stable in motion | screen-space strokes that slide over the scene |
| `abstraction` | focus crisp and saturated, edges lost toward the frame | even detail across the frame |
| `colour` | transparent washes, white paper for highlights, coloured shadows | opaque colour, dark grey shadows |
| `light` | soft light, warm or cool per area, gentle value range | flat or harsh light |

How far a run gets: A run reaches 2 to 3 with the paint passes; 4 needs hand-made stroke and
paper textures and a painter's eye on every area.

## Papercraft and diorama (`papercraft`)

A tabletop world made by hand: card with thickness, cut edges and fibre, visible tabs and
layers, small imperfections, soft lamp-like light with contact shadows and light through thin
paper, and a tilt-shift focus.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `material` | every piece with thickness, lighter cut cores, fibre and fold normals | paper textures on solid models |
| `construction` | pieces offset and slightly bent, tabs and glue visible, nothing perfectly straight | clean, perfectly aligned pieces |
| `lighting` | desk-lamp key, contact shadows under every piece, glowing translucent paper | even light, no translucency |
| `scale` | shallow focus and camera angle that make the set feel table-sized | a normal camera; the world feels full-size |
| `motion` | things fold and pop into place, characters on twos | smooth sliding motion |
| `dressing` | paper props, stamps and labels telling the place's story | sparse props |

How far a run gets: A run reaches 3 on lighting and scale; 4 on material and construction needs
modelled card pieces in volume.

## Noir and high contrast (`noir`)

A black and white frame cut by hard light: deep shadows that hold most of the image, one accent
colour on what matters, patterned light through blinds and railings, rain and smoke catching the
key, tilted frames and grain.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `contrast` | most of the frame in true black, the key carving the subject | high contrast, but lifted blacks and grey mid-tones dominate |
| `accent` | a single accent on the goal, danger or clue, nothing else in colour | an accent, but colour also leaks elsewhere |
| `light` | light through blinds, railings or leaves, practicals as the only fill | one hard key, no pattern |
| `atmosphere` | rain and smoke lit by the key, reflections on wet streets | dry, clear air |
| `composition` | tilted frames for tension, silhouettes, black negative space | level frames, centred subjects |
| `grain` | fine grain, vignette and halation on lights, all subtle | clean digital image |

How far a run gets: A run reaches 3 on contrast, accent and composition; 4 on atmosphere needs
rain, smoke and wet reflections done well.

## Faithful 8 and 16-bit console (`retro-console`)

A frame that could run on the chosen console: its resolution, 8x8 tiles, colours per tile and on
screen, sprites per line and the era's frame counts, used with the craft of the best games of
that generation.

| Pillar | 4 looks like | 2 looks like |
|---|---|---|
| `limits` | every screen fits the profile; the debug check passes | the resolution holds; sprite or colour limits broken in places |
| `palette` | every tile and sprite inside its palette; palette swaps and cycling used well | colours from the master palette, per-tile limits broken |
| `grid` | every pixel on one whole-number grid | the grid breaks on the UI or an effect |
| `tiles` | varied metatiles and variants hide the 8x8 grid | the same tile repeats visibly |
| `animation` | few frames with strong key poses, flips and cycling | too few or too many frames for the profile |
| `readability` | sprites outlined or contrasted against every background | sprites lost against some tiles |

How far a run gets: A run reaches 3 on limits, palette and grid with the art direction's machine
profile; 4 on tiles and animation needs a pixel artist.
