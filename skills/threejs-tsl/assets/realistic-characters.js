// Realistic people in three.js (r187, WebGPURenderer, WebGPU or its WebGL 2 fallback): skin that
// lets light through, hair that shines along its strands, wet eyes, and a body that is never still.
// Made for the files of ForjIA's human_model.py, but it only reads material, joint and morph names.
//
//   const gltf = await new GLTFLoader().loadAsync('hero.glb');
//   dressCharacter(gltf.scene);
//   const life = new Life(gltf.scene, { seed: 1 });
//   // each frame, after mixer.update(dt):
//   life.update(dt, { speed, turn });
//   // each frame, before mixer.update(dt): life.undo();
import { MeshStandardNodeMaterial, PhysicalLightingModel, Vector3 } from 'three/webgpu';
import { bitangentView, diffuseColor, normalView, normalViewGeometry, positionViewDirection, uniform, vec3 } from 'three/tsl';

const INV_PI = 1 / Math.PI;

// Light goes in, wanders and comes out: red farthest. Each colour wraps around the body by its own
// amount, and what light arrives from behind glows through thin parts (ears, nose, fingers).
class SkinLighting extends PhysicalLightingModel {
  constructor(depth, glow) { super(); Object.assign(this, { depth, glow }); }

  direct(input, builder) {
    super.direct(input, builder);
    const { lightDirection, lightColor, reflectedLight } = input;
    const wrap = vec3(0.26, 0.11, 0.06).mul(this.depth);
    // The deep, red light ignores the pores: it uses the smooth surface.
    const round = normalViewGeometry.dot(lightDirection);
    const wrapped = round.add(wrap).div(wrap.add(1)).clamp().pow(vec3(1.3));
    const sharp = normalView.dot(lightDirection).clamp();
    const bleed = wrapped.sub(sharp).max(0).mul(vec3(0.75, 0.6, 0.5));
    const behind = positionViewDirection.dot(lightDirection.add(normalViewGeometry.mul(0.35)).normalize().negate()).clamp().pow(5);
    const through = vec3(0.9, 0.16, 0.07).mul(behind).mul(this.glow);
    reflectedLight.directDiffuse.addAssign(bleed.add(through).mul(lightColor).mul(diffuseColor.rgb).mul(INV_PI));
  }
}

class SkinMaterial extends MeshStandardNodeMaterial {
  static get type() { return 'ForjiaSkinMaterial'; }

  constructor(depth = 1, glow = 0.2) {
    super();
    this.depth = uniform(depth);
    this.glow = uniform(glow);
  }

  setupLightingModel() { return new SkinLighting(this.depth, this.glow); }
}

// Two highlights along the strand (Kajiya-Kay with Marschner's shift): a pale one from the surface
// and a coloured one from inside the hair. A flat card with the usual highlight looks like plastic.
class HairLighting extends PhysicalLightingModel {
  constructor(shine) { super(); this.shine = shine; }

  direct(input, builder) {
    const { lightDirection, lightColor, reflectedLight } = input;
    const facing = normalViewGeometry.dot(lightDirection);
    const soft = facing.mul(0.65).add(0.35).clamp();
    const half = lightDirection.add(positionViewDirection).normalize();
    const lobe = (shift, power) => {
      const strand = bitangentView.add(normalView.mul(shift)).normalize();
      const along = strand.dot(half);
      return along.mul(along).oneMinus().max(0).sqrt().pow(power);
    };
    const jitter = diffuseColor.g.mul(1.5).sub(0.1);
    const pale = lobe(jitter.add(0.06), 90).mul(0.012);
    const deep = lobe(jitter.sub(0.14), 22).mul(diffuseColor.rgb).mul(0.28);
    reflectedLight.directDiffuse.addAssign(diffuseColor.rgb.mul(INV_PI).mul(soft).mul(lightColor));
    reflectedLight.directSpecular.addAssign(deep.add(pale).mul(soft).mul(lightColor).mul(this.shine));
  }
}

class HairMaterial extends MeshStandardNodeMaterial {
  static get type() { return 'ForjiaHairMaterial'; }

  constructor(shine = 1) { super(); this.shine = uniform(shine); }

  setupLightingModel() { return new HairLighting(this.shine); }
}

const SHARED = ['name', 'map', 'normalMap', 'roughnessMap', 'metalnessMap', 'aoMap', 'emissiveMap', 'roughness', 'metalness',
  'alphaTest', 'side', 'transparent', 'vertexColors', 'envMapIntensity', 'depthWrite'];

function take(from, to) {
  for (const key of SHARED) if (from[key] !== undefined) to[key] = from[key];
  to.color.copy(from.color);
  to.emissive.copy(from.emissive);
  if (from.normalScale) to.normalScale.copy(from.normalScale);
  return to;
}

