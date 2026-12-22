// Toon style proof: floating islands with a crooked house. Read it for the method; build the game's own place.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { Kit, noise, step, atmosphere, sunlight } from './world-kit.js';
import { toonMaterial, inkRenderer } from './ink-outline.js';
const W = innerWidth,
    H = innerHeight,
    C = (h) => new THREE.Color(h),
    TAU = Math.PI * 2,
    V2 = (x, y) => new THREE.Vector2(x, y);
const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
renderer.setSize(W, H);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NoToneMapping;
const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(34, W / H, 0.5, 1200);
camera.position.set(-5, 8.6, 35);
camera.lookAt(0.4, 2.9, 0);
const sun = new THREE.Vector3(-0.62, 0.72, 0.5);
const air = atmosphere(scene, {
    sun: new THREE.Vector3(-0.5, 0.35, -0.8),
    top: '#2a86dc',
    middle: '#5fbdee',
    low: '#b4e6f7',
    glow: '#ffe9b8',
    near: 44,
    density: 0.012,
    height: 400,
});
sunlight(scene, {
    sun,
    colour: '#fff0d0',
    power: 2.5,
    sky: '#b9a8ff',
    ground: '#ff9fb0',
    fill: 1.5,
    reach: 24,
});
const k = new Kit({ seed: 5, flat: false }),
    m = (g, c, at, turn, size, parent) => k.add(g, c, { at, turn, size, parent });
const ball = (r, d = 24) => new THREE.SphereGeometry(r, d, Math.round(d * 0.7)),
    box = (x, y, z, r = 0.12) =>
        new RoundedBoxGeometry(x, y, z, 3, Math.min(r, x / 2.01, y / 2.01, z / 2.01));
const warp = (g, f) => {
    const p = g.attributes.position,
        v = new THREE.Vector3();
    for (let i = 0; i < p.count; i++) {
        v.fromBufferAttribute(p, i);
        f(v);
        p.setXYZ(i, v.x, v.y, v.z);
    }
    g.computeVertexNormals();
    return g;
};
const lathe = (pts, n = 40) =>
    new THREE.LatheGeometry(new THREE.SplineCurve(pts.map((p) => V2(...p))).getPoints(28), n);

// an island: domed top, a lip of grass that drips over the edge, chunky stone drops below
function island(x, y, z, r, deep) {
    const edge = (a) => r * (1 + 0.09 * Math.sin(a * 3 + x) + 0.05 * Math.sin(a * 7 + z));
    m(
        warp(new THREE.CylinderGeometry(1, 1, 1, 72, 6), (v) => {
            const a = Math.atan2(v.z, v.x),
                q = Math.hypot(v.x, v.z),
                t = 0.5 - v.y,
                e = edge(a) * (0.97 - t * t * 0.35);
            v.x = Math.cos(a) * q * e;
            v.z = Math.sin(a) * q * e;
            v.y = -t * deep * 0.42 - 0.15;
        }),
        (p) => C(Math.sin(p.y * 3.4 + Math.sin(p.x) * 0.6) > 0.35 ? '#b07a66' : '#c9967a'),
        [x, y, z],
    );
    for (let i = 0; i < 26; i++) {
        const a = i * 2.4,
            q = Math.sqrt(i / 26) * r * 0.72,
            s = r * k.between(0.16, 0.26),
            h = deep * (1 - q / r) * k.between(0.5, 0.85) + 0.7;
        m(
            warp(ball(1, 14), (v) => {
                if (v.y < 0) {
                    v.x *= 1 + v.y * 0.55;
                    v.z *= 1 + v.y * 0.55;
                }
            }),
            i % 3 ? '#a56f64' : '#8c5a60',
            [x + Math.cos(a) * q, y - 0.75 - h * 0.62, z + Math.sin(a) * q],
            [0, i, 0],
            [s, h * 0.62, s],
        );
    }
    m(
        warp(new THREE.SphereGeometry(1, 96, 32, 0, TAU, 0, Math.PI * 0.6), (v) => {
            const a = Math.atan2(v.z, v.x),
                q = Math.hypot(v.x, v.z),
                e = edge(a) * 1.04,
                drip =
                    v.y < 0.12
                        ? (0.5 + 0.5 * Math.sin(a * r * 2.3 + Math.sin(a * 5) * 2)) * 0.75
                        : 0;
            v.set(
                Math.cos(a) * q * e,
                v.y > 0.12 ? v.y * 0.55 : v.y * 1.5 - drip * step(0.12, -0.2, v.y),
                Math.sin(a) * q * e,
            );
        }),
        (p) =>
            C(
                p.y < y - 0.12
                    ? '#4fae7a'
                    : noise(p.x * 0.45 + 3, p.z * 0.45) > 0.56
                      ? '#a6e07a'
                      : '#84cf6c',
            ),
        [x, y - 0.1, z],
    );
}
const top = (x, z, ix, iz, iy, r) =>
    iy - 0.1 + 0.55 * Math.sqrt(Math.max(0, 1 - ((x - ix) ** 2 + (z - iz) ** 2) / (r * r * 1.05)));
