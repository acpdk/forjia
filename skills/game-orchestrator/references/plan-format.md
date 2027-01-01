# Plan format

Contents: size, fields, shared ledgers, status machine, parallel slots, critical path, adding tasks, extending a trial.

`.forjia/plan.json` is made by `orchestrate.py init` from the brief and
[the template](../assets/plan-template.json), and changed only through `orchestrate.py set`,
`orchestrate.py add`, `orchestrate.py extend` and `orchestrate.py polish`, so every change is checked and logged. The plan
records the brief's `mode`, its `reach` and `levels_total`, the levels of the whole game, and
its `delivery` (`playable` or `polished`: what the delivery gate asks for) and
its token `budget`, which sets `max_attempts` (max 4, balanced 3, min 2), and `guidance`.
`"checks": "enforced"` turns on the task gate below; a plan made before that field runs without
it.

```json
{
  "format": 1, "game": "<game-name>", "scope": "indie", "effort": "overdrive",
  "budget": "balanced", "created": "2026-12-17T21:00:00Z", "max_attempts": 3,
  "phases": ["setup", "design", "prototype", "fun-gate", "production", "systems", "polish", "release"],
  "tasks": [
    {
      "id": "level-03", "phase": "production", "role": "designer",
      "title": "Level 03 built, guided and paced",
      "skills": ["level-design", "platformer", "engine-godot"],
      "owns": ["levels/level-03/"],
      "depends": ["fun-gate", "production-plan"],
      "accept": ["level-design review gate passes", "bot finishes level 03"],
      "human": false, "status": "todo", "attempts": 0, "notes": []
    }
  ],
  "log": [{"at": "2026-12-17T21:05:00Z", "task": "pillars", "from": "doing", "to": "review", "note": ""}]
}
```

## Size

At the scopes of the template's `joins` (`jam`), `init` makes one task of each group of tasks that are
read or seen together (`parts`), so a game of one level has 16 to 18 tasks, one more per extra level.
The joined task keeps every `accept` line, owned path and skill of its parts; what waited for a
part waits for the task. `joined` says so in the plan, and `extend` and `polish` keep the form the plan
was made with. `judges` is `one` in such a plan: one agent, never the author, does the reviewer's and
the guardian's check; elsewhere it is `all`. `search_budget` is the most `runs` and `minutes` of one
search for numbers by bots or simulation; each order says it.

## Fields

| Field | Meaning |
|---|---|
| `format` (of the plan) | The number of this format, 1. A plan without it is 1 too. ForjIA Editor reads the plan. |
| `phase` | One of the eight phases. Every phase has at least one task: the run goes from setup to release in one go (a tech demo or a prototype has only the phases it needs). |
| `role` | `designer`, `programmer`, `artist`, `audio`, `ui`, `qa` or `reviewer`; picks the worker brief in `references/roles.md`. `orchestrator` marks a phase stop of a phased run: no worker, the orchestrator asks the person its `ask` list. |
| `ask` | Phase stops only: the key questions, one to three. A stop owns no paths, so it runs alone, and every task of a later phase waits for it. |
| `skills` | Skills the worker loads, in order. Only these: a small context per worker keeps long runs sharp. |
| `technology` (of the plan) | The entries of [technology.json](../assets/technology.json) the game needs, from its genre and the brief. They add skills to tasks and the tasks `generation`, `world`, `vehicles`, `destruction`, `crowds`, `water` and `character-motion`. |
| `owns` | Paths relative to the repository root that only this task may change. `init` puts game content under the engine's content folder (Unity `Assets/_Game/`, Unreal `Content/<GameName>/`, `asset-conventions`, recorded as `content_root`); `docs/`, `art-source/`, `tests/`, `tools/`, `build/`, `store/`, `server/` and `.github/` stay at the root. Where an engine keeps code apart from content (Unreal `Source/<GameName>/`, O3DE `Gem/Code/`, CRYENGINE `Code/`), a programmer or ui task owns the same path there too, and `{settings}` in the template becomes the engine's project files and `{wiring}` the files that join the features into one game, owned by `core-loop` and `integration` ([engine table](../assets/engine-skills.json)). An empty list means the task may touch anything and runs alone. Paths compare with forward slashes and without case. |
| `parts` | The template tasks a joined task stands for, with the role, title and skills of each. A request or `--feeds` that names a part reaches the joined task. |
| `long` | `true` for a task that takes much longer than most; `next --together` never puts it beside short ones. |
| `depends` | Task ids that must be `done`, `skipped` or `handoff` first. |
| `early` | Set by `set ID doing --early`: what the task depends on and was still in review when it started. Its `done` waits until all of `depends` is finished. |
| `accept` | Checks that prove the task is done: a command and its pass condition, or an artifact. |
| `human` | `true` only for steps that need the person's own account, money or signature (store upload). |
| `status` | See the state machine below. |
| `attempts` | Review rounds that sent the task back. At `max_attempts` it becomes `failed`. |
| `notes` | Evidence, fix lists and reasons, newest last. |

