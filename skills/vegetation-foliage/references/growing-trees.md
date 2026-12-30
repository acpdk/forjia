# Growing trees

Contents: when, the steps, what a species says, from a real tree to values, forests, detail and
cost, the leaves in a shader, when it looks wrong.

`grow_tree.py` grows a tree before the game runs and writes a normal GLB: the engine needs
nothing special. Buds compete for light, so the crown, the bare inside and the thickness of the
trunk come out by themselves, and no two seeds give the same tree.

## When

Grow a tree when the game needs a species, an age or many different ones that no free bank has.
First look in `free-assets`: a scanned tree is better from a metre away, and worse when twenty
copies of it stand side by side. For low poly or toon trees, leave the pictures out: leaves become
plain kites in `leaves.tint`, and `--detail 0.1` gives few faces.

## The steps

1. **Bark**: `forjia asset search "bark" --type textures`, then `forjia asset download polyhaven
   pine_bark --res 1k`. Use the files `diff`, `nor_gl`, `arm` and `disp`.
2. **Leaves**: ambientCG has scanned leaves (`LeafSet`); `forjia asset download ambientcg
   LeafSet016 --res 2k`. Then `forjia run vegetation-foliage/leaf_sheet.py SCAN_Color.png
   --opacity SCAN_Opacity.png --out art-source/trees/oak.png`, and look at the picture. For a
   conifer, `leaf_sheet.py --needles 0.2 --out art-source/trees/needles.png` draws the sprigs:
   narrow ones read as needles from far, wide ones as the leaves of a maple.
3. **Species**: copy the nearest of `assets/trees/` to `art-source/trees/`, put the paths in
   `bark` and `leaves.sheet`, and change what makes the species different.
4. **Grow**: `forjia run vegetation-foliage/grow_tree.py art-source/trees/oak.json
   --out art/oak.glb --seed 7 --detail 1,0.35,0.1`. The answer has `height_m`, `crown_radius_m`
   and `trunk_m` of each tree, for the scatter rules and the collision of the trunk. Try three or four seeds with `--dry-run` for
   the measures, and look at each in the engine.
5. **Look** from 3 m, 30 m and 130 m, next to a person, and change one or two values at a time.

## What a species says

Only what differs from the defaults has to be written; the script refuses a name it does not know
and lists the right ones. Metres and degrees.

| `grow` | What it does |
|---|---|
| `height`, `years` | Growth stops at the first one reached. |
| `vigour` | Growth that light gives: more, denser and faster. |
| `lead_young`, `lead_old` | Share the main axis keeps when young and when tall. Over 0.6 a pole with side branches, under 0.5 the trunk splits into a round crown. |
| `angle` | Between a branch and what it leaves: 30 a poplar, 50 a maple, 70 an oak, 80 a fir. |
| `buds`, `whorl` | Side buds of each node (1 alternate, 2 opposite), and more at the end of each year. |
| `trunk_buds` | The same as `buds`, on the trunk between two whorls: 0 leaves gaps between tiers of branches. |
| `uneven` | Some branches of the trunk grow much stronger than others: 0.25 a fir, 0.45 an old pine. |
| `flat` | 1 keeps branches level, like a fir. |
| `to_light`, `up`, `up_side` | Turning to the light; how much the trunk and the branches go up. |
| `wiggle` | Crooked: 0.05 a birch, 0.35 an old oak. |
| `shade`, `shade_fade` | How dark the crown is under itself. |
| `dies_below`, `patience` | Light under which a branch dies, and the years it is given. Higher, a more open crown. |
| `bare_trunk`, `widest` | Height without branches; distance from the trunk to the edge. |
| `step`, `longest`, `side_step` | Length of a node, nodes in a year, and length of side nodes against the trunk's. |
| `twig`, `pipe` | Radius of the thinnest twigs; lower `pipe`, thicker trunk (2 to 3 in real trees). |
| `sag` | Bending under its weight. |
| `broken` | 1, a dead tree that lost most branches. |