// Swaps the materials of one character. Returns them, so a game can tune `skin.depth.value`.
export function dressCharacter(root, { depth = 1, glow = 0.2, shine = 1, anisotropy = 4 } = {}) {
  const made = new Map();
  const swap = (old) => {
    if (made.has(old)) return made.get(old);
    let fresh = old;
    if (/_(face|skin)$/.test(old.name)) fresh = take(old, new SkinMaterial(depth, glow));
    else if (/hair/.test(old.name)) {
      fresh = take(old, new HairMaterial(shine));
      fresh.metalness = 0;
      fresh.metalnessMap = null;
      fresh.envMapIntensity = 0.35; // a bright room must not turn black hair grey
    } else if (/eyes$/.test(old.name)) {
      old.envMapIntensity = 1.6;
    }
    for (const key of ['map', 'normalMap', 'roughnessMap']) if (fresh[key]) fresh[key].anisotropy = anisotropy;
    made.set(old, fresh);
    return fresh;
  };
  root.traverse((o) => {
    if (!o.isMesh) return;
    o.material = swap(o.material);
    o.castShadow = o.receiveShadow = true;
    o.frustumCulled = false; // the bounds are those of the rest pose
    if (/eyebrow|eyelash/.test(o.material.name)) o.castShadow = false;
  });
  return [...made.values()];
}

// Small movements over any clip: breath, a wandering head, blinking, leaning into starts and turns.
export class Life {
  constructor(root, { seed = 1, breath = 1, blink = true } = {}) {
    Object.assign(this, { seed: seed * 17.3, breath, blinks: blink, time: 0, nextBlink: 1 + (seed % 3), shut: 0, lean: 0, roll: 0, speed: 0, effort: 0 });
    this.bones = {};
    this.faces = [];
    root.traverse((o) => {
      if (o.isBone) this.bones[o.name] = o;
      if (o.morphTargetDictionary && !this.faces.includes(o)) this.faces.push(o);
    });
    this.saved = ['spine', 'chest', 'neck', 'head', 'clavicle_L', 'clavicle_R', 'upperarm_L', 'upperarm_R', 'eye_L', 'eye_R']
      .filter((n) => this.bones[n]).map((n) => [this.bones[n], this.bones[n].quaternion.clone()]);
    this.look = new Vector3();
    this.fresh = true;
  }

  // The mixer skips a joint whose clip value did not change, so additions are taken off first.
  undo() { if (!this.fresh) for (const [bone, pose] of this.saved) bone.quaternion.copy(pose); }

  face(name, value) {
    for (const mesh of this.faces) {
      const i = mesh.morphTargetDictionary[name];
      if (i !== undefined) mesh.morphTargetInfluences[i] = value;
    }
  }

  update(dt, { speed = 0, turn = 0 } = {}) {
    for (const [bone, pose] of this.saved) pose.copy(bone.quaternion);
    this.fresh = false;
    this.time += dt;
    const { bones, time: t, seed: s } = this;
    const ease = (rate) => 1 - Math.exp(-dt * rate);
    this.effort += (Math.min(1, speed / 3) - this.effort) * ease(0.4); // out of breath for a while after a run
    this.lean += ((speed - this.speed) / Math.max(dt, 1e-3) * 0.03 - this.lean) * ease(5);
    this.speed = speed;
    this.roll += (turn * 0.05 - this.roll) * ease(6);
    this.phase = (this.phase ?? s) + dt * (1.5 + 2.6 * this.effort);
    const air = Math.sin(this.phase) * this.breath * (0.012 + 0.018 * this.effort);
    const drift = (a, b) => Math.sin(t * a + s) * 0.6 + Math.sin(t * b + s * 2.1) * 0.4;
    const add = (name, x, y, z) => { const b = bones[name]; if (b) { b.rotation.x += x; b.rotation.y += y; b.rotation.z += z; } };
    const lean = Math.max(-0.12, Math.min(0.16, this.lean));
    add('spine', lean * 0.6 - air * 0.4, drift(0.31, 0.77) * 0.012, this.roll);
    add('chest', lean * 0.5 - air, drift(0.43, 0.9) * 0.014, this.roll * 0.6);
    add('neck', air * 0.7, 0, 0);
    add('head', air * 0.6 - lean * 0.6 + drift(0.53, 1.3) * 0.018, drift(0.37, 1.1) * 0.035, -this.roll);
    add('clavicle_L', 0, 0, air * 0.9);
    add('clavicle_R', 0, 0, -air * 0.9);
    if (this.blinks) this.blink(dt);
  }

  // One blink every 2 to 7 seconds, about 0.15 s long (common practice).
  blink(dt) {
    this.nextBlink -= dt;
    if (this.nextBlink < 0) { this.shut = 1; this.nextBlink = 2 + Math.random() * 5; }
    this.shut = Math.max(0, this.shut - dt / 0.16);
    this.face('blink', Math.sin(this.shut * Math.PI));
  }
}

