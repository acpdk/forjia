// ForjIA runtime: builds a three.js scene from src/scenes/*.json, runs the scripts attached
// to its nodes and reports its state on window.__forjia for `forjia engine run|capture`.
// Owned by forjia: put the game's own code in src/scripts/, so that this file can be replaced by a
// newer version (copy it, with vite.config.js, from a project made with `forjia engine
// project.create` elsewhere). vite.config.js builds only the scripts a scene names.
//
// Renderer: 'webgpu' (default) is WebGPURenderer, which falls back to WebGL 2 by itself and draws
// node materials (TSL) only. 'webgl' is WebGLRenderer, for GLSL ShaderMaterial, onBeforeCompile
// and EffectComposer. Set it in src/main.js: startGame({ renderer: 'webgl' }).
//
// The loop draws at most 60 frames a second, also on a faster screen, so that an open game does not
// take the whole graphics card. Change it with startGame({ maxFps: 120 }).
//
// `?measure` in the address keeps the time of every frame, for `forjia engine measure`.
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { createInput } from './input.js';
import inputMap from '../input-map.json';

// Every feature may keep its scenes, scripts and media in its own folder of src/. A scene or script
// name is a path from src/scenes/ or src/scripts/ (`test/greybox`), else from src/
// (`levels/level-01/main`).
const SCENES = import.meta.glob(['../**/*.json', '!../assets/**', '!../input-map.json'], { eager: true, import: 'default' });
const SCRIPTS = import.meta.glob(['../**/*.js', '!../forjia/**', '!../assets/**', '!../main.js', '!../**/*.test.js', '!../**/forjia_bot*.js']);
const ASSETS = import.meta.glob(['../assets/**/*', '../**/*.{glb,gltf,bin,png,jpg,jpeg,webp,ktx2,hdr,ogg,mp3,wav,woff2}'], { eager: true, query: '?url', import: 'default' });
const MAX_DT = 0.1;
const SLOW_MS = 10000; // a large first load on a slow connection may pass it: it is only a message
const FIXED_DT = 1 / 60;
const DEG = Math.PI / 180;
let THREE; // the three.js build of the chosen renderer, set once by startGame

const status = { ready: false, frames: 0, scene: null, state: {}, error: null, backend: null };
window.__forjia = status;

export function assetUrl(path) {
  const key = '../' + path.replace(/^src\//, '');
  const url = ASSETS[key];
  if (!url) throw new Error(`Asset not found: ${path} (import it with forjia engine asset.import)`);
  return url;
}

function sceneData(name) {
  const data = SCENES[`../scenes/${name}.json`] || SCENES[`../${name}.json`];
  if (!data) throw new Error(`Scene not found: src/scenes/${name}.json or src/${name}.json`);
  return data;
}

function material(node) {
  const color = new THREE.Color(node.color || '#9aa4b2');
  return new THREE.MeshStandardMaterial({ color, roughness: 0.8 });
}

const GEOMETRY = {
  box: () => new THREE.BoxGeometry(1, 1, 1),
  sphere: () => new THREE.SphereGeometry(0.5, 32, 16),
  capsule: () => new THREE.CapsuleGeometry(0.5, 1, 8, 16),
  cylinder: () => new THREE.CylinderGeometry(0.5, 0.5, 1, 32),
  plane: () => new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2),
};

async function buildNode(node, game) {
  const type = node.type || 'group';
  if (GEOMETRY[type]) {
    const mesh = new THREE.Mesh(GEOMETRY[type](), material(node));
    mesh.castShadow = mesh.receiveShadow = Boolean(game.shadows);
    return mesh;
  }
  if (type === 'camera') {
    if (game.kind === '2d') {
      const half = (node.size || 10) / 2;
      const camera = new THREE.OrthographicCamera(-half, half, half, -half, 0.1, 1000);
      if (node.width) camera.userData.view = { width: node.width, height: node.size || 0 };
      return camera;
    }
    return new THREE.PerspectiveCamera(node.fov || 60, 1, node.near || 0.1, node.far || 500);
  }
  if (type === 'light') {
    if (node.light === 'ambient') return new THREE.HemisphereLight(0xffffff, 0x444455, node.intensity ?? 1);
    const light = new THREE.DirectionalLight(node.color || 0xffffff, node.intensity ?? 2.5);
    light.castShadow = Boolean(game.shadows);
    return light;
  }
  if (type === 'asset') {
    const gltf = await game.loader.loadAsync(assetUrl(node.asset));
    const root = gltf.scene;
    root.userData.animations = gltf.animations;
    if (gltf.animations.length) {
      const mixer = new THREE.AnimationMixer(root);
      root.userData.mixer = mixer;
      game.mixers.push(mixer);
    }
    return root;
  }
  if (type === 'sprite') {
    const texture = await new THREE.TextureLoader().loadAsync(assetUrl(node.asset));
    texture.colorSpace = THREE.SRGBColorSpace;
    return new THREE.Sprite(new THREE.SpriteMaterial({ map: texture }));
  }
  return new THREE.Group();
}