| `wood` | What it does |
|---|---|
| `roots`, `flare` | Roots that show, and how much the foot opens. |
| `gnarl`, `bump`, `scars` | Ridges of an old trunk, unevenness, marks of dead branches. |
| `relief_m`, `thick` | Metres that the bark comes out, and the radius from which it does. |
| `thinnest`, `dark` | Branches not drawn because needles hide them; darkness inside the crown. |

| `leaves` | What it does |
|---|---|
| `sheet`, `cutoff` | The JSON of `leaf_sheet.py`; the alpha under which a pixel is cut. |
| `size`, `per_node`, `years` | Length, how many on a node, and age of the twigs that have them. |
| `angle`, `droop`, `curl`, `messy` | How they open, hang, bend and differ. |
| `crossed` | Two cards for each sprig: needles. |
| `soft`, `light_height` | Light on the crown as one round shape, and the height it faces away from. |
| `dark`, `vary`, `tint` | Darkness inside, change of colour, and the colour without a picture. |

`bark` has `tile_m` (metres one repeat covers), `colour`, `normal`, `rough`, `height` and `tint`.

## From a real tree to values

Look at a photograph and answer, in this order: does one trunk reach the top (`lead_*`)? At which
angle do branches leave (`angle`, `up_side`)? Is the crown a cone, a ball or a vase (`lead_old`,
`widest`, `to_light`)? Where does it start (`bare_trunk`)? Can you see through it (`dies_below`,
`leaves.per_node`)? Are the branches straight (`wiggle`)? Only then the bark and the leaves.

A pine from `conifer.json`: `angle` 80, `flat` 0.35, `up_side` 0.05, `uneven` 0.45, `whorl` 3, and in
`leaves` `size` 0.3, `per_node` 2, `angle` 50, `messy` 1, `years` 3.

## Forests

`"stand": [[0, 0], [3.5, 1], [-2, 4]]` grows those trees together, one GLB each: they lean apart,
the ones inside get tall and bare, those of the edge keep their low branches. Each GLB has its foot
at the origin, and `place` in the answer says where it goes. For a wood, one stand of six turned
and repeated is enough (common practice); keep the trees of its edge at the edge.

## Detail and cost

`--detail` gives the same tree with fewer sides, fewer rings and fewer but larger leaves, so its
outline stays. Measured on one CPU core with the examples of `assets/trees/`: 1 to 15 seconds for
each tree; 88,000 triangles for the city tree and 487,000 for the oak at detail 1, and
17,000 and 112,000 at 0.35. Whole trees are for standing next to; put the numbers of each detail in
`lods` of `docs/foliage.json`.

The relief of the bark is real geometry up to `thick`, so a whole tree also works where the engine
has no parallax. With an engine that reduces meshes by itself (Nanite), give it detail 1.

## The leaves in a shader

Two-sided, alpha test at `cutoff`, light that goes through (subsurface), and wind by height and by
distance to the trunk. The vertex colour already has the shade of the crown: multiply, do not use
it as a wind weight. Pictures with holes lose leaves in their small sizes: keep the coverage of
each mip (Unity "Preserve Coverage", Unreal "Scale Mips for Alpha Coverage"), or the crown thins
out from far.

## When it looks wrong

| Seen | Change |
|---|---|
| A bush with no trunk | `lead_young` up, `bare_trunk` |
| A broom: all branches go up | `angle` up, `up_side` down |
| Bald, thin crown | `dies_below` down, `vigour` or `leaves.per_node` up |
| A solid ball of leaves | `dies_below` up, `leaves.years` down |
| Thin trunk for its crown | `pipe` down by 0.1 |
| It stopped at `most_nodes` | `dies_below` or `step` up, `height` down |
| A conifer like a solid cone | `trunk_buds` 0, `longest` and `uneven` up, narrower sprigs |
| Dark or grey leaves | `--tint` of the sheet, `leaves.dark` down |
| Leaves upside down | `--turn 180` in `leaf_sheet.py` |