## Shared ledgers

`docs/assets.csv`, `docs/licences/`, `art-source/free/` (downloads), `THIRD_PARTY_NOTICES.md` and
`docs/debt.md` collect rows and files from many tasks: any worker may add its own without owning
the path, and none rewrites another's. The
task that owns one creates it. Every other file has one owner at a time.

## Status machine

```text
todo ──► doing ──► review ──► done
  │        │          │
  │        └─► todo   └─► todo (attempts + 1; at max_attempts ─► failed)
  ├─► skipped (note)            failed ─► todo (replanned, review rounds reset) | skipped (note)
  └─► handoff (human tasks only, from todo, doing or review; note says what the person does)
```

- **Task gate.** `review` needs `.forjia/reports/<id>.json` to be true (its files exist and lie
  under `owns`, every `accept` line the plan cannot run has an artifact) and every `accept`
  command to pass. The plan runs a command only when the line gives it whole: `forjia
  run <skill>/<script>.py <arguments> exits 0`, or `forjia project validate`, `play
  check` or `review visual-verdict`. Write the checks of an added task that way. `done` needs
  `accept` from every judge in this round (`verdict`) and the same commands to pass, with the
  ones that read a judge's scores. A check whose tool is missing on this computer is a warning.
  `verify ID` prints what is left.
- **Cold read.** A task whose `accept` runs `narrative_review.py verdict` writes what characters say.
  `set ID review` keeps it `doing`, with no review round spent, until a fresh `game-reader` that got
  only the text of `order ID --for reader` has answered (`verdict ID --by reader`) and nothing in its
  answer is open: every line understood, following from the one before and correct in its language.
  Changed words need a new reader; the same words keep their answer.
- **Requests.** `review` copies each row of the report's `requests` (`{"task", "path", "change"}`)
  to the notes of every `todo` task it names (`task` is an id, a list of ids, or a role, which is
  every waiting task of it), else of the first one that owns its path, else, when that owner has
  finished, of `integration` (`data.requests_given`). The `path` is granted to a task that does not
  own it, when it exists and no unfinished task owns it. Each
  name that is a finished or running task, or nothing, is a warning: it needs its own task (`add`).
- **Grants.** `grant ID PATH --note WHY` adds a path to an unfinished task's `owns` and records it
  in `granted`, in its notes and in the log, so the parallel slots, the report check and the judges
  know it. It is refused while a running task owns the path. Only the orchestrator runs it.
- **Lines left open.** An evidence row `{"accept": N, "for": "reviewer", "why": "..."}` passes the
  worker's gate, and the reviewer cannot accept without an `evidence` entry that starts with
  `accept N:`.
- **Kept reports.** `set ID doing` moves the last report to `.forjia/reports/previous/`, so it never
  passes a new round, and warns when no judge has read it: move it back when it is this round's work.
