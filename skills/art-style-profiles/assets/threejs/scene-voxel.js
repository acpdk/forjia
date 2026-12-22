// Voxel style proof: a pagoda over a lake at dusk. Read it for the method; build the game's own place.
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { noise, step, atmosphere, sunlight } from './world-kit.js';
import { Voxels, voxelMaterial } from './voxel-kit.js';
const W = innerWidth,
    H = innerHeight,
    S = 0.25,
    LAKE = 12,
    { round, abs, max, min, sin, cos, hypot } = Math;
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.05;
const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(36, W / H, 0.5, 1500);
const X = 330,
    Y = 150,
    Z = 260,
    at = (x, y, z) => new THREE.Vector3(x * S, y * S, z * S);
camera.position.copy(at(112, 72, 344));
camera.lookAt(at(168, 60, 120));

const v = new Voxels(X, Y, Z, {
    grass: { tones: ['#5d9a4e', '#6aa854', '#77b25a', '#548f50'] },
    moss: { tones: ['#86b955', '#97c55c'] },
    dirt: { tones: ['#8a5f4a', '#7c5344', '#966a50'] },
    stone: { tones: ['#8d879c', '#7d778f', '#9b95a6', '#857d92'] },
    cliff: { tones: ['#a28a93', '#917a88', '#b0979a', '#85708a'] },
    band: { tones: ['#75627f', '#6b5a78'] },
    path: { tones: ['#cdb493', '#bfa386', '#d8c2a0'] },
    bark: { tones: ['#5a3b3a', '#4c3034', '#664541'] },
    petal: { tones: ['#f7a3bd', '#f58fb0', '#fbbccb', '#ffd3d8', '#ec7ba4'] },
    pine: { tones: ['#2f6d5c', '#377a60', '#285f56'] },
    wall: { tones: ['#f6e6cf', '#efdcc4', '#fbeedb'] },
    red: { tones: ['#c8372f', '#b92f30', '#d3443a'] },
    beam: { tones: ['#7a2a30', '#6b2530'] },
    roof: { tones: ['#2f6f7d', '#2a6373', '#387d88'] },
    ridge: { tones: ['#1f4b5e', '#234f60'] },
    gold: { tones: ['#f3bb4a', '#ffce5e'] },
    lamp: { tones: ['#ffcf66', '#ffc04e'], glow: 15 },
    window: { tones: ['#ffb43c', '#ffc452', '#f5a232'], glow: 11 },
    fall: { tones: ['#d8f1fb', '#a9dcf2', '#f4fcff', '#8accea'] },
    foam: { tones: ['#f4fcff', '#dff4fb'] },
    pad: { tones: ['#4fa06a', '#5db074'] },
    cloth: { tones: ['#3b4a8c', '#34417e'] },
    straw: { tones: ['#e5bd6d', '#d8ab5b'] },
    snow: { tones: ['#fbeef2', '#f1dfea'] },
});

// ---- land: a height map in terraces, so the steps look chosen
const cliffAt = (x, z) => {
    const d = hypot((x - 222) / 54, (z - 112) / 44) + (noise(x * 0.06, z * 0.06) - 0.5) * 0.35;
    return 1 - step(0.86, 1.0, d);
};
const shoreAt = (x, z) =>
    1 -
    step(
        -9,
        12,
        z < 150
            ? 60
            : 222 +
                  12 * sin(x * 0.035 + 1) -
                  z +
                  (noise(x * 0.07, z * 0.07) - 0.5) * 16 +
                  max(0, 74 - x) * -0.55,
    );
const height = (x, z) => {
    let h = 4;
    h = max(h, cliffAt(x, z) * (LAKE + 33 + 5 * noise(x * 0.04 + 9, z * 0.04)));
    h = max(h, shoreAt(x, z) * (LAKE + 5 + 7 * noise(x * 0.03, z * 0.03) + max(0, 60 - x) * 0.18));
    // mountains behind: three peaks with a valley where the sun sets
    for (const [px, pz, top, wide] of [
        [40, 30, 74, 62],
        [118, 6, 50, 46],
        [286, 8, 96, 70],
        [176, 4, 84, 50],
        [4, 100, 52, 46],
        [326, 130, 44, 40],
    ]) {
        const d = hypot(x - px, (z - pz) * 1.1) / wide;
        if (d < 1)
            h = max(
                h,
                LAKE - 6 + top * (1 - d) ** 1.25 * (0.72 + 0.56 * noise(x * 0.07 + px, z * 0.07)),
            );
    }
    return round(h);
};
const ground = [];
for (let x = 0; x < X; x++)
    for (let z = 0; z < Z; z++) {
        const h = (ground[x + z * X] = min(Y - 2, height(x, z)));
        const steep =
            max(abs(height(x + 1, z) - h), abs(height(x, z + 1) - h), abs(height(x - 1, z) - h)) >
            2;
        for (let y = 0; y < h; y++) {
            const deep = h - y,
                strip = (y + round(noise(x * 0.05, z * 0.05) * 6)) % 11 < 2;
            v.set(
                x,
                y,
                z,
                deep <= 2 && !(steep && h > LAKE + 8)
                    ? h > 66 + noise(x * 0.1, z * 0.1) * 12
                        ? 'snow'
                        : h < LAKE + 2
                          ? 'path'
                          : noise(x * 0.09 + 4, z * 0.09) > 0.62
                            ? 'moss'
                            : 'grass'
                    : deep < 5 && !steep
                      ? 'dirt'
                      : strip
                        ? 'band'
                        : 'cliff',
            );
        }
    }
