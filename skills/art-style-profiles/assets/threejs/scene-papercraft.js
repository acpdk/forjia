// Papercraft style proof: a paper theatre with a whale at night. Read it for the method; build the game's own place.
import * as THREE from 'three';
import { Paper, outline, disc, paperMaterial, miniatureRenderer } from './paper-kit.js';
const W = innerWidth,
    H = innerHeight,
    { sin, cos, PI } = Math;
const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
renderer.setSize(W, H);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(27, W / H, 1, 80);
scene.background = new THREE.Color('#1a1026');
camera.position.set(2.6, 7.4, 25.5);
camera.lookAt(0.1, 3.75, 0);
const k = new Paper({ seed: 7 }),
    card = (s, c, o) => k.card(s, c, o),
    rect = (w, h) =>
        outline(
            [
                [-w / 2, 0],
                [w / 2, 0],
                [w / 2, h],
                [-w / 2, h],
            ],
            { smooth: false },
        );

// ---- the box: back sheet, floor, and a front frame cut in scallops
card(rect(17.4, 9.6), '#2b2f73', { at: [0, 0, -5.2], thick: 0.08, slack: 0 });
for (const [r, c, z] of [
    [5.6, '#343c8a', -5.0],
    [4.3, '#4350a3', -4.8],
    [3.1, '#5a6bbb', -4.6],
])
    card(disc(r, r, 80), c, { at: [3.6, 6.4, z] });
card(rect(19, 12), '#3a2350', { at: [0, 0, -5], turn: [PI / 2, 0, 0], slack: 0 });
{
    const w = 8.5,
        top = 9.6,
        hole = [];
    const lobes = (a, b, n, bow) => {
        for (let i = 0; i < n; i++)
            for (let j = 0; j < 6; j++) {
                const t = (i + j / 6) / n,
                    s = sin((j / 6) * PI) * bow;
                hole.push([
                    a[0] +
                        (b[0] - a[0]) * t -
                        ((b[1] - a[1]) / Math.hypot(b[0] - a[0], b[1] - a[1])) * -s,
                    a[1] +
                        (b[1] - a[1]) * t +
                        ((b[0] - a[0]) / Math.hypot(b[0] - a[0], b[1] - a[1])) * -s,
                ]);
            }
    };
    lobes([-7.5, 0.9], [-7.5, 8.5], 6, 0.3);
    lobes([-7.5, 8.5], [7.5, 8.5], 12, 0.3);
    lobes([7.5, 8.5], [7.5, 0.9], 6, 0.3);
    hole.push([7.5, 0.9]);
    const frame = (o, h, c, z) =>
        card(
            outline(
                [
                    [-w - o, -0.02],
                    [w + o, -0.02],
                    [w + o, top + o],
                    [-w - o, top + o],
                ],
                { smooth: false, holes: [h] },
            ),
            c,
            { at: [0, 0, z], thick: 0.1, slack: 0.002 },
        );
    frame(0, hole, '#e8604f', 2.0);
    frame(
        0.1,
        hole.map(([x, y]) => [x * 0.968, y > 5 ? y - 0.22 : y + 0.22]),
        '#f6b352',
        1.7,
    );
    for (const s of [-1, 1])
        card(rect(7.2, top), '#c8443f', { at: [s * w, 0, -1.6], turn: [0, PI / 2, 0], slack: 0 });
    // glued stars and dots on the frame
    for (let i = 0; i < 15; i++)
        card(disc(0.13), '#ffe2a3', { at: [-8 + i * 1.143, 9.1, 2.12], thick: 0.04 });
    for (const s of [-1, 1])
        for (let i = 0; i < 7; i++)
            card(disc(0.13), '#ffe2a3', { at: [s * 8.02, 1.2 + i * 1.12, 2.12], thick: 0.04 });
}

// ---- night: moon, stars and clouds hang from threads
const thread = (x, y, z) =>
    k.add(new THREE.CylinderGeometry(0.012, 0.012, 9.5 - y, 4), '#d9cfe8', {
        at: [x, (9.5 + y) / 2, z],
    });
