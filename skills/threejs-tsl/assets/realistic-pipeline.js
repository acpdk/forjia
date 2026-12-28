// Realistic real-time frame for WebGPURenderer (WebGPU, falls back to WebGL 2), three.js r187:
// screen-space GI with occlusion, stochastic screen-space reflections, volumetric fog lit by the
// scene's shadowed lights, temporal anti-aliasing, bloom and one grade.
// Sample for the fictional game Lantern Keeper.
//
//   const renderer = new THREE.WebGPURenderer({ antialias: false }); // steadyAntialiasing() does it
//   renderer.shadowMap.enabled = true;
//   await renderer.init();
//   const frame = createRealisticPipeline(renderer, scene, camera, {
//     lights: [sun, lamp], fog: { min: [-9, 0, -26], max: [9, 9, 3] },
//     lens: (image, buffers) => lensEffects(image, cine, buffers), // optional film camera
//     air: (image, depth) => ..., // optional sky and haze: references/open-sky.md
//   });
//   renderer.setAnimationLoop(() => frame.render()); // cap it: references/realistic-rendering.md, Cost
//   frame.dispose(); // before building another one, for example to change quality
import * as THREE from 'three/webgpu';
import { Fn, diffuseColor, float, fract, luminance, metalness, mix, mrt, normalView, output,
  packNormalToRGB, pass, renderOutput, roughness, sample, screenCoordinate, screenUV, smoothstep,
  time, triNoise3D, uniform, unpackRGBToNormal, vec2, vec3, vec4,
  velocity } from 'three/tsl';
import { bloom } from 'three/addons/tsl/display/BloomNode.js';
import { denoise } from 'three/addons/tsl/display/DenoiseNode.js';
import { gaussianBlur } from 'three/addons/tsl/display/GaussianBlurNode.js';
import { ssgi } from 'three/addons/tsl/display/SSGINode.js';
import { ssr } from 'three/addons/tsl/display/SSRNode.js';
import { bayer16 } from 'three/addons/tsl/math/Bayer.js';
import { steadyAntialiasing } from './steady-antialiasing.js';

// Starting points (common practice). A weaker device lowers samples and resolution first; it
// drops an effect last, because the effects carry the look. `effects` is the share of the screen's
// width and height at which bounced light and reflections are worked out.
export const QUALITY = {
  low: { effects: 0.5, slices: 1, steps: 6, reflections: 0.4, fogSteps: 10, fogScale: 0.25 },
  medium: { effects: 0.5, slices: 1, steps: 10, reflections: 0.7, fogSteps: 16, fogScale: 0.35 },
  high: { effects: 1, slices: 2, steps: 10, reflections: 1, fogSteps: 28, fogScale: 0.5 },
};
const FOG_LAYER = 10;

// RenderPipeline.dispose() frees only its last quad (three.js r187). Every pass and effect behind it
// keeps its textures, so a game that rebuilds the frame to change quality would fill the card.
function disposeNodes(root) {
  const seen = new Set();
  const left = [root];
  while (left.length) {
    const node = left.pop();
    if (seen.has(node)) continue;
    seen.add(node);
    for (const child of node.getChildren()) left.push(child);
  }
  for (const node of seen) if (node.dispose !== THREE.Node.prototype.dispose) node.dispose();
}

function fogVolume({ min, max }, steps, depth, frame) {
  const material = new THREE.VolumeNodeMaterial();
  material.steps = steps;
  material.depthNode = depth; // stops the march at the first surface
  material.offsetNode = fract(bayer16(screenCoordinate.add(frame.mul(5.588))).add(frame.mul(0.618)));
  material.scatteringNode = Fn(({ positionRay }) => {
    const wisps = triNoise3D(positionRay.mul(0.16).add(vec3(0, 0, time.mul(0.05))), 0.1, 0);
    const height = positionRay.y.sub(min[1]).div(max[1] - min[1]);
    return wisps.mul(1.1).add(0.55).mul(mix(1.55, 0.65, smoothstep(0, 0.35, height)));
  });
  const mesh = new THREE.Mesh(new THREE.BoxGeometry(...max.map((v, i) => v - min[i])), material);
  mesh.position.set(...max.map((v, i) => (v + min[i]) / 2));
  mesh.receiveShadow = true;
  mesh.layers.set(FOG_LAYER);
  return mesh;
}

