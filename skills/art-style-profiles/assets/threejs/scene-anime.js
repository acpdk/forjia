// Anime style proof: a railcar by the sea in summer. Read it for the method; build the game's own place.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { Kit, noise, step, atmosphere, sunlight } from './world-kit.js';
import { toonMaterial, inkRenderer } from './ink-outline.js';
import { paintClouds, blade, filmLight } from './anime-kit.js';
const W = innerWidth,
    H = innerHeight,
    { sin, cos, PI, abs, max, min } = Math,
    C = (h) => new THREE.Color(h);
const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
renderer.setSize(W, H);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(42, W / H, 0.3, 3000);
camera.position.set(-1.4, 2.0, 14.5);
camera.lookAt(-1.2, 4.3, -10);
const k = new Kit({ seed: 4, flat: false }),
    box = (w, h, d, c, at, turn, parent, r = 0.03) =>
        k.add(
            r
                ? new RoundedBoxGeometry(w, h, d, 2, min(r, w / 2.01, h / 2.01, d / 2.01))
                : new THREE.BoxGeometry(w, h, d),
            c,
            { at: [at[0], at[1] + h / 2, at[2]], turn, parent },
        ),
    tube = (r, h, c, at, turn, parent, n = 12) =>
        k.add(new THREE.CylinderGeometry(r, r, h, n), c, { at, turn, parent });
// the line runs from the right foreground to the sea on the left: rail(side, along) gives a place beside it
const TURN = 0.2,
    line = new THREE.Matrix4().compose(
        new THREE.Vector3(3.9, 0, 4),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, TURN, 0)),
        new THREE.Vector3(1, 1, 1),
    ),
    rail = (x, z, y = 0) => new THREE.Vector3(x, y, -z).applyMatrix4(line).toArray();
const across = (x, z) => {
    const p = new THREE.Vector3(x, 0, z).applyMatrix4(line.clone().invert());
    return [p.x, -p.z];
};

// ---- land: an embankment above the sea, a green hill on the right
const height = (x, z) => {
    const [a, t] = across(x, z);
    let h = -0.35 + 0.35 * step(2.2, 1.7, abs(a));
    h += 13 * step(7, 27, a + noise(x * 0.12, z * 0.12) * 5) + step(3, 6, a) * 0.7;
    h -= 6.5 * step(-9.5, -15, a + noise(z * 0.2, 3) * 2) * step(-6, 4, t);
    return h + (noise(x * 0.5, z * 0.5) - 0.5) * 0.25 * step(2, 4, abs(a));
};
k.ground({
    width: 110,
    depth: 130,
    at: [10, -46],
    cells: 170,
    jitter: 0,
    height,
    colour: (p, n) => {
        const [a] = across(p.x, p.z);
        return C(
            abs(a) < 2.05
                ? '#b9a89c'
                : n.y < 0.6
                  ? '#c8b28e'
                  : noise(p.x * 0.22, p.z * 0.22) > 0.52
                    ? '#7ccb4f'
                    : '#5fb548',
        );
    },
});
// ---- track: ballast, sleepers, shining rails
for (let t = -14; t < 95; t += 0.72)
    box(2.5, 0.12, 0.26, '#8a6a5a', rail(0, t, 0), [0, TURN, 0], undefined, 0);
for (const s of [-0.72, 0.72]) {
    box(0.13, 0.12, 110, '#8f7a78', rail(s, 41, 0.12), [0, TURN, 0], undefined, 0);
    box(0.08, 0.03, 110, '#f2f6ff', rail(s, 41, 0.24), [0, TURN, 0], undefined, 0);
}
for (let i = 0; i < 260; i++)
    k.add(
        new THREE.IcosahedronGeometry(k.between(0.05, 0.12), 0),
        k.pick(['#a8968e', '#cbbbb0', '#8f8086']),
        { at: rail(k.between(-1.9, 1.9), k.between(-12, 16), 0.03) },
    );
