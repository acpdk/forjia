# Free asset sources

Every source here can be used by an agent with no browser window and no account, except where a
key or the person is noted. Licences change: re-read the asset's page or API record when downloading.

| Source | What | Licence | How an agent gets it |
|---|---|---|---|
| Poly Haven | PBR textures, HDRIs, 3D models | CC0 | API, `fetch_free_assets.py polyhaven` |
| ambientCG | PBR materials, HDRIs, decals, models | CC0 | API, `fetch_free_assets.py ambientcg` |
| Freesound | Sound effects and ambiences | Mixed; filter to CC0 | API with a free key (`FREESOUND_API_KEY`) |
| VCSL, VSCO 2 Community Edition | Recorded instruments, note by note, to play a written score with real sound | CC0 | GitHub: `sgossner/VCSL`, `sgossner/VSCO-2-CE` |
| ESC-50 | 2,000 clips of 5 s from Freesound: animals, weather, bells, crowds, machines | Per clip, in its `LICENSE`: use the ones marked `[CC0]` | GitHub: `karolpiczak/ESC-50`; no key |
| Sketchfab | Models of many authors and styles | Only the ones under CC0 or CC-BY 4.0: credit the author, the page and the licence | `forjia asset search --source sketchfab` with no account; the download needs the token of the person's free account (`forjia services connect sketchfab`). Whoever uploaded the model declared the licence: skip one that shows a known brand or character |
| Kenney | 2D sprites, UI packs, 3D kits, audio | CC0 | A program must not download from kenney.nl: its robots.txt asks programs, and AI agents by name, to stay out of its files (read on 2026-12-29). Many of its packs are in OpenGameArt (`--source opengameart "kenney"`); for another, the person downloads the ZIP from its page |
| Quaternius | Low-poly 3D models and characters | CC0, except the packs under the Quaternius Asset License (its two newest on 2026-11-26: Bestiary - Dungeon Monsters Kit, Characters - Fantasy Races): free in a sold game, but the files may not be redistributed. Read the licence on the pack's page | Direct ZIP download from quaternius.com; 80 of its animated creatures come through `creature_model.py` (`model-sourcing`) |
| KayKit | About 900 low-poly models: characters rigged with 76 to 95 clips each, dungeon, city, medieval, furniture, restaurant, space | CC0 | `fetch_free_assets.py search kaykit` and `get kaykit`; GitHub, no key |
| MakeHuman | Realistic human body, clothes, hair, skins | CC0 | Through `human_model.py` (`model-sourcing`) |
| Open Source 3D Assets | GLB models in a JSON registry (Polygonal Mind collections) | CC0 per collection; read `license` in `projects.json` | `fetch_free_assets.py search registry` and `get registry`; raw GitHub URLs |
| Mesh2Motion | About 340 animation clips: 250 for people, the rest for a fox, horse, bird, dragon, kaiju, snake, spider and shark; auto-rig tool | CC0 animations, MIT code; some of its models are CC-BY, so the script offers clips only | `fetch_free_assets.py search mesh2motion` and `get mesh2motion`; GitHub, no key. The rig tool runs in a browser or a desktop build, so a person uses it |
| game-icons.net | 4,000+ SVG and PNG game icons | CC BY 3.0: credit "Lorc, Delapouite and contributors" | ZIP download from the site; credit in `THIRD_PARTY_NOTICES.md` |
| EmberGen free VDBs | Smoke, fire and explosion simulations | CC0 | Download page; render to a flipbook in Blender for engines without VDB (`vfx`) |
| OpenGameArt | About 4,200 pieces of music, 900 sound effects, 8,100 2D and 2,800 3D works, 1,100 textures | CC0 only through the script; mixed on the site | `fetch_free_assets.py search opengameart --type music` and `get opengameart`: the zuujis-cc0 copies on GitHub, no key. Whoever uploaded the work declared the licence: open its page (`page` in the results) and skip one that uses a known brand, character or song |
| Meta Open Sound | Piano, nylon and steel guitar recorded note by note, with SFZ maps | CC0 | GitHub: `facebookincubator/Meta-open-sound`; clone only the instrument with `git sparse-checkout` |
| Godot Asset Library | Engine add-ons and demos | Mixed, mostly MIT | `forjia setup` for add-ons it lists; others by Git |

## Reusable code

Not only assets: start from free code when it already does the job, and record it in
`docs/assets.csv` (type `other`) and `THIRD_PARTY_NOTICES.md` with its licence. Read the licence
of each file: an MIT or CC0 file may be copied into the game; a GPL file binds the whole game to
the GPL, so read it as a reference only.

| Source | What | Licence |
|---|---|---|
| Godot demo projects (github.com/godotengine/godot-demo-projects) | Official 2D and 3D gameplay and rendering demos | MIT |
| Godot Shaders (godotshaders.com) | Community 2D and 3D shaders | Per shader: CC0, MIT or GPLv3 |
| Clearwater (github.com/Aureliengmz/clearwater) | Single-file WebGL2 water with caustics | MIT |
| Tidewater (github.com/dgreenheck/tidewater) | WebGPU ocean, clouds and sky for three.js | MIT |
| Keijiro's repositories (github.com/keijiro) | Unity VFX Graph and shader experiments | MIT or Unlicense |
| Effekseer (effekseer.github.io) | Particle editor and runtimes for Unity, Unreal, Godot and the web | MIT |

## Needs a person, use only when they agree

These are free but need an account, a window, a large GPU or a very large download, so a one-shot run never waits on
them. Offer them at kickoff; use their output when the person provides it.

| Source | Why not automatic | Licence note |
|---|---|---|
| Mixamo | Adobe account and a browser | Free for games; the raw files may not be redistributed on their own |
| AccuRIG | Desktop app with a window | Freeware; read its terms for the rigged output |
| Sonniss GDC bundle | Many gigabytes, manual download | Royalty-free with no credit; the licence forbids AI training, so never feed it to a model |
| 100STYLE | One 1.5 GB ZIP of BVH motion capture, to retarget in Blender | CC BY 4.0: credit the authors (zenodo.org/record/8127870) |
| NVIDIA SimReady (`nvidia/simready-assets` on Hugging Face) | 506 GB, about 150 MB for each object, in USD with Omniverse materials: convert to GLB, rebuild the materials and shrink the textures | CC BY 4.0: credit NVIDIA. 3,285 realistic industrial, medical, workshop and household objects |
| TRELLIS.2, TripoSG, UniRig, SkinTokens (picture to 3D model, automatic rig) | Download many GB and need a graphics card with 8 to 24 GB, by program: `model-sourcing`, local 3D models | MIT code and models; stores ask for AI content to be declared |

## Rules

- Record every asset in `docs/assets.csv` with source `external`, the licence id, author and
  URL, even CC0, so the release check can prove where it came from.
- Refuse `-NC` (non-commercial) and `-ND` (no derivatives) licences for a game that is sold or
  edited.
- CC-BY and CC-BY-SA need the author in `THIRD_PARTY_NOTICES.md`; CC-BY-SA also asks that
  changed versions keep the same licence, which can bind the game's own art.
- Do not scrape a site that offers no API or direct download; prefer a source that does.

## Freesound

Get a key once at https://freesound.org/apiv2/apply (a free account is needed, so it belongs
to the kickoff, never the middle of a run). The script searches with
`filter=license:"Creative Commons 0"` and downloads the high-quality preview (OGG or MP3),
which token authentication allows; the original file needs OAuth2 and a person's login.

## Poly Haven

Asks clients to send a User-Agent that names them and, for products built on the live API, a
"Powered by Poly Haven" credit. A game that ships downloaded files needs no credit (CC0).