const land = (x, z) => ground[round(x) + round(z) * X];

// ---- landmark: a pagoda of five floors with flared roofs
{
    const px = 226,
        pz = 112;
    let y = land(px, pz);
    v.box([px - 24, y - 4, pz - 24], [px + 24, y + 1, pz + 24], 'stone');
    v.box([px - 21, y + 2, pz - 21], [px + 21, y + 3, pz + 21], 'path');
    for (let i = 0; i < 6; i++)
        v.box([px - 5, y - 4, pz + 25 + i], [px + 5, y + 2 - i, pz + 25 + i], 'stone');
    y += 4;
    for (let f = 0; f < 5; f++) {
        const w = 15 - f * 2,
            tall = f ? 8 : 11,
            R = w + 8 - (f > 2 ? 1 : 0);
        v.box([px - w, y, pz - w], [px + w, y + tall, pz + w], 'wall');
        for (let a = -w; a <= w; a++)
            for (const s of [-1, 1])
                for (let h = 0; h <= tall; h++) {
                    const post = abs(a) === w || abs(a) % 5 === 0,
                        rail = h === 0 || h >= tall - 1,
                        lit = h > 1 && h < tall - 2 && abs(a) % 5 !== 0;
                    const mat =
                        post || rail
                            ? 'red'
                            : lit && (f === 0 ? abs(a) < 5 : abs(a) < w - 1)
                              ? 'window'
                              : 'wall';
                    v.set(px + a, y + h, pz + s * w, mat);
                    v.set(px + s * w, y + h, pz + a, mat);
                }
        if (f)
            for (let a = -w - 2; a <= w + 2; a++)
                for (const s of [-1, 1]) {
                    for (const h of [0, 2]) {
                        v.set(px + a, y + h, pz + s * (w + 2), 'beam');
                        v.set(px + s * (w + 2), y + h, pz + a, 'beam');
                    }
                    if (a % 3 === 0) {
                        v.set(px + a, y + 1, pz + s * (w + 2), 'beam');
                        v.set(px + s * (w + 2), y + 1, pz + a, 'beam');
                    }
                }
        y += tall + 1;
        for (let dx = -R; dx <= R; dx++)
            for (let dz = -R; dz <= R; dz++) {
                const d = max(abs(dx), abs(dz)),
                    c = min(abs(dx), abs(dz)) / R;
                const h = round((R - d) * (f === 4 ? 0.85 : 0.5) + 4.2 * c ** 3 * (d / R) ** 3);
                if (f < 4 && d < w - 4) continue;
                v.set(px + dx, y + h, pz + dz, abs(abs(dx) - abs(dz)) < 1 ? 'ridge' : 'roof');
                v.set(px + dx, y + h - 1, pz + dz, d === R ? 'gold' : 'beam');
            }
        for (const [a, b] of [
            [-1, -1],
            [1, -1],
            [1, 1],
            [-1, 1],
        ]) {
            const q = R - 1;
            v.box([px + a * q, y + 1, pz + b * q], [px + a * q, y + 2, pz + b * q], 'beam');
            v.box(
                [px + a * q - 1, y - 2, pz + b * q - 1],
                [px + a * q + 1, y, pz + b * q + 1],
                'lamp',
            );
        }
        y += f === 4 ? round(R * 0.85) : 4;
    }
    v.box([px - 1, y, pz - 1], [px + 1, y + 12, pz + 1], 'gold');
    for (const h of [2, 5, 8]) v.box([px - 3, y + h, pz - 3], [px + 3, y + h, pz + 3], 'gold');
    v.set(px, y + 13, pz, 'gold');
}

