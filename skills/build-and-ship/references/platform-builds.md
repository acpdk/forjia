# Platform builds per engine

Contents: Godot (templates, presets, command line, web, Android) · Unity · Unreal · O3DE ·
Signing and notarisation · Packaging for upload · Store and host size limits

## Godot

**Export templates.** One set per exact engine version (4.x.y must match the editor). To install:
`forjia engine build` exits 3 with "Godot export templates" when they are missing. Ask the user
to follow these steps:

1. Open the project in the Godot editor. Check: the editor version in the title bar matches
   `engine.version` in `game.yaml`.
2. Editor > Manage Export Templates > Download and Install. Offline, use "Install from File"
   with the `.tpz` from godotengine.org/download. Check: the dialog lists the version as
   installed.
3. Run `forjia engine build --platform <p> --dry-run` again. Check: it names a preset and an
   output path, and exits 0.

**Export presets.** `export_presets.cfg` sits in the project root. Godot's docs say it is safe to
commit. Passwords and encryption keys go in `.godot/export_credentials.cfg`, which must not be
committed. A fresh clone therefore loses signing passwords; copy that file across by hand. Add
presets in Project > Export (GUI only):

1. Project > Export > Add... > choose the platform. Check: a preset appears in the list.
2. Name it after the platform (`Windows Desktop`, `Linux`, `Web`, `Android`). `forjia` matches
   `--platform` against the preset's platform field, and `--preset` against its exact name.
   Check: the name has no typo; it must match `--preset` exactly.
3. Set Export Path to `builds/<platform>/<Game>.<ext>`. Check: `export_presets.cfg` now holds
   `export_path=`.
4. Resources tab > Filters to exclude: add `*.blend, *.psd, *.kra, *.xcf, *.aup3` and other
   source files that sit inside the project. Check: `ship_check.py` later reports no source files.

**Command line (what `forjia engine build` runs).** It runs
`godot --headless --export-release|--export-debug <preset> <path>`; `--configuration debug`
picks `--export-debug`. A relative output path is relative to the folder that holds
`project.godot`, not to the current directory. Extensions: Windows `.exe`; macOS `.app` or
`.zip` (`.dmg` only when exporting from macOS); Linux anything, usually `.x86_64`; Android
`.apk`; iOS `.zip`. Web: the docs list `.zip`, but the usual output is
`builds/web/index.html` in a folder, which itch.io takes after zipping. `--export-pack` writes
only the `.pck`/`.zip` data pack (for patches or DLC); run it directly with Godot, because
`forjia` does not wrap it.

**Web.** With "Thread Support" on, the host must send cross-origin isolation headers
(`Cross-Origin-Opener-Policy: same-origin`, `Cross-Origin-Embedder-Policy: require-corp`).
Godot's docs call the single-threaded export more compatible with stores such as itch.io, so
keep thread support off unless the host is known to send the headers. Test the uploaded page in
a browser either way.

**Android.** Needs the Android SDK, a JDK and a keystore. For a Gradle build, run
`--install-android-build-template` (Godot command line) once. Release signing: the keystore path,
user and password go in the preset, and the password lands in
`.godot/export_credentials.cfg`. Never let a keystore into the build folder or version control;
`ship_check.py` fails on `.keystore`/`.jks`.

## Unity

`forjia engine build --platform windows|linux|macos` runs the editor in batch mode with
`-buildTarget Win64|Linux64|OSXUniversal` and `-buildWindows64Player` /
`-buildLinux64Player` / `-buildOSXUniversalPlayer`. Output: `Builds/<platform>/<Project>.exe`,
`.x86_64` or `.app`. Other platforms (Android, iOS, WebGL, consoles) need a build script: a
static C# method in an `Editor/` folder that calls `BuildPipeline.BuildPlayer`; the engine skill
(`engine-unity`) writes it. Run it with `forjia engine run --method Namespace.Class.Method`
(batch mode with `-executeMethod`; `forjia engine build` itself does not take `--method`). That
call uses the shorter open/run timeout, so long builds may need Unity's own command line
(`-batchmode -quit -projectPath <p> -executeMethod <m> -logFile -`) run directly. The script
owns the scene list, `BuildOptions` and the output path. Scenes come from
File > Build Profiles (Build Settings in older versions); the scene list is the first thing to
check when a build opens the wrong scene. The target platform module must be installed through
Unity Hub, or the build fails with an unsupported build target error.

