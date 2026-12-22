// Hand-painted style proof: a forge gate in a gorge. Read it for the method; build the game's own place.
import * as THREE from 'three';
import { noise, step, atmosphere, sunlight } from './world-kit.js';
import { PaintedKit, paintedMaterial } from './painted-kit.js';
const W = innerWidth,
    H = innerHeight,
    { sin, cos, PI, abs, max, min, hypot } = Math,
    C = (h) => new THREE.Color(h);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(36, W / H, 0.5, 1600);
camera.position.set(-8, 4.1, 26.5);
camera.lookAt(0.5, 4.5, 0);
const k = new PaintedKit({ seed: 21 });
// tones: shade, base, light, worn edge
const ROCK = ['#3f3a63', '#6b6788', '#8f90a6', '#c3bcc4'],
    BLOCK = ['#4d4668', '#857a8c', '#a99ea2', '#dccbb8'],
    TRIM = ['#54465f', '#9c8579', '#c4a78d', '#f2dcb4'],
    WOOD = ['#4a2b35', '#8a5238', '#ad6f43', '#e0a868'],
    IRON = ['#2b2a44', '#4b4e6c', '#6d7590', '#b3bfd0'],
    GOLD = ['#8a4a2a', '#d08a34', '#f0b84c', '#fff0a8'],
    CLOTH = '#b8323c',
    MOSS = '#7f9f4a';
const block = (size, at, tones = BLOCK, o = {}) => k.carve(size, tones, { at, detail: 6, ...o }),
    rock = (size, at, o = {}) =>
        k.carve(size, ROCK, {
            at,
            sides: 'rock',
            chips: 4,
            detail: 11,
            turn: [0, k.between(0, 6), 0],
            cap: MOSS,
            ...o,
        });

// ---- the gorge: tall columns of rock, larger towards the frame
for (const [x, y, z, w, h, d] of [
    [-13.5, 3, -4, 7, 17, 7],
    [-17.5, 5, 1, 8, 22, 8],
    [-10.2, 0.5, -8, 6, 11, 6],
    [-19, 1, 9, 8, 14, 7],
    [12.8, 5, -5, 8, 21, 8],
    [17.5, 7, 0, 9, 26, 9],
    [10.4, 2, -1.2, 4.6, 11, 4.6],
    [16.5, 0, 8, 7, 11, 7],
    [2, 15, -8.5, 15, 13, 8],
    [8.6, 14.5, -7, 8, 15, 8],
    [-5.4, 11.5, -8.8, 8, 14, 7],
    [-9.4, 7, -9.5, 7, 15, 7],
])
    rock([w, h, d], [x, y, z]);
for (let i = 0; i < 46; i++) {
    const s = k.pick([-1, 1]),
        z = k.between(-3, 12),
        x = s * (8.2 + k.between(0, 5) + max(0, z - 6) * 0.35),
        r = k.between(0.6, 2.2);
    rock([r * 1.5, r * 1.2, r * 1.4], [x, -1.4 + r * 0.3, z], { detail: 7 });
}
// ---- ground: a painted path between banks of grass
k.ground({
    width: 60,
    depth: 40,
    at: [0, 6],
    cells: 120,
    jitter: 0,
    height: (x, z) =>
        -1.6 +
        0.35 * noise(x * 0.5, z * 0.5) +
        0.9 * step(5, 12, abs(x + sin(z * 0.3))) -
        5 * step(0, -3, z),
    colour: (p) => {
        const way = abs(p.x - 0.4 - sin(p.z * 0.25) * 1.6) + noise(p.x * 1.2, p.z * 1.2) * 1.6;
        return C('#8a6a56')
            .lerp(
                C(noise(p.x * 0.7 + 5, p.z * 0.7) > 0.5 ? '#7f9f4a' : '#5b8449'),
                step(2.6, 3.9, way),
            )
            .multiplyScalar(0.85 + 0.3 * noise(p.x * 2, p.z * 2));
    },
});
for (let i = 0; i < 90; i++) {
    const z = k.between(6.5, 17),
        x = 0.4 + sin(z * 0.25) * 1.6 + k.between(-2.3, 2.3),
        r = k.between(0.45, 0.95);
    k.carve([r, 0.3, r * 0.85], TRIM, {
        at: [x, -1.32, z],
        sides: 'rock',
        detail: 4,
        turn: [0, k.between(0, 6), 0],
    });
}
// ---- platform and steps
for (let x = -7; x <= 7; x++)
    for (let z = -3; z < 5; z += 1.4)
        block([1.02, 0.7, 1.42], [x, -0.12 + k.between(-0.04, 0.04), z], BLOCK, {
            detail: 4,
            wear: 0.6,
        });