// ---- the road that crosses it, with worn white lines
{
    const m = new THREE.Matrix4().compose(
        new THREE.Vector3(...rail(0, 1.2)),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, TURN, 0)),
        new THREE.Vector3(1, 1, 1),
    );
    for (const [x, w] of [
        [-9, 13.9],
        [7.3, 10.5],
    ])
        box(w, 0.3, 4.6, '#8d93ad', [x, -0.05, 0], [0, 0, 0], m, 0);
    box(4, 0.3, 4.4, '#a7a2b0', [0, -0.09, 0], [0, 0, 0], m, 0);
    for (const x of [-0.95, 0.95]) box(0.09, 0.02, 4.4, '#5c5a78', [x, 0.2, 0], [0, 0, 0], m, 0);
    for (const z of [-2.05, 2.05])
        for (const x of [-9, 7.3])
            box(x < 0 ? 13.6 : 10, 0.02, 0.14, '#ffffff', [x, 0.25, z], [0, 0, 0], m, 0);
    for (const s of [-1, 1])
        for (let i = 0; i < 3; i++)
            box(0.42, 0.02, 3.4, '#ffffff', [s * 2.75, 0.25, 0], [0, 0, 0], m, 0);
}
// ---- crossing signal: the near accent on the left third
function signal(x, t, face) {
    const m = new THREE.Matrix4().compose(
        new THREE.Vector3(...rail(x, t)),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, face, 0)),
        new THREE.Vector3(1, 1, 1),
    );
    box(0.7, 0.3, 0.7, '#cfc6c4', [0, 0, 0], undefined, m);
    for (let i = 0; i < 9; i++)
        tube(0.085, 0.46, i % 2 ? '#3a3350' : '#ffd23c', [0, 0.5 + i * 0.46, 0], undefined, m);
    for (const s of [-1, 1]) {
        const turn = [0, 0, s * 0.72];
        for (let i = -3; i <= 3; i++)
            k.add(new THREE.BoxGeometry(0.3, 0.27, 0.05), i % 2 ? '#3a3350' : '#ffd23c', {
                at: [cos(turn[2]) * i * 0.3, 4.1 + sin(turn[2]) * i * 0.3, 0.12 + s * 0.02],
                turn,
                parent: m,
            });
        k.add(new THREE.CylinderGeometry(0.27, 0.27, 0.1, 26), '#3a3350', {
            at: [s * 0.42, 2.95, 0.1],
            turn: [PI / 2, 0, 0],
            parent: m,
        });
        k.add(new THREE.CylinderGeometry(0.17, 0.17, 0.12, 22), s < 0 ? '#ff4a3d' : '#a8323c', {
            at: [s * 0.42, 2.95, 0.13],
            turn: [PI / 2, 0, 0],
            parent: m,
        });
        k.add(new THREE.CylinderGeometry(0.21, 0.21, 0.3, 20, 1, true, PI / 2, PI), '#3a3350', {
            at: [s * 0.42, 2.99, 0.25],
            turn: [PI / 2, 0, 0],
            parent: m,
        });
    }
    box(1.0, 0.09, 0.09, '#8f8fa8', [0, 2.9, 0.03], undefined, m);
    box(0.6, 0.34, 0.08, '#fff6e6', [0, 2.15, 0.1], undefined, m);
    k.add(new THREE.ConeGeometry(0.12, 0.1, 3), '#e8403a', {
        at: [-0.12, 2.32, 0.15],
        turn: [0, 0, PI / 2],
        parent: m,
    });
    k.add(new THREE.ConeGeometry(0.12, 0.1, 3), '#e8403a', {
        at: [0.12, 2.32, 0.15],
        turn: [0, 0, -PI / 2],
        parent: m,
    });
    k.add(new THREE.SphereGeometry(0.14, 16, 10), '#c9ccd8', { at: [0, 4.75, 0], parent: m });
}
signal(-2.9, -1.7, 0.1);
signal(3.4, 4.6, 0.15);
{
    // raised gate arm with its weight
    const p = rail(-3.75, -1.8);
    box(0.4, 1.0, 0.4, '#e0dfe8', [p[0], 0, p[2]]);
    for (let i = 0; i < 11; i++)
        k.add(new THREE.CylinderGeometry(0.045, 0.045, 0.45, 8), i % 2 ? '#3a3350' : '#ffd23c', {
            at: [p[0] - 0.05 - i * 0.045, 1.0 + i * 0.44, p[2]],
            turn: [0, 0, 0.1],
        });
}
// ---- the railcar: the landmark, cream over green, sun on its nose
{
    const m = new THREE.Matrix4().compose(
            new THREE.Vector3(...rail(0, 13)),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(0, TURN, 0)),
            new THREE.Vector3(1, 1, 1),
        ),
        b = (w, h, d, c, at, r = 0.04, turn) => box(w, h, d, c, at, turn, m, r);
    b(2.75, 1.05, 15, '#2f9c86', [0, 0.75, -7.5], 0.2);
    b(2.76, 1.75, 15.02, '#fff3d6', [0, 1.6, -7.5], 0.22);
    b(2.79, 0.16, 15.04, '#f0693e', [0, 1.72, -7.5], 0.03);
    b(2.6, 0.42, 14.8, '#b9c2d6', [0, 3.2, -7.5], 0.2);
    for (const z of [-3.5, -7.5, -11.5]) b(1.5, 0.3, 1.9, '#dfe4ee', [0, 3.55, z], 0.08);
    // nose: three panes, door, board, lamps, wiper, coupler, steps
    for (const x of [-0.88, 0, 0.88]) {
        b(0.74, 0.98, 0.08, '#4a5a86', [x, 2.02, 0], 0.08);
        b(0.62, 0.86, 0.1, '#5f8fc4', [x, 2.08, 0.01], 0.08);
        k.add(new THREE.PlaneGeometry(0.16, 0.95), '#cfeaff', {
            at: [x - 0.06, 2.51, 0.07],
            turn: [0, 0, -0.35],
            parent: m,
        });
    }
    b(0.86, 2.15, 0.05, '#f7e6c2', [0, 0.95, 0.0], 0.03);
    b(0.62, 0.86, 0.1, '#5f8fc4', [0, 2.08, 0.02], 0.08);
    b(1.0, 0.28, 0.12, '#3a3350', [0, 3.05, 0.02], 0.05);
    b(0.8, 0.16, 0.13, '#ffb03c', [0, 3.11, 0.03], 0.02);
    for (const s of [-1, 1]) {
        k.add(new THREE.CylinderGeometry(0.19, 0.19, 0.12, 24), '#c9ccd8', {
            at: [s * 0.95, 1.3, 0.03],
            turn: [PI / 2, 0, 0],
            parent: m,
        });
        k.add(new THREE.CylinderGeometry(0.135, 0.135, 0.14, 24), '#fffbe0', {
            at: [s * 0.95, 1.3, 0.04],
            turn: [PI / 2, 0, 0],
            parent: m,
        });
        k.add(new THREE.CylinderGeometry(0.07, 0.07, 0.14, 16), '#e8403a', {
            at: [s * 0.62, 1.22, 0.04],
            turn: [PI / 2, 0, 0],
            parent: m,
        });
        for (let i = 0; i < 6; i++) {
            const z = -2.3 - i * 2.15;
            if (i === 0 || i === 5) {
                b(0.06, 2.15, 1.0, '#e9d9b4', [s * 1.37, 0.9, z], 0.02);
                b(0.07, 0.8, 0.6, '#5f8fc4', [s * 1.38, 2.05, z], 0.05);
            } else {
                b(0.06, 0.95, 1.62, '#4a5a86', [s * 1.37, 1.98, z], 0.06);
                b(0.08, 0.83, 0.72, '#5f8fc4', [s * 1.38, 2.04, z - 0.4], 0.05);
                b(0.08, 0.83, 0.72, '#7fb0dc', [s * 1.38, 2.04, z + 0.4], 0.05);
            }
        }
        for (const z of [-2.4, -4.2, -10.8, -12.6])
            k.add(new THREE.CylinderGeometry(0.42, 0.42, 0.14, 24), '#4a4660', {
                at: [s * 0.76, 0.66, z],
                turn: [0, 0, PI / 2],
                parent: m,
            });
    }
    b(2.3, 0.4, 14, '#4a4660', [0, 0.42, -7.4], 0.05);
    b(2.3, 0.32, 0.2, '#3a3350', [0, 0.35, -0.05], 0.05);
    b(0.3, 0.26, 0.5, '#6c6884', [0, 0.62, 0.15], 0.05);
}
// ---- poles and hanging wires pull the eye into the distance
const tops = [];
for (let i = 0; i < 8; i++) {
    const p = rail(-3.4, 2.6 + i * 11);
    if (i === 0) {
        p[0] -= 1.2;
    }
    tube(0.13, 8.6, '#a79a9e', [p[0], 4.2, p[2]]);
    for (const [y, w] of [
        [7.6, 2.1],
        [6.9, 1.5],
    ]) {
        box(w, 0.13, 0.13, '#7f7488', [p[0], y, p[2]], [0, TURN, 0]);
        for (const s of [-1, 0.45, 1])
            box(0.09, 0.2, 0.09, '#fff6e6', [p[0] + s * w * 0.46, y + 0.13, p[2]]);
    }
    if (i % 2 === 0)
        k.add(new THREE.CylinderGeometry(0.27, 0.27, 0.75, 16), '#b9bfd0', {
            at: [p[0] + 0.42, 6.1, p[2]],
        });
    tops.push(p);
}
tops.unshift(rail(-6.4, -14));
for (let i = 0; i + 1 < tops.length; i++)
    for (const [y, w] of [
        [7.85, 0.97],
        [7.85, -0.97],
        [7.15, 0.7],
        [7.15, -0.7],
    ]) {
        const [a, b] = [tops[i], tops[i + 1]];
        const c = new THREE.CatmullRomCurve3(
            [0, 0.25, 0.5, 0.75, 1].map(
                (t) =>
                    new THREE.Vector3(
                        a[0] + (b[0] - a[0]) * t + w,
                        y - 4 * t * (1 - t) * 0.55,
                        a[2] + (b[2] - a[2]) * t,
                    ),
            ),
        );
        k.add(new THREE.TubeGeometry(c, 24, 0.018, 4), '#4a4668');
    }