const star = (r, n = 5) =>
    outline(
        [...Array(n * 2)].map((_, i) => [
            sin((i * PI) / n) * (i % 2 ? r * 0.45 : r),
            cos((i * PI) / n) * (i % 2 ? r * 0.45 : r),
        ]),
        { smooth: false },
    );
thread(3.6, 7.9, -3.2);
card(disc(1.55, 1.55, 64), '#ffe9b0', { at: [3.6, 6.4, -3.2], glow: 0.95, thick: 0.06 });
for (const [x, y, r] of [
    [-0.5, 0.5, 0.33],
    [0.55, -0.35, 0.42],
    [-0.25, -0.75, 0.2],
    [0.6, 0.75, 0.18],
])
    card(disc(r), '#f7cf86', { at: [3.6 + x, 6.4 + y, -3.12], glow: 0.6, thick: 0.03 });
for (const [x, y, z, r] of [
    [-6, 7.2, -2.6, 0.34],
    [-4.4, 5.9, -3.4, 0.24],
    [-3.3, 7.8, -3, 0.24],
    [-0.6, 6.5, -3.6, 0.2],
    [0.8, 7.7, -2.8, 0.26],
    [6.3, 7.5, -2.6, 0.32],
    [6.7, 5.2, -3.2, 0.22],
    [-1.6, 5.2, -4, 0.16],
]) {
    thread(x, y + r, z);
    card(star(r), '#ffe08a', {
        at: [x, y, z],
        glow: 0.7,
        turn: [0, k.between(-0.5, 0.5), k.between(-0.2, 0.2)],
    });
}
const cloud = (w) =>
    outline([
        [-w, 0],
        [-w * 1.08, w * 0.16],
        [-w * 0.8, w * 0.3],
        [-w * 0.62, w * 0.28],
        [-w * 0.45, w * 0.55],
        [-w * 0.05, w * 0.6],
        [w * 0.15, w * 0.42],
        [w * 0.4, w * 0.5],
        [w * 0.65, w * 0.3],
        [w * 0.95, w * 0.24],
        [w * 1.05, w * 0.05],
        [w * 0.8, 0],
    ]);
for (const [x, y, z, w, f] of [
    [-4.9, 4.3, -3.7, 1.7, 1],
    [5.9, 4.2, -3.5, 1.5, -1],
    [-2.7, 7.0, -2.2, 1.25, -1],
    [5.4, 6.9, -2.2, 1.2, 1],
]) {
    if (y > 5) thread(x, y + w * 0.5, z);
    card(cloud(w), '#8fa3dc', { at: [x + 0.12, y - 0.1, z - 0.3], flip: f });
    card(cloud(w * 0.9), '#dfe6fb', { at: [x, y, z], flip: f });
}

// ---- hills with a paper village, windows lit from behind
const hill = (pts, c, z) =>
    card(outline([[-8.4, -0.5], ...pts, [8.4, -0.5]].map(([x, y], i, l) => [x, y])), c, {
        at: [0, 0, z],
        slack: 0.004,
    });
