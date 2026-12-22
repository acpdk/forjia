// Low-poly style proof: a bay with a lighthouse. Read it for the method; build the game's own place.
import * as THREE from 'three';
import { Kit, noise, step, atmosphere, sunlight } from './world-kit.js';
const W = innerWidth,
    H = innerHeight,
    C = (h) => new THREE.Color(h);
const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
renderer.setSize(W, H);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
renderer.toneMapping = THREE.NeutralToneMapping;
renderer.toneMappingExposure = 1.0;
const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(39, W / H, 0.5, 1200);
camera.position.set(-3.5, 8.6, 24);
camera.lookAt(4.2, 7.4, -30);
const sun = new THREE.Vector3(-0.72, 0.5, 0.3);
const air = atmosphere(scene, {
    sun,
    top: '#3b74c4',
    middle: '#8cc3e0',
    low: '#ffd9b0',
    glow: '#ffb070',
    near: 58,
    density: 0.0105,
    height: 26,
});
sunlight(scene, {
    sun,
    colour: '#ffc48a',
    power: 4.7,
    sky: '#8fb0ff',
    ground: '#9a7a90',
    fill: 1.9,
    reach: 70,
    target: [0, 0, -30],
});
const blob = (x, z, cx, cz, rx, rz, soft) =>
    1 -
    step(
        1 - soft,
        1 + soft,
        Math.hypot((x - cx) / rx, (z - cz) / rz) + (noise(x * 0.16 + 9, z * 0.16) - 0.5) * 0.3,
    );
const path = (x, z) => Math.abs(x - (-4.5 + Math.sin(z * 0.2) * 2.2));
function height(x, z) {
    const front = step(-10, 3, z + (noise(x * 0.1, 3) - 0.5) * 6 + Math.max(0, x - 6) * 0.35),
        left = blob(x, z, -31, -26, 24, 34, 0.3),
        head = blob(x, z, 25, -42, 17, 14, 0.1),
        far = blob(x, z, -60, -150, 70, 60, 0.5);
    const bumps = noise(x * 0.12, z * 0.12) * 2 + noise(x * 0.35, z * 0.35) * 0.5;
    let h = -3.5;
    h = Math.max(h, -3.5 + front * (5.2 + bumps * 0.45));
    h = Math.max(h, -3.5 + left * (5 + bumps + step(-14, -38, x) * 13 + step(-16, -46, z) * 4));
    h = Math.max(h, -3.5 + head * (12.4 + bumps * 0.5 + step(24, 40, x) * 7));
    return Math.max(h, -3.5 + far * (30 + noise(x * 0.05, z * 0.05) * 50));
}
const grass = ['#5c9a4b', '#83b552', '#b4cf62'];
const k = new Kit({ seed: 11 });
k.ground({
    width: 190,
    depth: 120,
    at: [0, -28],
    cells: 150,
    height,
    colour: (p, n) => {
        const t = noise(p.x * 0.2 + 5, p.z * 0.2);
        if (n.y < 0.72) return C(noise(p.x, p.y * 1.4) > 0.5 ? '#b59a94' : '#94808c');
        if (p.y < 0.55) return C(p.y < 0 ? '#c79c74' : '#efcf97');
        if (path(p.x, p.z) < 0.85 && p.z > -12) return C(t > 0.5 ? '#e0b988' : '#d3a777');
        return C(grass[Math.min(2, Math.floor((t * 0.8 + n.y * 0.5 - 0.35) * 3))] || grass[0]);
    },
});
const sea = new Kit({ seed: 4 });
sea.ground({
    width: 420,
    depth: 330,
    at: [0, -140],
    cells: 210,
    height: (x, z) => noise(x * 0.4, z * 0.4) * 0.5 - 0.25,
    colour: (p) => {
        const d = height(p.x, p.z),
            foam = d + noise(p.x * 0.8, p.z * 0.8) * 0.5;
        return foam > -0.12
            ? C('#f4f2e2')
            : foam > -1.1
              ? C('#6fcfc4')
              : foam > -2.4
                ? C('#3aa3b5')
                : C(
                      ['#2672a0', '#2b7fa6', '#3390b0'][
                          Math.floor(noise(p.x * 0.5, p.z * 0.5) * 2.99)
                      ],
                  );
    },
});
// far ridges, each paler through the air
for (let r = 0; r < 3; r++)
    for (let i = 0; i < 9; i++) {
        const h = k.between(24, 46) + r * 14;
        k.add(
            k.jitter(new THREE.ConeGeometry(h * 0.95, h, 6, 3), h * 0.07),
            (p, n) => (p.y > h * 0.62 ? C('#f6efe8') : C(n.x < 0 ? '#8b86a6' : '#6b6a94')),
            {
                at: [-170 + i * 44 + k.between(-12, 12), h * 0.42 - 4, -190 - r * 60],
                turn: [0, k.between(0, 6), 0],
            },
        );
    }
