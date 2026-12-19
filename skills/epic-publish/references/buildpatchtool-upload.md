# BuildPatchTool upload

Contents: The log · Upload pattern · CI wrapper · Test keys · Updates

The Developer Portal shows a command template with the IDs already filled; start from it. The
pattern below names every argument the tool requires, so a missing one is easy to spot.

## The log

Keep `docs/stores/epic.md` in the game project. No secrets in it.

```markdown
# Epic Games Store: Lantern Keeper
- Organization ID:            Product ID:
- Artifacts: Windows = <ArtifactId>, Mac = <ArtifactId>
- BuildPatchTool client: <ClientId> (secret in the EPIC_BPT_SECRET environment variable)
- Rating: IARC certificate ID; achievements: yes/no; crossplay: how
## Binaries
| Date | Artifact | BuildVersion | Manifest hash | Tested with key by | Live on |
```

## Upload pattern

Windows, from the folder holding `BuildPatchTool.exe` (download it from the portal):

```bat
set EPIC_BPT_SECRET=<paste the client secret here, in this terminal only>
BuildPatchTool.exe -OrganizationId="<org>" -ProductId="<product>" -ArtifactId="<artifact>" ^
  -ClientId="<client id>" -ClientSecretEnvVar="EPIC_BPT_SECRET" ^
  -mode=UploadBinary ^
  -BuildRoot="C:\work\lantern-keeper\builds\windows" ^
  -CloudDir="C:\work\bpt-cache\lantern-keeper" ^
  -BuildVersion="1.0.0-win64" ^
  -AppLaunch="LanternKeeper.exe" ^
  -AppArgs=""
```

- `BuildRoot`: absolute path to the tested build folder, nothing else in it.
- `CloudDir`: a local working folder the tool uses as a cache; keep it between uploads.
- `BuildVersion`: unique for every binary of the artifact.
- `AppLaunch`: the executable's path relative to `BuildRoot`.
- `AppArgs`: launch arguments; leave empty if none, but pass the argument.

The tool compares against earlier binaries and uploads only what changed. Read the whole console
output: success is at the end, and any error line means the binary is not usable.

## CI wrapper

Store the client secret as a CI secret mapped to `EPIC_BPT_SECRET`; keep the IDs in the CI
configuration. Run the same command on a Windows runner after `ship_check.py` passes, and save
the output as a build artifact. Making a binary live stays a manual portal step.

## Test keys

1. In the portal, set the new binary as the one served for testing (the portal's binaries page).
2. Generate access keys for the product and give one to each tester.
3. The tester redeems the key in the Epic Games Launcher, installs, and plays from the launcher.
4. Record who tested which BuildVersion in the log before making it live.

## Updates

Upload a new binary with a new `BuildVersion`, test it with a key, then make it live in the
portal. Keep earlier binaries: they allow a quick rollback.