for (let r = 0; r < 4; r++)
    for (let i = 0; i < 6; i++)
        block(
            [1.3, 0.42, 0.9],
            [-3.25 + i * 1.3 + (r % 2) * 0.12, 0.05 - r * 0.38, 5.1 + r * 0.7],
            TRIM,
            { detail: 5 },
        );
for (const s of [-1, 1]) {
    for (let i = 0; i < 3; i++)
        block([1.2, 1.1, 1.5], [s * 4.7, 0.25 - i * 0.45, 5.0 + i * 1.3], BLOCK);
    block([1.5, 0.4, 1.7], [s * 4.7, 1.0, 5.0], TRIM);
}
// ---- the gate: courses of blocks around an arch, trim, bronze bands and a shield
const OPEN = 2.9,
    SPRING = 4.6;
for (let r = 0; r < 11; r++) {
    const y = 0.75 + r * 1.02;
    for (let x = -7.4 + (r % 2) * 0.8; x < 7.6;) {
        const w = k.between(1.3, 2.1),
            cx = x + w / 2,
            top =
                y > SPRING ? Math.sqrt(max(0, (OPEN + 0.9) ** 2 - (y - SPRING) ** 2)) : OPEN + 0.9;
        if (abs(cx) > top + 0.2 && r < 10 - abs(cx) * 0.12)
            block([w, 1.04, 1.6], [cx, y, -2.6 + k.between(-0.08, 0.08)], BLOCK);
        x += w;
    }
}
for (let i = 0; i < 13; i++) {
    const a = (i / 12) * PI,
        r = OPEN + 0.62;
    k.carve([1.35, 1.0, 2.3], i === 6 ? GOLD : TRIM, {
        at: [cos(a) * r, SPRING + sin(a) * r, -2.2],
        turn: [0, 0, a],
        detail: 6,
    });
}
for (const s of [-1, 1]) {
    for (let i = 0; i < 4; i++)
        block([1.3, 1.25, 2.3], [s * (OPEN + 0.62), 0.7 + i * 1.18, -2.2], TRIM);
    // buttress towers with a stepped cap
    const x = s * 6.3;
    for (let i = 0; i < 7; i++)
        block(
            [2.7 - i * 0.06, 1.4, 2.7 - i * 0.06],
            [x, 0.8 + i * 1.36, -0.9],
            i % 3 === 2 ? TRIM : BLOCK,
            { detail: 8 },
        );
    for (const y of [2.0, 7.4])
        block([2.95, 0.34, 2.95], [x, y, -0.9], GOLD, { rough: 0.02, chips: 0 });
    block([3.5, 0.7, 3.5], [x, 10.2, -0.9], TRIM);
    block([2.7, 0.7, 2.7], [x, 10.85, -0.9], BLOCK);
    block([1.7, 0.5, 1.7], [x, 11.4, -0.9], GOLD);
}
for (let i = 0; i < 8; i++)
    block([1.5, 0.8, 2.4], [-5.2 + i * 1.5, 10.6 + 0.12 * cos(i * 2), -2.3], TRIM);
{
    // shield with crossed hammers
    const at = [0, 9.0, -1.0];
    for (const s of [-1, 1]) {
        k.carve([0.3, 4.4, 0.3], WOOD, {
            at: [0, at[1], at[2] + 0.05],
            turn: [0, 0, s * 0.85],
            detail: 7,
        });
        k.carve([1.5, 0.85, 0.8], IRON, {
            at: [s * -1.55, at[1] + 1.35, at[2] + 0.1],
            turn: [0, 0, s * 0.85],
            detail: 7,
        });
    }
    const plate = new THREE.SphereGeometry(1, 40, 20, 0, 2 * PI, 0, PI / 2).rotateX(PI / 2);
    k.add(
        plate,
        (p) => {
            const q = hypot(p.x - at[0], p.y - at[1]);
            return q > 1.12
                ? C('#f0b84c')
                : q > 1.0
                  ? C('#7a3a2a')
                  : C('#2f7f86').lerp(
                        C('#5fc0b4'),
                        step(-0.8, 0.9, (p.y - at[1]) * 0.7 - p.x * 0.5),
                    );
        },
        { at: [at[0], at[1], at[2] + 0.2], size: [1.35, 1.35, 0.5] },
    );
    k.carve([0.75, 0.75, 0.6], GOLD, {
        at: [at[0], at[1], at[2] + 0.65],
        turn: [0, 0, PI / 4],
        detail: 6,
    });
}
for (const s of [-1, 1])
    block([2.6, 11, 0.6], [s * 4.95, 5.4, -3.7], ['#2b2a44', '#4d4668', '#5f5674', '#6d6480']);
