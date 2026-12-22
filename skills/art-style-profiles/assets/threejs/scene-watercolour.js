// Watercolour style proof: a harbour town on a hill. Read it for the method; build the game's own place.
import * as THREE from 'three';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { Kit, noise, step, atmosphere, sunlight } from './world-kit.js';
import { watercolourRenderer } from './watercolour.js';
const W = innerWidth,
    H = innerHeight,
    { sin, cos, PI, hypot, max, min, abs } = Math,
    C = (h) => new THREE.Color(h);
const renderer = new THREE.WebGLRenderer({ preserveDrawingBuffer: true });
renderer.setSize(W, H);
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(33, W / H, 1, 1600);
camera.position.set(-9, 8.6, 43);
camera.lookAt(0.6, 8.1, 0);
const k = new Kit({ seed: 11, flat: true }),
    box = (w, h, d, at, c, turn, parent) =>
        k.add(new THREE.BoxGeometry(w, h, d), c, {
            at: [at[0], at[1] + h / 2, at[2]],
            turn,
            parent,
        });

// ---- a hill in terraces that falls to the quay; a headland on the left, open sea on the right
const terrace = (z) => min(5, max(0, Math.floor((3.5 - z) / 4.2))),
    land = (x, z) => {
        const hill = 1 - step(11, 24, abs(x + 1.5) + max(0, x) * 0.35);
        return (
            (terrace(z) * 2.35 + 1.1) * hill +
            1.1 * (1 - hill) -
            9 * step(17, 26, x) -
            3 * step(-30, -44, x)
        );
    };
k.ground({
    width: 90,
    depth: 40,
    at: [-6, -16],
    cells: 90,
    jitter: 0.2,
    height: (x, z) => (z > 3.4 ? -3 : land(x, z) + noise(x * 0.4, z * 0.4) * 0.5 - 0.3),
    colour: (p, n) =>
        n.y > 0.75 ? C(noise(p.x * 0.3, p.z * 0.3) > 0.5 ? '#a9b86a' : '#c2c47f') : C('#c9a98c'),
});
box(46, 4.2, 5, [-1.5, -3, 5.4], '#dcc6a8'); // the quay
for (let i = 0; i < 40; i++)
    box(1.05, 0.22, 0.5, [-24 + i * 1.14, 1.2, 7.7], i % 3 ? '#ecdcc2' : '#d8c3a6');
for (let i = 0; i < 9; i++) box(4, 0.3, 0.6, [-9.5, 0.75 - i * 0.3, 8 + i * 0.45], '#e3d1b4');

// ---- houses: plaster in four warm colours, tiled roofs, shutters that carry the accents
const WALLS = ['#f7e3bd', '#f3c196', '#f9efdc', '#eba889', '#f5d58f', '#f1cfc0'],
    SHUT = ['#3f8f8b', '#4d7fb3', '#5b9a62', '#b5563f'];
