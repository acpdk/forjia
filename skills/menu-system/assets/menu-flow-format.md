# Menu flow spec format

Copy [menu-flow.json](menu-flow.json) to `docs/menu-flow.json` in the game project, edit it, and
run `forjia run menu-system/check_menu_flow.py docs/menu-flow.json`. One JSON object, UTF-8.

## Top level

| Key | Type | Required | Meaning |
|---|---|---|---|
| `game` | string | no | working title, for the reader |
| `platforms` | list of strings | no | `pc`, `mac`, `linux`, `steamdeck`, `xbox`, `playstation`, `switch`, `ios`, `android`, `web`; `ios` warns on a Quit item |
| `online` | boolean | no | `true` makes a pause screen with `pauses_world: true` a problem |
| `boot` | string | yes | id of the first screen after launch |
| `gameplay` | string | no | id of the gameplay screen; default: the first screen of kind `gameplay` |
| `max_presses_to_gameplay` | integer | no | presses allowed from boot to gameplay; default 3; `--max-presses` overrides |
| `never` | list of objects | no | states that cannot happen, for `when` keys that depend on each other: `[{"save.exists": false, "save.finished": true}]` says that no save is finished when none exists. Without it every combination counts as possible |
| `screens` | list | yes | the screens below |

## Screen

| Key | Type | Meaning |
|---|---|---|
| `id` | string, unique | the screen's name; `previous` is reserved |
| `kind` | string | `boot`, `splash`, `legal`, `title`, `main_menu`, `loading`, `gameplay`, `pause`, `settings`, `confirm`, `load`, `save`, `credits`, `extras`, `game_over`, `results`, `other` |
| `items` | list | the focusable things on the screen, in focus order |
| `default_focus` | string or list | id of the item focused when the screen opens; a list when some items have `when`: the first one shown gets the focus |
| `back` | string | where Back/B/Escape goes: a screen id, or `previous` to pop the stack |
| `auto_next` | string | where a non-interactive screen goes by itself (splash, legal, loading) |
| `pauses_world` | boolean | pause screens only: whether the simulation stops |
| `notes` | string | free text, ignored by the checker |

## Item

| Key | Type | Meaning |
|---|---|---|
| `id` | string | unique within the screen |
| `label` | string | the text the player sees (a string key when localised) |
| `when` | object | only for an item that is not always shown: the yes/no state keys of the bot hooks (`playthrough-bot`) it needs, all of them, such as `{"save.exists": true}`. Without it the item is always shown |
| `to` | string | screen it opens: a screen id or `previous`; omit for in-place actions |
| `action` | string | what it does; destructive ones: `quit`, `quit_to_menu`, `overwrite_save`, `delete_save`, `discard_changes`, `reset_settings`, `new_game_overwrite`, `abandon_run`; `continue` marks the Continue item |

## Rules the checker applies

- Screen ids are unique and never `previous`; item ids are unique within their screen.
- Roots need no `back`: `boot`, `splash`, `legal`, `title`, `main_menu`, `gameplay`, `loading`.
  Every other screen needs one.
- `boot`, `splash`, `legal` and `loading` need `auto_next`.
- A destructive item outside a confirm screen must have `to` pointing at a `confirm` screen.
  Inside the confirm screen, the item with the action performs it.
- In every combination of the `when` keys of a screen (ten at most) that shows an item and that
  `never` does not rule out, an item of `default_focus` is shown. No item needs a state in `never`. `qa_cases.py` (`feature-qa`) makes a case per focus and gives each case
  the state it needs.
- A confirm screen's `default_focus` is never its destructive item.
- Presses: an item or Back costs 1, `auto_next` costs 0. Gameplay events (death, level end) are
  items on the gameplay screen; they do not shorten the path from boot.
- `previous` resolves to every screen that opens this one with an item or `auto_next`. It counts
  for leaving a screen (no dead end, a way back to the main menu), but not for reaching screens
  or for the press count from boot, because a pop only returns to a screen already open.