const A = [4, 0, 0, 7.6],
    B = [-9.6, -0.6, 3.4, 3.9],
    ya = (x, z) => top(x, z, A[0], A[2], A[1], A[3]),
    yb = (x, z) => top(x, z, B[0], B[2], B[1], B[3]);
island(...A, 8);
island(...B, 4.6);

// the crooked house: bulging floors that lean, a hat of a roof laid in rounded tiles
{
    const ox = 5.4,
        oz = -1.4,
        oy = ya(ox, oz) - 0.15,
        lean = (v) => {
            const t = Math.max(0, v.y);
            v.x += 0.012 * t * t - 0.05 * t;
        };
    const h = (g, c, at = [0, 0, 0], turn = [0, 0, 0], size = [1, 1, 1]) => {
        g.applyMatrix4(
            new THREE.Matrix4().compose(
                new THREE.Vector3(...at),
                new THREE.Quaternion().setFromEuler(new THREE.Euler(...turn)),
                new THREE.Vector3(...size),
            ),
        );
        m(warp(g, lean), c, [ox, oy, oz]);
    };
    h(
        lathe([
            [2.35, 0],
            [2.42, 0.35],
            [2.2, 0.75],
        ]),
        '#9b8fb0',
    );
    h(
        lathe([
            [2.12, 0.6],
            [2.3, 1.5],
            [2.15, 2.6],
            [2.0, 3.1],
        ]),
        '#fff0d2',
    );
    h(
        lathe([
            [2.0, 3.0],
            [2.55, 3.15],
            [2.62, 3.4],
            [2.4, 3.55],
        ]),
        '#a5634f',
    );
    h(
        lathe([
            [2.38, 3.5],
            [2.55, 4.3],
            [2.4, 5.4],
            [2.3, 5.8],
        ]),
        '#fff0d2',
    );
    for (let i = 0; i < 10; i++) {
        const a = (i / 10) * TAU + 0.2;
        h(
            box(0.24, 2.2, 0.2, 0.07),
            '#a5634f',
            [Math.cos(a) * 2.47, 4.6, Math.sin(a) * 2.47],
            [0, -a + Math.PI / 2, 0],
        );
        if (i % 2)
            h(
                box(0.18, 2.1, 0.14, 0.06),
                '#a5634f',
                [Math.cos(a + 0.31) * 2.4, 4.6, Math.sin(a + 0.31) * 2.4],
                [0, -a - 0.31 + Math.PI / 2, 0.62],
            );
    }
    const prof = new THREE.SplineCurve(
        [
            [3.5, 5.35],
            [2.6, 6.3],
            [1.7, 7.6],
            [1.0, 9.1],
            [0.42, 10.6],
            [0.12, 11.6],
        ].map((p) => V2(...p)),
    );
    h(
        new THREE.LatheGeometry(
            prof.getPoints(24).map((p) => V2(Math.max(0.01, p.x - 0.12), p.y)),
            40,
        ),
        '#c2405a',
    );
    for (let r = 0; r < 13; r++) {
        const p = prof.getPoint(r / 13.4),
            q = prof.getPoint(Math.min(1, r / 13.4 + 0.05)),
            n = Math.max(6, Math.round(p.x * 7.4)),
            tilt = Math.atan2(p.x - q.x, q.y - p.y);
        for (let i = 0; i < n; i++) {
            const a = ((i + (r % 2) / 2) / n) * TAU,
                w = (p.x * TAU) / n;
            h(
                ball(0.5, 10),
                k.pick(['#e8566a', '#f06f70', '#d9485f', '#e8566a']),
                [Math.cos(a) * p.x, p.y + 0.18, Math.sin(a) * p.x],
                [0, 0, 0],
                [1, 1, 1].map(() => 1),
            );
            const g = k.parts.pop();
            const t = ball(0.5, 12);
            t.scale(w * 1.06, 1.15, 0.26);
            t.rotateX(-tilt);
            t.rotateY(-a + Math.PI / 2);
            h(t, k.pick(['#e8566a', '#f06f70', '#d9485f', '#ee6a66']), [
                Math.cos(a) * p.x,
                p.y + 0.2,
                Math.sin(a) * p.x,
            ]);
        }
    }
    h(ball(0.26), '#ffd257', [0, 11.75, 0]);
    const face = (a, y, r, f) =>
        f((g, c, dx, dy, dz, tz = 0) => {
            g.rotateZ(tz);
            g.translate(dx, dy, dz + r);
            g.rotateY(a);
            h(g, c, [0, y, 0]);
        });
    face(-0.25, 0, 2.2, (d) => {
        const arch = (w, hh) => {
            const s = new THREE.Shape();
            s.moveTo(-w, 0);
            s.lineTo(-w, hh - w);
            s.absarc(0, hh - w, w, Math.PI, 0, true);
            s.lineTo(w, 0);
            return new THREE.ExtrudeGeometry(s, {
                depth: 0.16,
                bevelSize: 0.05,
                bevelThickness: 0.05,
                bevelSegments: 3,
                curveSegments: 16,
            });
        };
        d(arch(0.86, 2.35), '#9b8fb0', 0, 0.42, -0.02);
        d(arch(0.64, 2.1), '#3fa6a0', 0, 0.45, 0.12);
        for (const x of [-0.3, 0, 0.3]) d(box(0.04, 1.7, 0.05, 0.02), '#2c7f86', x, 1.35, 0.34);
        d(ball(0.09, 10), '#ffd257', 0.42, 1.35, 0.38);
        d(box(2, 0.26, 0.9), '#b7abc6', 0, 0.28, 0.5);
        d(box(1.6, 0.22, 0.6), '#c9bfd6', 0, 0.12, 1.1);
    });
    const pane = (a, y, r, s) =>
        face(a, y, r, (d) => {
            d(
                new THREE.CylinderGeometry(0.58 * s, 0.58 * s, 0.24, 24).rotateX(Math.PI / 2),
                '#a5634f',
                0,
                0,
                0,
            );
            d(
                new THREE.CylinderGeometry(0.44 * s, 0.44 * s, 0.28, 24).rotateX(Math.PI / 2),
                C('#ffdf7a').multiplyScalar(1.5),
                0,
                0,
                0.02,
            );
            d(box(0.08, 0.9 * s, 0.1, 0.03), '#a5634f', 0, 0, 0.17);
            d(box(0.9 * s, 0.08, 0.1, 0.03), '#a5634f', 0, 0, 0.17);
        });
    pane(-0.62, 4.65, 2.48, 1.15);
    pane(0.42, 4.65, 2.48, 1.15);
    pane(0.72, 1.9, 2.24, 1);
    face(0.42, 3.85, 2.75, (d) => {
        d(box(1.5, 0.34, 0.42), '#a5634f', 0, 0, 0);
        for (let i = 0; i < 6; i++)
            d(
                ball(0.19, 10),
                ['#ff8fa8', '#ffd257', '#fff'][i % 3],
                -0.6 + i * 0.24,
                0.28 + (i % 2) * 0.08,
                0.06,
            );
    });
    h(
        lathe(
            [
                [0.42, 0],
                [0.4, 1],
                [0.44, 1.9],
            ],
            16,
        ),
        '#b7abc6',
        [2.0, 6.6, -0.5],
    );
    h(new THREE.CylinderGeometry(0.58, 0.54, 0.26, 16), '#8b7fa3', [2.0, 8.55, -0.5]);
}
// puffy trees: few big clumps, a leaning trunk
function puff(x, y, z, s, tones, lean = 0.12) {
    m(
        warp(new THREE.CylinderGeometry(0.2, 0.42, 3, 14, 6), (v) => {
            const t = v.y + 1.5;
            v.x += lean * t * t * 0.4;
            if (v.y < -1) {
                v.x *= 1.35;
                v.z *= 1.35;
            }
        }),
        '#8f5a52',
        [x, y + 1.35 * s, z],
        [0, 0, 0],
        s,
    );
    for (const [a, b, c, r] of [
        [0, 3.6, 0, 1.45],
        [-1.2, 3.1, 0.3, 1.05],
        [1.25, 3.2, 0.2, 1.1],
        [0.35, 4.6, -0.2, 1.05],
        [-0.5, 3.0, 0.95, 0.85],
        [0.7, 2.8, 0.8, 0.75],
    ])
        m(
            ball(r, 26),
            (p, n) => C(tones[0]).lerp(C(tones[1]), step(0.1, 0.75, n.y * 0.7 - n.x * 0.5)),
            [x + (a + lean * 3) * s, y + b * s, z + c * s],
            [0, 0, 0],
            [s, s * 0.92, s],
        );
}
puff(-0.6, ya(-0.6, -2.8), -2.8, 1.45, ['#3fb58a', '#6fd694'], -0.12);
puff(10, ya(10, -1.6), -1.6, 1.05, ['#ffb14e', '#ffd36b'], 0.1);
puff(-11.4, yb(-11.4, 2.6), 2.6, 1.0, ['#ff8fa8', '#ffb9c0'], -0.1);
// arched bridge between the islands
for (let i = 0; i < 13; i++) {
    const t = i / 12,
        x = -6.2 + t * 3.5,
        z = 3.1 - t * 0.9,
        y = -0.05 + Math.sin(t * Math.PI) * 0.85 + t * 0.12,
        a = Math.cos(t * Math.PI) * 0.62;
    m(box(0.36, 0.16, 1.7, 0.06), i % 2 ? '#d99a62' : '#c98652', [x, y, z], [0, 0.25, a]);
    if (i % 3 === 0)
        for (const q of [-0.8, 0.8])
            m(box(0.18, 1.05, 0.18, 0.07), '#a5634f', [x + q * 0.24, y + 0.5, z + q]);
    if (i < 12)
        for (const q of [-0.8, 0.8])
            m(
                new THREE.CapsuleGeometry(0.065, 0.3, 4, 8),
                '#e8b07a',
                [x + 0.15 + q * 0.24, y + 0.98, z + q - 0.04],
                [0, 0.25, Math.PI / 2 + a * 0.9],
            );
}
// path, stones, bushes, flowers, lamp, fence
for (let i = 0; i < 9; i++) {
    const t = i / 8,
        x = -1.6 + t * 5.9,
        z = 2.6 + Math.sin(t * 3) * 1.5 - t * 1.4;
    m(
        ball(0.5, 14),
        i % 2 ? '#efe0c8' : '#e2cfc0',
        [x, ya(x, z) + 0.0, z],
        [0, i, 0],
        [1.05, 0.24, 0.72],
    );
}
for (const [x, z, s] of [
    [1.2, 5.4, 0.7],
    [2.1, 5.9, 0.42],
    [9.3, 3.8, 0.85],
    [8.3, 4.6, 0.5],
    [-2.2, 0.4, 0.5],
])
    m(
        warp(ball(1, 18), (v) => {
            v.y = Math.sign(v.y) * Math.abs(v.y) ** 0.75;
        }),
        (p, n) => C(n.y > 0.5 ? '#c9bfd6' : '#9b8fb0'),
        [x, ya(x, z) + s * 0.25, z],
        [0, x, 0.1],
        [s, s * 0.75, s * 0.9],
    );