function house(x, y, z, w, h, d, { wall = k.pick(WALLS), shut = k.pick(SHUT), shop = false } = {}) {
    const turn = k.between(-0.05, 0.05),
        m = new THREE.Matrix4().compose(
            new THREE.Vector3(x, y, z),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(0, turn, 0)),
            new THREE.Vector3(1, 1, 1),
        ),
        b = (a, bb, c, at, col) => box(a, bb, c, at, col, undefined, m);
    b(w, h, d, [0, 0, 0], wall);
    b(w + 0.02, 0.55, d + 0.02, [0, 0, 0], '#c9ab93');
    const front = k.random() > 0.45,
        rise = (front ? w : d) * 0.24,
        g = new THREE.BufferGeometry(),
        a = w / 2 + 0.3,
        e = d / 2 + 0.3,
        P = front
            ? [
                  [-a, 0, e],
                  [a, 0, e],
                  [0, rise, e],
                  [-a, 0, -e],
                  [a, 0, -e],
                  [0, rise, -e],
              ]
            : [
                  [a, 0, e],
                  [a, 0, -e],
                  [a, rise, 0],
                  [-a, 0, e],
                  [-a, 0, -e],
                  [-a, rise, 0],
              ];
    g.setAttribute(
        'position',
        new THREE.Float32BufferAttribute(
            [0, 1, 2, 4, 3, 5, 0, 2, 5, 0, 5, 3, 1, 4, 5, 1, 5, 2].flatMap((i) => P[i]),
            3,
        ),
    );
    g.computeVertexNormals();
    k.add(
        g,
        (p, n) =>
            n.y > 0.2 ? C(noise(p.x * 2.4, p.z * 2.4) > 0.5 ? '#d9764a' : '#c96542') : C(wall),
        { at: [0, h, 0], parent: m },
    );
    for (let i = 0; i < w / 0.42; i++)
        if (!front)
            k.add(new THREE.BoxGeometry(0.1, 0.09, hypot(e, rise)), '#b75339', {
                at: [-a + 0.2 + i * 0.42, h + rise / 2 + 0.03, e / 2],
                turn: [Math.atan2(rise, e), 0, 0],
                parent: m,
            });
    b(0.45, 0.9, 0.45, [w * 0.25, h + rise * 0.45, -d * 0.1], '#e8cfb4');
    const cols = max(1, Math.floor(w / 1.35)),
        rows = Math.floor((h - 0.7) / 1.75);
    for (let r = 0; r < rows; r++)
        for (let i = 0; i < cols; i++) {
            const wx = (i - (cols - 1) / 2) * 1.3,
                wy = 0.85 + r * 1.75;
            if (r === 0 && (shop || i === 0)) {
                b(0.75, 1.55, 0.08, [wx, 0, d / 2], shop ? '#6b5668' : shut);
                if (shop)
                    for (let s = 0; s < 4; s++)
                        k.add(
                            new THREE.BoxGeometry(0.29, 0.05, 1.1),
                            s % 2 ? '#fff6ea' : '#d2553f',
                            {
                                at: [wx - 0.43 + s * 0.29, 1.85, d / 2 + 0.5],
                                turn: [0.4, 0, 0],
                                parent: m,
                            },
                        );
                continue;
            }
            b(0.56, 0.95, 0.06, [wx, wy, d / 2], '#6d7796');
            for (const s of [-1, 1])
                b(0.27, 1, 0.09, [wx + s * 0.42, wy - 0.02, d / 2 + 0.02], shut);
            b(0.85, 0.09, 0.22, [wx, wy - 0.12, d / 2 + 0.06], '#f6e9d6');
            if ((i + r) % 3 === 1) {
                b(0.7, 0.2, 0.24, [wx, wy - 0.1, d / 2 + 0.16], '#a5613f');
                for (let q = 0; q < 4; q++)
                    k.add(
                        k.jitter(new THREE.IcosahedronGeometry(0.13, 0), 0.03),
                        q % 2 ? '#e2566a' : '#6f9e52',
                        { at: [wx - 0.25 + q * 0.17, wy + 0.17, d / 2 + 0.2], parent: m },
                    );
            }
        }
}
for (let r = 0; r < 5; r++) {
    let x = -15.5 + r * 1.9 + k.between(-0.6, 0.6);
    const end = 13.5 - r * 2.1;
    while (x < end) {
        const w = k.between(2.7, 4.1),
            z = 1.0 - r * 4.2 + k.between(-0.3, 0.3);
        const cx = x + w / 2,
            gap = (r === 2 && cx > 3.2 && cx < 8.6) || (r === 0 && cx > -11.2 && cx < -7.6);
        if (!gap)
            house(
                cx,
                max(0.9, land(cx, z)) - 0.1,
                z,
                w,
                k.between(3.6, 6.2) + (r === 0 ? 0.8 : 0),
                3.3,
                { shop: r === 0 && k.random() > 0.35 },
            );
        x += w + (k.random() > 0.75 ? 0.9 : 0.05);
    }
}
// ---- landmark: a bell tower and a blue dome
{
    const x = 5.6,
        z = -7.4,
        y = 5.6;
    box(4.4, 6, 4.4, [x + 0.9, y, z - 0.8], '#fbf1de');
    k.add(new THREE.CylinderGeometry(1.75, 1.75, 1.2, 12), '#f7e3bd', {
        at: [x + 0.9, y + 6.6, z - 0.8],
    });
    k.add(new THREE.SphereGeometry(1.85, 14, 8, 0, 2 * PI, 0, PI / 2), '#4f93b8', {
        at: [x + 0.9, y + 7.2, z - 0.8],
        size: [1, 1.15, 1],
    });
    k.add(new THREE.CylinderGeometry(0.2, 0.25, 0.8, 6), '#fbf1de', {
        at: [x + 0.9, y + 9.6, z - 0.8],
    });
    const t = [x - 2.3, y, z + 0.2];
    box(2, 11.5, 2, t, '#f8e6c6');
    for (const h of [3.6, 7.4, 11.4]) box(2.35, 0.28, 2.35, [t[0], y + h, t[2]], '#e4c39a');
    for (const [a, b] of [
        [-1, -1],
        [1, -1],
        [-1, 1],
        [1, 1],
    ])
        box(0.45, 2.2, 0.45, [t[0] + a * 0.77, y + 11.6, t[2] + b * 0.77], '#f8e6c6');
    box(1.1, 1.9, 1.1, [t[0], y + 11.6, t[2]], '#7a7391');
    box(2.35, 0.3, 2.35, [t[0], y + 13.8, t[2]], '#e4c39a');
    k.add(new THREE.ConeGeometry(1.6, 2.5, 4), '#c96542', {
        at: [t[0], y + 15.3, t[2]],
        turn: [0, PI / 4, 0],
    });
    box(0.07, 1.1, 0.07, [t[0], y + 16.4, t[2]], '#54465c');
    k.add(new THREE.CylinderGeometry(0.55, 0.55, 0.1, 14), '#fffaf0', {
        at: [t[0], y + 9.6, t[2] + 1.02],
        turn: [PI / 2, 0, 0],
    });
    for (const h of [1.6, 5.2]) box(0.4, 1.1, 0.1, [t[0], y + h, t[2] + 1], '#6d7796');
}
// ---- trees: cypresses as brush strokes, umbrella pines on the headland
const cypress = (x, y, z, h) =>
    k.add(
        k.jitter(new THREE.SphereGeometry(1, 8, 9), 0.09),
        (p, n) => C(n.x < -0.2 ? '#6d9a5a' : '#3f7160'),
        { at: [x, y + h * 0.5, z], size: [h * 0.12, h * 0.55, h * 0.12] },
    );
