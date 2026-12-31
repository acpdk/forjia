# Placing plants

Contents: when, the steps, what a species says, putting them in the engine, when it looks wrong.

`place_plants.py` lets plants live on a land of `shape_land.py` (`terrain-systems`) for some
centuries: seeds fall near their parents, tall plants shade small ones, and those in a bad place die.
So the wood is dense by the water, stops at cliffs and heights, and has bushes at its edge, without
painting anything.

## When

For natural ground seen from the eyes of a person. Scattering by noise and slope is enough for
grass, for ground seen from far, and for dry shores where few plants live. Gardens, crops and planted
streets are placed by rows.

## The steps

1. Copy the nearest of `assets/plants/` to `art-source/plants/` and keep 3 to 6 species.
2. Put in each `height_m` and `crown_radius_m` of its model, as `grow_tree.py` answers them or
   `forjia asset check` measures them, and its files in `models`.
3. `forjia run vegetation-foliage/place_plants.py art-source/plants/wood.json --land art/land --out
   art/plants.json`. The answer counts each species, and says which one does not live there.
4. Put them in the engine and look from the eyes of the player.
5. Grass and ferns: only around the camera, in the engine, with the maps of the land: ferns where
   `wet` is high under the crowns, grass where `green` is high and no crown is above.

## What a species says

| Value | What it does |
|---|---|
| `height_m`, `crown_radius_m` | Of the full plant: who shades whom. Needed. |
| `water`, `water_range` | Where it lives best, from the driest place, 0, to the wettest, 1, and how far from it. |
| `shade` | 0 dies under a tree, 1 does not mind. |
| `steepest`, `highest_m` | Slope (1 is 45 degrees) and height over which it does not live. |
| `on_rock`, `on_loose` | Share of its luck on bare rock and on loose stones or sand. |
| `shore_m` | Metres from the sea that salt keeps it away, up to 80. |
| `grown_years`, `lives_years`, `seeds_m` | Years to grow, to live, and how far its seeds fall. Without them, they come from the height. |
| `vary`, `lean` | Change of size, and degrees that it leans. |
| `models` | Files; each plant gets one of them. |

## Putting them in the engine

Each plant has `place` with y on the ground, `turn` around the vertical and `lean` around x, both in
degrees, and `scale` against `height_m`. `health` is low in the shade and in dry places: use it to
make leaves yellower. Sink trunks a little on slopes. The file goes from the biggest to the smallest,
so its first part is enough for far away or for a weak device.

A square kilometre of wood has some 15,000 plants, and the file has the 8,000 biggest unless `--most`
or `--area` says otherwise. ForjIA Engine draws up to 200,000 in a scene as `copies` of a few entities:

- One list for each model, in a folder below `scenes/`, with `[x, y, z, turn, scale]` for each plant:
  its `place`, `turn` and `scale`. `lean` and `health` have no place there.
- One entity for each list, at `[0, 0, 0]` when the land is centred there, with the `size` of the
  model at its `height_m`.
- Copies are only drawn. A trunk that stops the player, or a plant that something moves or breaks, is
  an entity of its own and leaves the list.

## When it looks wrong

| Seen | Change |
|---|---|
| One species everywhere | Lower its `water_range` or `shade`; move the others' `water` away |
| A lawn of equal trees | `vary` up, `lives_years` down |
| Bare slopes that should be green | `steepest` and `on_rock` up |
| Trees in the river | None grow where `stream` is 1: check that the land has `stream` there |