hill(
    [
        [-8.5, 3.4],
        [-6.6, 4.2],
        [-5, 3.3],
        [-3.2, 3.9],
        [-1.4, 2.6],
        [1, 2.2],
        [3, 2.7],
        [5.4, 3.7],
        [7, 3.1],
        [8.5, 3.8],
    ],
    '#4d4f9e',
    -4.2,
);
hill(
    [
        [-8.5, 2.6],
        [-7, 3.1],
        [-5.2, 2.7],
        [-3.6, 2.2],
        [-1.6, 1.4],
        [1, 1.2],
        [3.4, 1.5],
        [5, 2.3],
        [6.8, 2.7],
        [8.5, 2.5],
    ],
    '#6b4f9c',
    -3.4,
);
const COLOURS = ['#f3efe2', '#f7c9a9', '#e9e0c9', '#f4a988'];
[
    [-7.1, 2.9, 0.9],
    [-6.1, 2.75, 1.15],
    [-5.05, 2.45, 0.8],
    [5.5, 2.25, 0.9],
    [6.5, 2.5, 1.2],
    [7.3, 2.45, 0.8],
].forEach(([x, y, h], i) => {
    const z = -3.1;
    card(rect(0.8, h), COLOURS[i % 4], { at: [x, y, z] });
    card(
        outline(
            [
                [-0.55, 0],
                [0.55, 0],
                [0.3, 0.5],
                [-0.3, 0.5],
            ],
            { smooth: false },
        ),
        i % 2 ? '#e8604f' : '#d64c56',
        { at: [x, y + h - 0.05, z + 0.1] },
    );
    for (const q of [-0.19, 0.19])
        card(rect(0.2, 0.26), '#ffd36b', {
            at: [x + q, y + h * 0.5, z + 0.07],
            glow: 1.1,
            thick: 0.02,
        });
});
const fir = (x, y, z, s, c) => {
    for (let i = 0; i < 3; i++)
        card(
            outline(
                [
                    [-0.5 + i * 0.1, 0],
                    [0, 0.72],
                    [0.5 - i * 0.1, 0],
                ].map(([a, b]) => [a * s, b * s]),
                { smooth: false },
            ),
            c,
            { at: [x, y + i * 0.4 * s, z + i * 0.05] },
        );
};
for (const [x, y, s] of [
    [-7.7, 2.6, 0.9],
    [-4.3, 2.1, 0.8],
    [-3.7, 1.9, 1],
    [4.6, 1.9, 0.95],
    [4.1, 1.6, 0.7],
])
    fir(x, y, -2.9, s, '#2f8f86');

// ---- a lighthouse rolled from a sheet, its beam cut from tracing paper
{
    const x = -5.6,
        z = -1.4,
        y = 1.2;
    card(
        outline([
            [-1.9, -0.6],
            [-1.7, 0.5],
            [-1, 1.0],
            [-0.2, 1.3],
            [0.7, 1.15],
            [1.3, 0.6],
            [1.9, -0.6],
        ]),
        '#8a5a86',
        { at: [x, 0.8, z + 0.75] },
    );
    card(
        outline([
            [-1.7, -0.6],
            [-1.4, 0.2],
            [-0.4, 0.75],
            [0.8, 0.5],
            [1.6, -0.6],
        ]),
        '#b06f8d',
        { at: [x + 0.1, 0.8, z + 1.0] },
    );
    for (let i = 0; i < 5; i++)
        k.add(
            new THREE.CylinderGeometry(0.62 - (i + 1) * 0.045, 0.62 - i * 0.045, 0.62, 14),
            i % 2 ? '#fff3df' : '#e8604f',
            { at: [x, y + 1 + i * 0.62, z] },
        );
    k.add(new THREE.CylinderGeometry(0.62, 0.62, 0.09, 14), '#fff3df', { at: [x, y + 3.85, z] });
    k.add(new THREE.CylinderGeometry(0.3, 0.3, 0.5, 8), '#ffd36b', {
        at: [x, y + 4.15, z],
        glow: 1.6,
    });
    k.add(new THREE.ConeGeometry(0.58, 0.55, 10), '#d64c56', { at: [x, y + 4.65, z] });
}

