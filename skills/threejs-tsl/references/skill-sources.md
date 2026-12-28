# Sources of threejs-tsl

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- three.js documentation, TSL (node functions, `compute`, `instancedArray`, `instanceIndex`,
  control flow): https://threejs.org/docs/TSL.html
- three.js wiki, "Three.js Shading Language" (imports, `Fn`, `uniform`, NodeMaterial slots,
  `varying`): https://github.com/mrdoob/three.js/wiki/Three.js-Shading-Language
- three.js r187 source: `renderAsync()` deprecated in r181, `PostProcessing` renamed
  `RenderPipeline` in r183 (`src/renderers/common/Renderer.js`, `PostProcessing.js`).
- Atmosphere (`references/open-sky.md`): https://github.com/takram-design-engineering/three-geospatial
  (`packages/atmosphere/WEBGPU.md` and the source of 0.19.1, MIT). Rendered on 2026-12-27 with
  three.js 0.187.0 at several sun heights, alone and inside `realistic-pipeline.js`; with three.js
  0.184.0 it ran without the plugin.
- Anti-aliasing: source of `TRAANode.js`, `TAAUNode.js` and `TemporalReprojectNode.js` in the 0.187.0
  package; claims of US 10,116,916: https://patents.justia.com/patent/10116916. Read 2026-12-28.
- Last verified: 2026-12-19 with three.js 0.187.0: `assets/toon-water.js` and the compute
  example in the reference render in headless Chromium on the WebGL 2 backend (no GPU adapter
  for WebGPU was available there).
