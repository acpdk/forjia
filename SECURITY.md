# Security

## Reporting

Report a vulnerability privately through GitHub's "Report a vulnerability" on this repository.
Do not open a public issue. Expect a first answer within 7 days.

Scope: the latest `main`. ForjIA has had no external security audit; its security model and
checks are in [docs/FOUNDATIONS.md](docs/FOUNDATIONS.md).

## What ForjIA does on your computer

- `forjia install` creates symlinks (or copies with `--copy`) in each agent's skill folder and adds
  one MCP server entry named `forjia`. `forjia uninstall` removes only what it added, using the
  manifest it wrote.
- `forjia mcp` runs on stdio only. It never listens on the network: only
  `graphics_test` serves a page to this computer, as below. Over MCP, `blender_run` runs only
  scripts that ship with forjia or its skills; child processes never read the MCP stream.
- `forjia graphics test` serves one page on `127.0.0.1`, at an address with a random part, to a browser
  it starts with an empty profile, without a window unless `--window` is given; both end with the test. `services connect`
  and `watch` also serve pages only on `127.0.0.1`.
- Commands touch the network only when they say so (`install`, `setup apply`, `asset search`). Asset
  downloads ask only a fixed list of sites, over HTTPS and also after a redirect; the key of a site
  goes in a header, to that site alone. Everything else is local and supports `--dry-run` when it writes.
- You can deny the network, a site, the graphics card, running games or Blender, on the whole computer
  or in one game: `forjia access` ([permissions](docs/TOOLKIT.md#permissions)). It limits what ForjIA
  does. It does not limit an agent, which has its own terminal and its own permissions.
- No operation asks for administrator rights.
- `forjia setup apply` performs only the actions marked safe in `forjia setup plan`; the rest are
  printed as steps for you to run.

## Engine and tool MCP servers

Some engines and tools have their own MCP servers (Unity, Unreal, Blender add-ons). Several of
them can run arbitrary code inside the editor. The `tool-setup` skill explains how to pin
versions, keep them on `127.0.0.1` and keep secrets out of config files, and
`tool-setup/scripts/check_mcp_config.py` checks an agent's MCP config for these problems.
