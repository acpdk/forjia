# Build matrix

Fill one row per target platform before the first release build. Keep the filled copy in
`docs/build-matrix.md` in the game project.

| Platform | Engine command | Output (`--out`) | Launcher `ship_check.py` expects | Signing | Store channel |
|---|---|---|---|---|---|
| windows | `forjia engine build --platform windows --configuration release` | `builds/windows/<Game>.exe` | `.exe` | optional Authenticode | itch `windows` / Steam Windows depot |
| linux | `forjia engine build --platform linux --configuration release` | `builds/linux/<Game>.x86_64` | `.x86_64` or executable file | none | itch `linux` / Steam Linux depot |
| macos | `forjia engine build --platform macos --configuration release` | `builds/macos/<Game>.app` (Godot: `.zip` off macOS) | `.app`, `.zip` or `.dmg` | Developer ID + notarisation | itch `osx` / Steam macOS depot |
| web | `forjia engine build --platform web --configuration release` | `builds/web/index.html` | `index.html` + `.wasm`/`.js` | none | itch `html` |
| android | `forjia engine build --platform android --configuration release` | `builds/android/<Game>.aab` (Play) or `.apk` | `.apk` or `.aab` | release keystore | Google Play / itch `android` |

Configuration names per engine: Godot `release`/`debug`; Unreal `shipping`/`development`;
O3DE `release`/`profile`; Unity CLI builds have none (development builds need a build script).

Per release, record: version string, engine version, commit, `ship_check.py` manifest path,
size in MB, and who tested it on which machine.
