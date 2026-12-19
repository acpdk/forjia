# GOG builds

Contents: The log · Build Creator · Pipeline Builder · Branches · Testing in GOG GALAXY

Pipeline Builder's arguments and the project file are documented on GOG's pages listed at the
end; read the current page before writing a project file, and never guess a field name.

## The log

Keep `docs/stores/gog.md` in the game project. No passwords in it.

```markdown
# GOG: Lantern Keeper
- Submitted: YYYY-MM-DD; answer: YYYY-MM-DD; product manager contact:
- Product ID:          Branches: Staging (password in the person's password manager)
## Builds
| Date | Platform | Version name | Branch | Manifest hash | Tested on | Told the PM |
## Checklist delivered
| Item | Sent | Notes |
```

## Build Creator

The window tool from the Developer Portal. For a first upload:

1. Create a project for the product and platform; point it at the build folder.
2. Set the executable and working folder, the languages, and the version name.
3. Build, then publish to Staging (or another pre-release branch).
4. Public branches are published from the portal's Builds & Branches page.

## Pipeline Builder

The command-line tool for repeat uploads and CI, for Windows, macOS and Linux. The build step
reads a JSON project file and writes a local repository:

```bash
# macOS or Linux; on Windows run GOGGalaxyPipelineBuilder.exe
./GOGGalaxyPipelineBuilder build-game project.json --output "game_repository"
```

Then `publish-build` sends that repository to a branch. Its arguments (account, branch, branch
password, build ID) are on GOG's `publish-build` page; the branch name and password are on the
portal's Branches tab, the build ID on the Builds tab. Keep the password in a CI secret.

Run `--help` on each command for the installed version's arguments.

## Branches

- Upload to Staging or another password-protected branch first.
- Version names are unique across branches; Windows, macOS and Linux builds may share one.
- Do not unpublish or delete earlier builds in the portal; GOG uses them.

## Testing in GOG GALAXY

1. In the GOG GALAXY client, open the game's installation settings, choose the beta channel
   (branch) and enter its password; the menu names can move between client versions.
2. Install on a clean machine or user account, start it from the client, and run the `verify`
   smoke test.
3. Turn the network off and start again: single-player must work (DRM-free).
4. Check achievements, cloud saves and overlay if the GALAXY SDK is in.
5. Send the version name and branch to the product manager.

Sources: https://docs.gog.com/pb-quick-start/ · https://docs.gog.com/pb-build-game/ ·
https://docs.gog.com/pb-publish-build/ · https://docs.gog.com/build-delivery/
