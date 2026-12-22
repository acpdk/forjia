// Low-poly and stylised world kit for three.js: one merged mesh with vertex colours.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

export function rng(seed) {
    // mulberry32: the same world every run
    let a = seed >>> 0;
    return () => {
        a = (a + 0x6d2b79f5) | 0;
        let t = Math.imul(a ^ (a >>> 15), 1 | a);
        t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
}
const hash = (x, z) => {
    const s = Math.sin(x * 127.1 + z * 311.7) * 43758.5453;
    return s - Math.floor(s);
};
export function noise(x, z) {
    const i = Math.floor(x),
        j = Math.floor(z),
        f = x - i,
        g = z - j,
        u = f * f * (3 - 2 * f),
        v = g * g * (3 - 2 * g);
    return (
        (hash(i, j) * (1 - u) + hash(i + 1, j) * u) * (1 - v) +
        (hash(i, j + 1) * (1 - u) + hash(i + 1, j + 1) * u) * v
    );
}
export const step = (a, b, x) => {
    const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
    return t * t * (3 - 2 * t);
};
const V = (x = 0, y = 0, z = 0) => new THREE.Vector3(x, y, z);
const mix = (a, b, t) => new THREE.Color(a).lerp(new THREE.Color(b), t);

export class Kit {
    constructor({ seed = 1, flat = true } = {}) {
        this.random = rng(seed);
        this.flat = flat;
        this.parts = [];
    }
    between(a, b) {
        return a + (b - a) * this.random();
    }
    pick(list) {
        return list[Math.floor(this.random() * list.length)];
    }

    // colour: a hex, or f(centre, normal) per face when flat, per vertex when smooth
    add(geometry, colour, { at = [0, 0, 0], turn = [0, 0, 0], size = 1, parent } = {}) {
        let g = geometry.index && this.flat ? geometry.toNonIndexed() : geometry.clone();
        g = g.index ? g.toNonIndexed() : g;
        const m = new THREE.Matrix4().compose(
            V(...at),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(...turn)),
            Array.isArray(size) ? V(...size) : V(size, size, size),
        );
        g.applyMatrix4(parent ? parent.clone().multiply(m) : m);
        for (const name of Object.keys(g.attributes))
            if (!['position', 'normal'].includes(name)) g.deleteAttribute(name);
        if (this.flat) g.computeVertexNormals();
        const p = g.attributes.position,
            n = g.attributes.normal,
            c = new Float32Array(p.count * 3),
            a = V(),
            b = V();
        for (let i = 0; i < p.count; i += 3) {
            a.set(0, 0, 0);
            b.set(0, 0, 0);
            for (let k = 0; k < 3; k++) {
                a.add(V().fromBufferAttribute(p, i + k));
                b.add(V().fromBufferAttribute(n, i + k));
            }
            a.divideScalar(3);
            b.normalize();
            for (let k = 0; k < 3; k++) {
                const where = this.flat ? a : V().fromBufferAttribute(p, i + k),
                    face = this.flat ? b : V().fromBufferAttribute(n, i + k);
                const col =
                    typeof colour === 'function' ? colour(where, face) : new THREE.Color(colour);
                c.set([col.r, col.g, col.b], (i + k) * 3);
            }
        }
        g.setAttribute('color', new THREE.BufferAttribute(c, 3));
        this.parts.push(g);
        return this;
    }
    // Ambient occlusion baked into the vertex colours: no pass at run time, the same in every engine.
    occlude(
        geometry,
        { cell = 0.45, reach = 5, rays = 14, tint = '#5a4a86', strength = 0.8 } = {},
    ) {
        const p = geometry.attributes.position,
            n = geometry.attributes.normal,
            c = geometry.attributes.color,
            full = new Set();
        const key = (x, y, z) =>
            Math.floor(x / cell) +
            2048 +
            (Math.floor(y / cell) + 512) * 4096 +
            (Math.floor(z / cell) + 2048) * 8388608;
        const a = V(),
            b = V(),
            d = V(),
            q = V();
        for (let i = 0; i < p.count; i += 3) {
            a.fromBufferAttribute(p, i);
            b.fromBufferAttribute(p, i + 1);
            d.fromBufferAttribute(p, i + 2);
            const cuts = Math.min(
                40,
                Math.ceil(
                    (Math.max(a.distanceTo(b), a.distanceTo(d), b.distanceTo(d)) / cell) * 1.3,
                ),
            );
            for (let u = 0; u <= cuts; u++)
                for (let v = 0; v <= cuts - u; v++) {
                    q.copy(a)
                        .multiplyScalar(1 - (u + v) / cuts)
                        .addScaledVector(b, u / cuts)
                        .addScaledVector(d, v / cuts);
                    full.add(key(q.x, q.y, q.z));
                }
        }
        const ways = [...Array(rays)].map((_, i) => {
            const y = 1 - ((i + 0.5) / rays) * 0.95,
                r = Math.sqrt(1 - y * y);
            return V(Math.cos(i * 2.4) * r, y, Math.sin(i * 2.4) * r);
        });
        const up = V(0, 1, 0),
            turn = new THREE.Quaternion(),
            dark = new THREE.Color(tint),
            col = new THREE.Color();
        for (let i = 0; i < p.count; i++) {
            b.fromBufferAttribute(n, i);
            a.fromBufferAttribute(p, i).addScaledVector(b, cell * 1.8);
            turn.setFromUnitVectors(up, b);
            let hit = 0;
            for (const w of ways) {
                d.copy(w).applyQuaternion(turn);
                for (let s = 0; s < reach; s++) {
                    q.copy(a).addScaledVector(d, s * cell);
                    if (full.has(key(q.x, q.y, q.z))) {
                        hit += 1 - s / reach;
                        break;
                    }
                }
            }
            const t = Math.min(1, (hit / rays) * 1.6) * strength;
            col.fromBufferAttribute(c, i);
            col.lerp(
                q.set(col.r * dark.r, col.g * dark.g, col.b * dark.b) &&
                    new THREE.Color(q.x, q.y, q.z),
                t,
            );
            c.setXYZ(i, col.r, col.g, col.b);
        }
        return geometry;
    }
    mesh(material, ao) {
        const merged = mergeGeometries(this.parts),
            mesh = new THREE.Mesh(ao ? this.occlude(merged, ao) : merged, material);
        mesh.castShadow = mesh.receiveShadow = true;
        return mesh;
    }
    // moves each distinct corner once, so faces stay joined
    jitter(geometry, amount) {
        const g = geometry.index ? geometry.toNonIndexed() : geometry.clone(),
            p = g.attributes.position,
            seen = new Map();
        for (let i = 0; i < p.count; i++) {
            const key = [p.getX(i), p.getY(i), p.getZ(i)].map((v) => v.toFixed(3)).join();
            if (!seen.has(key))
                seen.set(
                    key,
                    [0, 0, 0].map(() => (this.random() - 0.5) * 2 * amount),
                );
            const d = seen.get(key);
            p.setXYZ(i, p.getX(i) + d[0], p.getY(i) + d[1], p.getZ(i) + d[2]);
        }
        return g;
    }
    ground({ width, depth, at = [0, 0], cells, height, colour, jitter = 0.35 }) {
        const g = new THREE.PlaneGeometry(
            width,
            depth,
            cells,
            Math.round((cells * depth) / width),
        ).rotateX(-Math.PI / 2);
        const p = g.attributes.position,
            unit = (width / cells) * jitter;
        for (let i = 0; i < p.count; i++) {
            const x = p.getX(i) + at[0] + (this.random() - 0.5) * 2 * unit,
                z = p.getZ(i) + at[1] + (this.random() - 0.5) * 2 * unit;
            p.setXYZ(i, x, height(x, z), z);
        }
        g.computeVertexNormals();
        return this.add(g, colour);
    }
    pine(at, tall = 5, greens = ['#1f5b4e', '#3c8a55', '#79b356'], bark = '#6a4636') {
        const lean = [this.between(-0.05, 0.05), this.between(0, 6.3), this.between(-0.05, 0.05)];
        const parent = new THREE.Matrix4().compose(
            V(...at),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(...lean)),
            V(1, 1, 1),
        );
        this.add(new THREE.CylinderGeometry(tall * 0.028, tall * 0.05, tall * 0.3, 5), bark, {
            at: [0, tall * 0.12, 0],
            parent,
        });
        const tiers = tall > 4 ? 4 : 3,
            tint = this.between(-0.12, 0.16);
        for (let i = 0; i < tiers; i++) {
            const t = i / tiers,
                r = tall * (0.27 - 0.19 * t),
                h = tall * (0.42 - 0.08 * t);
            const cone = this.jitter(new THREE.ConeGeometry(r, h, 7, 1), r * 0.13),
                y0 = tall * (0.2 + 0.66 * t);
            this.add(
                cone,
                (p, n) =>
                    n.y < -0.3
                        ? new THREE.Color(greens[0])
                        : mix(
                              greens[1],
                              greens[2],
                              Math.max(0, Math.min(1, t * 0.7 + n.y * 0.35 + tint)),
                          ),
                { at: [0, y0 + h / 2, 0], turn: [0, i * 0.9, 0], parent },
            );
        }
        return this;
    }
    tree(at, tall = 4, crown = ['#d9793a', '#f0a63f', '#f6cf5c'], bark = '#6a4636') {
        this.add(
            this.jitter(new THREE.CylinderGeometry(tall * 0.03, tall * 0.06, tall * 0.6, 5), 0.02),
            bark,
            { at: [at[0], at[1] + tall * 0.28, at[2]] },
        );
        for (let i = 0; i < 4; i++) {
            const r = tall * (i ? this.between(0.17, 0.24) : 0.3),
                a = i * 2.1 + this.random();
            const ball = this.jitter(new THREE.IcosahedronGeometry(r, 1), r * 0.12),
                base = i ? tall * this.between(0.55, 0.8) : tall * 0.78;
            this.add(
                ball,
                (p, n) => mix(crown[0], n.y > 0.2 ? crown[2] : crown[1], step(-0.6, 0.6, n.y)),
                {
                    at: [
                        at[0] + (i ? Math.cos(a) * tall * 0.2 : 0),
                        at[1] + base,
                        at[2] + (i ? Math.sin(a) * tall * 0.2 : 0),
                    ],
                },
            );
        }
        return this;
    }
    rock(at, size = 1, tones = ['#5a5f78', '#8f93a6', '#b9b9bd'], top) {
        const g = this.jitter(new THREE.IcosahedronGeometry(size, size > 1.2 ? 1 : 0), size * 0.22);
        return this.add(
            g,
            (p, n) =>
                new THREE.Color(
                    top && n.y > 0.72
                        ? top
                        : n.y > 0.35
                          ? tones[2]
                          : n.y > -0.1
                            ? tones[1]
                            : tones[0],
                ),
            {
                at,
                turn: [this.between(-0.2, 0.2), this.between(0, 6), 0],
                size: [1, this.between(0.6, 0.95), this.between(0.8, 1.15)],
            },
        );
    }
    tuft(at, size = 0.4, tones = ['#5f9e4e', '#a9cc62']) {
        for (let i = 0; i < 4; i++) {
            const a = this.between(0, 6.3),
                h = size * this.between(0.6, 1.2);
            this.add(new THREE.ConeGeometry(size * 0.1, h, 3), this.pick(tones), {
                at: [
                    at[0] + Math.cos(a) * size * 0.2,
                    at[1] + h * 0.4,
                    at[2] + Math.sin(a) * size * 0.2,
                ],
                turn: [Math.sin(a) * 0.4, 0, -Math.cos(a) * 0.4],
            });
        }
        return this;
    }
    cloud(at, size = 6, tones = ['#d99bb0', '#ffe9d6']) {
        for (let i = 0; i < 6; i++) {
            const u = (i / 5) * 2 - 1,
                r = size * (0.34 - 0.2 * Math.abs(u)) * this.between(0.8, 1.2);
            this.add(
                this.jitter(new THREE.IcosahedronGeometry(r, 1), r * 0.1),
                (p, n) => mix(tones[0], tones[1], step(-0.5, 0.5, n.y)),
                {
                    at: [
                        at[0] + u * size,
                        at[1] + r * 0.45,
                        at[2] + this.between(-0.2, 0.2) * size,
                    ],
                    size: [1.25, 0.62, 1],
                },
            );
        }
        return this;
    }
}