- `done` takes its note from the verdicts, and `todo` from their fixes, when you give none.
- **Blockers and notes.** Each entry of a verdict's `fixes` is a blocker of one kind: `broken`,
  `unfinishable`, `request`, `visible` or `accept` (with the number of the line). `verdict` refuses
  any other, and copies `notes` to the plan's `polish_list`, which the report shows and the next
  polish round starts with. A later round is judged only by the judges that sent the task back (and
  the reviewer, when the worker left it a line), on the `blockers` of the last one (`was`, its
  number) and on what the change broke (`regression`).
- A task that loads `game-code-quality` goes from `doing` to `review` only when
  `check_code_size.py` passes on its owned files, or on the whole project when it owns none or
  has `"gate": "code"` (`integration`). After a review sent it back, the report's
  `fixed` must give the root cause of each fix. `add` gives that skill to every `programmer` task.
- A phase stop goes `todo` → `doing` → `done`, with no review; `done` needs a note with the
  person's answers.
- `skipped`, `failed` and `handoff` need a note; the final report quotes it.
- `skipped` is not finished work: `status` and the report count it apart, and the delivery gate
  refuses the game when an `essential` task, `fun-gate` or a `level-NN` was skipped with no finished
  task that replaces it.
- **Who judged.** Each verdict keeps a `proof`: the subagent whose answer it is, as the flow hook of
  Claude Code or Codex kept it in `.forjia/judge-answers.jsonl`, or `null` in a program that does not
  show ForjIA its subagents' answers. The delivery gate refuses a verdict that is not the judge's
  answer and warns about each one with no proof. On a task whose `accept` runs `fun_review.py
  verdict`, an `accept` also carries `fun`, the judge's scores, which must be those of
  `.forjia/fun/review.json`.
- A task whose dependency `failed` is not offered by `next` until the failure is replanned.

## Parallel slots

`orchestrate.py next --max N` returns ready tasks whose owned paths do not overlap each other or
any task still running. Two paths overlap when one is the other or lies inside it
(`levels/` and `levels/level-01/` overlap). A task with no owned paths runs alone.

`N` counts workers building (`doing`). A task in `review` keeps its owned paths, because a fix
comes back to them, but not a slot, so the next task builds while the last one is judged. Call
`next` whenever anything returns instead of waiting for a whole batch. `--together` is for a host
whose calls return only when the last worker ends: it gives long tasks (`long`) or short ones, never
both.

## Critical path

Ready tasks come longest remaining chain first: the chain is the task plus the longest line of
unfinished tasks waiting on it, one after another. `check` and `status` print the critical path,
the longest such chain in the plan, which is the least number of steps the rest of the run can
take however many workers run. To make a run faster, shorten that chain (narrower dependencies,
splitting a long task), not the others. In the template, `systems` tasks wait only for the
production tasks they use, so they build alongside production; improvement passes stay one after
another, since each one replays the game the last one left.

## Adding tasks

`orchestrate.py add .forjia/plan.json --task '{"id": "level-03-split-b", ...}'` checks the new
task against the whole plan (ids, roles, phases, dependencies, cycles) before saving it. Use it to
split a failed task, add a fix found by a playtest, or add improvement passes in an `ultra` run.

- `--replaces ID`: every task that waits for ID also waits for the new task. Use it for the
  pieces of a failed task, then mark ID `skipped`, so nothing downstream starts early.
- `--feeds ID` (repeatable): ID also waits for the new task, for example an extra improvement
  pass that `full-playtest` must wait for.

## Extending a trial

`orchestrate.py extend .forjia/plan.json --brief .forjia/brief.json` turns a trial plan
(`reach` `one-level` or `few-levels`) into the full game: it adds the missing `level-NN` tasks and
the store page from the full template, a new chain of improvement passes after the trial's
(`polish-17` on, for an overdrive trial), and adds them to the dependencies of the tasks that need
them; the new passes also wait for the phase stops of a phased run. `environment-art` waits
for the new levels too, since it makes the scenery of every level. Then every `done` or
`handoff` task that waits for something new goes back to `todo` (environment art, integration, soul review, playtest, performance, builds, final review and later phase stops),
with a note. Finished levels, design, art, music and the trial's passes are never reopened, and a
`skipped` task stays cut. `--dry-run` checks without writing.
