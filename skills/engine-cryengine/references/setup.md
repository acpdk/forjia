# CRYENGINE 5.7 LTS: install and settings for AI work

## Before installing

Confirm with the user: Windows host, acceptance of manual steps, and that the public engine has
had no new public release since 5.7.1 LTS (May 2022). Offer Unreal (`engine-unreal`) or O3DE
(`engine-o3de`) first.

## Install

1. Create or sign in to a CRYENGINE account at https://www.cryengine.com/.
2. Download and install the CRYENGINE Launcher (Windows only; `env/tools.yaml` lists it as
   manual).
3. In the Launcher, install engine version 5.7 LTS (the latest public SDK, 5.7.1).
4. For C++ projects: Visual Studio with the C++ desktop workload and the Windows SDK version the
   5.7 release notes require (check the release notes; not re-verified here).
5. `forjia env detect` cannot detect the engine reliably; set `engine.path` in `game.yaml` to
   the project folder.

## Settings for AI work

- Keep the project inside the game repository folder so the agent can read logs and files.
- Turn on frequent saves and backups in Sandbox preferences (names vary; check the Preferences
  window).
- Leave log files in the project folder (default `Game.log`) so `forjia engine logs` finds them.
- No MCP server or plugin exists for agent control; do not install third-party editor bridges.

## Checks

- `forjia engine project.info` returns the `.cryproject` data.
- After the first Sandbox session, `forjia engine logs` finds a log and reports zero errors.