const bush = (x, y, z, s, c, l) => {
    for (const [a, b, r] of [
        [0, 0.35, 0.62],
        [-0.55, 0.2, 0.42],
        [0.55, 0.22, 0.46],
    ])
        m(
            ball(r, 18),
            (p, n) =>
                C(0)
                    .set(c)
                    .lerp(C(l), step(0.1, 0.7, n.y)),
            [x + a * s, y + b * s, z],
            [0, 0, 0],
            s,
        );
};
bush(2.6, ya(2.6, 1.1), 1.0, 1, '#2f9e80', '#5fcf90');
bush(8.4, ya(8.4, 1), 1.1, 1.2, '#2f9e80', '#5fcf90');
bush(-3, ya(-3, -1.4), -1.4, 1, '#2f9e80', '#5fcf90');
bush(-7.8, yb(-7.8, 5.6), 5.4, 0.8, '#2f9e80', '#5fcf90');
bush(10.6, ya(10.4, 2), 2, 0.9, '#2f9e80', '#5fcf90');
for (let i = 0; i < 90; i++) {
    const on = i % 4 ? [A, ya] : [B, yb],
        a = k.between(0, TAU),
        q = Math.sqrt(k.random()) * on[0][3] * 0.93,
        x = on[0][0] + Math.cos(a) * q,
        z = on[0][2] + Math.sin(a) * q;
    if (
        z < on[0][2] - 1 ||
        Math.hypot(x - 5.4, z + 1.4) < 3.2 ||
        (z > 0.4 && z < 4.2 && x > -2.6 && x < 5)
    )
        continue;
    const y = on[1](x, z);
    if (i % 3)
        for (let j = 0; j < 3; j++)
            m(
                warp(new THREE.ConeGeometry(0.09, 0.62, 8, 5), (v) => {
                    v.x += (j - 1) * 0.5 * (v.y + 0.31) ** 2;
                }),
                '#4fae7a',
                [x + (j - 1) * 0.12, y + 0.22, z],
                [0, i, 0],
            );
    else {
        m(new THREE.CylinderGeometry(0.03, 0.03, 0.5, 6), '#4fae7a', [x, y + 0.2, z]);
        const c = k.pick(['#fff', '#ff8fa8', '#ffd257']);
        for (let j = 0; j < 5; j++)
            m(ball(0.1, 8), c, [
                x + Math.cos(j * 1.257) * 0.12,
                y + 0.48 + Math.sin(j * 1.257) * 0.12,
                z,
            ]);
        m(ball(0.08, 8), '#ff9b3d', [x, y + 0.48, z + 0.07]);
    }
}
{
    const x = -8.0,
        z = 2.0,
        y = yb(x, z);
    m(box(0.2, 2.5, 0.2, 0.08), '#5b4a7a', [x, y + 1.1, z], [0, 0, 0.05]);
    m(box(0.8, 0.14, 0.14, 0.06), '#5b4a7a', [x + 0.26, y + 2.3, z]);
    m(ball(0.3, 16), C('#ffdf7a').multiplyScalar(1.5), [x + 0.6, y + 1.88, z]);
    m(new THREE.ConeGeometry(0.34, 0.3, 14), '#5b4a7a', [x + 0.6, y + 2.18, z]);
}
// a stream that leaves the pond, bends over the lip and falls
{
    const x = 6.9,
        line = new THREE.CatmullRomCurve3(
            [
                [3.6, 0.42],
                [5.4, 0.42],
                [7.0, 0.42],
                [8.0, 0.3],
                [8.65, -0.5],
                [8.9, -2.6],
                [9.0, -9.5],
            ].map(([z, y]) => new THREE.Vector3(0, y, z)),
        );
    m(
        warp(new THREE.PlaneGeometry(2, 1, 28, 90), (v) => {
            const t = 0.5 - v.y,
                p = line.getPoint(t),
                wide = 0.95 + 0.25 * t - 0.75 * Math.max(0, 1 - t * 9),
                bow = 0.22 * (1 - v.x * v.x) * step(0.35, 0.6, t);
            v.set(x + v.x * wide, p.y, p.z + bow);
        }),
        (p) =>
            C(
                Math.sin((p.x - x) * 8 + Math.sin(p.y * 0.8 + p.z * 0.6) * 0.9) > 0.45
                    ? '#eafcff'
                    : '#6fd0ee',
            ),
        [0, 0, 0],
    );
}
const solid = toonMaterial();
scene.add(k.mesh(air(solid)));