function place(object, node) {
  object.name = node.name;
  if (node.position) object.position.fromArray(node.position);
  if (node.rotation) object.rotation.set(...node.rotation.map((v) => v * DEG));
  if (node.scale) object.scale.fromArray(node.scale);
  if (node.target && object.lookAt) object.lookAt(new THREE.Vector3(...node.target));
  object.userData.props = node.props || {};
}

async function attachScript(name, object, game) {
  const load = SCRIPTS[`../scripts/${name}.js`] || SCRIPTS[`../${name}.js`];
  if (!load) throw new Error(`Script not found: src/scripts/${name}.js or src/${name}.js`);
  // A top-level await that never ends leaves a black page and no error, so say where to look.
  const slow = setTimeout(() => console.error(`Script ${name} has not loaded after ${SLOW_MS / 1000} s: a top-level `
    + 'await, in it or in a script built with it, may never end'), SLOW_MS);
  const module = await load().finally(() => clearTimeout(slow));
  const instance = (await module.default(object, game)) || {}; // a script may be async
  game.scripts.push(instance);
}

export async function loadScene(name, game) {
  const data = sceneData(name);
  const scene = new THREE.Scene();
  scene.name = name;
  if (data.background) scene.background = new THREE.Color(data.background);
  game.kind = data.kind || '3d';
  game.shadows = Boolean(data.shadows);
  game.renderer.shadowMap.enabled = game.shadows;
  const byName = new Map([['root', scene]]);
  const built = [];
  for (const node of data.nodes || []) {
    if (byName.has(node.name)) throw new Error(`Duplicate node name in ${name}: ${node.name}`);
    const object = await buildNode(node, game);
    place(object, node);
    byName.set(node.name, object);
    built.push([node, object]);
  }
  for (const [node, object] of built) {
    const parent = byName.get(node.parent || 'root');
    if (!parent) throw new Error(`Node ${node.name}: parent ${node.parent} not found`);
    parent.add(object);
  }
  game.scene = scene;
  game.camera = built.find(([, o]) => o.isCamera)?.[1] || defaultCamera(game.kind);
  game.find = (nodeName) => byName.get(nodeName);
  resize(game); // the loop may draw this camera while the scripts below still load
  for (const [node, object] of built) if (node.script) await attachScript(node.script, object, game);
  for (const script of data.scripts || []) await attachScript(script, scene, game);
  status.scene = name;
  return scene;
}

// Frees what a scene left keeps on the graphics card; without it every level visited stays there.
// three.js uploads again anything another scene still uses. A render target's texture has no copy
// to upload, so it is left to the script that made it.
function disposeScene(scene) {
  scene.traverse((object) => {
    object.geometry?.dispose();
    object.skeleton?.dispose();
    if (object !== scene) object.dispose?.(); // lights with shadows, instanced meshes
    for (const surface of [object.material].flat()) {
      if (!surface) continue;
      for (const value of Object.values(surface)) {
        if (value?.isTexture && !value.isRenderTargetTexture) value.dispose();
      }
      surface.dispose();
    }
  });
}

function defaultCamera(kind) {
  if (kind === '2d') return new THREE.OrthographicCamera(-5, 5, 5, -5, 0.1, 1000);
  const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 500);
  camera.position.set(0, 2, 6);
  camera.lookAt(0, 0, 0);
  return camera;
}

// True when a frame is due. Keeps the average rate on any screen: at 144 Hz it draws every second or
// third refresh.
export function frameCap(maxFps) {
  const gap = 1000 / maxFps;
  const slack = gap / 5; // a screen's own clock wavers by a few milliseconds
  let next = 0;
  return (now) => {
    if (now < next - slack) return false;
    next = Math.max(next + gap, now);
    return true;
  };
}

