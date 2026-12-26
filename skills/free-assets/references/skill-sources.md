# Sources of free-assets

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Poly Haven API (base URL, `/assets`, `/info/{id}`, `/files/{id}`, CC0, credit "Powered by
  Poly Haven" when building on the live API): https://github.com/Poly-Haven/Public-API and
  https://api.polyhaven.com/api-docs/swagger.json
- ambientCG API v3 (`/api/v3/assets`, `q`, `type`, `include=downloads`):
  https://docs.ambientcg.com/api/v3/assets/
- Freesound API (`/apiv2/search/`, filterable `license` with value "Creative Commons 0",
  `fields`, page size up to 150, `preview-hq-ogg`/`preview-hq-mp3`, OAuth2 only for the
  original download): https://freesound.org/docs/api/resources_apiv2.html
- Open Source 3D Assets registry (`data/projects.json` with a licence per collection,
  `data/assets/<id>.json` with `model_file_url`, raw GitHub URLs, CC0 metadata):
  https://github.com/ToxSam/open-source-3D-assets (AGENTS.md and README), fetched live on
  2026-12-20.
- KayKit (CC0 in the LICENSE.txt of each repository; ten repositories, last changed in 2023 and
  2024): https://github.com/KayKit-Game-Assets. `assets/kaykit-index.json` lists the `.gltf` and
  `.glb` files of each at the commit it names, read on 2026-12-26; clip counts come from the
  character files.
- OpenGameArt copies (CC0 entries only; topic pages in `cc0-catalog`, `MANIFEST.tsv` and
  `README.md` with title and author in each repository): https://github.com/zuujis-cc0/cc0-mirror,
  read on 2026-12-26. Not made by OpenGameArt.
- Meta Open Sound: https://github.com/facebookincubator/Meta-open-sound
- Quaternius Asset License (updated 2026-08-28): https://quaternius.com/license.html; the packs
  under it: https://vibegamer.io/blog/free-low-poly-3d-models (2026-11-26)
- 100STYLE: https://zenodo.org/record/8127870
- NVIDIA SimReady: https://huggingface.co/datasets/nvidia/simready-assets
- Creative Commons CC0 1.0: https://creativecommons.org/publicdomain/zero/1.0/
- KayKit and OpenGameArt: searched and downloaded live on 2026-12-26.
- The other APIs, last verified: 2026-12-18 (documentation only; the live APIs were not reachable from the
  authoring machine, so the scripts are tested against recorded responses).
