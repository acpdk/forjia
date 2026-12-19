// TSL example for WebGPURenderer (WebGPU, falls back to WebGL 2): a 3-band toon material and
// a scrolling water colour, both as node materials. Sample for the fictional game Lantern Keeper.
import * as THREE from 'three/webgpu';
import { Fn, uniform, color, normalWorld, positionWorld, uv, time, dot, normalize, step,
  mix, vec3, sin } from 'three/tsl';

export async function createRenderer(canvas) {
  const renderer = new THREE.WebGPURenderer({ canvas, antialias: true });
  await renderer.init(); // the backend (WebGPU or WebGL 2) is ready after this
  return renderer;
}

// Toon: N·L quantised into three bands; the light direction is a uniform the game updates.
export const lightDir = uniform(vec3(0.4, 0.8, 0.3));
export const shadowTint = uniform(color(0x6b5f8a));

export function toonMaterial(baseColor) {
  const material = new THREE.MeshBasicNodeMaterial();
  material.colorNode = Fn(() => {
    const ndl = dot(normalWorld, normalize(lightDir)).clamp(0, 1);
    const bands = step(0.15, ndl).mul(0.5).add(step(0.6, ndl).mul(0.5)); // 0, 0.5 or 1
    return mix(shadowTint, color(baseColor), bands);
  })();
  return material;
}

// Water: two slow sine ripples tint the surface; positions stay flat (waves belong in the
// vertex stage, see the water-shaders skill).
export function waterMaterial() {
  const material = new THREE.MeshStandardNodeMaterial({ roughness: 0.15, metalness: 0 });
  material.colorNode = Fn(() => {
    const p = positionWorld.xz;
    const ripple = sin(p.x.mul(0.8).add(time.mul(1.2))).mul(sin(p.y.mul(0.6).sub(time)));
    return mix(color(0x0b3d5c), color(0x2a8fa8), ripple.mul(0.5).add(0.5).mul(uv().y));
  })();
  return material;
}
