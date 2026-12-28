# Search and read patents

Contents: the file; words for a search; where to search; reading a claim; status; countries; what a
search cannot see.

## The file

`docs/patents.json` holds `features`, a list of rows:

| Field | What to write |
|---|---|
| `id` | the id in `docs/mechanics.json`, or a short name for a technique |
| `kind` | `mechanic`, `interface`, `technique`, `format` or `hardware` |
| `what` | the mechanism in general words: what the player does, what the game decides, what changes |
| `searched` | one entry per search: `where`, `query`, `date` (YYYY-MM-DD) |
| `unsearched` | only without web access: the reason |
| `found` | the near patents; an empty list when there is none |
| `decision` | `clear`, `changed`, `licensed`, `dropped` or `ask-lawyer` |
| `alternative` | with `changed`: `what` the game does now, and `keeps`, the effect kept for the player |
| `licence` | with `licensed`: the link or the document that gives the right |

Each entry of `found` has `number`, `url`, `status` (`in-force`, `pending`, `expired`, `lapsed`,
`revoked`), `checked` (the day the status was read) and, for the first two, `claims`: one entry per
independent claim with its number in `claim` and its `elements`. Each element has `text` (the part of the claim, short
and faithful), `in_game` and `how` (what the game does there). After a change, the elements describe
the game as it is now.

## Words for a search

Patents avoid the words of players. Write the mechanism in three or four ways: "virtual character",
"operation input", "game object", "in response to", "display control". Search the action and the
result together, not the genre. Then take the best result and follow what it cites and what cites
it: that finds more than new words do. Its classes give the next search.

- Class `A63F13` is video games; its children separate, among others, input, game progress and
  output. Computer graphics and animation are in `G06T`; networks in `H04L`.
- Google Patents: quotes for an exact phrase, `assignee:`, `inventor:`, `before:`, `after:`,
  `country:`, `status:grant`; `CPC=A63F13/low` takes the children too, and `CL=` searches only claims.
- Justia Patents (`patents.justia.com/patent/<number>`) shows the claims of United States patents
  first; its element `#claims` holds only them.
- Offices: Espacenet (Europe and most of the world), USPTO Patent Public Search, J-PlatPat (Japan),
  WIPO Patentscope (international applications). Japan matters: the 2024 lawsuit against
  *Palworld* was filed there, over Japanese patents.

## Reading a claim

- Only the claims are the right. The title, abstract, drawings and description help to understand
  the words and give no right by themselves.
- Start with the independent claims, the ones that do not say "according to claim N". A dependent
  claim adds parts, so what misses the independent one misses it too.
- The game must do every part of one claim. One part really missing, and that claim is not met.
- An equivalent counts as the part: a replacement that does the same function, in the same way, with
  the same result. Changing a button, a colour or a number is an equivalent. So is moving a step to
  a server.
- Method, system and storage-medium claims usually repeat the same parts: compare each one all the
  same, because one can be shorter.
- Words are read as the description defines them. Look there for each noun that decides the answer.

## Status

- Google Patents says that its status is an assumption. For a patent that decides something, read
  the register of the office: USPTO Patent Center, European Patent Register, J-PlatPat.
- `lapsed`: the fees were not paid; in some countries the owner can bring it back for a time.
- A patent under review stays in force until the decision is final. "Rejected" in the news is often
  a first answer: the owner can amend the claims, and narrower ones can survive.
- A granted patent can have children still pending (continuations, divisions) with other claims.
  The family list of its page shows them.

## Countries

A patent counts only where it was granted. A game sold on a world store is sold in all of them, so a
patent in one large market is enough to look for another way. Rules of a game alone are not
patentable in Europe, but technical means that carry them out can be, so "it is only a rule" does not
close a row.

## What a search cannot see

Applications are usually secret for 18 months after filing, words differ, and translations fail. This
is why the row says what was searched and never "free of patents".
