# three.js: project layout, setup and publishing

## Install

| Tool | Why | How |
|---|---|---|
| Node.js LTS (22 or newer) and npm | runs Vite, Vitest and the browser driver | https://nodejs.org/ or `forjia setup plan` |
| Chromium for Playwright | `run` and `capture` | `npx playwright install chromium` in the project, once per machine |

Check: `forjia engine project.info` shows `installed: true`, then `forjia engine run` passes.

## Layout

```text
game/
├── index.html              # canvas page; loads src/main.js
├── vite.config.js          # base './', 127.0.0.1 dev server
├── package.json            # three pinned with ~, dev: vite, vitest, playwright
├── src/
│   ├── main.js             # entry; calls startGame({ renderer })
│   ├── input-map.json      # forjia engine input.map
│   ├── scenes/*.json       # forjia engine scene.create / scene.add
│   ├── scripts/*.js        # forjia engine script.add
│   ├── assets/{models,textures,audio}/
│   ├── lib/                # modules copied from skills, such as physics-world.js
│   └── forjia/             # runtime.js and input.js, owned by forjia
├── tests/*.test.js         # Vitest
├── dist/                   # build output, not committed
├── release/                # desktop apps, not committed
└── .forjia/                # logs, captures, preview build, not committed
```

Names: lowercase with hyphens for scenes, scripts and assets (`level-01.json`, `hero.glb`),
matching `asset-conventions`.

## Git

- `.gitignore`: `project.create` writes a minimal one (`node_modules/`, `dist/`, `release/`, `.forjia/`);
  `env/gitignore/threejs.gitignore` is the full version.
- `.gitattributes`: `env/gitattributes/threejs.gitattributes` followed by
  `common.gitattributes`; `forjia setup apply` writes both. Models, images and audio go through
  Git LFS.
- Commit `package-lock.json` so every machine installs the same versions; CI uses `npm ci`.

## Publishing

1. `forjia engine build`.
2. Zip the contents of `dist/` (the zip's top level holds `index.html`).
3. On itch.io: kind of project HTML, upload the zip, tick "This file will be played in the
   browser", set the viewport size to the game's design resolution.
4. Other hosts (GitHub Pages, Cloudflare Pages, Netlify) serve `dist/` as static files; no
   server code is needed.

Mobile browsers: test touch input with `web-game-playtest` on a phone viewport, and keep the
first download small, because phones on mobile data drop slow pages.
