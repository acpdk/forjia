# Sources of threejs-physics

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Rapier JavaScript guide: https://rapier.rs/docs/user_guides/javascript/getting_started_js
- Rapier package types (0.21.0), read for the character controller, sensors and ray casts:
  https://www.npmjs.com/package/@dimforge/rapier3d-compat
- three-mesh-bvh: https://github.com/gkjohnson/three-mesh-bvh
- recast-navigation: https://github.com/isaac-mason/recast-navigation-js
- Versions from the npm registry on 2026-12-22. Both modules ran together in headless Chromium
  with three.js 0.187.0 on that date: a step, a 20 degree slope, a jump, a 200 m/s body against a
  wall, a zone, a pick and a path around a wall. Download sizes were measured on that build.
