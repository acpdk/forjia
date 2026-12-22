# Stylised 3D scenes: the style proof

Contents: what the proof is, files, what made the picture work, low poly, toon, the critique loop,
other engines, limits.

A row of good models on a flat green plane still looks like a prototype. The step from there to a
finished look comes from the place around them: land with a shape, one landmark, air, light and
dressing. Prove it in one frame before making the asset set (step 5 of the skill).

## Files

`assets/threejs/`, for `WebGLRenderer` and three.js (run with 0.188). No textures and no downloads.

| File | Gives |
|---|---|
| `world-kit.js` | `Kit`: every shape goes into one mesh with vertex colours, so the scene is a few draw calls. `add`, `ground`, `pine`, `tree`, `rock`, `tuft`, `cloud`, `jitter`, `occlude`. `atmosphere`: sky and matching fog. `sunlight`: key, sky fill and shadows |
| `ink-outline.js` | `toonMaterial`: light in bands. `inkRenderer`: an outline from depth and normals with a steady width in pixels |
| `scene-low-poly.js`, `scene-toon.js` | The two proofs made with them. Read them for the method; a game builds its own place |

Bundle a scene with the project's Vite or esbuild. `window.ready` turns true when the frame is drawn.
Imported models (`model-sourcing`) stand in the same scene: give them `air(material)` too.

## What made the picture work

In the order in which each gave the most:

1. **Land with levels**: a shore, a cliff, a slope; never one plane. Write a height function with two or
   three masses and place everything on it.
2. **One landmark** a third into the frame, taller than all else, with the strongest colour contrast.
   A path, a pier or a bridge leads there, and a second, smaller point answers on the other side.
3. **Three depths**: a near frame (a tree, rocks, flowers), the story in the middle, ridges or islands
   far away.
4. **Air**: fog takes the colour of the sky behind each pixel, not one fixed colour. Far shapes
   melt into the sky and the scene gains kilometres.
5. **Warm key, cool shadow**: a sun from the front side at 30 to 45 degrees high, a blue or violet sky
   fill at about a third to a half of the key. Shadows keep a colour; they never go black.
6. **Contact shade baked into vertex colours** (`occlude`): corners, eaves and feet of trees darken
   towards violet. It costs nothing while playing.
7. **Someone lives here**: a house, a pier, a cart, a fence, smoke from a chimney, in groups along the
   path (`set-dressing`). Trees, flowers and stones are land; a scene with only those is empty.
8. **Something moves**: smoke, leaves, flags, boats, and an effect for each thing the player does
   (`vfx`, `fx-kit.js`).

## Low poly

- `new Kit({ flat: true })`: one colour per face, from its height, slope and noise. Three greens, two
  rocks, one sand are enough for the land.
- `jitter` every primitive by 10 to 20 % of its size: a perfect cone or sphere looks like a default.
- Water is a faceted plane: colour by depth, with a pale band where it touches land.
- Khronos neutral tone mapping keeps the palette; a filmic curve washes it out.

## Toon

- `new Kit({ flat: false })` and round, fat shapes: bulging walls, a roof that hangs over, trunks
  that widen at the foot. Bend and lean through a function on the vertices; no straight house.
- Large repeated parts carry the style: rounded roof tiles in rows, planks, stepping stones.
- Three bands (0.42, 0.75, 1), no tone mapping, no ambient occlusion pass.
- Outline 2 to 2.5 px at 1080 lines in a dark violet, not black; it fades between 40 and 110 metres,
  and clouds have none (`userData.ink = false`).
- A two-tone colour on a smooth shape needs a soft step between the tones; a hard one follows
  the triangles and looks torn.

## The critique loop

Capture at 1920x1080, look at it at full size, write the weakest thing and its fix, and build again, up to
about six rounds. Ask in this order: is the landmark whole and in frame, does anything float or stick
through, is a big area dead or black, does the near frame help, do the colours stay in one family.
Move the sun and the camera before touching the models: most dull captures are light from behind
or a horizon in the middle.

## Other engines

The method is the same; only the technique changes.

| Part | Godot | Unity | Unreal |
|---|---|---|---|
| Vertex colours | `vertex_color_use_as_albedo` | Shader Graph Vertex Color node | Vertex Color node |
| Fog in the sky's colour | Environment fog, `aerial_perspective` near 1 | A fog function in the shader that samples the sky | Sky Atmosphere with Height Fog |
| Bands and outline | `toon-shading` recipes | `toon-shading` recipes | `toon-shading` recipes |
| Baked contact shade | The same loop on the mesh, or in Blender | The same | The same |

The table comes from the engines' documentation; only three.js was run.

## Limits

- The proofs are still pictures from one camera: no wind, waves or characters move, and a game needs
  the same density along its whole path. Characters come from
  `model-sourcing`.
- `occlude` runs once at load (the low-poly proof, 119,000 triangles, was ready in under three seconds); for a phone export the mesh
  with its colours already baked.
- `inkRenderer` draws the scene twice at double size. On a phone lower `over` to 1 and use FXAA.
