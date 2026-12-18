# Free asset sources

Every source here can be used by an agent with no browser window and no account, except where a
free API key is noted. Licences change: re-read the asset's page or API record when downloading.

| Source | What | Licence | How an agent gets it |
|---|---|---|---|
| Poly Haven | PBR textures, HDRIs, 3D models | CC0 | API, `fetch_free_assets.py polyhaven` |
| ambientCG | PBR materials, HDRIs, decals, models | CC0 | API, `fetch_free_assets.py ambientcg` |
| Freesound | Sound effects and ambiences | Mixed; filter to CC0 | API with a free key (`FREESOUND_API_KEY`) |
| Kenney | 2D sprites, UI packs, 3D kits, audio | CC0 | Direct ZIP download from each pack page on kenney.nl |
| Quaternius | Low-poly 3D models and characters | CC0 | Direct ZIP download from quaternius.com |
| OpenGameArt | 2D, 3D, music, sound | Mixed per asset | Only assets marked CC0; read the licence field on the page |
| Godot Asset Library | Engine add-ons and demos | Mixed, mostly MIT | `forjia setup` for add-ons it lists; others by Git |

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
