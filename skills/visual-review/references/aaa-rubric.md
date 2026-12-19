# AAA rubric

Contents: how to score · the scale · anchors per dimension · writing scores · reporting the gap.

Used when the review runs with `--target aaa` (the brief's `visual_target` is `aaa`). The target
itself, its six reference scenes and the rules per pillar are in `art-style-profiles`'
`aaa-target.md` reference; read it once before the first sheet.

## How to score

- Score each capture against the target, never against the previous build or other games
  of the same budget. A tidy indie scene is a 2, however clean it is.
- Score what the frame shows, not what the task report says was built.
- When unsure between two scores, take the lower one and write why in `gap`.
- `n/a` only when the dimension cannot appear (no sky in an interior, no plants in a space
  station), with the reason in `evidence`; at most two per capture.

## The scale

| Score | Meaning |
|---|---|
| 0 | Absent: the pillar is missing or broken (grey boxes, no fog, untextured floor). |
| 1 | Prototype: present but basic (one tiled material, flat fog colour, sparse props). |
| 2 | Competent indie: deliberate and consistent, but a player would not mistake it for a big-studio frame. |
| 3 | Close to the target: holds up in a still next to the reference scenes, with one or two visible shortcuts. |
| 4 | Matches the target: nothing in the frame gives away a smaller production. |

## Anchors per dimension

| Dimension | 1 looks like | 2 looks like | 4 looks like |
|---|---|---|---|
| `detail` | a few props on a clean floor, the same crate repeated | props in groups, some decals, empty patches remain | every surface dressed with debris, wear and story; three layers; no repeat visible |
| `materials` | one material per object, uniform roughness, plastic sheen | PBR maps present, some wear, uniform across copies | roughness varies at two scales, grime in cavities, edge wear, wet/moss/snow layers |
| `atmosphere` | no fog or a flat colour fog, ambient light only | height fog and a clear key, no shafts, flat distance | shafts through gaps, aerial perspective, warm practicals against cool ambient, contact shadows |
| `vegetation` | scattered single plants, no wind | ground cover and trees, one tint, little layering | four layers, plants growing into ruins and paths, wind, colour variation |
| `sky` | gradient or static photo unrelated to the light | cloud layer that matches the sun | volumetric clouds with lit edges and gaps, sky colour driving fog and fill, weather agreeing with the ground |
| `depth` | the world stops at a fog wall, no scale cue | a far layer and a landmark, little overlap | near frame, dressed middle, landmark, leading lines, scale cues, full distance |
| `wet-particles` | no particles, dry everything | some ambient particles or a wet surface, reflections break when the camera turns | wet ground with stable reflections, lit ambient particles, gameplay particles touching the world |
| `composition` | subject centred, no framing, HUD clutter | rule of thirds, a clear goal | film framing: foreground frame, leading lines, the goal as the strongest contrast, a lens like a camera |

3 sits between the 2 and 4 columns: most of the 4 column, with one or two shortcuts named in `gap`.

## Writing scores

```json
"target": {
  "name": "aaa",
  "measured": {"edge_share": 0.14, "value_spread": 0.61},
  "scores": {
    "detail": {"score": 2, "evidence": "rubble at the gate, crates near the wall",
               "gap": "left third is a bare wall; no debris on the path; one crate model repeated"},
    "sky": {"score": 3, "evidence": "layered clouds lit from the low sun",
            "gap": "clouds do not move; no light breaking through gaps"},
    "vegetation": {"score": "n/a", "evidence": "interior of the keep, no plants possible"}
  }
}
```

`forjia review visual-verdict` fails when a score is missing, a score under 4 has no `gap`, or
`detail` or `atmosphere` is scored 3 or 4 while the measures are under the reference band. A low
score does not fail the review: the target is a goal, and the verdict reports the percent
reached and the three widest gaps.

## Reporting the gap

Write the result in plain words for the person: "This level reaches about 40 % of the AAA
target. Closest: sky and composition. Farthest: vegetation, materials, detail. To close
vegetation: ..." Never round up, never call a 2 "almost AAA", and keep the same captures, camera
and seed between rounds so the percent can be compared.