// ---- waterfall from the cliff, with foam where it lands
for (let x = 176; x <= 187; x++) {
    let z = 60;
    for (let q = 60; q < 190; q++) if (land(x, q) > 30) z = q;
    const h = land(x, z);
    for (let q = z - 26; q <= z; q++) v.box([x, land(x, q) - 2, q], [x, land(x, q) - 1, q], 'fall');
    for (let y = LAKE - 1; y < h; y++) {
        v.set(x, y, z + 1, 'fall');
        v.set(x, y, z + 2, 'fall');
        if ((x * 7) % 5 < 2) v.set(x, y, z + 3, 'fall');
    }
    for (let i = 0; i < 26; i++)
        v.set(
            x + v.random() * 14 - 7,
            LAKE - 1 + round(v.random() * v.random() * 5),
            z + 3 + v.random() * 9,
            'foam',
        );
}

// ---- plants
function blossom(x, z, tall, wide, mat = 'petal', lean = 0) {
    const y = land(x, z);
    let p = [x, y - 2, z];
    for (let i = 1; i <= 4; i++) {
        const q = [
            x + lean * i * i * 0.6 + sin(i * 2.1) * 1.6,
            y + (tall * i) / 4,
            z + cos(i * 1.7) * 1.4,
        ];
        v.line(p, q, [max(1.2, tall / 9 - i * 0.55), max(1, tall / 9 - i * 0.7)], 'bark');
        p = q;
    }
    for (let i = 0; i < 9; i++) {
        const a = i * 2.4,
            r = wide * (0.25 + 0.6 * ((i % 4) / 3)),
            c = [
                p[0] + cos(a) * r,
                p[1] + (i % 3) * wide * 0.2 - r * 0.22,
                p[2] + sin(a) * r * 0.8,
            ].map(round),
            s = wide * (0.36 + v.random() * 0.16);
        if (i % 2) v.line(p.map(round), c, 0.5, 'bark');
        v.ball(c, [s, s * 0.62, s], mat, 0.38);
    }
    for (let i = 0; i < wide * 9; i++) {
        const a = v.random() * 6.3,
            r = v.random() * wide * 1.5,
            gx = round(x + cos(a) * r),
            gz = round(z + sin(a) * r);
        if (v.inside(gx, 1, gz) && land(gx, gz) >= LAKE) v.set(gx, land(gx, gz) - 1, gz, mat);
        else v.set(gx, LAKE - 1, gz, mat);
    }
}
function pine(x, z, tall) {
    const y = land(x, z);
    v.box([x, y, z], [x, y + tall, z], 'bark');
    for (let h = 3; h <= tall; h++) {
        const r =
            ((tall - h) / tall) * tall * 0.36 * (h % 4 === 0 ? 1.1 : 0.55 + (4 - (h % 4)) * 0.13) +
            0.6;
        for (let a = -r; a <= r; a++)
            for (let b = -r; b <= r; b++)
                if (hypot(a, b) <= r && v.random() > 0.1) v.set(x + a, y + h, z + b, 'pine');
    }
}
for (let i = 0; i < 420; i++) {
    const x = round(v.random() * (X - 12)) + 6,
        z = round(v.random() * 150) + 4,
        h = land(x, z);
    if (h > LAKE + 2 && h < 62 && cliffAt(x, z) < 0.2 && abs(land(x + 2, z) - h) < 4)
        pine(x, z, 9 + round(v.random() * 9));
}
blossom(258, 134, 16, 15);
blossom(192, 122, 13, 12);
blossom(252, 84, 14, 12);
blossom(68, 226, 50, 23, 'petal', 1.3);

