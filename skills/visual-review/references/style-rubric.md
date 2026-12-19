# Style rubric

Contents: which target · how to score · the person's references · writing scores · reporting.

Used when the review runs with `--target FAMILY`, one of the style families of
`art-style-profiles`. Each family's target, its six pillars and what a 2 and a 4 look like are
in that skill's `style-targets.md` reference; read the family's section once before the first
sheet. For `--target aaa` use the AAA rubric instead.

## Which target

The brief's `visual_target` when set (`aaa`), else its `style_family`. A mix of families is
scored against the base family; the trait taken from the second family is judged under `style`
in the four rubric items.

## How to score

- The same scale as the AAA rubric: 0 absent, 1 prototype, 2 competent indie, 3 close to the
  target with one or two shortcuts, 4 matches the target.
- Score against the target's "4 looks like" column and the person's references, never against
  the previous build or other games of the same budget.
- Score what the frame shows. When unsure between two scores, take the lower one and say why in
  `gap`.
- `n/a` only when the pillar cannot appear in the frame (no animation in a still menu, no fog in
  a flat puzzle screen), with the reason in `evidence`; at most two per capture.
- Judge the style's own idea of quality: a 4 in pixel art is a clean grid and deliberate
  clusters, not more detail; a 4 in silhouette is restraint, not density.

## The person's references

When `review.json` has `target.references`, the person gave captures of the look they want
(`docs/style-references/`). Open them once, next to the art direction's words for each.
Score the traits they share (palette, contrast, line, light, density), never their characters,
places or HUD. Their measured band replaces the default caps; the verdict enforces it.

## Writing scores

```json
"target": {
  "name": "pixel-art",
  "measured": {"edge_share": 0.09, "value_spread": 0.52, "mean_saturation": 0.41,
               "colours": 28, "grid_scale": 4},
  "scores": {
    "grid": {"score": 4, "evidence": "every edge on the 4x grid, HUD included"},
    "animation": {"score": 2, "evidence": "walk of 6 frames, attack of 2",
                  "gap": "no anticipation or smear on the attack; hair does not move"},
    "depth": {"score": "n/a", "evidence": "single-screen menu, no background layers"}
  }
}
```

`forjia review visual-verdict` fails when a score is missing, a score under 4 has no `gap`, or
a capped pillar is scored 3 or 4 while its measure misses the threshold.

## Reporting

As for AAA: the percent of the target per capture and overall, the closest and farthest
pillars, and what would close the three widest gaps, in plain words. Keep captures, camera and
seed the same between rounds so the percent can be compared.