// ---- the sea: rows of wave cards, each with a foam sheet behind it
function wave(z, base, colour, foam, { long = 2.6, high = 0.55, shift = 0, wide = 8.3 } = {}) {
    const crest = (lift) => {
        const pts = [];
        for (let x = -wide; x <= wide + 0.01; x += 0.08) {
            const t = ((x + shift) / long) * 2 * PI,
                q = cos(t);
            const up = Math.pow((1 + q) / 2, 1.7) * 2 * high,
                lean = Math.pow((1 + q) / 2, 3) * high * 0.75;
            pts.push([
                Math.max(-wide, Math.min(wide, x - lean)),
                base + up + lift + sin(x * 1.3 + z) * 0.08,
            ]);
        }
        return outline([[-wide, -0.02], ...pts, [wide, -0.02]], { smooth: false });
    };
    card(crest(0.17), foam, { at: [0, 0, z - 0.12], slack: 0.004 });
    card(crest(0), colour, { at: [0, 0, z], slack: 0.004, thick: 0.07 });
    // a paler ribbon glued on the face of each wave
    for (let x = -wide + long * 0.8 - (shift % long); x < wide - 0.9; x += long)
        card(
            outline([
                [-0.7, 0],
                [-0.3, 0.17],
                [0.1, 0.26],
                [0.42, 0.2],
                [0.18, 0.12],
                [-0.2, 0.03],
            ]),
            foam,
            { at: [x, base - 0.18, z + 0.1], thick: 0.03 },
        );
}
wave(-2.3, 1.05, '#2f6fae', '#a9d8ee', { long: 2.2, high: 0.3, shift: 0.4 });
wave(-1.0, 0.95, '#2d86bd', '#c5e8f3', { long: 2.8, high: 0.36, shift: 1.5 });
wave(0.35, 0.72, '#33a0c4', '#e2f5f8', { long: 2.5, high: 0.4, shift: 0.2 });
wave(1.35, 0.35, '#2a7fb4', '#d3eef6', { long: 3.1, high: 0.42, shift: 1.9 });

// ---- the whale leaps between the rows: stacked cards, belly ribs, a fin that stands off
{
    const p = new THREE.Matrix4().compose(
        new THREE.Vector3(1.5, 2.55, -0.35),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, -0.12, 0.3)),
        new THREE.Vector3(1.12, 1.12, 1.12),
    );
    const w = (s, c, o) => card(s, c, { ...o, parent: p, slack: 0.006 });
    w(
        outline([
            [-3.3, -0.5],
            [-3.95, 0.35],
            [-4.7, 0.75],
            [-4.95, 1.25],
            [-4.2, 1.25],
            [-3.65, 0.95],
            [-3.5, 1.65],
            [-2.95, 2.05],
            [-2.75, 1.45],
            [-2.95, 0.7],
            [-2.4, 0.0],
        ]),
        '#27408f',
        { at: [0.35, 0.1, -0.12] },
    );
    const body = [
        [-3.1, 0.2],
        [-2.2, 0.55],
        [-0.9, 1.2],
        [0.7, 1.55],
        [2.1, 1.35],
        [3.0, 0.7],
        [3.2, 0.0],
        [2.7, -0.55],
        [1.4, -1.05],
        [-0.2, -1.05],
        [-1.7, -0.6],
        [-2.7, -0.15],
    ];
    w(outline(body), '#1f3580', { at: [-0.03, 0.05, -0.05] });
    w(outline(body), '#3558b0', { at: [0, 0, 0.05] });
    w(
        outline([
            [-2.0, 0.55],
            [-0.8, 1.1],
            [0.7, 1.42],
            [2.0, 1.22],
            [2.7, 0.75],
            [1.6, 0.95],
            [0.4, 0.95],
            [-0.9, 0.7],
        ]),
        '#4d76cc',
        { at: [0, 0, 0.14], thick: 0.03 },
    );
    w(
        outline([
            [3.13, 0.05],
            [2.4, 0.12],
            [1.2, -0.05],
            [0, -0.35],
            [-1.5, -0.55],
            [-0.2, -1.0],
            [1.4, -1.0],
            [2.65, -0.52],
        ]),
        '#f1ead9',
        { at: [0, 0, 0.16], thick: 0.05 },
    );
    for (let i = 0; i < 5; i++)
        w(
            outline([
                [2.75 - i * 0.2, -0.08 - i * 0.14],
                [1.4 - i * 0.24, -0.2 - i * 0.14],
                [0.2 - i * 0.18, -0.47 - i * 0.12],
                [1.4 - i * 0.24, -0.25 - i * 0.14],
            ]),
            '#c9b9b4',
            { at: [0, 0, 0.225], thick: 0.015 },
        );
    w(
        outline([
            [-0.4, 0.1],
            [0.35, 0],
            [0.1, -0.75],
            [-0.75, -1.6],
            [-1.25, -1.75],
            [-0.95, -0.9],
        ]),
        '#27408f',
        { at: [0.7, -0.35, 0.34], turn: [-0.3, 0.12, 0] },
    );
    w(disc(0.17), '#f1ead9', { at: [2.15, 0.32, 0.19], thick: 0.03 });
    w(disc(0.105), '#171433', { at: [2.18, 0.31, 0.23], thick: 0.03 });
    w(disc(0.035), '#ffffff', { at: [2.21, 0.36, 0.27], thick: 0.01 });
    for (const [x, y, r] of [
        [1.2, 0.95, 0.09],
        [0.75, 1.1, 0.06],
        [0.2, 0.85, 0.08],
        [-0.5, 0.75, 0.06],
        [1.6, 0.72, 0.05],
    ])
        w(disc(r), '#a9d8ee', { at: [x, y, 0.18], thick: 0.02 });
    // the spout: strips that curl over
    for (let i = 0; i < 6; i++) {
        const s = i < 3 ? -1 : 1,
            n = (i % 3) * 0.32 + 0.35,
            pts = [];
        for (let j = 0; j <= 10; j++)
            pts.push([
                ((s * n * j) / 10) * 1.3 + (j > 6 ? s * 0.02 : 0),
                1.55 * sin((j / 10) * 2.35) * (1.1 - n * 0.35),
            ]);
        const back = pts.map(([x, y]) => [x - s * 0.02, y - 0.1]).reverse();
        w(outline([...pts, ...back], { smooth: false }), i % 2 ? '#e2f5f8' : '#a9d8ee', {
            at: [0.95, 1.5, -0.02 + i * 0.05],
            turn: [0, 0, -0.3],
            thick: 0.03,
        });
    }
}