function resize(game) {
  const width = window.innerWidth;
  const height = window.innerHeight;
  game.renderer.setSize(width, height, false);
  const camera = game.camera;
  if (camera.isPerspectiveCamera) {
    camera.aspect = width / height;
  } else if (camera.isOrthographicCamera) {
    const { view } = camera.userData; // the area a scene with a camera `width` always shows whole
    const half = view ? Math.max(view.width * (height / width), view.height) / 2 : (camera.top - camera.bottom) / 2;
    camera.top = half;
    camera.bottom = -half;
    camera.left = -half * (width / height);
    camera.right = half * (width / height);
  }
  camera.updateProjectionMatrix();
}

// Milliseconds of each frame drawn since reset(): from the last frame, in the game's own code, and on
// the graphics card, which answers some frames later and only where the browser gives those times.
function createMeter(renderer) {
  const times = { frame_ms: [], cpu_ms: [], gpu_ms: [], compute_ms: [], draw_calls: null, triangles: null };
  const waiting = new Set();
  let last = null;
  async function readCard(kind, list) {
    if (!renderer.backend || waiting.has(kind)) return; // WebGLRenderer has no such times
    waiting.add(kind);
    const ms = await renderer.resolveTimestampsAsync(kind).catch(() => undefined);
    waiting.delete(kind);
    if (Number.isFinite(ms)) list.push(ms);
  }
  status.measure = Object.assign(times, {
    reset() {
      for (const list of [times.frame_ms, times.cpu_ms, times.gpu_ms, times.compute_ms]) list.length = 0;
      last = null;
    },
  });
  return (now, cpu) => {
    if (last !== null) times.frame_ms.push(now - last);
    last = now;
    times.cpu_ms.push(cpu);
    const { render, compute } = renderer.info;
    if (render.drawCalls !== undefined) {
      times.draw_calls = render.drawCalls;
      times.triangles = render.triangles;
    }
    readCard('render', times.gpu_ms);
    if (compute?.frameCalls) readCard('compute', times.compute_ms);
  };
}

async function createRenderer(kind, trackTimestamp) {
  if (kind !== 'webgpu' && kind !== 'webgl') throw new Error(`Unknown renderer: ${kind} (webgpu or webgl)`);
  // Both builds share three.core.js, so classes imported from 'three' work with either one.
  THREE = kind === 'webgl' ? await import('three') : await import('three/webgpu');
  if (kind === 'webgl') {
    status.backend = 'webgl';
    return new THREE.WebGLRenderer({ antialias: true });
  }
  const renderer = new THREE.WebGPURenderer({ antialias: true, trackTimestamp });
  await renderer.init();
  status.backend = renderer.backend.isWebGPUBackend ? 'webgpu' : 'webgl2-fallback';
  return renderer;
}

export async function startGame(options = {}) {
  const params = new URLSearchParams(window.location.search);
  let renderer;
  try {
    renderer = await createRenderer(options.renderer || 'webgpu', params.has('measure'));
  } catch (error) {
    status.error = String(error);
    console.error(error);
    throw error;
  }
  renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
  document.body.appendChild(renderer.domElement);
  const game = {
    THREE, renderer, mixers: [], scripts: [], state: status.state,
    loader: new GLTFLoader().setMeshoptDecoder(MeshoptDecoder), input: createInput(inputMap, renderer.domElement),
  };
  game.loadScene = async (name) => {
    for (const script of game.scripts) script.dispose?.();
    game.scripts = [];
    game.mixers = [];
    const left = game.scene;
    await loadScene(name, game);
    if (left) disposeScene(left);
  };
  try {
    await game.loadScene(params.get('scene') || options.scene || 'main');
  } catch (error) {
    status.error = String(error);
    console.error(error);
    throw error;
  }
  window.addEventListener('resize', () => resize(game));
  const fixed = params.has('fixed');
  const due = frameCap(options.maxFps || 60);
  const meter = params.has('measure') ? createMeter(renderer) : null;
  let last = performance.now();
  renderer.setAnimationLoop((now) => {
    if (!due(now)) return;
    const begin = performance.now();
    const dt = fixed ? FIXED_DT : Math.min((now - last) / 1000, MAX_DT);
    last = now;
    game.input.startFrame();
    for (const script of game.scripts) script.update?.(dt);
    for (const mixer of game.mixers) mixer.update(dt);
    game.input.endFrame();
    renderer.render(game.scene, game.camera);
    meter?.(now, performance.now() - begin);
    status.frames += 1;
    status.ready = true;
  });
  return game;
}
