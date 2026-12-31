# Sources of color-grading-and-post

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Unreal Engine, "Using Lookup Tables for Color Grading" (16³ LUT as a 256 × 16 texture, Color
  Lookup Table texture group, no mipmaps).
- Unity HDRP, "Authoring LUTs in Photoshop" (Grading LUT Size, 32 recommended, .cube import).
- Adobe Cube LUT Specification 1.0 (.cube format, red changes fastest).
- Lift / gamma / gain grading and post-effect restraint: common practice in colour grading.
- three.js r187 source: `Lut3DNode.js`, `LUTPass.js`, `LUTImageLoader.js`, `LUTCubeLoader.js`
  (https://github.com/mrdoob/three.js/tree/r187/examples/jsm).
- postprocessing 6.39.6, README (frame buffers, tone mapping) and `package.json` (three range):
  https://github.com/pmndrs/postprocessing.
- Last verified: 2026-12-18; the three.js and postprocessing parts on 2026-12-31.
