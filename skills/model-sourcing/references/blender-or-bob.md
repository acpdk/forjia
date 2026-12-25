# Blender or Bob

Decide per asset, by what the finished file must hold, and take the first row that applies. A game
may use both. The table says which tool can do the job, never what to make.

| The asset needs | Use | Why |
|---|---|---|
| A realistic person or animal | `human_model.py`, `creature_model.py` (step 2.3) | Neither tool gives anatomy by itself |
| A change to an existing model that has textures, a rig or clips (every reworked CC0 one) | Blender | Bob loads only shapes and plain colours |
| Baked normal or occlusion maps, painted or procedural textures, trim sheets | Blender | Bob has no baking, and its patterns stay in its own renderer |
| Clips made for this game, weights corrected by hand, face shapes for speech | Blender | Bob's weights are automatic; its own clips cover walk, run, idle, jump, turn, wave and attack |
| Leaf cards, hair cards, cloth or anything of one open layer; scattering with Geometry Nodes | Blender | Every Bob surface is a closed solid: the leaves of one tree took 36,000 triangles in Bob and 4,600 in Blender |
| Exact solids: machines, weapons, furniture, architecture, kit pieces, with holes, bevels and moving parts | Bob | Shorter script, built in well under a second, and every part is checked as a closed solid |
| Many sizes of one part, or a quick base mesh to continue in Blender | Bob | One script with `--set`; `glb_to_blend.py` hands it over |
| A simple plain-colour character with standard moves | Bob | Skeleton, weights and clips from one script |
| None of these rows | The one installed; Blender when both are | Blender is the mature tool and the rest of the pipeline reads `.blend` |

- Only one is installed: use it for every row it can do. Do not install the other for one asset
  that the installed one or the generators can also make.
- Neither is installed: with `allowed.install_tools`, install the one that more rows of the asset
  list need; without it, go on to the generators.
- Bob's first release is from December 2026. When a build fails twice for a reason that is not in
  your script, make that asset in Blender and record it in `tried`.
