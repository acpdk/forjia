"""The quality target of every art style family: pillars a reviewer scores from 0 to 4.

Each family of `art-style-profiles` has a target written in words in that skill's
`style-targets.md` reference (the AAA target in `aaa-target.md`). The keys here are the pillar
ids the review sheet holds; the text is what a 4 looks like in one line. CAPS keep a score of 3
or 4 honest where a script can measure the pillar: the thresholds are the family profile's
capture checks (`profiles.json`, common practice) and, for AAA, the measured reference captures.
The person's own reference captures replace the default thresholds (`visual_target.band`).
"""

from __future__ import annotations

STYLE_TARGETS: dict[str, dict[str, str]] = {
    "pixel-art": {
        "grid": "One pixel grid: every pixel the same size, no mixels, no blurred, rotated or "
            "freely scaled sprite.",
        "palette": "Limited palette with hue-shifted ramps and no near-duplicate colours.",
        "clusters": "Clean clusters: deliberate shapes, hand anti-aliasing, no jaggies, pillow "
            "shading or banding.",
        "readability": "Reads at 1x: player, hazards and pickups clear by silhouette and value at "
            "real size.",
        "animation": "Animation with enough frames, anticipation, holds and smears.",
        "depth": "Depth and mood: parallax layers, value layering and one light direction in all "
            "art.",
    },
    "illustrated-2d": {
        "linework": "Line weight consistent per depth layer, confident tapered strokes, no sketch "
            "leftovers.",
        "shapes": "A clear shape language per faction and appealing, readable silhouettes.",
        "colour": "A harmonious limited palette and a visible material shared by every asset.",
        "depth": "Layers that separate in value and detail: framed foreground, softer background.",
        "animation": "Frame-by-frame on twos or a cut-out rig with squash and stretch; no stiff "
            "tweening.",
        "cohesion": "World, characters and UI drawn in the same hand and material.",
    },
    "low-poly": {
        "silhouette": "Triangles spent on silhouettes; strong, simple shapes that read from the "
            "game camera.",
        "faceting": "Consistent flat shading with no mix of smooth and flat assets or stray "
            "texture detail.",
        "palette": "One palette atlas, harmonious, with gradients by height or distance.",
        "atmosphere": "A directional key, fog bands and a coloured sky that give depth and mood.",
        "composition": "A landmark, a readable path, grouped props and scale cues.",
        "dressing": "A world dressed with clusters of props, plants and life.",
    },
    "cartoon": {
        "colour": "Saturated, harmonious colour that the tonemapper does not wash out.",
        "shapes": "Rounded, chunky shapes with exaggerated proportions and a clear shape "
            "language.",
        "readability": "Every interactive thing readable at a glance and in grayscale.",
        "animation": "The twelve principles pushed: squash and stretch, anticipation, overshoot, "
            "follow-through.",
        "lighting": "Bright warm key, soft short shadows, rim light, a contact shadow under every "
            "jumper.",
        "charm": "A world with personality: props with character, idle life and particles.",
    },
    "toon": {
        "bands": "Light in 2 or 3 hard, clean bands; the terminator falls in drawn shapes, not "
            "noise.",
        "outlines": "Outlines of steady screen-space width, inner lines at creases, no flicker.",
        "colour": "Flat fills with hue-shifted shadow tints and a saturated palette.",
        "silhouettes": "Strong shapes that read in black fill, separated in value.",
        "effects": "Stylised effects: shaped smoke and fire, impact frames, speed lines.",
        "cohesion": "World and characters shaded by the same rules.",
    },
    "hand-painted": {
        "brushwork": "Visible strokes with light, ambient occlusion and wear painted into the "
            "colour texture.",
        "lighting": "One light direction for painting and scene; nothing lit twice.",
        "shapes": "Chunky, exaggerated forms with wide bevels.",
        "texel": "Even texel density: no blurry or oversharp asset beside another.",
        "colour": "Warm and cool painted ramps and a harmonious palette.",
        "dressing": "A dressed world: painted foliage cards, props and story.",
    },
    "voxel": {
        "grid": "One voxel size, no mixed scales or off-grid rotations.",
        "palette": "A harmonious palette of 32 to 64 colours with variation inside each material.",
        "lighting": "Ambient occlusion in corners, soft shadows, sky light and flood-filled "
            "torches.",
        "forms": "Readable silhouettes and expressive characters despite the cubes.",
        "world": "Varied places, landmarks and scale cues.",
        "effects": "Voxel particles, destruction, water and fog in the same grid.",
    },
    "retro-3d": {
        "resolution": "Low internal resolution scaled with nearest filtering; vertex snap and "
            "texture warp applied the same everywhere.",
        "textures": "Small unfiltered textures, painted tiles and dithering.",
        "fog": "Depth fog and draw distance as mood.",
        "models": "Few triangles with strong silhouettes; detail in textures.",
        "palette": "Reduced colour depth with ordered dithering and a coherent palette.",
        "lighting": "Per-vertex light, few coloured lights and a strong mood.",
    },
    "realistic": {
        "materials": "PBR inside measured ranges, roughness that varies, no plastic surfaces.",
        "lighting": "Global illumination, a motivated key, contact shadows and occlusion.",
        "scale": "Real-world units, believable proportions and scale cues.",
        "dressing": "Spaces dressed with story; no empty floors or bare walls.",
        "atmosphere": "Fog, aerial perspective and a sky that matches the light.",
        "camera": "A lens like a camera: field of view, exposure and framing.",
    },
    "stylized-realism": {
        "shapes": "Exaggerated proportions on believable anatomy; a silhouette per character "
            "class.",
        "materials": "PBR with painted accents, pushed wear and readable roughness contrast.",
        "colour": "A saturated, art-directed palette and colour script under the realism.",
        "lighting": "Real-time GI, a strong key, a coloured rim and warm against cool.",
        "readability": "Characters and interactives separated from the world in value and "
            "saturation.",
        "dressing": "Detail dense where the eye goes, calm elsewhere.",
    },
    "anime-3d": {
        "face": "Clean face shadows from any light angle; no noisy terminator on the face.",
        "bands": "Two bands with hue-shifted shadow colour, hair highlight and rim.",
        "linework": "Outlines of varying width, inner lines at creases, stable with distance.",
        "expression": "Anime proportions; expressive eyes, mouths and hair shapes.",
        "colour": "A saturated palette, painted skies, characters the sharpest thing in the "
            "frame.",
        "animation": "Held poses on twos or threes, smears, impact frames and hand-timed blinks.",
    },
    "hd-2d": {
        "sprites": "Pixel sprites at one density matching the textures, grounded with shadows.",
        "diorama": "A 3D world of pixel-textured models, dressed and layered.",
        "lighting": "Many small coloured lights, real shadows and bloom.",
        "focus": "Tilt-shift depth of field on the play plane; the world reads as a miniature.",
        "atmosphere": "Particles, light shafts, water reflections and a grade per area.",
        "palette": "A harmonious palette per area on which sprites and world agree.",
    },
    "vector-flat": {
        "shapes": "Clean geometric primitives, one corner radius scale, no stray strokes.",
        "colour": "4 to 8 flat colours per screen, one reserved for what the player can touch.",
        "hierarchy": "A clear hierarchy where interactive shapes stand out.",
        "motion": "Eased tweens with overshoot and squash, crisp timing.",
        "layout": "Negative space, an alignment grid and balance.",
        "consistency": "One icon and stroke language across UI and world.",
    },
    "silhouette": {
        "contrast": "Subject and background separated by deep value contrast.",
        "shapes": "Everything recognisable from its outline alone.",
        "palette": "Two to four colours plus gradients, cohesive per area.",
        "depth": "Layers of fog and gradient that fade with distance.",
        "light": "Backlight, shafts and glow carrying the mood.",
        "restraint": "Negative space; nothing superfluous on screen.",
    },
    "painterly-3d": {
        "pigment": "Edge darkening, granulation and bleeding: paint, not plastic.",
        "paper": "Paper grain visible and stable.",
        "strokes": "Brush strokes follow the form and do not swim.",
        "abstraction": "Detail and saturation fade away from the focus; lost and found edges.",
        "colour": "Harmonious washes with light paper showing through; shadows as washes, never "
            "black.",
        "light": "A soft key and a mood per area.",
    },
    "papercraft": {
        "material": "Paper and card with thickness, cut edges, fibre and folds.",
        "construction": "Visible tabs, layers, offsets and handmade imperfection.",
        "lighting": "Miniature light: soft key, contact shadows, light through thin paper.",
        "scale": "A miniature read from tilt-shift focus and a high angle.",
        "motion": "Pop-up, fold and stop-motion timing.",
        "dressing": "A world full of paper props with story.",
    },
    "noir": {
        "contrast": "Deep blacks and hard light holding most of the frame in shadow.",
        "accent": "One accent colour under about 5 % of the frame, on what matters.",
        "light": "A hard key, patterned light and practicals.",
        "atmosphere": "Rain, wet reflections, smoke and fog catching the light.",
        "composition": "Diagonals, silhouettes in doorways and negative space in black.",
        "grain": "Film grain, vignette and subtle halation.",
    },
    "retro-console": {
        "limits": "The machine profile's resolution, sprite sizes and sprites per line respected.",
        "palette": "Only the master palette, split into the profile's per-tile palettes.",
        "grid": "One pixel grid with nearest filtering and integer scale.",
        "tiles": "Tile reuse that does not look repetitive; metatiles and variants.",
        "animation": "The era's frame counts used well: flips, palette cycling and timing.",
        "readability": "Sprites read against busy tiles; backdrop and priority used well.",
    },
}