for (const [x, z, h] of [
    [-13.5, -3.4, 6.5],
    [-12.2, -3.8, 5],
    [9.5, -3.6, 6],
    [10.6, -3.2, 4.6],
    [2.6, -11.4, 6.5],
    [-6.4, -15.5, 7],
    [-9.6, 1, 5.6],
    [-8.3, 0.4, 4.4],
    [8.6, -12, 6],
    [13.6, 1.4, 5],
])
    cypress(x, land(x, z), z, h);
const pine = (x, z, h) => {
    const y = land(x, z);
    k.add(new THREE.CylinderGeometry(0.16, 0.3, h, 6), '#9a6b56', {
        at: [x, y + h / 2, z],
        turn: [0, 0, 0.08],
    });
    for (let i = 0; i < 6; i++)
        k.add(
            k.jitter(new THREE.IcosahedronGeometry(1.5, 1), 0.2),
            (p, n) => C(n.y > 0.15 ? '#8fb164' : '#4f7f5e'),
            {
                at: [
                    x + cos(i * 2.4) * h * 0.24,
                    y + h + (i % 2) * 0.5,
                    z + sin(i * 2.4) * h * 0.2,
                ],
                size: [1.3, 0.62, 1.2],
            },
        );
};
for (const p of [
    [-20, -2, 6.5],
    [-24.5, -5, 7.5],
    [-29, -1, 6],
    [-22, -11, 8],
])
    pine(...p);