// ---- a folded paper boat rides the front row
{
    const g = new THREE.BufferGeometry(),
        a = [-1.25, 0.62, 0],
        b = [1.25, 0.62, 0],
        c = [-0.62, -0.1, 0],
        d = [0.62, -0.1, 0],
        e = [0, 0.42, 0.42],
        f = [0, 0.42, -0.42],
        t = [0, 1.25, 0],
        l = [-0.56, 0.4, 0.05],
        r = [0.56, 0.4, 0.05];
    const tri = [a, c, e, c, d, e, d, b, e, a, f, c, c, f, d, d, f, b, l, r, t, r, l, t];
    g.setAttribute('position', new THREE.Float32BufferAttribute(tri.flat(), 3));
    k.add(g, '#fff8ea', {
        at: [-3.1, 1.5, 0.95],
        turn: [0.1, 0.35, -0.13],
        size: [1.15, 1.15, 1.15],
    });
    const flag = [-3.02, 2.95, 0.95];
    k.add(new THREE.CylinderGeometry(0.02, 0.02, 0.6, 5), '#c98b5a', {
        at: [flag[0], flag[1] + 0.1, flag[2]],
        turn: [0, 0, -0.13],
    });
    card(
        outline(
            [
                [0, 0],
                [0.55, 0.14],
                [0, 0.32],
            ],
            { smooth: false },
        ),
        '#e8604f',
        { at: [flag[0] + 0.05, flag[1] + 0.08, flag[2]], thick: 0.02 },
    );
}
// fish on sticks
for (const [x, y, z, f, c] of [
    [5.3, 2.35, -0.1, 1, '#f6b352'],
    [6.4, 1.95, 0.75, 1, '#e8604f'],
    [-7.0, 1.9, 0.6, -1, '#f6b352'],
]) {
    k.add(new THREE.CylinderGeometry(0.025, 0.025, y, 5), '#d8b07c', { at: [x, y / 2, z - 0.05] });
    card(
        outline([
            [-0.6, 0.26],
            [-0.35, 0.02],
            [0, 0.22],
            [0.4, 0.14],
            [0.6, -0.02],
            [0.35, -0.18],
            [0, -0.22],
            [-0.35, -0.03],
            [-0.62, -0.24],
            [-0.5, 0],
        ]),
        c,
        { at: [x, y, z], turn: [0, 0, 0.35 * f], flip: f },
    );
    card(disc(0.045), '#2a1a3d', { at: [x + 0.36 * f, y + 0.16, z + 0.06], thick: 0.02 });
}
const model = k.mesh();
scene.add(model);

