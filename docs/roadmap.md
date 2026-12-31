# Roadmap

## 0.1 (done)

145 skills (203 today), the `forjia` toolkit and MCP server, one-command install for eight agents, Godot
engine operations tested with Godot 4.8, CI on Linux, macOS and Windows.

## 0.2: one shot, proven on real projects

Done: one-shot runs (one kickoff round, `game-orchestrator`, nine role agents (seven builders and judges, the soul guardian and the cold reader of its text), bot fun gate,
checkpoints and resume, final report) with the eval briefs in `evals/one-shot/`. Games with a
soul (`game-soul`): a personal seed, core emotion and odd rule at kickoff, a style bible, a
cliché scan, a screenshot test and a soul guardian agent.

Exit criteria:
- A person outside the project builds a small game with ForjIA from `gamedev-start` to a build.
- Each eval brief in `evals/one-shot/` run end to end by an agent with zero questions after the
  kickoff, builds that start and every acceptance criterion passed (D13).
- A report of every Unity and Unreal operation on a reference machine (D2); both already work in the
  maintainer's own use.
- Unverified agent paths confirmed or corrected (D4); copied-skill edits survive uninstall (D1).
- No critical debt.

## 0.3: engine parity and harder testing

Done: ForjIA Engine, made for agents, through the twelve operations of the contract, the playing bot and the
plan of a one-shot run (`engine-forjia`).

Exit criteria:
- A one-shot run makes a whole game with ForjIA Engine (D104).
- Scene, input and capture operations through the CLI for Unity, Unreal and O3DE (D3).
- Fuzzing of the parsers and mutation testing of install and engine code (D5).
- An adversarial review by a second model on the whole toolkit.
