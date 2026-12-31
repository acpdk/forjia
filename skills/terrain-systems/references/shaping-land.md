# Shaping land

Contents: when, the steps, what a land says, from a real place to values, the maps, stones, cost,
when it looks wrong.

`shape_land.py` ages a land under the rain before the game runs. Noise alone gives hills that no
water ever touched; here valleys join down to the border, hard layers stay as cliffs, loose earth
gathers at their feet and waves cut the coast. The result is a normal heightmap, maps and GLB.

## When

For natural ground from a square of 100 m to 4 km that no generator (Gaea, World Machine) makes for
the game. Not for flat floors, cities, or cartoon ground, where a few smooth shapes read better.
It has one height per place: caves and overhangs are meshes on top.

## The steps

1. Copy the nearest of `assets/lands/` (mountain, desert, forest, coast) to `art-source/terrain/`.
2. Draw the level in `shape.sketch`: rows from north to south, columns from west to east, in metres.
   Put the peaks, the pass, the plain where the fight happens and the sea where the level needs them.
3. Try: `forjia run terrain-systems/shape_land.py art-source/terrain/land.json --out art/land
   --cells 256 --mesh 256`. Look at it in the engine, change one or two values, and try other seeds.
4. Write the good one with `--cells 1024`, or 2048 for the size of a big level.
5. Flatten what the game needs flat (roads, buildings) in the engine, after the rain.
6. Plants: `place_plants.py` of `vegetation-foliage` reads the same folder.

## What a land says

Only what differs from the defaults has to be written; the script refuses a name it does not know
and lists the right ones. Metres. `size_m` is the side of the land, and its middle is the origin.

| `shape` | What it does |
|---|---|
| `sketch` | The heights of the level, 2 to 65 rows and columns, joined by curves. |
| `bend_m`, `bend_size_m` | How far coasts and slopes wander from the sketch, and in waves of which size. |
| `hills` | A list, each with `height_m`, `size_m`, `octaves` (small shapes over the big ones), `ridged` (crests), `sharp` (over 1, wide valleys and thin tops) and `between_m`: the heights of the sketch with none and with all of them. |
| `mesas` | A list of flat tops: `height_m`, `size_m`, `share` of the land, `softness` of the edge, `between_m`. |
| `starts` | Share of the height there at the start; the rest rises while it rains. Low for young mountains. |
| `edge` | Height of the border against the sketch: rivers go out through it. Low lets them dig deep. |

| `rock` | What it does |
|---|---|
| `layer_m`, `tilt` | Thickness of the layers and how much they lean. |
| `contrast` | Between hard and soft layers: 0 none, 1 steps on the slopes, 3 cliffs with shelves. |
| `stands` | Slope that rock holds, as rise over run: 1 crumbles, 1.8 stands as walls. |

| `water` | What it does |
|---|---|
| `rain`, `age` | How hard it digs and for how long. |
| `power` | How much more a big river digs than a small one. Higher, fewer and deeper valleys. |
| `carries` | Earth that water can carry: low fills the valleys with flat ground. |
| `drops` | Single drops that leave gullies and fans. |
| `lift` | How much the land rises while it is dug: high, tall and steep. |
| `sea_m`, `waves_m` | Height of the sea, and metres that the waves eat of an open shore. |

| `ground` | What it does |
|---|---|
| `soil_slope` | Slope that loose earth holds: 0.6 sand, 0.7 stones. |
| `creep` | Rounds the hills: 0.02 a desert, 0.5 old green hills. |
| `dry` | 1 when plants live only along the rivers, 0 when they live everywhere. |

`colours` has `rock`, `earth`, `green` and `loose`, for a first look without textures. They are
linear, as light works, so darker than in a picture editor: grass is about [0.08, 0.12, 0.04].

## From a real place to values

Look at a photograph and answer in this order: are the tops thin or round (`ridged`, `creep`)? Are
there cliffs in bands (`contrast`, `layer_m`)? Do the bands lean (`tilt`)? Are the valleys narrow or
flat (`carries`, `edge`)? Where does the loose earth start (`soil_slope`)?

## The maps

`height.png` goes from `low_m` to `high_m` of `land.json`. `cover.png` weighs the material layers:
red rock, green ground where plants grow, blue loose stones and sand, and what is left is earth.
The GLB has the same map in its UVs, from 0 to 1 over the whole land; put the textures by the place
in the world, and rock from its three sides. `land.npz` has every map as numbers for Python:

| Map | Unit |
|---|---|
| `height`, `soil` | Metres; `soil` is how thick the loose earth is |
| `slope` | Rise over run: 1 is 45 degrees |
| `sun` | Share of the sun of a day, about 1 on open flat ground; the south is +z |
| `wet` | Place among all the cells, from the driest, 0, to the wettest, 1 |
| `stream` | 1 where a stream runs |
| `rock`, `green`, `loose` | The weights of `cover.png` |
| `shore` | Metres to the sea, up to 80; only with a sea |

## Stones

From the eyes of a person, ground without stones looks painted, whatever its texture. Put them where
the maps say: round ones where `stream` is high and at the edge of the sea, angular ones within some
10 m below `rock`, in patches, and few elsewhere. For each metre-wide block put hundreds of small
ones (common practice), sunk a tenth in the ground, with the colour of the rock of the land.

## Cost

On one core of a cloud computer, 1024 cells take about a minute, 512 about 20 seconds and 256 about
5. It is done once, before the game runs. At 1024 cells, `height.png` has 1 to 2 MB and a GLB of 1024
squares has 62 MB, so prefer the terrain of the engine when it has one: ForjIA Engine reads
`height.png` as a `land`. For an engine without terrain, make tiles: `--mesh 512 --tiles 2` for far
ground and more only where the player walks.

## When it looks wrong

| Seen | Change |
|---|---|
| Dunes or bumps without valleys | `age` or `rain` up |
| Everything is a needle | `lift` down, `stands` down, `creep` up |
| Valleys all alike | More `sketch` and `bend_m`: water only follows what it finds |
| Stairs on every slope | `contrast` down, `tilt` up |
| Smooth walls close to the player | More `--mesh`, rock texture from three sides, and stones |
| Coast like a cut cake | `bend_m` up, `waves_m` near the height of the cliffs |
| The level lost its plain | Lower `starts` and `hills` with `between_m`, or flatten it after |
