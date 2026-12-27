---
name: data-driven-design
description: >
  Moves game content and tuning out of code into data: tables for units, items, abilities,
  levels and dialogue with stable ids, schemas with types, ranges and references, one source
  of truth from spreadsheets or editors to JSON or engine assets (ScriptableObjects, Godot
  Resources, Unreal DataTables and Data Assets), validation in CI, hot reload while playing
  and versioned migrations. A script lints data files against a schema, references and
  unique ids. Use for "designers should tweak without code", spreadsheets to game,
  balancing tables, "a typo crashed the build". Not for save files (use save-systems) or
  balance maths (use economy-and-balancing).
---

# Data-driven design

Delivers content and tuning that live in data with a schema, checked before they reach the
game: `data/schema.json` describing every table, the data files, a lint step with
`scripts/data_lint.py` in CI, the import path into the engine, and hot reload for tuning while
the game runs.

## When to use

- Numbers and content are hard-coded and every tweak needs a programmer.
- Designers work in spreadsheets; items, enemies, abilities, quests or levels grow in number.
- "A typo in the item file crashed the build", "this enemy references a loot table that no
  longer exists", "I want to tune while playing", preparing for mods (`modding-support`).

**Not this skill:** saving and loading player progress (`save-systems`); the balance maths
itself (`economy-and-balancing`, `combat-design`); engine-specific data asset APIs in depth
(`godot-resources`, `unity-scriptableobjects`); ECS components (`ecs-architecture`).

## Inputs

1. The code: constants and hard-coded content to move out; who edits what (designers,
   writers, modders).
2. `game.yaml`: engine; existing data assets.
3. `.forjia/decisions.json`. Choose formats, folder layout and tooling yourself and say what you
   chose; ask only the card below.

## Decision points

Decision cards (`decision-cards`). One-shot or phased run: ask none; take the recommended option,
record it with `"auto": true`, and run the lint in CI instead of a person's review.

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Where will you edit game data? | Spreadsheets exported to the game (familiar, good for balance) / The engine's own editor and assets (visual, per item) / Text files in the repository (diffable, good for mods) | *Always*, at step 1 |

## Workflow

1. **Inventory**: list tables (units, weapons, items, abilities, loot, levels, dialogue lines)
   and which code reads them; one table per kind of thing.
2. **Ids**: every row gets a stable string id (`<table>.<name>`), never an index; renames keep
   the id.
3. **Schema**: write `data/schema.json` from `assets/schema.json`: per table the file, key,
   fields with type (string, number, integer, bool, list, ref), required, min, max, enum,
   and the table a ref points to.
4. **Lint**: `forjia run data-driven-design/data_lint.py data/schema.json --data data/`. Fix every problem;
   add it to CI so a broken table never merges.
5. **Pipeline**: spreadsheet → CSV or JSON export script → lint → engine import (Godot
   `Resource` generation, Unity ScriptableObjects via an editor importer, Unreal DataTable
   from CSV or JSON). The engine asset is generated; the source is the table.
6. **Code reads data**: a registry loads tables at start, resolves refs once, exposes typed
   lookups; code never parses files mid-game.
7. **Hot reload**: in development builds, watch the data folder, re-lint, reload the registry,
   and refresh live objects that read changed rows.
8. **Versions**: a `data_version` field; migrations convert old rows when fields change;
   saves store ids, not copies of data.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Format | JSON for tables in the repository; CSV only as a spreadsheet export | Common practice |
| Ids | Lowercase dotted strings, unique per table | Common practice |
| Validation | Schema lint in CI and on hot reload | Common practice |
| Ranges | Every number has a min and max | Common practice (catches unit and typo errors) |
| Source of truth | One place per table; generated engine assets are not edited by hand | Common practice |

## Depth by scope

| Scope | Deliver |
|---|---|
| jam | Constants in one tuning file the designer can edit. |
| indie | Schema and lint for every table, engine import, hot reload in development. |
| aa | Spreadsheet pipeline, migrations, localisation keys in data, designer tools in the editor. |
| aaa | Content database with review, per-branch data, live tuning on servers, automated balance checks on export. |

## Review gate

- **Lint** (always): `forjia run data-driven-design/data_lint.py data/schema.json --data data/ --json` exits 0
  in CI.
- **No hard-coded content** (indie and up): a search of the code for the moved constants finds
  none outside the registry (record the search command in `docs/data.md`).
- **Hot reload** (indie and up): a test changes a value while a development build runs and the
  game shows the new value without a restart.

## Gotchas

- A rename breaks saves and references → ids derived from names → separate stable id.
- Build crashes on a typo → no validation → lint in CI.
- Designers edit the generated asset and lose changes → two sources of truth → mark generated
  files, edit only the source.
- References to deleted rows → no ref check → `ref` fields in the schema.
- Floats like 0.1 drift in spreadsheets → locale decimal commas or formatting → export with a
  fixed locale and lint ranges.
- Data loaded lazily mid-fight → hitch → load tables at start or level load.

## Resources

- `assets/schema.json`: blank schema for two tables.
- `assets/data/`: blank tables in the shape of the schema.
- `scripts/data_lint.py`: types, required fields, ranges, enums, unique ids and references;
  run in CI and on hot reload.
- `references/data-pipelines.md`: read when building spreadsheet exports, engine importers or
  hot reload.
- `references/skill-sources.md`: where the numbers come from; only to check or update one.

## Related skills

- `localization`: text keys in data.