// ---- guard rail along the sea, hill trees, grass, sunflowers
for (let t = 5; t < 60; t += 2.4) {
    const p = rail(-7.6, t);
    box(0.14, 1.0, 0.14, '#ffffff', [p[0], height(p[0], p[2]) - 0.1, p[2]]);
}
for (const y of [0.35, 0.72])
    box(0.07, 0.13, 56, '#ffffff', rail(-7.6, 32, y - 0.35), [0, TURN, 0]);
const LEAF = [
    ['#2f8f55', '#4fb551'],
    ['#3f9f4d', '#76c94f'],
    ['#2a7f5f', '#46a85a'],
];
function tree(x, z, r, y = height(x, z)) {
    const [dark, lit] = k.pick(LEAF);
    tube(r * 0.1, r * 1.6, '#7a5a55', [x, y + r * 0.6, z]);
    for (let i = 0; i < 34; i++) {
        const u = 1 - ((i + 0.5) / 34) * 1.55,
            q = Math.sqrt(1 - u * u),
            a = i * 2.4,
            s = r * k.between(0.3, 0.46);
        const g = new THREE.IcosahedronGeometry(s, 2),
            p = g.attributes.position;
        for (let j = 0; j < p.count; j++) {
            const n =
                1 +
                0.17 *
                    sin((p.getX(j) * 13) / r) *
                    sin((p.getY(j) * 15) / r + 1) *
                    sin((p.getZ(j) * 14) / r);
            p.setXYZ(j, p.getX(j) * n, p.getY(j) * n, p.getZ(j) * n);
        }
        k.add(g, (v, n) => C(dark).lerp(C(lit), step(-0.2, 0.5, u * 0.6 + n.y * 0.5)), {
            at: [x + cos(a) * q * r * 0.8, y + r * 1.75 + u * r * 0.72, z + sin(a) * q * r * 0.8],
        });
    }
}
for (const [a, t, r] of [
    [8.4, 9, 2.0],
    [10.2, 14, 2.7],
    [8.8, 20, 2.3],
    [12.6, 24, 3.4],
    [9.4, 29, 2.6],
    [15, 17, 3.2],
    [16, 33, 4],
    [11, 38, 3],
    [20, 26, 4],
    [13, 48, 3.6],
    [9.5, 55, 3],
    [19, 44, 4.4],
    [24, 38, 4.6],
    [12, 64, 4],
    [18, 62, 5],
]) {
    const p = rail(a, t);
    tree(p[0], p[2], r);
}
const field = new Kit({ seed: 6, flat: false }); // grass has no ink: lines on every blade turn a field black
const tuft = (x, z, tall, n, tones) => {
    const y = height(x, z);
    for (let i = 0; i < n; i++)
        field.add(
            blade(tall * k.between(0.6, 1.2), 0.07, tall * k.between(-0.5, 0.5)),
            (p) => C(tones[0]).lerp(C(tones[1]), step(0, tall, p.y - y)),
            {
                at: [x + k.between(-0.22, 0.22), y - 0.03, z + k.between(-0.22, 0.22)],
                turn: [0, k.between(-0.9, 0.9), 0],
            },
        );
};
for (let i = 0; i < 900; i++) {
    const s = k.random() < 0.5 ? -1 : 1,
        t = -10 + k.random() ** 1.6 * 48,
        a = s * (s < 0 ? k.between(2.3, 7.2) : k.between(2.4, 9));
    if (t > -1.4 && t < 3.8) continue;
    const p = rail(a, t);
    tuft(
        p[0],
        p[2],
        k.between(0.35, 0.75),
        9,
        k.pick([
            ['#3f9a48', '#a8e25a'],
            ['#4aa548', '#c4ee6a'],
        ]),
    );
}
function sunflower(x, z, tall, face) {
    const y = height(x, z),
        lean = k.between(-0.08, 0.08),
        m = new THREE.Matrix4().compose(
            new THREE.Vector3(x + lean * tall, y + tall, z),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(-0.15, face, lean)),
            new THREE.Vector3(1, 1, 1),
        );
    tube(0.032, tall, '#4aa548', [x + (lean * tall) / 2, y + tall / 2, z], [0, 0, -lean]);
    for (let i = 0; i < 5; i++) {
        const g = new THREE.SphereGeometry(1, 12, 8);
        k.add(g, i % 2 ? '#58b84e' : '#3f9a48', {
            at: [x + (i % 2 ? 0.2 : -0.2), y + tall * (0.25 + i * 0.13), z + 0.05],
            turn: [0.4, 0, i % 2 ? 0.5 : -0.5],
            size: [0.23, 0.035, 0.14],
        });
    }
    for (let r = 0; r < 2; r++)
        for (let i = 0; i < 15; i++) {
            const a = ((i + r * 0.5) / 15) * 2 * PI;
            k.add(new THREE.SphereGeometry(1, 8, 6), r ? '#ffc61f' : '#ffdf3f', {
                at: [cos(a) * 0.29, sin(a) * 0.29, r * -0.02],
                turn: [0, 0, a],
                size: [0.15, 0.055, 0.018],
                parent: m,
            });
        }
    k.add(new THREE.SphereGeometry(0.18, 20, 12), (p, n) => C('#7a4632'), {
        size: [1, 1, 0.4],
        parent: m,
    });
}
for (const [a, t, h] of [
    [-5.6, -2.6, 1.25],
    [-6.3, -2.9, 1.6],
    [-7.0, -2.5, 1.35],
    [-7.7, -3.1, 1.75],
    [-8.5, -2.7, 1.4],
    [-9.2, -3.2, 1.8],
    [-6.7, -3.9, 1.1],
    [-8.1, -4.1, 1.25],
    [-9.6, -4.3, 1.3],
    [-5.3, -3.7, 0.95],
]) {
    const p = rail(a, t);
    sunflower(p[0], p[2], h, k.between(-0.3, 0.45));
}
// ---- a town on the far shore and a headland
for (let i = 0; i < 74; i++) {
    const x = -96 + (i % 25) * 3.6 + k.between(-1, 1),
        row = Math.floor(i / 25),
        z = -150 - row * 9,
        y = -5 + row * 2.6,
        w = k.between(2.4, 4),
        h = k.between(2.2, 4.4);
    box(w, h, 3, k.pick(['#fff6e6', '#f6e3d0', '#e8eef6']), [x, y, z], undefined, undefined, 0);
    k.add(
        new THREE.CylinderGeometry(0.01, w * 0.78, 1.5, 4),
        k.pick(['#e8704a', '#5a7fb8', '#c8584a', '#6f8f9c']),
        { at: [x, y + h + 0.75, z], turn: [0, PI / 4, 0] },
    );
}
for (const [x, z, w, h] of [
    [-70, -190, 60, 26],
    [-118, -200, 60, 40],
    [-24, -215, 40, 13],
])
    for (let i = 0; i < 9; i++)
        k.add(
            new THREE.SphereGeometry(1, 20, 12),
            (p, n) => C(n.y > 0.35 ? '#5fae5c' : '#3f8f62'),
            {
                at: [x + (i - 4) * w * 0.12, -7, z + (i % 3) * 6],
                size: [w * 0.2, h * (1 - abs(i - 4) * 0.17) * k.between(0.8, 1.1), 16],
            },
        );