// ---- red bridge, gate and lamps lead the eye to the pagoda
{
    const from = [112, 214],
        to = [196, 156],
        n = 200;
    const len = hypot(to[0] - from[0], to[1] - from[1]),
        side = [-(to[1] - from[1]) / len, (to[0] - from[0]) / len];
    for (let i = 0; i <= n; i++) {
        const t = i / n,
            x = from[0] + (to[0] - from[0]) * t,
            z = from[1] + (to[1] - from[1]) * t,
            y = LAKE + 4 + 11 * sin(t * 3.1416);
        for (let q = -5; q <= 5; q += 0.5) {
            v.set(
                x + side[0] * q,
                y,
                z + side[1] * q,
                abs(q) > 4 ? 'beam' : i % 7 < 1 ? 'dirt' : 'path',
            );
            if (abs(q) === 5) {
                v.set(x + side[0] * q, y + 4, z + side[1] * q, 'red');
                if (i % 16 === 0)
                    v.box(
                        [round(x + side[0] * q), round(y), round(z + side[1] * q)],
                        [round(x + side[0] * q), round(y) + 6, round(z + side[1] * q)],
                        'red',
                    );
                if (i % 50 === 25)
                    v.line(
                        [x + side[0] * q, 6, z + side[1] * q],
                        [x + side[0] * q, y, z + side[1] * q],
                        1.2,
                        'beam',
                    );
                if (i % 48 === 0)
                    v.box(
                        [round(x + side[0] * q), round(y) + 7, round(z + side[1] * q)],
                        [round(x + side[0] * q) + 1, round(y) + 8, round(z + side[1] * q) + 1],
                        'lamp',
                    );
            }
        }
    }
    // stairs in the cliff from the bridge to the pagoda
    for (let i = 0; i < 46; i++) {
        const t = i / 45,
            x = round(196 + 28 * t),
            z = round(158 - 18 * t),
            y = round(LAKE + 3 + 33 * t);
        v.box([x - 3, 6, z - 3], [x + 3, y, z + 3], 'stone');
        v.box([x - 3, y + 1, z - 3], [x + 3, y + 26, z + 3], null);
    }
}
function gate(x, z, y) {
    for (const s of [-9, 9]) v.box([x + s - 1, y - 3, z - 1], [x + s + 1, y + 20, z + 1], 'red');
    v.box([x - 11, y + 14, z], [x + 11, y + 15, z], 'red');
    for (let a = -15; a <= 15; a++) {
        const u = round((a / 15) ** 4 * 3);
        v.box([x + a, y + 20 + u, z - 1], [x + a, y + 21 + u, z + 1], 'red');
        v.box([x + a, y + 22 + u, z - 2], [x + a, y + 22 + u, z + 2], 'ridge');
    }
    v.box([x - 1, y + 16, z], [x + 1, y + 19, z], 'gold');
}
gate(105, 221, land(105, 221));
function lantern(x, z) {
    const y = land(x, z);
    v.box([x - 2, y, z - 2], [x + 2, y, z + 2], 'stone');
    v.box([x, y + 1, z], [x, y + 4, z], 'stone');
    v.box([x - 2, y + 5, z - 2], [x + 2, y + 5, z + 2], 'stone');
    v.box([x - 1, y + 6, z - 1], [x + 1, y + 8, z + 1], 'lamp');
    v.box([x - 2, y + 9, z - 2], [x + 2, y + 9, z + 2], 'stone');
    v.box([x - 1, y + 10, z - 1], [x + 1, y + 10, z + 1], 'stone');
}
for (const p of [
    [88, 226],
    [140, 236],
    [250, 134],
    [204, 134],
])
    lantern(...p);
for (let i = 0; i < 230; i++) {
    const t = v.random(),
        x = round(105 + 22 * sin(t * 2.5) + v.random() * 9 - 4),
        z = round(219 + 40 * t);
    if (v.inside(x, 1, z)) v.set(x, land(x, z) - 1, z, 'path');
}
for (let i = 0; i < 520; i++) {
    const x = round(v.random() * (X - 2)),
        z = round(200 + v.random() * 58),
        y = land(x, z);
    if (y > LAKE + 1 && v.get(x, y - 1, z) && !v.get(x, y, z)) {
        v.set(x, y, z, 'moss');
        if (i % 3 === 0) v.set(x, y + 1, z, i % 9 ? 'moss' : i % 2 ? 'petal' : 'gold');
    }
}
// lily pads and a boat with a lamp
for (let i = 0; i < 26; i++) {
    const x = 176 + round(v.random() * 90),
        z = 178 + round(v.random() * 34);
    if (land(x, z) < LAKE)
        v.box([x, LAKE - 1, z], [x + 1 + (i % 3), LAKE - 1, z + 1 + (i % 2)], 'pad');
}
{
    const x = 216,
        z = 196,
        y = LAKE - 1;
    for (let a = -11; a <= 11; a++) {
        const w = round(3.6 * (1 - (a / 12) ** 4)),
            up = round((a / 11) ** 4 * 4);
        v.box([x + a, y + up, z - w], [x + a, y + 1 + up, z + w], 'dirt');
        for (const s of [-w, w])
            v.box([x + a, y + 2 + up, z + s], [x + a, y + 3 + up, z + s], 'bark');
    }
    v.box([x - 5, y + 2, z - 1], [x - 2, y + 8, z + 1], 'cloth');
    v.box([x - 5, y + 9, z - 1], [x - 2, y + 11, z + 1], 'wall');
    for (let i = 0; i < 3; i++)
        v.box([x - 7 + i, y + 12 + i, z - 3 + i], [x - i, y + 12 + i, z + 3 - i], 'straw');
    v.line([x - 2, y + 7, z + 2], [x - 13, y + 1, z + 6], 0.5, 'bark');
    v.box([x + 9, y + 5, z], [x + 9, y + 12, z], 'bark');
    v.box([x + 7, y + 9, z - 1], [x + 8, y + 11, z + 1], 'lamp');
}

