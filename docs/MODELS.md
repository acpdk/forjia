# Models: which one for each job

ForjIA works with any agent and any model. This page says which model and effort to give each
job of a one-shot or phased run, what it costs, and how to set it in Claude Code, OpenCode and
the other hosts. Prices and model names move fast: each table says when it was checked, and
the `game-orchestrator` Models table uses family aliases so it does not go stale when a family
gets a new version.

## The short answer

| Job | Tier | Claude Code | Effort | Why |
|---|---|---|---|---|
| Orchestrator (the main session) | strongest | `claude --model fable --effort high`, or `opus` at `high` | high | Plans, checks every report, decides alone for hours; it never writes game code, so its tokens are few |
| designer | strong | `opus` | high | Pillars, rules and levels every other task builds on |
| programmer | strong | `opus` | xhigh | Code every later task runs; coding gains most from effort |
| guardian | strong | `opus` | high | Judges taste against the seed; a weaker judge lets the generic through |
| reviewer | fast | `sonnet` | high | Checks written criteria; a missed bug costs a later task |
| artist, audio, ui | fast | `sonnet` | high | Follow the style bible and the direction tasks |
| qa | fast | `sonnet` | medium | Runs bots and reports numbers |
| Last review round of a task | strongest | `fable` on the Agent call | xhigh | One more failure would ship a broken task |
| Searches, summaries, CI watching (outside a run) | cheapest | `haiku` | low | No design in it (`gamedev-method`) |

The role rows are the Models table in `skills/game-orchestrator/references/roles.md`; the
agents in `agents/` are generated from it (`scripts/sync_agents.py`).

Three set-ups, from most to least spent:

- **Best result:** orchestrator on Fable 5.2 at `high`, the role agents as in the table.
- **Balanced (recommended):** orchestrator on Opus 5.5 at `high`, the role agents as in the
  table. Opus is half Fable's price and scored the same on the official Terminal-Bench 4.0 board
  (65.76 %, December 2026 ranking below).
- **Lowest cost:** orchestrator on Sonnet 5.5 at `high`; keep `opus` for designer, programmer
  and guardian, and lower the effort level of the game (`game-loop` effort, chosen at kickoff)
  before lowering the models.

## Claude models (checked 2026-12-18)

| Model | Claude Code alias | API id | Context | Max output | $ per 1M tokens in / out | Default effort |
|---|---|---|---|---|---|---|
| Claude Fable 5.2 | `fable` | `claude-fable-5-2` | 1M | 128K | 8 / 40 | high |
| Claude Opus 5.5 | `opus` | `claude-opus-5-5` | 1M | 128K | 4 / 20 | **medium** |
| Claude Sonnet 5.5 | `sonnet` | `claude-sonnet-5-5` | 1M | 128K | 2 / 10 | high |
| Claude Haiku 5.5 | `haiku` | `claude-haiku-5-5` | 1M | 128K | 0.10 / 0.50 (up to 100K prompt; 0.50 / 2.50 above) | **medium** |

Sources: Anthropic's models overview and pricing pages; the Claude Code sub-agents page for the
aliases. Cached input costs a twentieth of the input price on Opus and Sonnet and a fortieth on
Fable ($0.20, $0.10 and $0.20 per 1M), so a long run that keeps its
skills and brief at the start of every prompt pays much less than the list price.

Effort, from Anthropic's guidance for these models:

- Effort levels are `low`, `medium`, `high`, `xhigh` and `max`. Effort changes how much the model
  thinks and how many tool calls it makes, not how long its replies are.
- `xhigh` is the best level for most coding and agentic work; `high` is the floor for work that
  needs judgement; `low` suits chores and simple subagents.
- On Fable, start at `high`: gains above it are uneven, so use `xhigh` only where it measured
  better, and `max` almost never.
- Opus 5.5 and Haiku 5.5 default to `medium`, one level lower than the others: always set the
  effort for them, as the role agents do.
- Fast mode (Opus 5.5 and Fable 5.2, up to 2.5 times faster output at twice the price) is only
  worth it when a person is waiting; a one-shot run has no one waiting.

## Claude Code

- `claude --model fable --effort high` (or `/model` and `/effort` inside a session) sets the
  orchestrator.
- The plugin and `forjia install` give the eight `game-<role>` agents a `model` and `effort`
  from the table. Claude Code uses, in order: the model passed on the Agent call, the agent's
  `model`, `CLAUDE_CODE_SUBAGENT_MODEL`, then the session's model.