# Pillar -> (measure, "min" or "max", threshold) a score of 3 or 4 needs.
STYLE_CAPS: dict[str, dict[str, tuple[str, str, float]]] = {
    "pixel-art": {"grid": ("grid_scale", "min", 2), "palette": ("colours", "max", 64)},
    "illustrated-2d": {"depth": ("value_spread", "min", 0.235)},
    "low-poly": {"atmosphere": ("value_spread", "min", 0.27)},
    "cartoon": {
        "colour": ("mean_saturation", "min", 0.35),
        "readability": ("value_spread", "min", 0.31),
    },
    "toon": {"silhouettes": ("value_spread", "min", 0.31)},
    "hand-painted": {"lighting": ("value_spread", "min", 0.27)},
    "voxel": {"lighting": ("value_spread", "min", 0.27)},
    "retro-3d": {"resolution": ("grid_scale", "min", 2)},
    "realistic": {
        "lighting": ("value_spread", "min", 0.35),
        "dressing": ("edge_share", "min", 0.12),
    },
    "stylized-realism": {
        "colour": ("mean_saturation", "min", 0.25),
        "lighting": ("value_spread", "min", 0.33),
        "dressing": ("edge_share", "min", 0.12),
    },
    "anime-3d": {"colour": ("mean_saturation", "min", 0.3)},
    "hd-2d": {"lighting": ("value_spread", "min", 0.29)},
    "vector-flat": {
        "hierarchy": ("value_spread", "min", 0.27),
        "layout": ("edge_share", "max", 0.15),
    },
    "silhouette": {
        "contrast": ("value_spread", "min", 0.59),
        "restraint": ("edge_share", "max", 0.12),
    },
    "painterly-3d": {"light": ("value_spread", "min", 0.235)},
    "papercraft": {"lighting": ("value_spread", "min", 0.27)},
    "noir": {"contrast": ("value_spread", "min", 0.67), "accent": ("mean_saturation", "max", 0.12)},
    "retro-console": {"grid": ("grid_scale", "min", 2), "palette": ("colours", "max", 256)},
}
