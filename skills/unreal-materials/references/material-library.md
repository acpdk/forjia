# Material library

Contents: master plan · stats export to materials.csv · Custom node HLSL · post-process and
decals · mobile and quality tiers · Nanite notes.

## Master plan

| Master | Domain and blend | Parameters (examples) | Notes |
|---|---|---|---|
| `M_Surface_Master` | Surface, opaque | Base colour tint, packed ORM texture, normal strength, triplanar toggle (static) | Most props and architecture |
| `M_Foliage_Master` | Surface, masked, two-sided foliage | Wind strength (from the collection), subsurface colour | Limit WPO distance on Nanite |
| `M_Character_Master` | Surface, opaque | Skin or cloth switch (static), rim strength | Toon: unlit with the collection's light |
| `M_Water_Master` | Surface, Single Layer Water | Absorption, scattering, wave normal maps | Waves from `water-shaders` |
| `M_Post_Outline` | Post Process, before tonemapping | Line width in pixels, depth and normal thresholds | Masks by Custom Depth stencil |
| `M_Decal_Master` | Deferred Decal | Opacity, normal blend | DBuffer decals with Lumen |

Name instances `MI_<Asset>_<Variant>` and keep them in the asset's folder
(`asset-conventions`).

## Stats export to materials.csv

Run in the editor's Python (through `engine-unreal`'s editor script command):

```python
import csv
import unreal

rows = []
registry = unreal.AssetRegistryHelpers.get_asset_registry()
for data in registry.get_assets_by_path("/Game/Materials", recursive=True):
    asset = data.get_asset()
    if isinstance(asset, unreal.Material):
        stats = unreal.MaterialEditingLibrary.get_statistics(asset)
        rows.append({
            "material": asset.get_name(), "parent": "",
            "blend": asset.get_editor_property("blend_mode").name.replace("BLEND_", "").lower(),
            "device": "pc",
            "ps_instructions": stats.num_pixel_shader_instructions,
            "vs_instructions": stats.num_vertex_shader_instructions,
            "samplers": stats.num_samplers,
            "shared_samplers": "no", "static_switches": "", "placed": "",
        })
if not rows:
    raise RuntimeError("no materials under /Game/Materials")
with open(unreal.Paths.project_saved_dir() + "materials.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
```

The statistics are for the editor's current shader platform. Fill `device` rows for phones
from the Platform Stats window (Window > Platform Stats in the material editor), and fill
`static_switches`, `shared_samplers` and `placed` from the material graph and the level. The
blend names map as: opaque, masked, translucent, additive; other blend modes need a budget row
of their own.

## Custom node HLSL

A Custom expression's inputs become function parameters; the code is the function body.
Toon step on a light vector from a Material Parameter Collection:

```hlsl
// Inputs: N (float3, world normal), L (float3, to light), Ramp (Texture2D), RampSampler
float ndl = saturate(dot(normalize(N), normalize(L)));
return Texture2DSample(Ramp, RampSampler, float2(ndl, 0.5)).r;
```

A loop (raymarching) goes in a Custom node with Output Type set and every value it reads
passed as an input; scene textures are not reachable by name inside it, so pass
`SceneDepth` in. Keep the step cap a constant or an input from the settings file of
`raymarching-sdf`.

## Post-process and decals

- Post-process materials pick a Blendable Location: before tonemapping for effects that
  should be graded (outlines, toon on the lit scene), after for UI-like overlays.
- Mask objects with Custom Depth and a stencil value (Render CustomDepth Pass on the
  component); read `SceneTexture:CustomStencil` in the material.
- Post-process volume: add the material to Blendables with weight 1; unbound volumes affect
  the whole level.
- Decals: DBuffer decals keep working with Lumen and the forward renderer; keep decal
  materials to colour, normal and roughness.

## Mobile and quality tiers

- `Quality Switch` node: Low, Medium, High, Epic inputs; the project's material quality level
  per device profile picks one.
- `Feature Level Switch`: separate graphs for the mobile renderer (ES3.1 or Vulkan mobile)
  and SM5/SM6.
- Fully Rough and no clear coat on mobile variants; fewer texture samples; no translucency
  stacking.

## Nanite notes

- Nanite supports opaque and masked materials, World Position Offset and Pixel Depth Offset,
  but masked materials and WPO cost more in Nanite's shading; use World Position Offset
  Disable Distance on foliage.
- Translucent materials do not render through Nanite; meshes that need them use the regular
  path.
