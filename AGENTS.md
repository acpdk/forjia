# Working on Forjia

This repository is the Forjia skills and the `forjia` toolkit. These rules are for agents that
change this repository, not for agents making a game with it.

- **No personal data.** Never write names, emails, user names, machine names, home paths or
  private repository names into skills, docs, tests or commit messages. Examples use fictional
  games (for example "Lantern Keeper") and generic paths.
- **Skills follow [docs/AUTHORING.md](docs/AUTHORING.md).** Run `uv run forjia skills validate
  --strict` after any change under `skills/`.
- **Vendored skills** (`source: upstream@...` in `catalog.yaml`) keep upstream's text; record any
  change in [docs/UPSTREAM-REVIEW.md](docs/UPSTREAM-REVIEW.md).
- **Toolkit rules** are in [docs/TOOLKIT.md](docs/TOOLKIT.md): JSON envelope, exit codes 0/1/2/3,
  `--dry-run` on every write, standard library first.
- **Before a PR:** `uv run ruff check .`, `uv run pytest -q`, `uv run forjia skills validate
  --strict`, and `uv run forjia skills catalog` with no diff.
- **Facts:** a number in a skill cites its source, or says "common practice" when it has none.