// ---- light: a low sun behind the valley and a violet sky
const sun = new THREE.Vector3(-0.72, 0.42, 0.3);
const air = atmosphere(scene, {
    sun: new THREE.Vector3(-0.12, 0.05, -1),
    top: '#4b4f9e',
    middle: '#c878a8',
    low: '#ffb07c',
    glow: '#ffb070',
    near: 42,
    density: 0.011,
    height: 40,
});
sunlight(scene, {
    sun,
    colour: '#ffc08a',
    power: 2.7,
    sky: '#a7a0ff',
    ground: '#d98aa0',
    fill: 1.55,
    reach: 48,
    target: [42, 8, 34],
});
const world = new THREE.Mesh(v.geometry({ size: S, floor: LAKE - 1 }), voxelMaterial(air));
world.castShadow = world.receiveShadow = true;
scene.add(world);
// drifting petals and square clouds stay on the grid
const loose = new Voxels(X, Y, Z, { petal: { tones: ['#ffc4d3', '#f79dbb', '#ffe0e4'] } }, 4);
for (let i = 0; i < 70; i++)
    loose.set(
        50 + loose.random() * 200,
        20 + loose.random() * 60,
        130 + loose.random() * 70,
        'petal',
    );
scene.add(new THREE.Mesh(loose.geometry({ size: S }), voxelMaterial(air)));
const sky = new Voxels(520, 26, 150, { cloud: { tones: ['#ffd2c4', '#ffc7bf', '#ffdccb'] } }, 6);
for (const [x, z, w] of [
    [70, 60, 44],
    [170, 110, 26],
    [330, 50, 56],
    [460, 110, 36],
    [255, 125, 20],
])
    for (let i = 0; i < 16; i++) {
        const u = sky.random() * 2 - 1,
            q = w * (0.34 - 0.2 * u * u);
        sky.ball(
            [round(x + u * w), 6, round(z + (sky.random() - 0.5) * w * 0.5)],
            [q * 1.3, min(16, q * 0.8), q],
            (a, b) => (b < -0.12 ? null : 'cloud'),
        );
    }
const clouds = new THREE.Mesh(sky.geometry({ size: 1 }), voxelMaterial(air));
clouds.position.set(-190, 52, -230);
scene.add(clouds);

// ---- the lake: a mirror broken into cells of the same grid
const water = new Reflector(new THREE.PlaneGeometry(500, 500), {
    textureWidth: W,
    textureHeight: H,
    clipBias: 0.001,
    shader: {
        name: 'VoxelWater',
        uniforms: {
            color: { value: null },
            tDiffuse: { value: null },
            textureMatrix: { value: null },
            cell: { value: S },
            deep: { value: new THREE.Color('#2f4f8f') },
            shallow: { value: new THREE.Color('#5fb7c4') },
        },
        vertexShader:
            'uniform mat4 textureMatrix; varying vec4 q; varying vec3 w; void main(){ q=textureMatrix*vec4(position,1.); w=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
        fragmentShader: `uniform sampler2D tDiffuse; uniform float cell; uniform vec3 deep,shallow; varying vec4 q; varying vec3 w;
      float h(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
      void main(){ vec2 c=floor(w.xz/cell); float far=length(w-cameraPosition); float a=h(c),b=h(floor(c/vec2(5.,2.))+7.);
        vec2 p=q.xy/q.w; p+=vec2(a-.5,(b-.5)*2.)*vec2(.004,.012);
        vec3 r=texture2D(tDiffuse,p).rgb; float look=normalize(cameraPosition-w).y; float f=mix(.86,.34,smoothstep(.05,.5,look));
        vec3 body=mix(deep,shallow,.25+.3*b+.1*a); vec3 o=mix(body*.7,r,f); o+=step(.992,h(c+3.))*.3*(1.-smoothstep(20.,60.,far));
        gl_FragColor=vec4(o,1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
    },
});
water.rotation.x = -Math.PI / 2;
water.position.set(40, (LAKE - 0.3) * S, 0);
scene.add(water);
renderer.render(scene, camera);
window.info = { triangles: world.geometry.index.count / 3 };
window.ready = true;
