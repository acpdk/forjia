# Style proofs with a material: voxel, papercraft, watercolour, hand-painted and anime

Contents: files, wiring each kit, what carries each look, voxel, papercraft, watercolour, hand-painted, anime, what
went wrong while making them, other engines, limits.

Land, landmark, depth, air and the critique loop are the same as in
[stylised scenes](stylized-scenes.md): read that first. This file adds what each of these five styles
needs on top, which is one material the eye believes: cubes, card, pigment, brush or cel.

## Files

`assets/threejs/`, for `WebGLRenderer` and three.js (run with 0.188). No textures and no downloads;
each uses `world-kit.js`.

| Style | Kit |
|---|---|
| Voxel | `voxel-kit.js`: `Voxels` (grid, `box`, `ball`, `line`, `flood`, `geometry`), `voxelMaterial` |
| Papercraft | `paper-kit.js`: `Paper` (`card`, `add`), `outline`, `disc`, `paperMaterial`, `miniatureRenderer` |
| Watercolour | `watercolour.js`: `watercolourRenderer`, a pass over any lit scene |
| Hand-painted | `painted-kit.js`: `PaintedKit` (`carve`), `paintedMaterial` |
| Anime | `anime-kit.js`: `paintClouds`, `blade`, `filmLight`; bands and line from `ink-outline.js` |

No finished scene ships with the kits: each game shows its own place.

## Wiring each kit