## Unreal

`forjia engine build --platform windows|linux|macos|android|ios --configuration shipping|development`
runs `RunUAT BuildCookRun -build -cook -stage -pak -archive -archivedirectory=<out>
-clientconfig=<Config> -unattended`. The default configuration is Shipping. The archive folder
holds `<Platform>/` with the launcher and `Content/Paks`. Cross-compiling Linux from Windows
needs Epic's clang toolchain. Android needs the SDK/NDK versions that the engine release names.
A first cook can take an hour or more, so give it the full timeout. Shipping builds strip the
console and logging. To diagnose, build Development, but never upload it.

## O3DE

`forjia engine build --configuration profile|release` builds the `<Project>.GameLauncher`
target. It configures once with `cmake -B <build dir> -S <project> -G "Ninja Multi-Config"` if
the build folder is missing (the command tells you). A shippable package also needs the asset
bundler (Asset Processor batch, then a release-layout export). Follow O3DE's
"Project Export" docs for your installed version: the `export_project` script options change
between releases, so check `--help` before using them.

## Signing and notarisation

Players see warnings, or the game does not start at all, without these. All three need the
user's accounts and certificates, so the agent prepares commands and the user runs or approves
them.

| Platform | What | Without it |
|---|---|---|
| Windows | Authenticode signature (`signtool sign /fd SHA256 /tr <timestamp URL> /td SHA256 <exe>`) | SmartScreen "Windows protected your PC" on download |
| macOS | `codesign --deep --options runtime --sign "Developer ID Application: ..." Game.app`, then `xcrun notarytool submit Game.zip --wait` and `xcrun stapler staple Game.app` | Gatekeeper refuses to open the app downloaded from the web |
| Android | Release keystore (APK v2+ signing; for Play, upload key with Play App Signing) | Play rejects the upload; devices refuse unsigned APKs |
| Linux, web | None required | n/a |

Steam does not require Windows code signing, and itch.io does not require it either. Unsigned
indie builds are common, and the SmartScreen warning fades as the file gains reputation. Steam
on macOS still needs notarised apps for a smooth launch. Verify these flags against each tool's
current docs before running them: signing tools change, and the exact flags above are the
commonly documented ones, not tested here.

## Packaging for upload

- One folder per platform, `builds/<platform>/`, then `ship_check.py` with `--manifest`.
- itch.io: hand the folder to upstream `itch-publish` (`butler push builds/<platform>
  user/game:<channel> --userversion <v>`). butler diffs, so do not zip first.
- Steam: hand the folders to upstream `steam-publish`. The folders become depot content in
  `app_build`/`depot_build` `.vdf` scripts, uploaded with steamcmd.
- Web zip for manual itch upload: zip the folder contents, not the folder, so `index.html` is at
  the zip root.
- Version: the same string goes in the engine project version, the butler `--userversion` or
  the Steam build description, and the manifest file name.

## Store and host size limits (published)

| Host | Limit | Source |
|---|---|---|
| itch.io HTML5 | ≤ 1,000 files, ≤ 500 MB extracted, ≤ 200 MB per file, path ≤ 240 chars (they can lift it on request) | itch.io/docs/creators/html5 |
| Google Play (AAB) | Base module ≤ 500 MB compressed download; ≤ 4 GB total compressed download per device | developer.android.com/guide/app-bundle/faq |
| Steam | No small per-build cap documented in the sources read here; SteamPipe chunks at about 1 MB and uploads only changes | upstream `steam-publish` |