// far islands, balloon, clouds: thinner line, drowned in the air
const f = new Kit({ seed: 3, flat: false }),
    keep = [k.parts, k.random];
k.parts = f.parts;
k.random = f.random;
island(-25, 3, -34, 6, 9);
puff(-27, 3.3, -34, 1.5, ['#3fb58a', '#6fd694']);
puff(-23, 3.3, -33, 1.1, ['#ffb14e', '#ffd36b']);
island(26, 8, -52, 7, 11);
puff(24, 8.4, -52, 1.8, ['#3fb58a', '#6fd694']);
puff(29, 8.4, -51, 1.3, ['#ff8fa8', '#ffb9c0']);
island(-6, 13, -78, 6, 9);
puff(-6, 13.4, -78, 1.7, ['#3fb58a', '#6fd694']);
{
    const x = -12.5,
        y = 10.2,
        z = -9;
    for (let i = 0; i < 12; i++)
        m(
            warp(new THREE.SphereGeometry(2.1, 6, 24, (i / 12) * TAU, TAU / 12), (v) => {
                if (v.y < 0) {
                    const t = 1 + v.y * 0.24;
                    v.x *= t;
                    v.z *= t;
                    v.y *= 1.25;
                }
            }),
            i % 2 ? '#fff0d2' : '#ff7f6a',
            [x, y, z],
        );
    m(box(0.95, 0.7, 0.95, 0.15), '#c98652', [x, y - 3.9, z]);
    m(box(1.05, 0.16, 1.05, 0.07), '#a5634f', [x, y - 3.5, z]);
    for (const [a, b] of [
        [-1, -1],
        [1, -1],
        [-1, 1],
        [1, 1],
    ])
        m(
            new THREE.CylinderGeometry(0.03, 0.03, 1.4, 5),
            '#5b4a7a',
            [x + a * 0.5, y - 2.95, z + b * 0.5],
            [b * 0.08, 0, -a * 0.08],
        );
}
[k.parts, k.random] = keep;
scene.add(f.mesh(air(toonMaterial())));
const c = new Kit({ seed: 9, flat: false });
for (const [x, y, z, s] of [
    [-30, -9, -40, 11],
    [4, -13, -36, 14],
    [34, -8, -44, 12],
    [-16, 21, -70, 9],
    [24, 24, -80, 11],
    [-46, 12, -80, 10],
    [16, -8, -12, 5],
    [-15, -7.5, -6, 4.6],
    [-2, -9.5, 6, 5],
])
    for (let i = 0; i < 7; i++) {
        const u = (i / 6) * 2 - 1,
            r = s * (0.36 - 0.22 * u * u) * c.between(0.75, 1.15);
        c.add(ball(r, 28), '#ffffff', {
            at: [x + u * s, y + r * 0.35, z + c.between(-0.15, 0.15) * s],
            size: [1.1, 0.8, 0.8],
        });
    }
const clouds = c.mesh(
    air(toonMaterial({ bands: [0.62, 0.62, 1], emissive: '#5a6fa8', emissiveIntensity: 0.35 })),
);
clouds.castShadow = clouds.receiveShadow = false;
clouds.userData.ink = false;
scene.add(clouds);
inkRenderer(renderer, scene, camera, { colour: '#3a2150', width: 2.2 })();
window.info = {
    triangles: Math.round(
        k.parts.concat(f.parts, c.parts).reduce((s, g) => s + g.attributes.position.count / 3, 0),
    ),
};
window.ready = true;