// doors of planks, one ajar
for (const s of [-1, 1]) {
    const m = new THREE.Matrix4().compose(
        new THREE.Vector3(s * (OPEN + 0.05), 0, -2.6),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, s < 0 ? -0.95 : 1.15, 0)),
        new THREE.Vector3(1, 1, 1),
    );
    for (let i = 0; i < 5; i++) {
        const x = -s * (0.3 + i * 0.55),
            h = SPRING + Math.sqrt(max(0, OPEN ** 2 - (OPEN - abs(x)) ** 2)) - 0.3;
        k.carve([0.54, h, 0.26], WOOD, {
            at: [x, 0.25 + h / 2, 0],
            parent: m,
            detail: 7,
            rough: 0.03,
        });
    }
    for (const y of [1.3, 4.0])
        k.carve([2.7, 0.34, 0.4], IRON, { at: [-s * 1.4, y, 0], parent: m, detail: 6 });
}
// ---- banners with painted folds
for (const s of [-1, 1]) {
    const g = new THREE.PlaneGeometry(1.5, 4.8, 24, 30),
        p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
        const u = p.getX(i) / 0.75,
            t = 0.5 - p.getY(i) / 4.8;
        p.setXYZ(
            i,
            p.getX(i) * (1 - 0.12 * t),
            p.getY(i) + (t > 0.98 ? (abs(u) - 0.5) * -0.7 + 0.2 : 0),
            sin(u * 5 + t * 1.5) * 0.12 * (0.3 + t),
        );
    }
    g.computeVertexNormals();
    const x0 = s * 6.3;
    k.add(
        g,
        (q) => {
            const u = (q.x - x0) / 0.75,
                y = (q.y - 5.0) / 2.4,
                fold = 0.8 + 0.28 * sin(u * 5 + (0.5 - y / 2) * 1.5 + 1.2);
            const mark = abs(u) + abs(y - 0.1) * 1.7;
            return (
                abs(u) > 0.78 || (mark < 0.62 && mark > 0.36) || mark < 0.16
                    ? C('#f0b84c')
                    : C(CLOTH)
            ).multiplyScalar(fold);
        },
        { at: [x0, 5.0, 0.75] },
    );
    k.carve([2.1, 0.2, 0.2], GOLD, { at: [x0, 7.45, 0.75], detail: 5 });
}
// ---- the smithy: anvil on a stump, sword, barrels, crate, ore cart
const lathe = (pts, c, at) =>
    k.add(
        new THREE.LatheGeometry(
            new THREE.SplineCurve(pts.map((p) => new THREE.Vector2(...p))).getPoints(70),
            40,
        ),
        c,
        { at },
    );
{
    const x = -4.6,
        z = 10.2,
        y = -1.2;
    lathe(
        [
            [0, 0],
            [0.85, 0],
            [0.72, 0.3],
            [0.68, 0.85],
            [0.72, 1.0],
            [0, 1.02],
        ],
        (p, n) =>
            n.y > 0.7
                ? C(sin(hypot(p.x - x, p.z - z) * 26) > 0 ? '#d9a468' : '#b9824f')
                : C(sin(Math.atan2(p.z - z, p.x - x) * 14) > 0.3 ? '#6b3f35' : '#8a5a40'),
        [x, y, z],
    );
    k.carve([1.15, 0.3, 0.75], IRON, { at: [x, y + 1.17, z] });
    k.carve([0.6, 0.45, 0.45], IRON, { at: [x, y + 1.5, z] });
    k.carve([1.7, 0.42, 0.7], IRON, { at: [x + 0.08, y + 1.9, z], detail: 8, chips: 1 });
    k.add(new THREE.ConeGeometry(0.3, 0.95, 20), (p, n) => C(n.y > 0.1 ? '#8792ab' : '#45486a'), {
        at: [x - 1.15, y + 1.94, z],
        turn: [0, 0, PI / 2],
    });
    k.carve([0.14, 1.3, 0.14], WOOD, {
        at: [x + 0.95, y + 2.5, z + 0.1],
        turn: [0, 0, -0.5],
        detail: 5,
    });
    k.carve([0.7, 0.42, 0.42], IRON, {
        at: [x + 0.62, y + 2.0 + 0.32, z + 0.1],
        turn: [0, 0, -0.5],
        detail: 6,
    });
}
const barrel = (x, z, y = -1.25) => {
    lathe(
        [
            [0, 0],
            [0.5, 0],
            [0.64, 0.7],
            [0.5, 1.4],
            [0.42, 1.4],
            [0.42, 1.28],
            [0, 1.28],
        ],
        (p) => {
            const h = p.y - y;
            return abs(h - 0.32) < 0.08 || abs(h - 1.08) < 0.08
                ? C('#6d7590')
                : C(
                      sin(Math.atan2(p.z - z, p.x - x) * 11) > -0.75 ? '#a5683f' : '#5a3036',
                  ).multiplyScalar(0.75 + h * 0.32);
        },
        [x, y, z],
    );
};
barrel(-6.3, 7.4);
barrel(-7.3, 8.3);
barrel(6.4, 7.0);
k.carve([1.5, 1.3, 1.4], WOOD, { at: [7.7, -0.6, 8.0], turn: [0, 0.4, 0], chips: 0 });
for (const y of [-0.05, -1.15])
    k.carve([1.66, 0.22, 1.56], ['#5a3036', '#6b3f35', '#8a5238', '#c98d58'], {
        at: [7.7, y, 8.0],
        turn: [0, 0.4, 0],
        chips: 0,
        detail: 5,
    });
{
    const m = new THREE.Matrix4().compose(
        new THREE.Vector3(5.6, -0.55, 10.8),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -0.45, 0)),
        new THREE.Vector3(1, 1, 1),
    );
    for (let i = 0; i < 3; i++)
        for (const s of [-1, 1])
            k.carve([2.7, 0.42, 0.18], WOOD, {
                at: [0, 0.1 + i * 0.4, s * 0.8],
                parent: m,
                detail: 6,
            });
    for (const s of [-1, 1])
        k.carve([0.2, 1.25, 1.7], WOOD, { at: [s * 1.3, 0.5, 0], parent: m, detail: 6 });
    k.carve([2.7, 0.2, 1.6], WOOD, { at: [0, 0, 0], parent: m });
    for (const a of [-0.8, 0.8])
        for (const s of [-1, 1]) {
            k.add(new THREE.TorusGeometry(0.42, 0.11, 10, 26), '#4b4e6c', {
                at: [a, -0.35, s * 1.0],
                parent: m,
            });
            for (let i = 0; i < 3; i++)
                k.carve([0.12, 0.8, 0.1], WOOD, {
                    at: [a, -0.35, s * 1.0],
                    turn: [0, 0, (i * PI) / 3],
                    parent: m,
                    detail: 3,
                });
        }
    for (let i = 0; i < 15; i++)
        k.carve([0.65, 0.6, 0.65], i % 4 ? ROCK : GOLD, {
            at: [k.between(-1, 1), 1.15 + (i % 3) * 0.15, k.between(-0.5, 0.5)],
            sides: 'rock',
            parent: m,
            detail: 4,
            turn: [i, i, 0],
        });
}
// The highest point of what stands at x, z, so trees and crystals never float
const roof = (x, z, r = 0.8) => {
    let y = -1.6;
    for (const {
        attributes: { position: p },
    } of k.parts)
        for (let i = 0; i < p.count; i += 2)
            if (abs(p.getX(i) - x) < r && abs(p.getZ(i) - z) < r) y = max(y, p.getY(i));
    return y;
};
// ---- pines, grass and mushrooms in clumps
function pine(x, z, h) {
    const y = roof(x, z) - 0.35;
    k.add(new THREE.CylinderGeometry(h * 0.03, h * 0.06, h * 0.4, 8), '#5a3036', {
        at: [x, y + h * 0.15, z],
    });
    for (let i = 0; i < 5; i++) {
        const t = i / 5,
            r = h * (0.29 - 0.21 * t),
            g = new THREE.ConeGeometry(r, h * 0.3, 36, 6, true),
            p = g.attributes.position;
        for (let q = 0; q < p.count; q++) {
            const a = Math.atan2(p.getZ(q), p.getX(q)),
                e = 0.5 - p.getY(q) / (h * 0.3),
                s = 0.62 + 0.4 * e * e + 0.2 * abs(sin(a * 4.5 + i)) * e;
            p.setXYZ(
                q,
                p.getX(q) * s,
                p.getY(q) - (0.1 * h * abs(sin(a * 4.5 + i)) * e * e) / 1.6,
                p.getZ(q) * s,
            );
        }
        g.computeVertexNormals();
        k.add(
            g,
            (q, n) =>
                C('#1f4f57').lerp(
                    C('#7fb45e'),
                    step(
                        0.1,
                        0.95,
                        1 - (((q.y - y) / h - 0.17 - t * 0.6) / 0.3) * 1.0 + n.x * -0.3,
                    ),
                ),
            { at: [x, y + h * (0.32 + t * 0.6), z] },
        );
    }
}
for (const p of [
    [-11.6, 7.4, 6],
    [-13.6, 9.6, 7.5],
    [-10.2, -7.6, 4.6],
    [-13.4, -4, 5],
    [11.8, 6.4, 6],
    [14.6, 9.5, 7],
    [10.6, -1.4, 4],
    [12.6, -4.4, 5],
    [-4.8, -8.6, 4.2],
])
    pine(...p);
