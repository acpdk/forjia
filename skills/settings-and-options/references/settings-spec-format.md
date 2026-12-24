# Settings spec format

The settings spec is one JSON file, `docs/settings-spec.json` in the game project, read by
`scripts/check_settings.py`. It describes the menu, not the engine code: the code reads the same
ids and keys. Save it as UTF-8 (a BOM is accepted).

## Top level

| Field | Required | Meaning |
|---|---|---|
| `schema_version` | yes | Integer ≥ 1. Raise it when a key is renamed or a meaning changes; the game migrates old files. |
| `tabs` | yes | List of `{"id", "label", "reset": true}`. `reset: true` means the tab has a "Reset to defaults" action for that tab only. |
| `reset` | no | `true`: one "Reset to defaults" for the whole menu. Enough, with a toggle on the master bus in place of its slider, for a menu of at most 6 settings. |
| `settings` | yes | List of settings (below). |
| `presets` | no | List of graphics presets. When present, one must be `{"id": "custom", "custom": true}`. |
| `motion_effects` | no | Roles of motion or screen effects the game uses, e.g. `camera_shake`, `motion_blur`, `head_bob`. Each needs a setting with that `role` that can be turned off. |
| `game` | no | Display name, for reports. |

## Setting

| Field | Required | Meaning |
|---|---|---|
| `id` | yes | Unique id used by code and presets (`shadow_quality`). |
| `tab` | yes | One of the tab ids. |
| `type` | yes | `toggle`, `slider`, `choice` or `keybind`. |
| `default` | yes | `toggle`: true/false. `slider`: number within `min`–`max`. `choice`: one of `choices`. `keybind`: key or button name. |
| `min`, `max`, `step` | sliders | Numeric range, `min` < `max`. |
| `choices` | choices | Non-empty list of stored values (not translated labels). |
| `key` | yes | Unique persistence key in the user config file (`graphics.shadows`). Never reuse an old key for a new meaning. |
| `apply` | yes | `live` (applies on change, with preview), `on-confirm` (applies on Apply; display changes then show a revert countdown) or `restart` (saved now, used next launch; say so next to the setting). |
| `role` | some | Marks special settings: `display_mode`, `resolution`, `monitor` (need a revert countdown), `preset`, or a motion effect role. |
| `revert_seconds` | display | Seconds before an unconfirmed display change reverts. Must be > 0 with `apply: on-confirm`. |
| `bus` | audio | Mix bus a volume slider drives (`master`, `music`, `sfx`, `dialogue`, `ambience`). One slider must use `master`. |

Extra fields (labels, help text, platform lists) are allowed and ignored by the checker.

## Preset

```json
{"id": "low", "values": {"shadow_quality": "low", "ambient_occlusion": false}}
```

`values` maps setting ids to values valid for that setting. A preset may set a subset of the
graphics settings; settings it leaves out keep their current value. The Custom preset has no
values: the menu shows it whenever the current values match no preset.

## Rules the checker enforces

1. `schema_version` is an integer ≥ 1.
2. Every setting has an id (unique), a declared tab, a known type, a valid default, a unique key
   and an apply mode.
3. Display mode, resolution and monitor settings use `apply: on-confirm` and `revert_seconds` > 0.
4. Presets name only existing settings and valid values; a Custom preset exists.
5. Every tab has `reset: true`; tab ids and preset ids are unique.
6. At least one slider drives the master bus.
7. Every entry of `motion_effects` has a setting with that role that can reach off: a toggle,
   a slider whose `min` is 0, or a choice containing `off`, `none` or `disabled`.

Exit codes: 0 pass, 1 problems, 2 bad input (unreadable file, not JSON, no `tabs` or `settings`).
