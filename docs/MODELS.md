# Models: which one for each job, in every agent

ForjIA runs in any agent that reads skills: Claude Code, OpenCode, Codex (ChatGPT), Gemini CLI,
Antigravity, Cursor and VS Code Copilot. A one-shot or phased run splits the game into tasks for
nine role agents, and each role runs on a **model tier** and an **effort** set by the **token
budget** the person picks at kickoff. This page explains the three budgets, the tiers in each
agent, and how to set them. Prices and model names move fast: each table says when it was
checked, and the skills only name tiers, never a model, so they do not go stale.

## Pick a token budget

The kickoff asks "How many tokens should I spend?" and stores the answer as the brief's
`budget`. Polish (`effort`: quick to ultra) is a separate card: polish sets how much gets
built, the budget sets how much each step may spend.

| Budget | Orchestrator | Role agents | Review rounds per task | Cost (estimate) | Choose it when |
|---|---|---|---|---|---|
| `max` | strongest, `high` | design, code, guardian on strongest; qa on fast; the rest on strong | 4 | about twice balanced | quality matters more than cost, or the game is aa or aaa |
| `balanced` (default) | strongest, `high` | design, code, guardian on strong; the rest on fast | 3 | the reference | most games |
| `min` | strong, `high` | design, code, guardian on fast; qa on cheap; lower effort for art, audio, ui and review | 2 | about half balanced | a tight plan or quota, a jam, a first test of ForjIA |

The cost column is an estimate from Claude list prices (the tables below), the share of work
each role does and the review rounds (with four rounds, `max` may reach 2.5 times); a real run
depends on the game. In Codex and Gemini CLI the strongest and strong tiers are the same model,
so `max` costs less more there. In every budget design, code and the soul guardian never run on
a weaker tier than another role but the short cold reader: their mistakes cost the most rework or
let the generic through. What characters say is the exception to every budget: its writer, its judge
and its cold reader (`game-reader`, a short call that gets only the text) run on the strong tier or
better, because a weak model writes, and passes, lines a player cannot follow.
`max` pays for `xhigh` on the strongest model for code and the last review round, where one
failure costs most; Anthropic advises measuring before using `xhigh` on Fable widely.
`min` still finishes the game; it leaves more small flaws for the person to notice.

The full table, role by role, is the Models table in
`skills/game-orchestrator/references/roles.md`. During a run,
`orchestrate.py models .forjia/plan.json --host claude-code` (or `codex`, `gemini-cli`) prints
each role's model and effort.

## Tiers in each agent (checked 2026-12-19; Claude models 2026-12-22)

| Tier | Claude Code | Codex | Gemini CLI | OpenCode |
|---|---|---|---|---|
| strongest | `fable` (Claude Fable 5.2) | `gpt-6.3-astra` | `gemini-4-argon` | your provider's id |
| strong | `opus` (Claude Opus 5.6) | `gpt-6.3-astra` | `gemini-4-argon` | your provider's id |
| fast | `sonnet` (Claude Sonnet 5.6) | `gpt-6.2-sol` | `gemini-3.8-flash` | your provider's id |
| cheap | `haiku` (Claude Haiku 5.5) | `gpt-6-luna` | `gemini-3.8-flash` | your provider's id |

`forjia install` reads these from `src/forjia/install/models.json`; change them there or with
`--model HOST:TIER=MODEL`. Claude Code aliases follow the newest model of each family.

| Model | $ per 1M tokens in / out | Context | Notes |
|---|---|---|---|
| Claude Fable 5.2 | 8 / 40 | 1M | Start at `high`; `xhigh` only where it measured better |
| Claude Opus 5.6 | 4 / 20 | 1M | Defaults to `medium` effort: always set it |
| Claude Sonnet 5.6 | 2 / 10 | 1M | Defaults to `medium` effort: always set it |
| Claude Haiku 5.5 | 0.10 / 0.50 (0.50 / 2.50 above 100K prompt) | 1M | Defaults to `medium` |
| GPT-6.3 Astra | 8 / 40 | | Codex's model for demanding work; Persistent mode for runs of hours |
| GPT-6.2 Sol | | | Codex's everyday coding model |
| GPT-6 Luna | 0.10 / 0.50 | | High-volume, focused tasks |
| Gemini 4 Argon | 4 / 20 (from 2026-12-01) | 1M | Thinking `low`, `medium` (default), `high` |
| Gemini 3.8 Flash | 0.75 / 3.75 (introductory) | 1M in, 64K out | Thinking `low`, `medium`, `high` |