for (let i = 0; i < 130; i++) {
    const s = k.pick([-1, 1]),
        z = k.between(5.8, 17),
        x = 0.4 + sin(z * 0.25) * 1.6 + s * (3.3 + k.random() ** 2 * 6),
        y = -1.5 + 0.9 * step(5, 12, abs(x + sin(z * 0.3)));
    for (let j = 0; j < 6; j++) {
        const h = k.between(0.35, 0.8),
            a = k.between(0, 6.3),
            g = new THREE.PlaneGeometry(0.15, h, 1, 4),
            p = g.attributes.position;
        for (let q = 0; q < p.count; q++) {
            const t = p.getY(q) / h + 0.5;
            p.setXYZ(q, p.getX(q) * (1 - t * 0.95), p.getY(q) + h / 2, t * t * h * 0.5);
        }
        g.computeVertexNormals();
        for (const f of [0, PI])
            k.add(g, (q) => C('#3f6f48').lerp(C('#c3cf6a'), step(0, 0.7, q.y - y)), {
                at: [x + cos(a) * 0.2, y, z + sin(a) * 0.2],
                turn: [0, a + f, 0],
            });
    }
}
// ---- things that shine: lava, crystals, the hearth; unlit, with their own light beside them
const hot = new PaintedKit({ seed: 8 }),
    LAVA = (p) => {
        const n =
            noise(p.x * 2.4, p.y * 1.1 + p.z * 2.4) * 0.6 + noise(p.x * 6, p.y * 3 + p.z * 6) * 0.4;
        return C('#c22f1c')
            .lerp(C('#ff9a2e'), step(0.25, 0.55, n))
            .lerp(C('#fff0a0'), step(0.55, 0.78, n));
    };