// A sky that the fog fades into: distance takes the colour of the sky behind it, warmer near the sun.
export function atmosphere(
    scene,
    { sun, top, middle, low, glow, near = 30, density = 0.012, height = 14 },
) {
    const u = {
        aSun: { value: sun.clone().normalize() },
        aTop: { value: new THREE.Color(top) },
        aMid: { value: new THREE.Color(middle) },
        aLow: { value: new THREE.Color(low) },
        aGlow: { value: new THREE.Color(glow) },
        aNear: { value: near },
        aDensity: { value: density },
        aHeight: { value: height },
    };
    const air = `uniform vec3 aSun,aTop,aMid,aLow,aGlow; uniform float aNear,aDensity,aHeight;
    vec3 airColour(vec3 d){ float h=max(d.y,0.); vec3 c=mix(aLow,aMid,smoothstep(0.,.16,h)); c=mix(c,aTop,smoothstep(.12,.62,h));
      float s=max(dot(d,aSun),0.); return c+aGlow*(pow(s,6.)*.35+pow(s,40.)*.45); }`;
    const dome = new THREE.Mesh(
        new THREE.SphereGeometry(900, 48, 24),
        new THREE.ShaderMaterial({
            side: THREE.BackSide,
            depthWrite: false,
            uniforms: u,
            vertexShader:
                'varying vec3 d; void main(){ d=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
            fragmentShader: `${air} varying vec3 d; void main(){ vec3 n=normalize(d); vec3 c=airColour(n); float s=dot(n,aSun);
      c=mix(c,vec3(1.,.97,.88)*1.6,smoothstep(.9988,.9991,s)); gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }`,
        }),
    );
    dome.name = 'sky';
    scene.add(dome);
    return (material) => {
        material.onBeforeCompile = (s) => {
            Object.assign(s.uniforms, u);
            s.vertexShader = s.vertexShader
                .replace('#include <common>', '#include <common>\nvarying vec3 vAir;')
                .replace(
                    '#include <project_vertex>',
                    `#include <project_vertex>
          vec4 aAt=vec4(transformed,1.);
          #ifdef USE_INSTANCING
            aAt=instanceMatrix*aAt;
          #endif
          vAir=(modelMatrix*aAt).xyz;`,
                );
            s.fragmentShader = s.fragmentShader
                .replace('#include <common>', `#include <common>\nvarying vec3 vAir; ${air}`)
                .replace(
                    '#include <tonemapping_fragment>',
                    `vec3 aRay=vAir-cameraPosition; float aDist=length(aRay);
          float aFog=1.-exp(-max(aDist-aNear,0.)*aDensity*mix(1.,.35,smoothstep(0.,aHeight,vAir.y)));
          gl_FragColor.rgb=mix(gl_FragColor.rgb,airColour(normalize(vec3(aRay.x,max(aRay.y,0.02*aDist),aRay.z))),aFog);
          #include <tonemapping_fragment>`,
                );
        };
        return material;
    };
}

export function sunlight(
    scene,
    { sun, colour, power, sky, ground, fill, reach = 60, target = [0, 0, 0], map = 4096 },
) {
    const key = new THREE.DirectionalLight(colour, power);
    key.position
        .copy(sun)
        .normalize()
        .multiplyScalar(160)
        .add(V(...target));
    key.target.position.set(...target);
    key.castShadow = true;
    key.shadow.mapSize.set(map, map);
    Object.assign(key.shadow.camera, {
        left: -reach,
        right: reach,
        top: reach,
        bottom: -reach,
        near: 1,
        far: 400,
    });
    key.shadow.bias = -0.0004;
    key.shadow.normalBias = 0.06;
    key.shadow.radius = 3;
    scene.add(key, key.target, new THREE.HemisphereLight(sky, ground, fill));
    return key;
}
