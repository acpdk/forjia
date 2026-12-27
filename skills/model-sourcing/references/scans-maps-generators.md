# Models from a scan, a map, photos or a generator

Contents: which one, a scan of a real thing, a real place from a map, depth from photos, natural
things from a generator, what they share.

Four optional ways to get a shape that no pack has and that is slow to draw by hand. All give a dense
or rough mesh: a start, not an asset. Nothing in ForjIA needs them. Ask before installing any.

## Which one

| The person has | Use | Runs on |
|---|---|---|
| A 3D scan of a thing they may use (a phone app, a museum file) | MeshLab, below | any computer |
| A real town or street the game must look like | OpenStreetMap, below | any computer |
| Photos of a room or place, to know its proportions | Depth Anything 3, below | NVIDIA card as it comes |
| Need of a realistic rock, plant, shell, coral or piece of furniture | Infinigen, below | any computer; slower without a graphics card |

A scan or a photo needs the right to use what it shows: a sculpture, a branded product or a face has an
owner. Write who gave it in the asset list.

## A scan of a real thing

Scans come with holes, loose crumbs, doubled points and far too many triangles. `pymeshlab`
(MeshLab without its window, GPL, `pip install pymeshlab`) repairs them in a script; on Linux it
also needs the system package `libopengl0`, or loading stops with "Unknown format for load". The GPL
covers the program, not the models that pass through it.

```python
import pymeshlab as ml
m = ml.MeshSet()
m.load_new_mesh('raw.ply')
m.meshing_merge_close_vertices()            # first: many files share no points between triangles
m.meshing_remove_duplicate_faces()
m.meshing_remove_null_faces()
m.meshing_remove_connected_component_by_diameter(mincomponentdiag=ml.PercentageValue(10))
m.meshing_repair_non_manifold_edges()
m.meshing_repair_non_manifold_vertices()
m.meshing_close_holes(maxholesize=400)      # edges of the hole, not a length
m.save_current_mesh('clean.ply')            # the detailed one, to bake from
m.meshing_decimation_quadric_edge_collapse(targetfacenum=budget, preservenormal=True)
m.save_current_mesh('low.obj')
print(m.get_topological_measures())         # number_holes, connected_components_number, boundary_edges
```

- `10` removes every piece smaller than a tenth of the whole: a separate button or tooth goes too.
  Count the pieces before and after, and look.
- The underside of a scan is one large hole. A higher `maxholesize` closes it with a flat, stretched
  patch: right for a base that stands on the ground, wrong for a side that is seen.
- Compare the light mesh with the original: `get_hausdorff_distance` gives the largest and the mean
  distance, in the units of the file. The silhouette suffers first, on thin parts.
- Merging points and cutting triangles spoil the scan's own texture layout. Unwrap the light mesh
  again and bake colour and relief from the original (`blender-uv-bake`).
- Take the light of the room out of the colour texture, or the thing looks wrong at another hour.

## A real place from a map

OpenStreetMap has the outline of buildings, streets, water and trees of most towns. The Overpass
service answers with JSON, with no account; ask for one small area, once, and keep the file:

```text
[out:json][timeout:25];way["building"](south,west,north,east);out geom tags;
```

- To metres, from the centre of the area: east = degrees of longitude x 111,320 x the cosine of the
  latitude, north = degrees of latitude x 111,320. Good for a town, not for a country.
- Height: the tag `height` in metres; without it `building:levels` x the height of a floor. Many
  buildings have neither, so decide what they get and write it down. `building:part` and
  `roof:shape` exist for few.
- The result is plain volumes in the right place. It gives the plan, the widths and the skyline.
  Façades, ground and props are the game's work, and a street that is fun to play often has to be
  wider or shorter than the real one (`level-design`).
- Licence: Open Database License. Show "© OpenStreetMap contributors" where players see it, such as the
  splash screen or the credits, with a link to openstreetmap.org/copyright. A finished model can have
  the game's own licence; a changed copy of the data, if it is given to others, stays open.
- Never take the shapes of Google's 3D maps: its terms do not allow it.
- With Blender open, the person can use the Blosm add-on (GPL), which imports the same data and relief.

## Depth from photos

[Depth Anything 3](https://github.com/ByteDance-Seed/Depth-Anything-3) estimates how far each point of
a photo is, and joins several photos of one place into one cloud of points with the cameras. Use it to
measure the proportions of a real room before a blockout, or to give relief to a painted backdrop. It
is not a clean mesh.

```text
da3 images <folder> --model-dir depth-anything/DA3-BASE --export-format glb --export-dir <out>
```

Always name the model: the default one, and every GIANT, LARGE and NESTED model, forbid commercial use.
`DA3-BASE`, `DA3-SMALL`, `DA3METRIC-LARGE` (one photo, real distances) and `DA3MONO-LARGE` (one photo)
are Apache 2.0.

## Natural things from a generator

[Infinigen](https://github.com/princeton-vl/infinigen) (BSD-3) makes realistic rocks, plants,
corals, shells, creatures and furniture from rules, not from an AI model, so there is nothing to
declare to a store. Each seed gives another one. It needs Python 3.11 exactly and brings its own Blender
module. Install it from a clone of its repository: the package on PyPI lacks the lists it reads.

```text
python -m infinigen_examples.generate_individual_assets -f BoulderFactory -n 1 -D <seed> --render none --export fbx --output_folder <out>
```

- The names for `-f` are the classes in `infinigen/assets/objects/`.
- One boulder came out with 1.04 million triangles and one fern with 1.67 million, each in about 35 s
  with no graphics card. Reduce them as a scan: 4,000 triangles kept that boulder within 0.02 m. For
  leaves do not reduce: draw them on cards (`vegetation-foliage`).
- It writes colour, relief and roughness textures of 1,024 px (`--export_texture_res`). The materials of
  leaves, water and glass lose their translucency.
- Whole landscapes do not fit a game: they are made to be filmed.
- It is realistic by nature. In a game with another style it only gives a shape to work from.

## What they share

After any of them follow "From the result to the game" in [local 3D models](local-3d-models.md): size
in metres, origin, topology for what bends, the game's palette, `forjia review mesh` and a capture.
In the model map a shape from a scan, a town or photos is `"source": "original"`, and one from Infinigen
is `"generated"`; both with the program and the seed in `tool`. In the asset list write the licence
and who gave the scan or the photos.