for (const s of [-1, 1]) {
    const x = s * 6.3;
    hot.add(new THREE.PlaneGeometry(0.95, 1.7, 16, 24), LAVA, { at: [x, 1.35, 0.72] });
    k.carve([1.7, 0.6, 1.3], IRON, { at: [x, 2.35, 0.7], detail: 7 });
    for (const q of [-1, 1])
        k.carve([0.35, 1.9, 0.6], TRIM, { at: [x + q * 0.68, 1.3, 0.75], detail: 6 });
    hot.add(new THREE.PlaneGeometry(1.15, 4.8, 20, 60).rotateX(-PI / 2), LAVA, {
        at: [x, 0.34, 3.0],
    });
    hot.add(new THREE.PlaneGeometry(1.15, 1.9, 20, 30), LAVA, { at: [x, -0.6, 5.42] });
    for (const q of [-1, 1])
        for (let i = 0; i < 4; i++)
            block([0.45, 0.5, 1.2], [x + q * 0.78, 0.42, 1.5 + i * 1.18], TRIM, { detail: 5 });
    hot.add(new THREE.CircleGeometry(1.35, 40).rotateX(-PI / 2), LAVA, { at: [x, -1.05, 6.1] });
    for (let i = 0; i < 9; i++)
        k.carve([0.85, 0.7, 0.6], ROCK, {
            at: [x + cos(i * 0.7) * 1.55, -1.1, 6.1 + sin(i * 0.7) * 1.45],
            turn: [0, -i * 0.7 + PI / 2, 0],
            detail: 5,
        });
}
hot.add(
    new THREE.PlaneGeometry(9, 10, 40, 40),
    (p) => C('#ffd36b').lerp(C('#c2401f'), step(0.3, 5.2, hypot(p.x * 1.1, p.y - 1.6))),
    { at: [0, 3.6, -5.6] },
);
k.carve([2.2, 1.4, 1], IRON, { at: [0.4, 1.0, -4.6] });
hot.carve([0.1, 2.7, 0.3], ['#ff7a2a', '#ffb04a', '#ffe08a', '#fffbd0'], {
    at: [-4.75, 0.98, 10.3],
    turn: [0.1, 0.3, PI / 2 - 0.05],
    detail: 6,
});
const crystal = (x, y, z, n, big) => {
    for (let i = 0; i < n; i++) {
        const h = big * k.between(0.45, 1),
            a = (i / n) * 6.3 + k.random();
        hot.carve([h * 0.3, h, h * 0.3], ['#1f6f9c', '#35b8c9', '#7feadf', '#eafff4'], {
            at: [x + cos(a) * big * 0.28, y + h * 0.3, z + sin(a) * big * 0.28],
            turn: [sin(a) * 0.5, a, -cos(a) * 0.5],
            sides: 'rock',
            chips: 0,
            detail: 5,
        });
    }
};
crystal(-9.4, -0.8, 9.4, 7, 2.4);
crystal(9.8, -0.6, 5.2, 7, 2.8);
crystal(3.8, -1.2, 14.2, 4, 0.9);
for (let i = 0; i < 70; i++)
    hot.add(new THREE.IcosahedronGeometry(k.between(0.02, 0.06), 0), '#ffc45a', {
        at: [k.between(-8, 8), k.between(0, 9), k.between(-1, 10)],
    });