for (let i = 0; i < 60; i++) {
    const x = k.between(-30, 16),
        z = k.between(-18, 2.5),
        r = k.between(0.4, 0.95);
    k.add(
        k.jitter(new THREE.IcosahedronGeometry(r, 1), r * 0.15),
        (p, n) => C(n.y > 0 ? '#a5bd66' : '#5f8a5c'),
        { at: [x, land(x, z) + r * 0.4, z], size: [1.2, 0.8, 1] },
    );
}
// ---- boats, posts, nets and washing on a line
function boat(x, z, turn, hull, s = 1, sail) {
    const m = new THREE.Matrix4().compose(
            new THREE.Vector3(x, 0.05, z),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(0, turn, 0.02)),
            new THREE.Vector3(s, s, s),
        ),
        g = new THREE.BoxGeometry(4, 0.9, 1.5, 8, 1, 2),
        p = g.attributes.position;
    for (let i = 0; i < p.count; i++) {
        const t = p.getX(i) / 2,
            low = p.getY(i) < 0;
        p.setXYZ(
            i,
            p.getX(i) * (low ? 0.8 : 1),
            p.getY(i) + (low ? 0 : t * t * 0.4),
            p.getZ(i) * (1 - abs(t) ** 2.6 * 0.95) * (low ? 0.6 : 1),
        );
    }
    k.add(g, (q, n) => C(n.y > 0.5 ? '#e7c79c' : hull), { at: [0, 0.35, 0], parent: m });
    box(3.7, 0.12, 0.08, [0, 0.62, 0.72], '#fff6ea', undefined, m);
    box(1.1, 0.9, 0.9, [-0.7, 0.8, 0], '#fff6ea', undefined, m);
    box(1.35, 0.12, 1.15, [-0.7, 1.7, 0], hull, undefined, m);
    box(0.08, 3.4, 0.08, [0.5, 0.7, 0], '#8a6353', undefined, m);
    if (sail) {
        const q = new THREE.BufferGeometry();
        q.setAttribute(
            'position',
            new THREE.Float32BufferAttribute(
                [0.6, 1.2, 0, 2.6, 1.3, 0.2, 0.6, 5.4, 0, 2.6, 1.3, 0.2, 0.6, 1.2, 0, 0.6, 5.4, 0],
                3,
            ),
        );
        q.computeVertexNormals();
        k.add(q, sail, { parent: m });
        box(0.08, 5, 0.08, [0.5, 0.7, 0], '#8a6353', undefined, m);
    }
}
boat(-15.4, 13.4, 0.28, '#3f7fae', 1.25);
boat(-2.6, 11.4, -0.12, '#d2553f', 1.2);
boat(3.8, 13.6, 0.3, '#3f8f8b', 1.35, '#fff1da');
boat(11.4, 10.6, -0.2, '#e0a23f', 1.1);
boat(24, -14, 0.5, '#a55a4a', 1.3, '#fff6ea');
boat(33, -42, 0.2, '#7a7391', 1.6, '#f3c196');
for (const x of [-18, -12.5, -5.6, 0.8, 7.4, 14.8])
    k.add(new THREE.CylinderGeometry(0.16, 0.19, 3, 6), x % 2 ? '#8a6353' : '#a5785c', {
        at: [x, 0.4, 9.1 + (x % 3) * 0.3],
        turn: [0, 0, 0.05],
    });
for (let i = 0; i < 7; i++)
    box(
        0.55,
        0.75 + (i % 3) * 0.2,
        0.03,
        [-11.1 + i * 0.68, 5.1 - 0.22 * sin((i / 6) * PI), 2.6],
        ['#fffaf0', '#e2566a', '#fffaf0', '#4d7fb3', '#f5d58f', '#fffaf0', '#3f8f8b'][i],
    );
for (let i = 0; i < 9; i++)
    box(
        0.5,
        0.42,
        0.5,
        [k.between(-22, 14), 1.2, k.between(5.2, 6.8)],
        i % 2 ? '#b98258' : '#d9a673',
    );
// people as three brush marks each
for (const [x, z, c] of [
    [-13, 6.2, '#d2553f'],
    [-12.4, 6.4, '#4d7fb3'],
    [-4.6, 5.8, '#fffaf0'],
    [2.2, 6.3, '#5b9a62'],
    [6.6, 5.7, '#d2553f'],
    [10.4, 6.4, '#4d7fb3'],
]) {
    box(0.34, 0.65, 0.26, [x, 1.2, z], '#54465c');
    box(0.44, 0.7, 0.3, [x, 1.8, z], c);
    k.add(new THREE.IcosahedronGeometry(0.2, 1), '#c98a68', { at: [x, 2.7, z] });
}
// ---- light: high and warm, with a violet shade that stays transparent
const sun = new THREE.Vector3(-0.75, 0.8, 0.55),
    air = atmosphere(scene, {
        sun: new THREE.Vector3(0.6, 0.4, -1),
        top: '#7fb4de',
        middle: '#cfe4f0',
        low: '#fdf3e2',
        glow: '#fff0d0',
        near: 45,
        density: 0.013,
        height: 60,
    });