Blank cells were not published on the pages checked. Cached input (cache reads: $0.20 per 1M on
Fable and Opus, $0.10 on Sonnet, from the pricing page) costs a twentieth of the input price on
Opus and Sonnet and a fortieth on Fable, so a long run that keeps its skills and
brief at the start of every prompt pays far less than the list price.

## Guidance: how closed the steps are

The tier also decides how much of the method a worker is told. The goal, the files it may touch,
the checks and the report are the same for every model, so the game asked for is the same; only
the way there changes.

| Guide | Tier | What the worker gets |
|---|---|---|
| open | strongest, strong | Goal, limits and checks. It chooses order and method, and reads the skills as a reference |
| standard | fast, or a model nobody knows | The skills in order, with their workflows: how every worker ran before the guides |
| closed | cheap | Numbered steps, one at a time, with each command written out and when to stop trying |

- `orchestrate.py order PLAN ID --host HOST` writes a task's work order with its guide. `--tier`
  replaces `--host` when you know the tier and the host has no table (OpenCode, or a phase that
  moved down a tier to save tokens).
- A task that a review sent back gets one level more closed, whatever the model is called.
- The brief's `guidance: closed` (or `open`, `standard`) fixes one guide for the run. Use `closed`
  when every role runs on one small model.
- Outside a run, the flow hook does the same: an agent that stops twice at the same problems gets
  only the first problem to fix, instead of the whole list.
- Nothing depends on a model following the text: the plan runs the checks itself
  (`skills/game-orchestrator/references/plan-format.md`, Task gate).

Why: vendors ask to match the detail to the task and to test skills with each model, because a
small one may need more guidance and a strong one less; OpenAI adds that step-by-step recipes can
hold GPT-6 Astra back. Which tier gets which guide is this project's choice, not measured (D67).

## Effort

Effort is `low`, `medium`, `high`, `xhigh` or `max` in the Models table:

- Code gains most from effort, so the programmer runs at `xhigh` in every budget.
- Judgement needs `high` or more: the guardian never drops below it.
- Chores and simple checks do well at `low` or `medium`.
- Codex takes up to `xhigh` in an agent file; Gemini CLI and OpenCode agent files have no effort
  field, so those roles run at the model's default (OpenCode V2 can take a `#variant` in the
  model id, for example `anthropic/claude-opus-5-6#high`).
- Fast mode (Claude Opus 5.6 and Fable 5.2: up to 2.5 times faster output at twice the price)
  pays only when a person is waiting; nobody waits during a one-shot run.

## Set it up

`forjia install` writes the nine role agents for every agent it finds that supports them:

```sh
forjia install                       # balanced (the default), every detected agent
forjia install --budget max          # or min
forjia install --agents codex --model codex:fast=gpt-6.2-sol   # change one tier in one agent
```

### Claude Code

- Start the orchestrator with `claude --model fable --effort high` (`max`, `balanced`) or
  `claude --model opus --effort high` (`min`), or `/model` and `/effort` in a session.
- The agents carry `model` (an alias) and `effort`; the plugin ships `balanced`. The orchestrator
  passes `model` and `effort` on the Agent call when the brief's budget differs, and for the last
  review round.
- **Do not set `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` or `CLAUDE_CODE_EFFORT_LEVEL` for a run**: the
  first makes every agent ignore its model, the second overrides every agent's effort.
- During a run, `/tasks` shows each worker's model.

### Codex (ChatGPT)

- Agents are TOML files in `~/.codex/agents/` with `model`, `model_reasoning_effort` and the role
  brief as `developer_instructions`.
- Start the orchestrator on GPT-6.3 Astra (`codex --model gpt-6.3-astra`; at `min`, GPT-6.2
  Sol). The agent file's model and effort win over a spawn's, so install the budget of the
  run (`forjia install --agents codex --budget <budget> --no-mcp`); the orchestrator does this
  before its first dispatch.