- **Do not set `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` or `CLAUDE_CODE_EFFORT_LEVEL` for a run.**
  The first makes every agent ignore its `model`; the second overrides every agent's `effort`.
  `CLAUDE_CODE_SUBAGENT_MODEL` alone is harmless: the role agents name their own model.
- Escalation: the orchestrator passes `model: "fable"` and `effort: "xhigh"` on the Agent call
  of a task's last round. The Agent call takes an alias, not a full model id.
- Check: during a run, `/tasks` shows the model of each worker.

## OpenCode

OpenCode has no aliases, so the role agents carry a model only when you give one:

```sh
# Anthropic account
forjia install --agents opencode \
  --strong-model anthropic/claude-opus-5-5 --fast-model anthropic/claude-sonnet-5-5
# OpenCode Zen (pay-as-you-go gateway, same prices for Claude models)
forjia install --agents opencode \
  --strong-model opencode/claude-opus-5-5 --fast-model opencode/claude-sonnet-5-5
```

- `--strong-model` goes to designer, programmer and guardian; `--fast-model` to the reviewer,
  artist, audio, ui and qa. A role with no flag runs on the session's model.
- Pick the orchestrator with `opencode --model anthropic/claude-fable-5-2` or `/models`.
- `opencode models` lists the exact ids of your providers. OpenCode V2 accepts a variant after
  `#` (for example `anthropic/claude-opus-5-5#high`) to choose the reasoning level where the
  provider offers one; OpenCode V1 ignores effort, so the role agents for OpenCode carry none.
- OpenCode's task tool takes no model, so escalation starts the `general` subagent, which runs
  on the session's model.

## Other models and hosts

Any model with tool use and a long context runs ForjIA. Put it in the same tier as the Claude
model it matches on agentic coding, and keep the strong tier for design, code and the guardian.
Benchmarks below are vendor-reported unless the source says otherwise; check them before
relying on them.

| Tier | Examples (checked 2026-12-18) | $ per 1M in / out |
|---|---|---|
| strongest | GPT-6.3 Astra (Codex, with Persistent mode for runs of hours), GPT-6.2 Astra | 8 / 40 |
| strong | Claude Opus 5.5; open weights: Kimi K3, GLM-5.3 | 4 / 20; 1.7-2.5 / 5-14 |
| fast | GPT-6.1 Sol (Codex default), Claude Sonnet 5.5, Grok 4.7 | 2 / 6-10 |
| cheapest | Claude Haiku 5.5, GPT-6 Luna, DeepSeek V4.1 Flash, Gemini 3.8 Flash | 0.10-0.75 / 0.50-3.75 |

- Codex, Gemini CLI, Antigravity, Cursor and Copilot run the roles as general subagents with
  the role briefs (D15). Choose the session model in the host; if the host can set a
  subagent's model, follow the tiers above.
- Mixing vendors is fine: the orchestrator reads only the workers' JSON reports. A second vendor
  as the reviewer is the "second adversary" that `gamedev-method` asks for at aaa scope.

## Spending less

- Keep the run going in one session: the skills, brief and plan are cached after the first
  call and cost a twentieth or less on every later one.
- Workers get only their task, `game.yaml`, the brief and the contract; never paste the whole
  plan or logs into them (`game-orchestrator`, Dispatch).
- An orchestrator on the strongest model with workers on cheaper ones spends less of the
  expensive model, but more in total than one strong session doing everything when the job is
  short: one public test of Fable orchestrating Opus workers cost $20.70 against $10.73 for
  Fable alone on the same job. Use the role agents for long runs, where parallel workers and
  small contexts pay off.

## Sources

- Claude Code sub-agents (aliases, effort and model order, `CLAUDE_CODE_SUBAGENT_MODEL_FORCE`):
  https://code.claude.com/docs/en/sub-agents
- Claude models and prices: https://platform.claude.com/docs/en/about-claude/models/overview,
  https://platform.claude.com/docs/en/about-claude/pricing
- OpenCode models and agents (`provider/model#variant`, subagents inherit the session model):
  https://opencode.ai/docs/models, https://opencode.ai/docs/agents
- OpenCode Zen prices: https://opencode.ai/docs/zen
- Fast mode: https://platform.claude.com/docs/en/build-with-claude/fast-mode
- Coding model ranking and prices, December 2026 (vendor and board figures):
  https://www.morphllm.com/best-ai-model-for-coding
- GPT-6.3 Astra (release 2026-12-11, $8 / $40, Persistent mode):
  https://emergent.sh/learn/what-is-gpt-6-3-astra
- Fable orchestrating Opus workers, cost of one job in three set-ups:
  https://flaviocopes.com/fable-orchestrator