`scene`, `camera`, `renderer`, `air` and the light come from
[wiring a scene](stylized-scenes.md#wiring-a-scene).

```js
// voxel: a grid, then one mesh. A material with glow lights its neighbours after geometry()
const grid = new Voxels(width, height, depth, { ground: { tones: groundTones }, lamp: { tones: lampTones, glow: 15 } });
grid.box([0, 0, 0], [width - 1, 4, depth - 1], 'ground');
scene.add(new THREE.Mesh(grid.geometry({ size: 0.25 }), voxelMaterial(air)));

// papercraft: cards at different depths, then a shallow focus
const paper = new Paper({ seed: 1 });
paper.card(outline(points), colour, { at: [0, 0, 0.4], thick: 0.05 });
scene.add(paper.mesh(paperMaterial()));
miniatureRenderer(renderer, scene, camera, { focus: 20, sharp: 2, blur: 9 })();

// watercolour: any lit scene, then the pass; tone mapping off
watercolourRenderer(renderer, scene, camera, { drift: [0, 0] })();

// hand-painted: carved forms; four tones are shade, base, light and worn edge
const kit = new PaintedKit({ seed: 1 });
kit.carve([2, 1, 1], tones, { at: [0, 0.5, 0] });
scene.add(kit.mesh(paintedMaterial(air), { cell: 0.3, reach: 5, tint, strength: 0.85 }));

// anime: clouds on a far plane with no ink, and the film light as the last stage
const sky = new THREE.MeshBasicMaterial({ transparent: true, depthWrite: false, map: paintClouds({ towers }) });
filmLight(renderer, inkRenderer(renderer, scene, camera, { width: 1.5 }))();
```

## Voxel

- **Light baked per corner.** Each face corner counts its filled neighbours (0.42, 0.62, 0.81, 1) and
  tints the shade violet. Split the quad along its lighter diagonal, or the shade streaks.
- **Lamps flood the grid**: level 15 at the lamp, one less per cell, kept as a vertex value. Windows and
  lanterns then warm the walls around them without a single point light.
- **Three to five tones per material**, one per voxel at random. One flat tone looks like plastic.
- **Everything on the grid**: clouds, foam, people, and the water, whose mirror is broken into cells of the
  same size.
- Curves come from counting: a roof corner that lifts with the cube of the distance along the eave, leaf
  balls with a third of their outer cells missing, cliffs with a dark band every eleven rows.

## Papercraft

- **The edge sells it**: every card is extruded (thickness about 1 % of its size) and its cut side is
  paler than its face.
- **Air between cards**: glue layers 0.1 to 1 unit apart and light them from the upper front, so each
  throws a soft shadow on the next.
- **Two or three cards per object**: body, lighter back, belly, a fin that stands off. One card is a sticker.
- **Hands made it**: turn every card by up to a degree at random; hang things from threads, put fish on sticks.
- **Fibre** changes colour and surface. Keep its fine grain out of the surface: it sparkles under a
  grazing light.
- **Table scale**: a frame, a desk with a pencil and scraps, a 27 degree lens and a focus that falls off fast.
- Glow only on what is thin paper with a light behind it: moon, stars, windows.

## Watercolour

The pass runs in this order; each step is one shader in `watercolour.js`.

1. Wobble the picture by a few pixels with paper noise, then keep the calmest of the four squares around each
   pixel (a Kuwahara filter): detail turns into patches with clean edges. Wider away from the centre.
2. Change **density**, not brightness: `c - (c - c²)(d - 1)`. More pigment gets darker and more saturated,
   as paint does. Density rises at the edge of a wash, in the hollows of the paper and in slow clouds.
3. Let some areas bleed into a blurred copy; let light strokes skip the hollows of the paper.
4. Pencil from depth and normals, thin, pressed harder in places, gone in the distance.
5. Stop the paint short of the sheet in a ragged line, and light the paper grain.

In the scene: high-key plaster colours, sky fill almost as strong as half the sun, white left for clouds
and sails, small accents (shutters, awnings, hulls). The sky shader paints blue around white shapes.

## Hand-painted

- **Carve, do not box**: `carve` cuts each stone with planes slightly out of true and knows how near each
  point is to an edge. That number paints the worn light edge that a texture artist adds by hand.
- **Four tones per material**: shade (violet), base, light, worn edge. Low parts take the shade, tops
  the light, before any lamp is on.
- **Dabs in world space** (`paintedMaterial`): overlapping brush marks with bristles, the same size on
  every asset; each shifts warm or cool, not only lighter or darker. They are drawn once into a tile
  when the first material is built: a shader that draws them per pixel is too slow for small cards.
- **Warm against cold**: one side of the frame in each family. Give every shining thing a point light and a
  soft halo.
- Exaggerate the part that says what a thing is: a top wider than its base, a tool too big for its owner.

## Anime

- **The sky is the picture.** `paintClouds` grows puffs on puffs with depth and shades them in four clean
  tones; the light of each puff is bent towards that of the mass it sits on. Without that second part
  the cloud is a heap of balls. The foot melts into the haze.
- Two bands (0.3 and 1) with a violet-blue fill, saturated local colour, ink 1.5 px in dark violet.
- **No ink on grass**: lines on every blade turn a field black. Blades take a normal that points
  up, so the field is one clean tone.
- Wires, poles and rails run to one point and carry the eye to the landmark. Everyday things of
  that place, drawn with care and worn, give it its truth.
- `filmLight` is the last stage: bright areas spill, light falls in from a corner, blacks lift to blue.
- Characters come from `model-sourcing` and `toon-shading`; their faces need more than this kit gives.

## What went wrong while making them

| Seen in the capture | Cause | Fix |
|---|---|---|
| Black sky | `camera.far` shorter than the sky dome (900) | far 1,500 or more |
| Trees float beside a cliff | Height guessed from a formula | Ask the geometry: highest vertex near x, z |
| White slits between carved blocks | Nothing behind the joints of the blocks | A dark wall behind them |
| Lamps look white | Lamp light added on top of a bright colour | Saturated lamp colour, added light near 1 |
| Specks on card | Fine noise in the surface | Coarser fibre in the surface, fine only in colour |
| The subject is cut at the frame | Camera placed before the landmark was built | Move the camera first, then the models |

## Other engines

| Part | Godot | Unity | Unreal |
|---|---|---|---|
| Voxel corner shade and lamps | Vertex colour and a custom vertex channel from the mesher | The same | The same |
| Card with a pale edge | Extruded curves, a second surface for the side | Extruded meshes, second material | Second material slot |
| Watercolour pass | `CompositorEffect` or a full-screen quad with depth and normals | Full Screen Pass renderer feature | Post-process material |
| Dabs in world space | Spatial shader | Shader Graph, Position node in world space | Material with World Position |
| Painted clouds | Save the canvas as PNG once | The same | The same |

The table comes from the engines' documentation; only three.js was run.

## Limits

- Still pictures: nothing moves, and no frame rate was measured. The watercolour paper is fixed to the
  frame; pass `drift` with the camera's movement, or the paint swims.
- A voxel world as one mesh reached about 430,000 triangles. A game cuts it into chunks and merges faces of
  one tone.
- A carved scene reached about 490,000 triangles, because every stone is cut from a sphere. Lower `detail`, or bake
  to simpler meshes, for a phone.
