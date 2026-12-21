---
name: build-and-ship
description: >
  Turns a game project into release builds that are ready to upload, for Windows, Linux, macOS,
  web and Android, from Godot, Unity, Unreal or O3DE. Covers export templates and presets, one
  command per platform, size against the build budget, a check that no source art, secrets or
  editor folders leak into the build, a SHA-256 manifest, and signing notes. Use when the user
  says "make a build", "export the game", "the exe won't start", or "the build is huge". Not for
  store pages and uploads (use the store's publish skill, such as steam-publish) or the full
  launch list (use release-checklist).
---

# Build and ship

Deliver one tested, release-configuration build folder per target platform under
`builds/<platform>/`. Each folder is within the size budget, holds nothing that must not ship,
and has a manifest that proves the uploaded files are the ones that were tested.

## When to use

- First export of the game, or a new target platform.
- Every build that a player, tester, jam or store will receive.
- "The export fails", "templates missing", "the exe won't start on another PC", "build too big".
- Before handing folders to an upload skill.

**Not this skill:** store pages, upload commands and branches (`itch-publish`, `steam-publish`,
`epic-publish`, `gog-publish`, `google-play-publish`, `apple-publish`), the whole launch checklist (`release-checklist`), choosing and measuring budgets
(`performance-budgets`), engine scripting and build scripts' code (engine skills), testing the
build's gameplay (`verify`, `playtesting`).

## Inputs

- `game.yaml`: `engine.name`, `engine.version`, `targets` (platforms), `budgets.build_size_mb`,
  `game.scope`, `milestone`.
- The engine project: `export_presets.cfg` (Godot), the Build Profiles scene list (Unity),
  `.uproject` (Unreal), `project.json` (O3DE).
- `.forjia/decisions.json`: choices already taken. Ask the cards in Decision points that are not
  recorded there. Ask for any signing account or certificate separately (never ask for passwords
  in chat; they go into the engine's credential store).

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Which platforms do we build for now? | Every platform in `targets` (recommended once each dry run passes) / only your own computer's system first (fastest to test) / web browser first (easiest to share; itch.io file limits apply) | *Always*, at step 1 when `targets` is empty or lists more than one platform |
| The build is bigger than its size budget: what gives? | Compress textures and audio (recommended: players rarely notice) / raise the budget (longer download) / cut content | At step 4 when over budget |
| Who starts the build on a computer without the engine? | A tester or friend (recommended: closest to a real player) / you, on a second PC or a clean virtual machine / a hidden itch.io page (web builds) | At step 5 |
| Sign the Windows or macOS build? | Sign it with your certificate (recommended for a public release: no security warning) / ship unsigned to testers only (Windows warns; macOS refuses web downloads) | At step 6 for Windows or macOS builds |

## Workflow

1. **Dry run per platform.** Ask the platforms card first. `forjia engine build --platform <p> --configuration release --out
   builds/<p>/<file> --dry-run`. Godot: if it says there is no `export_presets.cfg` or asks for a
   preset, add presets first ([platform builds](references/platform-builds.md), Godot section;
   GUI steps with checks). Use the output names from `assets/build-matrix.md`.
2. **Build.** Run the same command without `--dry-run`. If it exits 3 with "Godot export
   templates", have the user install templates for the exact editor version (reference, Godot
   section), then run it again. Unity platforms other than windows/linux/macos, and Unity
   development builds: build script plus `forjia engine run --method` (reference, Unity).
   Unreal: `--configuration shipping`; O3DE: `--configuration release`.
3. **Check the folder.** `python skills/build-and-ship/scripts/ship_check.py builds/<p>
   --platform <p> --budget-mb <budgets.build_size_mb> --manifest builds/<p>-manifest.json`.
   It also runs the delivery gate (release-checklist's `delivery_gate.py`) on the game
   project (`--project`, default: the folder above the build with `game.yaml`): no build or
   zip ships without feature-qa's coverage all green, music the bot heard, and `CREDITS.md`
   copied into the build. Fix every problem at its source, never by deleting files from the
   folder. Exclude source files with export filters (Godot Resources tab, Unity: keep them
   outside `Assets/` or in an `Editor` folder, Unreal: outside `Content/`). Then rebuild.
4. **Budget.** `forjia budget --build builds/<p>`. Over budget: ask the build-size card;
   `performance-budgets` finds the
   heaviest assets (usually textures without compression, so run `textures-to-engine`; or
   uncompressed audio, so run `audio-to-engine`). Rebuild, then re-check.
5. **Smoke test.** `forjia engine run` tests the editor, not the build. Start the built launcher
   on a machine without the engine installed: ask the clean-machine card, and record who launched it, where, and that the game reached the main menu. Web: serve the
   folder (`python -m http.server -d builds/web`) and open it in a browser, or upload to a
   hidden itch.io page.
6. **Sign** where the platform needs it (reference, Signing); ask the signing card first. The user runs the signing
   commands with their certificate; then re-run `ship_check.py` and keep the new manifest.
7. **Hand over.** Give the folders, manifests and version string to the store's publish skill
   (`itch-publish`, `steam-publish`, `epic-publish`, `gog-publish`, `google-play-publish`,
   `apple-publish`). Record the build in the filled build matrix.

## Defaults

| Item | Default | Source |
|---|---|---|
| Configuration | Release (Godot), Shipping (Unreal), release (O3DE); never ship debug or Development builds | engine docs |
| Output layout | `builds/<platform>/`, one folder per platform, plus `builds/<platform>-manifest.json` | ForjIA convention |
| Version string | `MAJOR.MINOR.PATCH`, the same in the engine, the store upload and the manifest name | common practice |
| `build_size_mb` budget | jam 200, indie 2,000, aa 20,000, aaa per platform | `performance-budgets` starting table (common practice) |
| itch.io HTML5 | ≤ 1,000 files, ≤ 500 MB extracted, ≤ 200 MB per file, path ≤ 240 chars | itch.io HTML5 docs |
| Google Play | base module ≤ 500 MB compressed download; ≤ 4 GB per device in total | Android App Bundle FAQ |
| Godot web | Thread support off unless the host sends cross-origin isolation headers | Godot web export docs |
| Debug symbols | Keep `.pdb`/`.dSYM` per build in an archive outside the upload | common practice |
| Secrets | Godot `.godot/export_credentials.cfg`, keystores and certificates stay out of builds and version control | Godot export docs |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One platform (usually web or Windows); `ship_check.py` and a launch on another machine; no signing. |
| indie | Every platform in `targets`; manifests kept per version; build matrix filled; Windows signing if the budget allows, macOS notarised if shipping on Mac. |
| aa | Builds from CI on every milestone (engine command in the pipeline, `ship_check.py` as a failing step); symbol archives; per-platform budgets. |
| aaa | Build farm, platform holders' certification (TRC/XR/lotcheck) handled under NDA outside ForjIA; patch size budgets; reproducible builds tracked by manifest hash. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Build produced | `forjia engine build --platform <p> --configuration release` | exit 0; `data.artifact` exists |
| Folder clean and in budget | `ship_check.py builds/<p> --platform <p> --budget-mb <n> --manifest ...` | exit 0; manifest written; `delivery_gate` true |
| Budget | `forjia budget --build builds/<p>` | exit 0 |
| Launches outside the editor | launcher started on a machine without the engine | the user (or tester) confirms the main menu appears; logged in the build matrix |
| Uploaded = tested | compare the manifest of the tested folder with the uploaded folder | identical hashes |

## Gotchas

- **"No export template found"** → templates missing or for another Godot version → install the
  templates for that exact version (reference).
- **Godot writes the build to an odd folder** → a relative `--out` is relative to the folder
  holding `project.godot`, not the shell's folder → pass an absolute path or `builds/...`.
- **Works in the editor, crashes or is missing assets in the build** → resources loaded by a
  path string are not exported → Godot: add them to the export filter "include" list or
  reference them; Unity: put them in `Resources/` or Addressables; Unreal: add the folder to
  "Additional Asset Directories to Cook".
- **A zip for itch.io with no music, no CREDITS and no QA** → packaged before the game was
  finished → `ship_check.py` runs the delivery gate on the zip too; copy `CREDITS.md` into the
  build folder before zipping.
- **Wrong first scene** → Unity scene list or Godot main scene not set → fix the project setting
  and rebuild.
- **`.blend`/`.psd` inside the build** → source files inside the engine project → export
  filters, or move the sources to `art-src/` outside the project.
- **"Windows protected your PC" / "app is damaged" on macOS** → unsigned or not notarised →
  sign (Windows, optional) and notarise (macOS) (reference).
- **Web build is a blank page** → opened via `file://`, or threads on without isolation headers
  → serve over HTTP; turn Godot thread support off for itch.io.
- **Linux build "permission denied"** → the executable bit was lost in a zip made on Windows →
  `chmod +x`, or upload the folder with butler, which keeps it.
- **Build size doubled** → debug symbols or a leftover old build inside the folder → clean
  `builds/<p>/` before each build.

## Explain to the user

"I made a build for each platform you're targeting and checked it automatically. The size is
within your budget, and no work files, passwords or editor data slipped in. I also saved a
fingerprint of every file, so we can prove that what goes to the store is exactly what was tested.
The last step needs a person: open the game on a computer that doesn't have the engine
installed and confirm it reaches the menu."

## Resources

- [platform builds](references/platform-builds.md): read at steps 1, 2 and 6. Covers Godot
  templates and presets (GUI steps with checks), the Unity build script route, Unreal and O3DE
  notes, signing and notarisation, packaging, and published size limits.
- `assets/build-matrix.md`: copy into the game project at step 1, and fill a row per release.
- `scripts/ship_check.py`: run at steps 3 and 6. Checks the launcher, forbidden files, budget,
  itch.io HTML5 limits and debug files, writes the manifest and runs the delivery gate. Takes
  `--platform`, `--budget-mb`, `--manifest`, `--project` and `--json`.

## Related skills

- `loading-and-streaming`: shader caches and load times to test before shipping.
- `release-checklist`: everything else a launch needs (accessibility, licences, store assets).
- `performance-budgets`: setting `build_size_mb` and finding what makes a build heavy.
- `textures-to-engine`, `audio-to-engine`: the usual fixes for build size.
- `verify`, `playtesting`: testing the game itself.
- Engine skills (`engine-godot`, `engine-unity`, `engine-unreal`, `engine-o3de`): presets, build
  scripts and engine settings.
- `itch-publish`, `steam-publish`, `epic-publish`, `gog-publish`, `google-play-publish`,
  `apple-publish`: uploads, tracks, branches and store review.
- `decision-cards`: how every question here is asked.

## Sources

- Godot, Exporting projects (templates, `export_presets.cfg` vs `.godot/export_credentials.cfg`, command line export, extensions, relative paths): https://docs.godotengine.org/en/stable/tutorials/export/exporting_projects.html
- Godot command line tutorial (`--export-release`, `--export-debug`, `--export-pack`, `--headless`): https://docs.godotengine.org/en/stable/tutorials/editor/command_line_tutorial.html
- Godot, Exporting for the web (thread support, cross-origin isolation headers, itch.io compatibility): https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_web.html
- itch.io HTML5 upload limits: https://itch.io/docs/creators/html5
- Android App Bundle FAQ (500 MB base module, 4 GB per device): https://developer.android.com/guide/app-bundle/faq
- Unity command line arguments (`-buildTarget`, `-executeMethod`, `-batchmode`): https://docs.unity3d.com/Manual/EditorCommandLineArguments.html
- Unreal BuildCookRun via forjia's command builder (`src/forjia/engines/unreal.py`); Unreal packaging docs: https://dev.epicgames.com/documentation/en-us/unreal-engine/packaging-your-project
- Last verified: 2026-12.