// ---- light: a cool sky behind, a warm low key from the left, fire from inside
const sun = new THREE.Vector3(-0.75, 0.72, 0.62),
    air = atmosphere(scene, {
        sun: new THREE.Vector3(-0.5, 0.2, -1),
        top: '#2f5f9e',
        middle: '#6fb3c4',
        low: '#ffdca8',
        glow: '#ffd090',
        near: 26,
        density: 0.013,
        height: 60,
    });
sunlight(scene, {
    sun,
    colour: '#ffdfae',
    power: 2.7,
    sky: '#8fa8f0',
    ground: '#8a5a78',
    fill: 1.35,
    reach: 26,
    target: [0, 4, 2],
});
for (const [x, y, z, c, p, r] of [
    [0, 3, -3.2, '#ff8a3a', 130, 16],
    [-6.3, 1.4, 4.4, '#ff7a2e', 34, 9],
    [6.3, 1.4, 4.4, '#ff7a2e', 34, 9],
    [-4.4, 1.8, 11.2, '#ffa04a', 9, 5],
    [-9, 1.2, 10.4, '#4fe0e0', 22, 8],
    [9.4, 1.6, 6.6, '#4fe0e0', 26, 8],
    [3.8, 0.2, 15, '#4fe0e0', 6, 4],
]) {
    const l = new THREE.PointLight(c, p, r, 1.7);
    l.position.set(x, y, z);
    scene.add(l);
}
scene.add(k.mesh(paintedMaterial(air), { cell: 0.32, reach: 5, tint: '#4a3f7a', strength: 0.85 }));
scene.add(
    new THREE.Mesh(hot.mesh(null).geometry, new THREE.MeshBasicMaterial({ vertexColors: true })),
);
// halos: a soft disc that faces the camera
const halo = (x, y, z, s, c, o) => {
    const m = new THREE.Mesh(
        new THREE.PlaneGeometry(s, s),
        new THREE.ShaderMaterial({
            transparent: true,
            depthWrite: false,
            blending: THREE.AdditiveBlending,
            uniforms: { c: { value: C(c).multiplyScalar(o) } },
            vertexShader:
                'varying vec2 v; void main(){ v=uv*2.-1.; gl_Position=projectionMatrix*(modelViewMatrix*vec4(0.,0.,0.,1.)+vec4(position.xy,0.,0.)); }',
            fragmentShader:
                'uniform vec3 c; varying vec2 v; void main(){ float a=max(0.,1.-length(v)); gl_FragColor=vec4(c*a*a,1.); }',
        }),
    );
    m.position.set(x, y, z);
    scene.add(m);
};
halo(0, 3.4, -1.8, 13, '#ff8a3a', 0.55);
halo(-6.3, 1, 5, 6, '#ff7a2e', 0.4);
halo(6.3, 1, 5, 6, '#ff7a2e', 0.4);
halo(-9.4, 0, 10, 5, '#4fe0e0', 0.3);
halo(9.8, 0.4, 6, 5.5, '#4fe0e0', 0.3);
// far peaks
const far = new PaintedKit({ seed: 2 });
for (const [x, z, w, h] of [
    [-46, -90, 50, 70],
    [-90, -110, 70, 60],
    [-20, -130, 60, 88],
    [40, -120, 80, 80],
])
    far.carve([w, h, w], ['#4d6a94', '#7f9fc0', '#dbe8f0', '#ffffff'], {
        at: [x, 4, z],
        sides: 'rock',
        detail: 11,
        cap: '#f4f8ff',
    });
scene.add(far.mesh(paintedMaterial(air, { dab: 5 })));
renderer.render(scene, camera);
window.info = { triangles: k.parts.reduce((s, g) => s + g.attributes.position.count / 3, 0) };
window.ready = true;
