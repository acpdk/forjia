# Data pipelines

Contents: spreadsheet export, engine importers, registry, hot reload, migrations.

## Spreadsheet export

1. One sheet per table; first row is field names matching the schema; an `id` column.
2. Export with a script (Google Sheets API, or CSV download, or `openpyxl` for .xlsx) into
   `data/<table>.json`, converting numbers with a fixed locale (dot decimals).
3. Run `data_lint.py` right after export; refuse to write the file when it fails.
4. Commit the JSON; the spreadsheet is the editing surface, the JSON is what the game reads and
   what reviews diff.

## Engine importers

| Engine | Importer |
|---|---|
| Godot | An `EditorImportPlugin` or a tool script that reads `data/*.json` and writes typed `Resource` files (`.tres`), or a runtime registry that loads JSON directly with `JSON.parse_string` |
| Unity | An editor script (`AssetPostprocessor` or a menu item) that creates or updates ScriptableObjects per row, keyed by id; or a `ScriptedImporter` for `.json` tables |
| Unreal | DataTable with a row struct (`FTableRowBase`); import from CSV or JSON; reimport keeps the asset; Data Assets for per-item assets |
| Web | Fetch or bundle the JSON; validate in development builds |

## Registry

```text
load all tables at start (or per level)
index rows by id
resolve refs to direct references once; fail loudly on a missing ref
expose typed getters: weapons.get("weapon.longbow")
```

## Hot reload (development builds)

1. Watch `data/` (file system watcher or poll timestamps every second).
2. On change: lint, reload the table into a new registry, swap atomically.
3. Notify live objects with the changed ids (event with the table and ids) so they re-read.

## Migrations

- `data_version` at the top of each table file or in a manifest.
- A migration per version step (rename field, split a field, change units); run them in the
  export or load step; keep old files loadable for saves and mods.
