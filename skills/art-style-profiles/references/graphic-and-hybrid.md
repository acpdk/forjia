# Graphic and hybrid styles: HD-2D, silhouette, papercraft and noir

Contents: HD-2D · silhouette and minimalist · papercraft and diorama · noir and high contrast.

How each stage of the pipeline changes for four families whose look comes from one strong idea:
2D sprites lit in 3D, shape against light, a handmade miniature, or black against white. Budgets
and capture checks are in `assets/profiles.json`.

## HD-2D

Pixel art characters stand in a 3D diorama whose models wear pixel textures; real lights, shadows,
bloom and a tilt-shift focus make the world read as a lit miniature.

| Stage | What to do |
|---|---|
| Sprites | Pixel art made as in the `pixel-art` family (`art-2d`): one palette per character, 24 to 48 px tall, 4 or 8 facing directions. Billboards turned to the camera around the vertical axis only, so they keep their feet on the ground. |
| World | Low and medium poly models with pixel textures at the same pixel density as the sprites (one texel = one sprite pixel at the play distance), nearest filtering, no mipmaps or a coarse bias. |
| Shaders | Sprites lit by the scene with a flat normal facing the camera, alpha clip (not blend) so they cast and receive shadows; water with reflections and a pixel-snapped ripple (`water-shaders`). |
| Lighting | Many small coloured point lights (torches, windows, crystals) against a soft key; real shadows from the key; volumetric shafts in caves and interiors. |
| Camera | A fixed or slowly orbiting high angle with a long lens; tilt-shift depth of field: sharp on the play plane, blurred in front and behind. |
| Post | Depth of field, bloom on lights, a colour grade per area, vignette; ambient particles (dust, leaves, embers). |
| UI | Pixel fonts and panels at a whole multiple of the sprite density. |
| Review | Value spread; a still where sprites and textures show the same pixel size; the focus plane on the player in every capture. |

## Silhouette and minimalist

Shapes read from their outline alone, dark against light or light against dark, with two to four
colours, gradients and fog for depth. Everything not needed is left out.

| Stage | What to do |
|---|---|
| Shapes | Design every character, hazard and pickup so it is recognisable as a black fill (`character-design` silhouette test, `forjia review silhouettes`). Thin parts only where they say something (antennae, a cape). |
| Palette | 2 to 4 colours plus gradients; the background holds the colour, the foreground is near black or near white. |
| Depth | 3 to 6 layers that get lighter (or darker) and less contrasted with distance; fog between them. |
| Shaders | Unlit or flat; a rim glow on the player or on interactive shapes; gradient and fog in the background shader. |
| Lighting | A backlight or sky behind the action; god rays through gaps carry the mood. |
| Animation | Fluid, physical motion that reads in outline: clear key poses, no pose where the limbs hide against the body. |
| UI | Almost none; numbers and text in the background colour or white, thin type. |
| Post | Bloom on the light source, grain at most; no depth of field that blurs the outline. |
| Review | `style_profile.py check` (value spread); a capture with colour removed in which the player, hazards and path still read. |

## Papercraft and diorama

A world made of paper, card, felt or a model kit: pieces have thickness, folds and cut edges,
imperfections show it was made by hand, and light behaves like light on a tabletop.

| Stage | What to do |
|---|---|
| Modelling | Pieces built as real card: flat shapes with a thickness of about 1 % of their size, bevelled cut edges that show a lighter core, visible tabs, folds and layered cut-outs. Slight bends and offsets so nothing is perfectly straight. |
| Textures | Paper fibre, print grain and pencil marks at a shared scale; felt or cloth where the bible asks. One material per kind of paper. |
| Shaders | Lit with soft shadows; subsurface or transmission on thin paper so light glows through it; a fold normal map on creases. |
| Lighting | Miniature lighting: a soft key like a desk lamp or window, contact shadows under every piece, warm practicals made of paper. |
| Camera | A tilt-shift focus and a slightly high angle sell the miniature scale. |
| Animation | Pop-up, fold and flip motion; stop-motion timing on twos for characters (12 changes a second, common practice). |
| UI | Cut paper labels, stamps and tape in the same materials. |
| Post | Depth of field, gentle bloom, a light vignette. |
| Review | Value spread; a close capture where card thickness and cut edges show; a wide one where the depth of field reads as a miniature. |

## Noir and high contrast

Black and white with hard light, deep shadow and one accent colour that the eye goes to first:
rain on streets, smoke in the light, grain on the image.

| Stage | What to do |
|---|---|
| Palette | Greyscale plus one accent colour (for example red, gold or cyan), kept under about 5 % of the frame and only on what matters: the goal, danger or a clue (common practice). |
| Textures | Value only; an accent mask marks what may keep its colour. |
| Shaders | A final grade to greyscale that keeps masked pixels in colour; a hard light ramp (one or two bands) so shadows go fully black. |
| Lighting | One hard key per shot, often low or from the side; pattern light through blinds, railings and leaves; practicals (lamps, signs) as the only fill. |
| Atmosphere | Rain, wet reflections, smoke and fog that catch the key light; most of the frame in shadow. |
| Composition | Strong diagonals and tilted frames for tension, silhouettes in doorways, negative space in black (`composition-and-framing`). |
| UI | White or the accent on black, typewriter or condensed type. |
| Post | Film grain, slight vignette, optional halation on lights; no colour grading other than the accent. |
| Review | `style_profile.py check` (saturation under the limit, value spread); a capture where the accent is the brightest or only colour. |
