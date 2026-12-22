# Sources of game-orchestrator

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Codex persistent mode (a goal with checkable success criteria, run until met):
  https://the-decoder.com/openai-details-codexs-persistent-mode-for-keeping-gpt-6-3-astra-working-without-repeated-prompts/
- Orchestrator pattern with file-ownership contracts and a fresh reviewer (astra-orchestrator):
  https://www.agensi.io/skills/astra-orchestrator
- Building games with Astra (debug state interface, named test scenes, browser-driven tests):
  https://developers.openai.com/ja-JP/blog/how-to-build-games-with-astra
- Claude Code plugin agents (`agents/` folder): https://code.claude.com/docs/en/plugins-reference
- OpenCode agents (`mode: subagent`, the `subagent` tool, V1 frontmatter still read):
  https://opencode.ai/docs/agents/, https://opencode.ai/docs/tools/,
  https://opencode.ai/docs/migrate-v1/
- How closed the steps are per tier: match specificity to the task and test with every model,
  since a small one needs more guidance and a strong one less
  (https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices,
  https://geminicli.com/docs/cli/skills-best-practices/); step-by-step recipes can hold back the
  newest models (https://developers.openai.com/blog/rethinking-skills-and-prompts-for-gpt-6-astra).
  The three guides and their tiers are common practice, not measured (D67).
- Last verified: 2026-12-22.
