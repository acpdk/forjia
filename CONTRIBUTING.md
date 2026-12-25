# Contributing

Thanks for helping. ForjIA is skills (Markdown for language models) plus a small Python toolkit.

## Set up

```sh
git clone https://github.com/acpdk/forjia && cd forjia
uv sync --all-extras
uv run pytest -q
```

## Where things are

| Path | What |
|---|---|
| `skills/<name>/` | One folder per skill; `catalog.yaml` lists them all with their layer and origin |
| `src/forjia/` | The toolkit: CLI and MCP server |
| `schemas/`, `env/` | `game.yaml` schema; tool install recipes and engine git settings |
| `agents/` | The nine role agents of a one-shot run, for the Claude Code plugin |
| `evals/one-shot/` | Briefs for testing one-shot runs |
| `tests/` | Toolkit, skill scripts and vendored upstream tests |
| `scripts/` | CI checks and the repository settings script |
| `docs/` | The documentation; [its index](docs/README.md) says who each page is for |

## Changing or adding a skill

1. Follow [docs/AUTHORING.md](docs/AUTHORING.md): frontmatter with only `name` and `description`,
   the required sections, a review gate verified by an artifact, sources for every number.
2. Scripts are Python 3.10+ standard library, with `--help`, `--json` and exit codes 0/1/2, and a
   test in `tests/skills/`.
3. New skill: run `uv run forjia skills catalog` and set its `layer` in `catalog.yaml`. Add it to
   `gamedev-router` if people would ask for it in their own words.
4. Vendored upstream skill: keep upstream's text and record your change in
   [docs/UPSTREAM-REVIEW.md](docs/UPSTREAM-REVIEW.md).

## Changing the toolkit

Read [docs/TOOLKIT.md](docs/TOOLKIT.md). Every command prints one JSON envelope, never prompts,
supports `--dry-run` when it writes and touches the network only when its help says so.

## Before opening a pull request

```sh
uv run python scripts/ci.py fast    # what the required ci-fast check runs
uv run python scripts/ci.py full    # adds the dependency audit (needs network)
```

Engine changes for Unity or Unreal, and changes to one-shot runs, also need a run on a computer
with the editors: [docs/REAL-ENGINE-TESTS.md](docs/REAL-ENGINE-TESTS.md).

Fill in the pull request template, including **LLM use**. Every pull request gets an audit by an
agent that did not write it; the guarantees in [docs/guarantees.md](docs/guarantees.md) and the
debt in [docs/debt.md](docs/debt.md) stay up to date in the same pull request.

Use [Conventional Commits](https://www.conventionalcommits.org) (`feat(skills): ...`,
`fix(engines): ...`). Keep pull requests small and say how you checked the change. Never include
personal data (names, emails, home paths) in skills, tests or examples.
