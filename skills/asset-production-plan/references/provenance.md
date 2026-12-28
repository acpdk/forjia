# Provenance and licences

Contents: before a file enters; licences; works of others; AI-generated assets; commissions.

Not legal advice: when a licence is unclear, the asset is not used until the person has asked
someone qualified.

## Before an external file enters the project

1. Find the licence on the page where the asset is offered, not on a re-upload or aggregator.
2. Record in `docs/assets.csv`: `source=external`, `licence` (SPDX id: `CC0-1.0`, `CC-BY-4.0`,
   `CC-BY-SA-4.0`, `OFL-1.1`, `MIT`...; `store-licence` for marketplaces; `commissioned` for paid
   work with a contract), `author`, `url`.
3. Save proof in `docs/licences/A-NNN.*`: the licence text or a capture of the page showing it,
   the receipt for purchases, the contract for commissions. The check asks for it for every
   licence that is not a known open one.
4. Credit attribution licences in `THIRD_PARTY_NOTICES.md` as the licence asks (Creative Commons:
   title, author, source, licence, and whether it was changed).

## Licence quick reference

| Licence | Commercial use | Credit | Changes | Notes |
|---|---|---|---|---|
| CC0-1.0 | yes | not required (nice to give) | yes | Preferred |
| CC-BY-4.0 | yes | required | yes, say so | Most common for free assets |
| CC-BY-SA-4.0 | yes | required | yes, changed asset under CC-BY-SA | Applies to the asset, not the whole game; keep the changed asset's source available as the licence asks |
| Any `-NC` | no | — | — | Never in a sold game |
| Any `-ND` | depends | required | no changes at all | Even resizing or recolouring may count as a change |
| OFL-1.1 (fonts) | yes | keep the licence with the font | yes, renamed if a Reserved Font Name exists | Do not sell the font on its own |
| Store licence | per EULA | per EULA | per EULA | Usually no redistribution of source files |

## Works of others

A licence covers only what its giver owns, and making the file yourself does not make its content
yours: only the owner of a work may adapt it or allow an adaptation (US Copyright Office,
Circular 14). It does not matter whether the copy was modelled, drawn, played or generated.

| Do not use without written permission | What is free to use |
|---|---|
| Files taken out of another game, film, video, stream or site, also as a base to edit or trace | Looking at them to learn proportions, light or timing, then making your own |
| A recognisable character, creature, vehicle, costume or place of another work, also renamed or recoloured | The role it plays: its function, a common archetype, a genre's conventions |
| Text, dialogue, lyrics, a map or a level layout copied from another work | The idea of a game and its way of playing (US Copyright Office, Games); patents are `patent-check` |
| A song, also played again or as a cover: the composition and the recording are two works (Circular 56A), so an old tune may be free and its recording not | Your own tune, or a public-domain composition performed for the game or in a CC0 recording |
| Logos, brand names, product designs and real teams | Invented brands with their own name and shape |
| The face, name or voice of a real person | An invented person; voices: `voice-and-dialogue-audio` |

- **The uploader may not be the owner.** CC0 gives no trademark rights and does not promise that the
  rights of other people in the work were cleared (CC0 1.0, section 4). Skip a download that shows a known
  character, brand or song, whatever licence its page gives.
- **Reference captures** stay in `docs/style-references/`, out of the build and out of a public
  repository. A capture is never a texture, a sprite, a tracing base or the input of an image,
  model or music generator, unless the project has the rights to it.
- **The person asks for a known character, brand or song.** Say in one sentence that it needs its owner's
  permission and ask the card. In a one-shot run make our own version and list it in the
  report. A free fan game needs the permission too; if the owner publishes rules for fans, save
  them as the proof and follow them.
- **Found late:** replace the asset, mark its row `cut` and remove the file from the game and from every build.
  Steam's rules do not allow content the publisher has no rights to.

## AI-generated assets

- Record `source=ai-generated`, `ai_tool` (tool, model and version), and save the tool's terms of
  use at the time of generation.
- Copyright protection for purely AI-generated material is limited in some jurisdictions (see the
  US Copyright Office's reports); human editing and arrangement are protected more clearly.
  Record how much was edited by hand in `notes`.
- Some stores ask developers to disclose AI-generated content (Steam's content survey does);
  `release-checklist` collects these rows for the store pages.
- Never name a living artist, a game, a character, a brand or a song in a prompt: describe visible or
  audible traits. Look at the result: when it resembles a known work, throw it away.

## Commissions

Written agreement stating who owns the result or what licence the game gets, delivered source
files, and credit wishes. Save it under `docs/licences/`.