// woods on the left, thinning towards the water
let placed = [];
for (let i = 0; i < 900 && placed.length < 105; i++) {
    const x = k.between(-60, -7),
        z = k.between(-62, 6),
        y = height(x, z);
    if (
        y < 1.4 ||
        path(x, z) < 2.6 ||
        noise(x * 0.12 + 40, z * 0.12) < 0.42 ||
        (x > -19 && z > -24)
    )
        continue;
    if (placed.some((p) => Math.hypot(p[0] - x, p[1] - z) < 2.1)) continue;
    placed.push([x, z]);
    k.random() < 0.8
        ? k.pine([x, y - 0.2, z], k.between(3.6, 7.4))
        : k.tree([x, y - 0.2, z], k.between(3, 4.6));
}
for (let i = 0; i < 26; i++) {
    const x = k.between(14, 44),
        z = k.between(-54, -34),
        y = height(x, z);
    if (y > 8 && Math.hypot(x - 20, z + 38) > 5) k.pine([x, y - 0.2, z], k.between(2.6, 4.8));
}
// lighthouse: the landmark
{
    const x = 19,
        z = -37.5,
        y = height(x, z) - 0.3,
        red = '#d9503f',
        white = '#fbf1e2';
    k.add(new THREE.CylinderGeometry(3, 3.4, 1.2, 10), '#a79aa0', { at: [x, y + 0.5, z] });
    for (let i = 0; i < 5; i++)
        k.add(
            new THREE.CylinderGeometry(2.05 - i * 0.2 - 0.2, 2.05 - i * 0.2, 2.5, 10),
            i % 2 ? red : white,
            { at: [x, y + 2.2 + i * 2.5, z] },
        );
    k.add(new THREE.CylinderGeometry(1.75, 1.35, 0.5, 10), '#4a4560', { at: [x, y + 13.6, z] });
    k.add(new THREE.CylinderGeometry(0.8, 0.8, 1.7, 8), C('#ffd978').multiplyScalar(2), {
        at: [x, y + 14.7, z],
    });
    for (let i = 0; i < 8; i++) {
        const a = (i / 8) * 6.283;
        k.add(new THREE.BoxGeometry(0.12, 1.7, 0.12), '#4a4560', {
            at: [x + Math.cos(a) * 0.95, y + 14.7, z + Math.sin(a) * 0.95],
        });
        k.add(new THREE.BoxGeometry(0.08, 0.7, 0.08), '#fbf1e2', {
            at: [x + Math.cos(a) * 1.65, y + 14.2, z + Math.sin(a) * 1.65],
        });
    }
    k.add(new THREE.ConeGeometry(1.45, 1.4, 10), red, { at: [x, y + 16.2, z] });
    k.add(new THREE.SphereGeometry(0.2, 5, 4), '#4a4560', { at: [x, y + 17, z] });
    for (const [a, h] of [
        [2.2, 4.4],
        [1.5, 7.6],
        [2.0, 10.6],
    ])
        k.add(new THREE.BoxGeometry(0.55, 0.9, 0.3), '#4a4560', {
            at: [
                x + Math.cos(a) * 1.72 * (1 - h * 0.03),
                y + h,
                z + Math.sin(a) * 1.72 * (1 - h * 0.03),
            ],
            turn: [0, Math.PI / 2 - a, 0],
        });
    const hx = x + 6,
        hy = height(hx, z + 1) - 0.2;
    house(hx, hy, z + 1, 0.5, 0.95, red);
}
function house(x, y, z, turn, s = 1, roof = '#c8553d') {
    const parent = new THREE.Matrix4().compose(
            new THREE.Vector3(x, y, z),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(0, turn, 0)),
            new THREE.Vector3(s, s, s),
        ),
        a = (g, c, at, t) => k.add(g, c, { at, turn: t, parent });
    a(new THREE.BoxGeometry(4.4, 0.6, 3.6), '#8f8794', [0, 0.2, 0]);
    a(new THREE.BoxGeometry(4, 2.3, 3.2), '#f3e2c4', [0, 1.6, 0]);
    const gable = new THREE.ExtrudeGeometry(
        new THREE.Shape([
            new THREE.Vector2(-1.6, 0),
            new THREE.Vector2(1.6, 0),
            new THREE.Vector2(0, 1.7),
        ]),
        { depth: 4, bevelEnabled: false },
    );
    a(gable, '#f3e2c4', [-2, 2.75, 0], [0, Math.PI / 2, 0]);
    for (const q of [-1, 1])
        a(
            new THREE.BoxGeometry(4.7, 0.22, 2.65),
            (p, n) => C(roof).multiplyScalar(n.y > 0.4 ? 1 : 0.7),
            [0, 3.55, q * 0.96],
            [q * 0.815, 0, 0],
        );
    a(new THREE.BoxGeometry(0.6, 1.6, 0.6), '#a0838a', [1.2, 4.2, -0.6]);
    a(new THREE.BoxGeometry(0.76, 0.2, 0.76), '#6a5a70', [1.2, 5, -0.6]);
    a(new THREE.BoxGeometry(0.85, 1.5, 0.12), '#7a4a3a', [-0.9, 1.2, 1.62]);
    for (const wx of [0.45, 1.4]) {
        a(new THREE.BoxGeometry(0.72, 0.82, 0.1), '#7a4a3a', [wx, 1.75, 1.6]);
        a(new THREE.BoxGeometry(0.54, 0.64, 0.14), C('#ffc964').multiplyScalar(2.4), [
            wx,
            1.75,
            1.62,
        ]);
    }
}
house(-11.5, height(-11.5, -14) - 0.1, -14, 0.35, 1.15);
for (let i = 0; i < 6; i++)
    k.add(k.jitter(new THREE.IcosahedronGeometry(0.25 + i * 0.11, 0), 0.05), '#fff4ea', {
        at: [-10.4 + i * i * 0.06, height(-11.5, -14) + 6.4 + i * 0.85, -14.8],
    });
