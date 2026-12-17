# Tool choice for painting and touch-ups

| Tool | Licence | Use for | Automation |
|---|---|---|---|
| ArmorPaint 1.0 | zlib (source); paid prebuilt binaries | Full 3D painting: layers, smart masks from curvature and AO, decals, export presets per engine | None documented; guided manual steps |
| Blender Texture Paint | GPL | Simple masks, quick colour blocking, painting directly on the model already in Blender | Full Python (`bpy`); painting strokes are impractical to script, but image setup and baking are |
| Krita 5.2+ | GPL | 2D touch-ups on exported PNGs, hand-painted stylised textures, logos and decals | Python API; `krita --export` for file conversion |
| GIMP 3 | GPL | Batch fixes on many PNGs (resize, convert, colour adjust) | Batcher plug-in from the command line (see `art-2d`) |

## Rules for touch-ups

- Edit base colour, roughness, metallic, AO and emission freely in 2D.
- Do not paint on normal maps. Fix normals by fixing the height or the bake, then re-export.
- Keep the same size and bit depth as the export; save as PNG without colour profile changes.
- Keep alpha only where the engine uses it (opacity, smoothness in Unity's metal-smoothness map).

## Blender Texture Paint quick path (no ArmorPaint)

1. In Blender, select the model, switch to the Texture Paint workspace. Check: the model shows
   pink or its current texture.
2. In the Properties > Material, add an Image Texture node with a new image of the asset plan's
   size linked to Base Color. Check: painting a stroke shows on the model.
3. Paint colour blocks per part; save the image (Image > Save As) to
   `art/textures/<asset>/<asset>_basecolor.png`. Check: the file exists.
4. Tell the agent; it runs `map_set_check.py` and renders the contact sheet.
