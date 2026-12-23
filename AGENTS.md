# Working on ForjIA

This repository is the ForjIA skills and the `forjia` toolkit. These rules are for agents that
change this repository, not for agents making a game with it.

- **No personal data.** Never write names, emails, user names, machine names, home paths or
  private repository names into skills, docs, tests or commit messages. Examples use generic
  paths and placeholders (`<game name>`), never an invented game: a model copies it. What a skill
  teaches about games comes from shipped games, with their source.
- **Skills follow [docs/AUTHORING.md](docs/AUTHORING.md).** Run `uv run forjia skills validate
  --strict` after any change under `skills/`.
- **Vendored skills** (`source: upstream@...` in `catalog.yaml`) keep upstream's text; record any
  change in [docs/UPSTREAM-REVIEW.md](docs/UPSTREAM-REVIEW.md).
- **Toolkit rules** are in [docs/TOOLKIT.md](docs/TOOLKIT.md): JSON envelope, exit codes 0/1/2/3,
  `--dry-run` on every write, standard library first.
- **Before a PR:** `uv run python scripts/ci.py fast` passes. New debt goes in `docs/debt.md`;
  a new promise goes in `docs/guarantees.md` with its tests.
- **English only.** Code, identifiers, comments, skills, docs, tests, commit messages and PR text
  are in English, written for an AI agent to read: explicit, literal, one meaning per sentence.
  A skill that talks to the person says to use the person's language in the chat and on decision
  cards, and English in every file it writes (`gamedev-method`, Language).
- **Facts:** a number in a skill cites its source, or says "common practice" when it has none.
