// Entry point. Game code lives in src/scripts and is attached to scene nodes
// (forjia engine script.add); scenes are data in src/scenes (forjia engine scene.create).
import { startGame } from './forjia/runtime.js';

// 'webgpu' falls back to WebGL 2 by itself. Use 'webgl' only for GLSL materials or EffectComposer.
startGame({ renderer: 'webgpu' });