export function createRealisticPipeline(renderer, scene, camera, {
  lights = [], fog = null, fogAmount = 0.1, bounce = 5, occlusion = 1.3, reach = 6,
  reflectionDistance = 22, bloomStrength = 0.22, vignette = 0.42, quality = 'low',
  lens = null, air = null,
} = {}) {
  const q = QUALITY[quality];
  const frame = uniform(0);
  const uniforms = { fogAmount: uniform(fogAmount), vignette: uniform(vignette) };

  const scenePass = pass(scene, camera);
  // Four targets are the limit: 8 bytes each fill WebGPU's default 32 bytes per sample, and a
  // fifth one draws nothing on WebGPU although the WebGL 2 fallback accepts it.
  scenePass.setMRT(mrt({
    output,
    base: vec4(diffuseColor.rgb, metalness),
    normal: vec4(packNormalToRGB(normalView), roughness),
    velocity,
  }));
  scenePass.getTexture('base').type = THREE.UnsignedByteType; // less bandwidth
  const color = scenePass.getTextureNode('output');
  const albedo = scenePass.getTextureNode('base');
  const packed = scenePass.getTextureNode('normal');
  const depth = scenePass.getTextureNode('depth');
  const normal = sample((uv) => unpackRGBToNormal(packed.sample(uv).rgb));

  // Bounced light and occlusion from what the screen shows.
  const gi = ssgi(color, depth, normal, camera);
  gi.sliceCount.value = q.slices;
  gi.stepCount.value = q.steps;
  gi.radius.value = reach;
  gi.thickness.value = 0.6;
  gi.giIntensity.value = bounce;
  gi.aoIntensity.value = occlusion;
  gi.resolutionScale = q.effects;
  const indirect = denoise(gi.getGINode(), depth, normal, camera);
  const ao = denoise(gi.getAONode(), depth, normal, camera);

  // Reflections that blur with roughness. r187 needs metalnessNode in this mode: without it the
  // shader fails to build and the pass draws nothing.
  const mirror = ssr(color, depth, normal, {
    stochastic: true, binaryRefine: true, camera,
    roughnessNode: packed.a, metalnessNode: albedo.a, diffuseNode: albedo,
  });
  mirror.maxDistance.value = reflectionDistance;
  mirror.thickness.value = 0.25;
  mirror.quality.value = q.reflections;
  mirror.resolutionScale = q.effects;
  const reflections = denoise(mirror.getTextureNode(), depth, normal, camera);
  reflections.radius.value = 3;

  let lit = color.rgb.mul(ao.r).add(albedo.rgb.mul(float(1).sub(albedo.a)).mul(indirect.rgb)).add(reflections.rgb);

  let volume = null;
  if (fog) {
    volume = fogVolume(fog, q.fogSteps, depth.sample(screenUV), frame);
    scene.add(volume);
    // A light only reaches the fog when it is on the fog's layer too.
    for (const light of lights) light.layers.enable(FOG_LAYER);
    const only = new THREE.Layers();
    only.set(FOG_LAYER);
    const fogPass = pass(scene, camera, { depthBuffer: false });
    fogPass.setLayers(only);
    fogPass.setResolutionScale(q.fogScale);
    lit = lit.add(gaussianBlur(fogPass.getTextureNode(), vec2(1), 4).rgb.mul(uniforms.fogAmount));
  }

  // Sky and distant haze: references/open-sky.md. Before the anti-aliasing, which cleans its noise.
  if (air) lit = air(vec4(lit, 1), depth);

  const stable = steadyAntialiasing(vec4(lit, 1), depth, scenePass.getTextureNode('velocity'), camera);
  // Depth of field and motion blur: lensEffects() of cinematography's threejs-cine-camera.js.
  const filmed = lens ? lens(stable, {
    viewZ: scenePass.getViewZNode(), velocity: scenePass.getTextureNode('velocity'),
  }) : stable;
  const glow = bloom(filmed, bloomStrength, 0.65, 1); // threshold 1: only true highlights
  const display = renderOutput(filmed.add(glow), THREE.ACESFilmicToneMapping, THREE.SRGBColorSpace);

  const pipeline = new THREE.RenderPipeline(renderer);
  pipeline.outputColorTransform = false; // renderOutput above already did it
  pipeline.outputNode = Fn(() => {
    const c = display.rgb.toVar();
    const tint = mix(vec3(0.95, 1, 1.07), vec3(1.03, 1, 0.96), smoothstep(0.05, 0.7, luminance(c)));
    const edge = smoothstep(0.35, 0.85, screenUV.sub(0.5).length()).mul(uniforms.vignette);
    return vec4(c.mul(tint).mul(float(1).sub(edge)), 1);
  })();

  return {
    uniforms,
    render() {
      frame.value = (frame.value + 1) % 1024; // moves the fog's sampling pattern for the anti-aliasing
      pipeline.render();
    },
    dispose() {
      if (volume) {
        scene.remove(volume);
        volume.geometry.dispose();
        volume.material.dispose();
      }
      disposeNodes(display); // not pipeline.outputNode: a Fn hides the nodes it uses
      pipeline.dispose();
    },
  };
}