sunlight(scene, {
    sun,
    colour: '#fff1d6',
    power: 3.5,
    sky: '#b9b8ff',
    ground: '#ffcfae',
    fill: 1.95,
    reach: 34,
});
scene.add(
    k.mesh(air(new THREE.MeshLambertMaterial({ vertexColors: true })), {
        cell: 0.4,
        tint: '#7a6fb0',
        strength: 0.6,
    }),
);
const far = new Kit({ seed: 5 });
for (const [x, z, w, h] of [
    [60, -150, 60, 24],
    [100, -170, 70, 34],
    [-80, -120, 70, 30],
    [-30, -190, 80, 40],
    [20, -220, 70, 28],
])
    far.add(
        far.jitter(new THREE.ConeGeometry(w, h, 9, 1), 3),
        (p, n) => C(n.x < 0 ? '#a9bcd6' : '#8aa2c8'),
        { at: [x, h * 0.3, z] },
    );
const hills = far.mesh(air(new THREE.MeshLambertMaterial({ vertexColors: true })));
hills.userData.ink = false;
scene.add(hills);
// sky wash: clouds are the paper left white
scene.getObjectByName('sky').material.fragmentShader = scene
    .getObjectByName('sky')
    .material.fragmentShader.replace(
        'varying vec3 d;',
        'varying vec3 d; float rn(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5); } float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(rn(i),rn(i+vec2(1,0)),f.x),mix(rn(i+vec2(0,1)),rn(i+vec2(1,1)),f.x),f.y); }',
    )
    .replace(
        'gl_FragColor=vec4(c,1.);',
        'vec2 q=n.xy/max(.2,-n.z)*vec2(5.,10.); float k=vn(q)*.55+vn(q*2.2+3.)*.28+vn(q*5.)*.17; vec3 blue=mix(vec3(.33,.6,.86),vec3(.13,.36,.7),smoothstep(.15,.5,n.y)); gl_FragColor=vec4(mix(blue,vec3(1.,.985,.95),max(smoothstep(.44,.6,k),1.-smoothstep(.02,.2,n.y))),1.);',
    );
// ---- water: the town pulled into vertical strokes
const water = new Reflector(new THREE.PlaneGeometry(700, 500), {
    textureWidth: W,
    textureHeight: H,
    shader: {
        name: 'WashWater',
        uniforms: {
            color: { value: null },
            tDiffuse: { value: null },
            textureMatrix: { value: null },
            tint: { value: C('#5fa3b5') },
        },
        vertexShader:
            'uniform mat4 textureMatrix; varying vec4 q; varying vec3 w; void main(){ q=textureMatrix*vec4(position,1.); w=(modelMatrix*vec4(position,1.)).xyz; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
        fragmentShader: `uniform sampler2D tDiffuse; uniform vec3 tint; varying vec4 q; varying vec3 w; float rn(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5); } float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(rn(i),rn(i+vec2(1,0)),f.x),mix(rn(i+vec2(0,1)),rn(i+vec2(1,1)),f.x),f.y); }
      void main(){ vec2 p=q.xy/q.w; float a=vn(w.xz*vec2(.55,2.2)),b=vn(w.xz*vec2(1.6,5.)+9.); p.x+=(a-.5)*.03; vec3 r=vec3(0.); for(int i=0;i<7;i++) r+=texture2D(tDiffuse,p+vec2(0.,(float(i)-3.)*.007+(b-.5)*.03)).rgb; r/=7.;
        vec3 c=mix(tint,r*vec3(.88,.97,1.),.62); c=mix(c,vec3(1.),smoothstep(.72,.8,vn(w.xz*vec2(.35,3.)+20.))*.75); c=mix(c,vec3(.98,.95,.9),smoothstep(90.,420.,length(w-cameraPosition))); gl_FragColor=vec4(c,1.);
        #include <colorspace_fragment>
      }`,
    },
});
water.rotation.x = -PI / 2;
water.userData.ink = false;
scene.add(water);
watercolourRenderer(renderer, scene, camera)();
window.info = { triangles: k.parts.reduce((s, g) => s + g.attributes.position.count / 3, 0) };
window.ready = true;