// ---- the desk around it gives the scale
const d = new Paper({ seed: 3, core: '#c99a6a' });
d.add(new THREE.BoxGeometry(60, 0.3, 40), '#7a4a3c', { at: [0, -0.17, 4] });
d.add(new THREE.BoxGeometry(13, 0.05, 6), '#2f7f78', { at: [2.6, 0.02, 7.2], turn: [0, 0.06, 0] });
for (let i = 0; i < 12; i++)
    d.add(new THREE.BoxGeometry(0.03, 0.01, 5.8), '#79b8ab', {
        at: [-3 + i * 1.05, 0.05, 7.2 + (2.6 - (-3 + i * 1.05)) * 0.06],
        turn: [0, 0.06, 0],
    });
{
    const at = [-6.2, 0.22, 5.6],
        turn = [0, 0.5, PI / 2],
        m = new THREE.Matrix4().compose(
            new THREE.Vector3(...at),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(...turn)),
            new THREE.Vector3(1, 1, 1),
        );
    d.add(new THREE.CylinderGeometry(0.2, 0.2, 5, 6), '#f0b23e', { parent: m });
    d.add(new THREE.CylinderGeometry(0.06, 0.2, 0.6, 6), '#f3dcb4', { at: [0, 2.8, 0], parent: m });
    d.add(new THREE.ConeGeometry(0.06, 0.18, 6), '#33264a', { at: [0, 3.18, 0], parent: m });
    d.add(new THREE.CylinderGeometry(0.21, 0.21, 0.35, 12), '#b9bccb', {
        at: [0, -2.65, 0],
        parent: m,
    });
    d.add(new THREE.CylinderGeometry(0.2, 0.2, 0.4, 12), '#f08a8a', {
        at: [0, -3.0, 0],
        parent: m,
    });
}
for (let i = 0; i < 26; i++)
    d.card(
        i % 3
            ? outline(
                  [
                      [-0.2, 0],
                      [0.25, 0.05],
                      [0.1, 0.35],
                  ],
                  { smooth: false },
              )
            : star(0.22),
        ['#e8604f', '#f6b352', '#a9d8ee', '#fff3df', '#3558b0'][i % 5],
        {
            at: [d.between(-7, 8), 0.06 + (i % 3) * 0.02, d.between(3.2, 7.5)],
            turn: [-PI / 2, 0, d.between(0, 6)],
            thick: 0.02,
            slack: 0.08,
        },
    );
scene.add(d.mesh(paperMaterial({ fibre: 0.8 })));

// ---- a desk lamp from the upper left, the moon's own light, a cool room
const lamp = new THREE.SpotLight('#ffdcae', 1750, 60, 0.5, 0.7, 2);
lamp.position.set(-7, 13, 20);
lamp.target.position.set(0.5, 2.6, -1);
lamp.castShadow = true;
lamp.shadow.mapSize.set(2048, 2048);
lamp.shadow.radius = 4;
lamp.shadow.bias = -0.0006;
lamp.shadow.normalBias = 0.03;
lamp.shadow.camera.near = 8;
lamp.shadow.camera.far = 45;
const moon = new THREE.PointLight('#ffd58a', 40, 12, 1.5);
moon.position.set(3.6, 6.4, -2.2);
const beam = new THREE.PointLight('#ffc46b', 9, 5, 1.6);
beam.position.set(-5.6, 5.4, -0.6);
scene.add(lamp, lamp.target, moon, beam, new THREE.HemisphereLight('#b4b2f2', '#a0688a', 2.1));
miniatureRenderer(renderer, scene, camera, { focus: 25.6, sharp: 2.6, blur: 10 })();
window.info = {
    triangles: k.parts.concat(d.parts).reduce((s, g) => s + g.attributes.position.count / 3, 0),
};
window.ready = true;
