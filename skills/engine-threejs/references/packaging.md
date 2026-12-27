# three.js: desktop and phone builds

Contents: desktop · phones · before release

`forjia engine build --platform P` builds `dist/` and wraps it. It installs the packages it needs
in the project the first time. Files it writes once are yours to edit; it never replaces them.

## Desktop (Electron)

| Item | Where |
|---|---|
| Window, size, full screen | `desktop/main.cjs` |
| App id, name, icon, targets | `electron-builder.json` |
| Result | `release/win-unpacked`, `release/linux-unpacked` or `release/mac` |

- The result is an app folder, which is what Steam and itch.io upload. For an installer, change
  `"target": "dir"` to `nsis` (Windows), `AppImage` (Linux) or `dmg` (macOS).
- The app carries its own Chromium, so the game looks the same on every PC and adds about
  280 to 360 MB on disk before the game's own files (measured on an empty project, 2026-12-22).
- The game is served from `game://app/`, a secure origin. `file://` would block modules and WebGPU.
- Saves: `localStorage` and IndexedDB work and stay with the user's app data.
- The Linux and Windows folders build on Linux. Build and sign macOS on a Mac.

## Phones (Capacitor)

1. Install Bun 1.4 or newer; it runs Capacitor 9, so Node.js is not needed.
2. `forjia engine build --platform android` (or `ios`) writes `android/` or `ios/` and copies the
   game in. It answers `ok: false` with `data.steps`, because compiling needs the vendor's tools.
3. Android: Android Studio or an Android SDK in `ANDROID_HOME`, then the Gradle command in the
   steps. iOS: a Mac with Xcode.
4. Commit the native folder: icons, permissions and signing settings live there. Run the command
   again after each change to the game.

The phone's own web view draws the game, so the renderer depends on the phone: check
`data.backend`-style readouts on a real device and measure the frame rate there.

## Before release

- Replace the `com.example.*` id in `electron-builder.json` and `capacitor.config.json` before
  the first store upload; stores do not let it change afterwards.
- Unsigned Windows and macOS builds show a warning to the player. Signing needs the person's own
  certificate or developer account, so it goes in the report as their step.
- Store pages and uploads: `build-and-ship`, `steam-publish`, `itch-publish`,
  `google-play-publish`, `apple-publish`.