// ---- light: high summer sun, shade in blue-violet
const air = atmosphere(scene, {
    sun: new THREE.Vector3(-0.5, 0.6, -0.6),
    top: '#1259c4',
    middle: '#3f9bea',
    low: '#bfeaf8',
    glow: '#bfe4ff',
    near: 60,
    density: 0.0035,
    height: 400,
});
sunlight(scene, {
    sun: new THREE.Vector3(-0.62, 0.8, 0.62),
    colour: '#fff2d2',
    power: 2.75,
    sky: '#8fa4ff',
    ground: '#b48fe0',
    fill: 1.55,
    reach: 34,
    target: [0, 0, -8],
});
const drawn = air(toonMaterial({ bands: [0.3, 1] })),
    grass = field.mesh(air(toonMaterial({ bands: [0.3, 1], side: THREE.DoubleSide })));
grass.userData.ink = false;
grass.castShadow = false;
scene.add(k.mesh(drawn), grass);
const clouds = new THREE.Mesh(
    new THREE.PlaneGeometry(1900, 950),
    new THREE.MeshBasicMaterial({
        transparent: true,
        depthWrite: false,
        map: paintClouds({
            width: 2048,
            height: 1024,
            towers: [
                { at: [0.92, 0.8], size: [0.3, 0.22], seed: 3 },
                { at: [0.12, 0.8], size: [0.26, 0.2], seed: 9 },
                { at: [0.62, 0.8], size: [0.24, 0.17], seed: 14 },
                { at: [0.41, 0.81], size: [0.34, 0.52], seed: 5 },
            ],
        }),
    }),
);
clouds.position.set(-30, 262, -900);
clouds.userData.ink = false;
scene.add(clouds);
const sea = new THREE.Mesh(
    new THREE.PlaneGeometry(3000, 1500).rotateX(-PI / 2),
    new THREE.ShaderMaterial({
        uniforms: {
            near: { value: C('#2fc4cf') },
            deep: { value: C('#1a6fd0') },
            sky: { value: C('#a9e2f6') },
        },
        vertexShader:
            'varying vec3 w; void main(){ w=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*viewMatrix*vec4(w,1.); }',
        fragmentShader: `uniform vec3 near,deep,sky; varying vec3 w; float rn(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*7.13); } float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(rn(i),rn(i+vec2(1,0)),f.x),mix(rn(i+vec2(0,1)),rn(i+vec2(1,1)),f.x),f.y); }
      void main(){ float d=length(w-cameraPosition); vec2 p=w.xz/(1.+d*.02); vec3 c=mix(near,deep,smoothstep(20.,110.,d)); c=mix(c,sky,smoothstep(160.,900.,d)*.8);
        float wave=vn(p*vec2(.7,4.)+7.); c=mix(c,c*1.22+.03,step(.62,wave)*.8); c=mix(c,vec3(1.),step(.83,vn(p*vec2(1.6,9.)))*(.35+.65*smoothstep(-90.,-10.,w.x)*smoothstep(260.,60.,d)));
        gl_FragColor=vec4(c,1.);
        #include <colorspace_fragment>
      }`,
    }),
);
sea.position.y = -5;
sea.userData.ink = false;
scene.add(sea);
filmLight(
    renderer,
    inkRenderer(renderer, scene, camera, { colour: '#2c2456', width: 1.5, fade: [30, 120] }),
)();
window.info = { triangles: k.parts.reduce((s, g) => s + g.attributes.position.count / 3, 0) };
window.ready = true;
