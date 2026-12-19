# Stylised 3D: low poly, cartoon, toon, hand-painted, anime 3D and painterly 3D

Contents: low poly · cartoon · toon and cel shading · hand-painted · anime 3D · watercolour and
painterly 3D · choosing between them.

How each stage of the pipeline changes for the stylised 3D families. Budgets and capture
checks are in `assets/profiles.json`.

## Low poly

| Stage | What to do |
|---|---|
| Modelling | Big planes and clear facets; a silhouette that reads from the game camera. Spend triangles on the silhouette, never on flat interior detail. Flat shading (split normals) unless the style says otherwise. |
| Textures | No painted detail: UVs mapped into a small palette atlas (`blender-modeling`'s `palette_atlas.py`) or vertex colours. One material for most assets, so the whole scene batches. |
| Shaders | The engine's standard lit material, rough and non-metallic. Optional gradient on large surfaces (height or distance) for depth. |
| Lighting | One strong directional key, coloured sky ambient, soft shadows. Fog and height gradients carry depth and mood (`lighting-and-mood`). |
| Animation | Simple rigs; snappy keyframes; rigid parts are fine and suit the look. |
| UI | Flat shapes and solid colours that reuse the palette. |
| Post | Anti-aliasing (MSAA or FXAA) matters most because facet edges shimmer; gentle ambient occlusion; distance fog; filmic tonemapping. |
| Review | Value spread; silhouettes in a black-fill capture; the atlas is the only colour source. |

## Cartoon (colourful, rounded, readable)

The family behind bright family-friendly platformers and adventures. Its traits, never any one
game's characters or art, are what the profile copies: saturated colour, soft rounded shapes,
exaggerated proportions and everything readable at a glance.

| Stage | What to do |
|---|---|
| Shapes | Round, chunky, bevelled edges; no thin parts. Characters with large heads and hands, short limbs; one primary shape language per faction (round friendly, spiky danger, square solid). |
| Readability | Interactive things get the most saturated colours and a clear silhouette; the world behind is softer and less saturated. Collectables spin or bob. Check each in grayscale with `lighting-and-mood`'s `value_report.py`. |
| Textures | Mostly flat colour with soft gradients and a little hand-painted detail; few photographic textures. Roughness high, metals rare and stylised. |
| Shaders | Standard lit with a rim light term or fresnel to separate characters from the world; soft subsurface-like warmth on skin. Optional thin outline on characters only. |
| Lighting | Bright, warm key, cheerful sky fill, soft short shadows; never dark enough to hide a hazard. A blob or contact shadow under every jumping character shows where it will land (`platformer`). |
| Animation | The twelve principles pushed hard: squash and stretch, anticipation, overshoot, follow-through; fast, readable poses (`animation`, `game-feel`). |
| UI | Chunky rounded panels, thick outlines, bouncy motion, big friendly type (`ui-art-direction`). |
| Post | Light bloom, no film grain or chromatic aberration. Filmic curves (Filmic, ACES, AgX) can wash out or shift saturated colours: compare a capture with the palette swatch and pick the curve that keeps them. |
| Review | `style_profile.py check` (saturation and value spread); grayscale read of the player, hazards and collectables. |

## Toon and cel shading

| Stage | What to do |
|---|---|
| Modelling | Clean, simple forms; normals edited or transferred on faces so the shadow bands fall in drawn-looking shapes, not noise. |
| Textures | Flat base colour plus a shadow-tint map or a second colour per material; little texture detail, because the bands carry the form. |
| Shaders | Light quantised to 2 or 3 bands by a ramp texture with nearest filtering. Godot: `light()` with a step on N·L, or BaseMaterial3D diffuse mode Toon and specular mode Toon. three.js: `MeshToonMaterial` with a gradient map. Unity and Unreal: a custom lit shader or material function. Build it with `toon-shading`. |
| Outlines | Inverted hull (a back-face shell pushed along normals) on characters, screen-space edges from depth and normals on the world; outline width set in screen pixels so it reads the same at every distance (`toon-shading`). |
| Lighting | One main directional light the shader reads; extra lights add a band, not a gradient. No screen-space ambient occlusion, which muddies the flat fills. |
| Animation | Animate on twos or threes (12 or 8 poses a second) for an anime feel; smear frames on fast actions; facial expressions as swapped textures. |
| UI | Comic or anime layout: bold panels, speed lines, hand-lettered type. |
| Post | Little: maybe a paper or halftone overlay. Temporal anti-aliasing can smear thin outlines; prefer MSAA or FXAA. |
| Review | Captures at three distances show the same outline width and two to three clean bands. |

## Hand-painted

| Stage | What to do |
|---|---|
| Modelling | Chunky, exaggerated shapes, wide bevels; a medium triangle budget because the paint carries the detail. |
| Textures | The colour texture holds light, shadow, wear and ambient occlusion, painted with a top-down light (`texture-painting`, hand-painted option). Bake AO and a gradient first, paint over them. Usually no normal or roughness maps. |
| Shaders | Unlit, or lit with a soft half-Lambert wrap so painted light and real light do not fight. Low or no specular. |
| Lighting | Mostly baked or painted; real-time light only adds a soft key and coloured ambient. |
| Animation | Classic keyframed, readable arcs; cloth and hair as stylised chunks. |
| UI | Painted frames and icons in the same brush and palette. |
| Post | Bloom on magic only; no realistic depth of field. |
| Review | A capture beside the painted texture sheet: the same light direction everywhere; value spread. |

## Anime 3D

Cel shading built to look like a drawn frame from close up, where plain toon shading breaks
first: on faces. Everything in this family protects the face, the line and the eyes.

| Stage | What to do |
|---|---|
| Modelling | Anime proportions (large eyes, small nose and mouth, long limbs); hair as a few big locks with clear shapes. Face normals edited or transferred from a sphere so the shadow follows a drawn shape. |
| Textures | Flat base colour, a shadow-colour map (shadows hue-shifted, not darkened), an ID or mask map for hair highlight, metal and skin. Eyes and mouths as texture swaps or blend shapes. |
| Shaders | Two bands from a ramp; on the face a signed-distance shadow map driven by the light's angle around the head, instead of N·L, so the shadow moves like a drawn one. Rim light from the screen-space depth edge. An anisotropic band on hair (`toon-shading`). |
| Outlines | Inverted hull with width from vertex colour (thin at the tip of hair and fingers, thicker at the jaw), scaled by camera distance and field of view; inner lines baked into the texture at creases. |
| Lighting | One key the shader reads; colour from the sky and a fixed character rim; shadows on characters from the shader, not from shadow maps that dirty the face. |
| Animation | Held poses on twos or threes for action, smooth for idle and cloth; smear and impact frames on hits; blinks and mouth shapes timed by hand (`facial-animation`). |
| World | Painted skies and backgrounds with soft detail, so characters stay the sharpest thing in the frame. |
| Post | Bloom on light sources, a slight colour grade; no screen-space ambient occlusion on characters. |
| Review | Close-ups of the face lit from front, side and back: the shadow shape stays clean in all three; outline width the same at three distances. |

## Watercolour and painterly 3D

A 3D scene drawn as if painted: pigment pools at the edges of washes, paper shows through, brush
strokes follow the form, and detail fades away from the point of interest.

| Stage | What to do |
|---|---|
| Modelling | Simple forms; detail where the eye should go, little elsewhere. |
| Textures | Flat colour plus shared stroke and paper textures; vertex colour masks for pigment density. |
| Shaders | Lit with soft bands or a wrap term, then: edge darkening where a wash ends (depth or colour discontinuity), pigment granulation from a noise texture in screen space, colour bleeding with a small displacement, paper normal for the light catch (`toon-shading`, `shader-programming`). Strokes follow surface direction, not the screen. |
| Lighting | Soft key and a warm or cool ambient; shadows as a second wash, never black. |
| Abstraction | Fade detail and saturation with distance from the focus; lost and found edges. |
| Temporal | Stroke and paper textures anchored to objects or to a slowly shifting screen offset (8 to 12 changes a second), so the paint does not swim (common practice). |
| Animation | Keyframed with readable arcs; optional stepped timing for a hand-made feel. |
| UI | Painted on the same paper texture. |
| Post | The paint passes above, merged on phones; no bloom or film grain. |
| Review | Value spread; a still beside a painted reference of the person's; a short capture to check that the paint does not swim. |

## Choosing between them

- Fewest assets and fastest to make well: low poly.
- Most readable for families and fast action: cartoon.
- A drawn, graphic or anime feel: toon.
- A warm, crafted fantasy feel on modest hardware: hand-painted.
- Characters who carry the story in close-ups with a drawn look: anime 3D.
- A gentle, storybook mood where light and paper matter more than detail: painterly 3D.