for (let i = 0; i < 7; i++) {
    const z = -9.5 + i * 1.05,
        x = -9.6 + i * 0.75;
    k.add(k.jitter(new THREE.CylinderGeometry(0.42, 0.5, 0.18, 6), 0.05), '#cfc3bd', {
        at: [x, height(x, z) + 0.05, z],
    });
}
// pier, boats, fence
for (let i = 0; i < 9; i++) {
    k.add(new THREE.BoxGeometry(1.9, 0.14, 0.95), i % 2 ? '#b98a5e' : '#a97b53', {
        at: [-3.2 + i * 0.52, 1.0, -3.6 - i * 0.92],
        turn: [0, -0.51, k.between(-0.02, 0.02)],
    });
    if (i % 2)
        for (const q of [-0.9, 0.9])
            k.add(new THREE.CylinderGeometry(0.11, 0.13, 3, 5), '#7a5340', {
                at: [-3.2 + i * 0.52 + q * 0.87, 0.2, -3.6 - i * 0.92 + q * 0.49],
            });
}
function boat(x, z, turn, sail, s = 1) {
    const parent = new THREE.Matrix4().compose(
        new THREE.Vector3(x, 0, z),
        new THREE.Quaternion().setFromEuler(new THREE.Euler(0, turn, 0.04)),
        new THREE.Vector3(s, s, s),
    );
    const hull = new THREE.CylinderGeometry(1, 0.55, 0.9, 6, 1),
        p = hull.attributes.position;
    for (let i = 0; i < p.count; i++) p.setX(i, p.getX(i) * 2.4);
    k.add(hull, (q, n) => C(n.y > 0.8 ? '#8a5a40' : sail ? '#d9503f' : '#4f8fa8'), {
        at: [0, 0.3, 0],
        parent,
    });
    k.add(new THREE.BoxGeometry(4.3, 0.12, 1.5), '#fbf1e2', { at: [0, 0.74, 0], parent });
    if (!sail) return;
    k.add(new THREE.CylinderGeometry(0.06, 0.09, 5.4, 5), '#7a5340', { at: [0.2, 3.2, 0], parent });
    const tri = (pts) => {
        const g = new THREE.BufferGeometry();
        g.setAttribute(
            'position',
            new THREE.Float32BufferAttribute(
                [...pts, ...pts.slice(0, 3), ...pts.slice(6, 9), ...pts.slice(3, 6)],
                3,
            ),
        );
        g.computeVertexNormals();
        return g;
    };
    k.add(tri([0.1, 5.8, 0, 0.1, 1.2, 0, -2.3, 1.2, 0.5]), '#fff3dd', { parent });
    k.add(tri([0.35, 5.4, 0, 0.35, 1.2, 0, 2.2, 1.0, 0.35]), '#f6b35c', { parent });
}
boat(7.5, -21, 2.7, true, 1.15);
boat(3.2, -9.5, 0.6, false, 0.62);
boat(-2, -78, 0.4, true, 1.1);
// shore rocks, foreground and dressing
for (const [x, z, s] of [
    [9.5, 7, 1.7],
    [11.6, 5.2, 1.1],
    [8, 5.2, 0.7],
    [13.5, 8.5, 1.5],
    [-12.5, 10.5, 1.3],
    [-14, 8.6, 0.8],
    [11, -28, 2.1],
    [8.6, -29.5, 1.2],
    [13, -26.5, 1],
    [38, -27, 2.4],
    [2.5, 1.5, 0.6],
    [3.4, 0.8, 0.4],
    [-19, -6, 1.1],
])
    k.rock(
        [x, Math.max(height(x, z), -0.4) + s * 0.25, z],
        s,
        undefined,
        height(x, z) > 0.8 ? '#83b552' : undefined,
    );
