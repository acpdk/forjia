# The format of docs/npcs.json

Times are `"HH:MM"` of the game's clock. Every text is about this game: nothing here suggests content.

| Field | Required | Meaning |
|---|---|---|
| `clock.day_min` | with day plans | Minutes of a day in the game's own clock (1440 for 24 hours) |
| `clock.s_per_min` | with day plans | Seconds of play that one minute of the clock lasts |
| `places.<id>.at` | yes | `[x, y]` or `[x, y, z]`, in world units |
| `places.<id>.holds` | no | How many characters may be there at once. Absent: no limit |
| `places.<id>.open` | no | `["HH:MM", "HH:MM"]`; it may cross midnight. Absent: always |
| `facts.<id>.set_by` | yes | What the player or the world does to make it true |
| `facts.<id>.ends` | yes | When it stops being true, or `never` |
| `npcs[].id` | yes | The id that the game logs in its `npc` events |
| `npcs[].noticed` | yes | What a player who watches or comes back sees (Workflow, step 1) |
| `npcs[].stays` | one of three | The id of its only place |
| `npcs[].days` | one of three | Day plans, from the most special to the usual one |
| `npcs[].needs` | one of three | Need id → list of places that meet it. It may go with `days` |
| `npcs[].speed` | with `days` | World units per second when walking |
| `npcs[].reacts` | no | List of `{"to": "<fact id>", "shows": "<what the player sees or hears>"}` |

A day plan is `{"when": "<condition>", "plan": [{"at": "HH:MM", "place": "<id>", "does": "<activity>"}]}`.
`at` is when it must have arrived. The last activity goes on until the first one of the next day. The
last plan of `days` has `"when": "always"`.