- `[agents] max_concurrent_threads_per_session` in `~/.codex/config.toml` caps parallel workers.

### Gemini CLI

- Agents are Markdown files in `~/.gemini/agents/` with `model`, `max_turns` and `timeout_mins`
  (raised from the defaults of 30 turns and 10 minutes, which would stop a worker mid-task).
- Start the orchestrator on Gemini 4 Argon. Subagents take no model or effort per call, so the
  orchestrator installs the run's budget before its first dispatch.

### OpenCode

OpenCode reaches many providers, so it has no default ids; give one per tier:

```sh
forjia install --agents opencode \
  --model opencode:strongest=anthropic/claude-fable-5-2 \
  --model opencode:strong=anthropic/claude-opus-5-6 \
  --model opencode:fast=anthropic/claude-sonnet-5-6 \
  --model opencode:cheap=anthropic/claude-haiku-5-5
# shortcuts: --strong-model ID (strongest and strong), --fast-model ID (fast and cheap)
```

Any provider works: `opencode/claude-opus-5-6` through OpenCode Zen, an OpenAI or Google model,
or an open-weights model; `opencode models` lists your exact ids. A tier with no id runs on the
session's model. OpenCode's task tool takes no model, so the last review round runs on the
session's model.

### Antigravity, Cursor, VS Code Copilot and others

These run the roles as general subagents with the role briefs (D15). Start the session on the
strongest model the agent offers; if it can choose a subagent's model, follow the tiers above.

## Mixing vendors

The orchestrator reads only the workers' JSON reports, so roles can run on different vendors.
A reviewer from another vendor is the "second adversary" that `gamedev-method` asks for at aaa
scope.

## Spending less, at any budget

- Keep the run in one session: the skills, brief and plan are cached after the first call.
- Workers get only their task, `game.yaml`, the brief, the contract and the project map; never
  paste the whole plan or logs into them (`game-orchestrator`, Dispatch).
- Let scripts read for the model: `forjia digest log` and `digest tests` instead of raw logs
  and reports, `forjia shot reduce` instead of full-size captures (a 1920x1080 capture is about
  2,700 visual tokens on Claude, a 768x432 copy about 450), `forjia map --find` instead of
  walking folders, and `forjia cache run` so an unchanged check is not run and read again.
  How much they save depends on the game; every command reports its own estimate in
  `data.tokens`.
- `forjia tokens report` shows the spend per phase, task and role against the budget's
  allowance, and in Claude Code it counts it by itself from the session's transcripts; the run rules of `game-orchestrator` say what the run does when a phase goes over.
- For a short job, one strong session alone can cost less than an orchestrator with workers:
  one public test of Fable orchestrating Opus workers cost $20.70 against $10.73 for Fable
  alone on the same job. Role agents pay off on long runs, where parallel workers and small
  contexts matter.

## Sources

- Claude Code sub-agents (aliases, effort, model order, `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`):
  https://code.claude.com/docs/en/sub-agents
- Claude models and prices: https://platform.claude.com/docs/en/about-claude/models/overview,
  https://platform.claude.com/docs/en/about-claude/pricing
- Fast mode: https://platform.claude.com/docs/en/build-with-claude/fast-mode
- Codex custom agents and models: https://developers.openai.com/codex/subagents,
  https://learn.chatgpt.com/docs/models
- GPT-6.3 Astra (2026-12-11, $8 / $40): https://emergent.sh/learn/what-is-gpt-6-3-astra
- Gemini CLI subagents: https://geminicli.com/docs/core/subagents
- Gemini 4 Argon and Gemini 3.8 Flash: https://ai.google.dev/gemini-api/docs/latest-model,
  https://ai.google.dev/gemini-api/docs/models/gemini-3.8-flash
- Guidance per model: https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices,
  https://geminicli.com/docs/cli/skills-best-practices/,
  https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra
- OpenCode models and agents: https://opencode.ai/docs/models, https://opencode.ai/docs/agents
- Coding model ranking and prices, December 2026 (vendor and board figures; GPT-6 Luna, Gemini
  3.8 Flash prices): https://www.morphllm.com/best-ai-model-for-coding
- Fable orchestrating Opus workers, cost of one job in three set-ups:
  https://flaviocopes.com/fable-orchestrator