k.pine([-13.6, height(-13.6, 7) - 0.2, 7], 9.4);
k.pine([-10.9, height(-10.9, 4) - 0.2, 4], 6.6);
k.pine([-16, height(-16, 3) - 0.2, 3], 8.2);
k.pine([13.2, height(13.2, 6.2) - 0.2, 6.8], 5.6);
k.tree([15.6, height(15.6, 8) - 0.2, 7.4], 4.8);
for (let i = 0; i < 260; i++) {
    const x = k.between(-15, 15),
        z = k.between(-5, 14),
        y = height(x, z);
    if (y < 0.75 || path(x, z) < 1.1) continue;
    k.random() < 0.72
        ? k.tuft([x, y, z], k.between(0.25, 0.55))
        : (k.add(new THREE.ConeGeometry(0.03, 0.4, 3), '#5f9e4e', { at: [x, y + 0.2, z] }),
          k.add(new THREE.OctahedronGeometry(0.12), k.pick(['#fff3dd', '#f0725c', '#ffd36b']), {
              at: [x, y + 0.44, z],
          }));
}
for (let i = 0; i < 7; i++) {
    const z = 9 - i * 2.1,
        x = -4.5 + Math.sin(z * 0.2) * 2.2 + 1.7,
        y = height(x, z);
    if (y < 0.8) continue;
    k.add(new THREE.BoxGeometry(0.16, 1, 0.16), '#a97b53', {
        at: [x, y + 0.4, z],
        turn: [k.between(-0.08, 0.08), 0.2, k.between(-0.08, 0.08)],
    });
    if (i)
        k.add(new THREE.BoxGeometry(0.08, 0.12, 2.2), '#b98a5e', {
            at: [x + 0.1, y + 0.62, z + 1.05],
            turn: [0.03, 0.12, 0],
        });
}
const matte = air(
    new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.95 }),
);
scene.add(k.mesh(matte, {}));
const wet = sea.mesh(
    air(new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.45 })),
);
wet.castShadow = false;
scene.add(wet);
const c = new Kit({ seed: 8 });
for (const a of [
    [-52, 44, -170, 17],
    [24, 52, -190, 21],
    [84, 36, -180, 15],
    [-8, 30, -210, 10],
])
    c.cloud(a.slice(0, 3), a[3]);
for (let i = 0; i < 7; i++) {
    const x = 4 + c.between(-6, 8),
        y = 13 + c.between(-2, 4),
        z = -34 + c.between(-8, 8),
        t = c.between(0.2, 0.6);
    for (const q of [-1, 1])
        c.add(new THREE.BoxGeometry(0.75, 0.05, 0.24), '#fff8ec', {
            at: [x + q * 0.34, y, z],
            turn: [0, 0.3, q * t],
        });
}
const clouds = c.mesh(
    air(
        new THREE.MeshStandardMaterial({
            vertexColors: true,
            flatShading: true,
            roughness: 1,
            emissive: '#6a4a5a',
            emissiveIntensity: 0.5,
        }),
    ),
);
clouds.castShadow = clouds.receiveShadow = false;
scene.add(clouds);
renderer.render(scene, camera);
window.info = {
    triangles: k.parts.concat(sea.parts).reduce((s, g) => s + g.attributes.position.count / 3, 0),
};
window.ready = true;
