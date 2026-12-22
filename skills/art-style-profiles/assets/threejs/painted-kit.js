// Hand-painted look for three.js without texture files: carved forms with painted edges, and brush dabs in the shader.
import * as THREE from 'three';
import { Kit, step } from './world-kit.js';

const mix = (a, b, t) => new THREE.Color(a).lerp(new THREE.Color(b), t);

export class PaintedKit extends Kit {
    constructor(options = {}) {
        super({ flat: false, ...options });
    }
    // A form cut by planes, so it has broad faces, soft bevels and worn edges.
    // sides 'box': six planes a little out of true; 'rock': planes at random. tones: [shade, base, light, edge]
    carve(
        size,
        tones,
        {
            at = [0, 0, 0],
            turn = [0, 0, 0],
            parent,
            sides = 'box',
            rough = 0.07,
            chips = 3,
            soft = 0.035,
            detail = 7,
            cap,
            wear = 1,
        } = {},
    ) {
        const planes = [],
            r = (a) => this.between(-a, a);
        if (sides === 'box')
            for (const n of [
                [1, 0, 0],
                [-1, 0, 0],
                [0, 1, 0],
                [0, -1, 0],
                [0, 0, 1],
                [0, 0, -1],
            ])
                planes.push([
                    new THREE.Vector3(...n.map((v) => v + r(rough))).normalize(),
                    0.5 - this.between(0, rough * 0.4),
                ]);
        else
            for (let i = 0; i < 13; i++) {
                const y = 1 - ((i + 0.5) / 13) * 2,
                    q = Math.sqrt(1 - y * y),
                    a = i * 2.4 + r(0.5);
                planes.push([
                    new THREE.Vector3(
                        Math.cos(a) * q + r(0.2),
                        y + r(0.2),
                        Math.sin(a) * q + r(0.2),
                    ).normalize(),
                    this.between(0.38, 0.5),
                ]);
            }
        for (let i = 0; i < chips; i++) {
            const n = new THREE.Vector3(
                this.pick([-1, 1]),
                this.between(-1, 1),
                this.pick([-1, 1]),
            ).normalize();
            planes.push([n, sides === 'box' ? this.between(0.6, 0.72) : this.between(0.4, 0.5)]);
        }
        const g = new THREE.IcosahedronGeometry(1, detail),
            p = g.attributes.position,
            d = new THREE.Vector3(),
            edges = new Float32Array(p.count);
        for (let i = 0; i < p.count; i++) {
            d.fromBufferAttribute(p, i).normalize();
            let first = 9,
                next = 9;
            for (const [n, far] of planes) {
                const c = d.dot(n);
                if (c < 0.05) continue;
                const t = far / c;
                if (t < first) [next, first] = [first, t];
                else if (t < next) next = t;
            }
            const near = Math.max(0, 1 - (next - first) / 0.12);
            edges[i] = near;
            d.multiplyScalar(first - near * near * soft);
            p.setXYZ(i, d.x * size[0], d.y * size[1], d.z * size[2]);
        }
        const m = new THREE.Matrix4().compose(
            new THREE.Vector3(...at),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(...turn)),
            new THREE.Vector3(1, 1, 1),
        );
        if (parent) m.premultiply(parent);
        g.applyMatrix4(m);
        // smooth over each face, sharp across its edges: normals from the triangles, averaged where they agree
        g.computeVertexNormals();
        const n = g.attributes.normal,
            c = new Float32Array(p.count * 3),
            low = at[1] - size[1] / 2,
            shift = this.between(-0.09, 0.09);
        for (let i = 0; i < p.count; i++) {
            const up = n.getY(i),
                h = parent ? 0.5 : (p.getY(i) - low) / size[1];
            const col = mix(tones[0], tones[1], step(-0.15, 0.75, h * 0.75 + up * 0.3 + 0.2)).lerp(
                new THREE.Color(tones[2]),
                step(0.25, 1, up) * 0.75,
            );
            if (cap && up > 0.55) col.lerp(new THREE.Color(cap), step(0.55, 0.75, up));
            col.lerp(
                new THREE.Color(tones[3]),
                edges[i] ** 1.5 * step(-0.9, 0.2, up) * 0.95 * wear,
            );
            col.multiplyScalar(1 + shift);
            c.set([col.r, col.g, col.b], i * 3);
        }
        for (const name of Object.keys(g.attributes))
            if (!['position', 'normal'].includes(name)) g.deleteAttribute(name);
        g.setAttribute('color', new THREE.BufferAttribute(c, 3));
        this.parts.push(g);
        return this;
    }
}

// The brush: dabs laid over each other, drawn once into a tile that repeats. Red is the tone of the top dab,
// green its bristles. Working them out for every pixel of every frame (36 dabs each) is too much for a small
// graphics card; reading a tile twice is not.
const CELLS = 8; // dabs across the tile
let tile;
function brushTile(size = 512) {
    if (tile) return tile;
    const fract = (v) => v - Math.floor(v),
        clamp01 = (v) => Math.max(0, Math.min(1, v)),
        smooth = (a, b, v) => {
            const t = clamp01((v - a) / (b - a));
            return t * t * (3 - 2 * t);
        };
    // the cheap hash of a grid cell: three values from 0 to 1
    const three = (x, y) => {
        let [a, b, c] = [fract(x * 0.1031), fract(y * 0.103), fract(x * 0.0973)];
        const d = a * (b + 33.33) + b * (a + 33.33) + c * (c + 33.33);
        [a, b, c] = [a + d, b + d, c + d];
        return [fract((a + b) * c), fract((a + c) * b), fract((b + c) * a)];
    };
    const wrap = (v) => ((v % CELLS) + CELLS) % CELLS,
        dabs = [];
    for (let y = -1; y <= CELLS; y++)
        for (let x = -1; x <= CELLS; x++)
            for (let k = 0; k < 2; k++) {
                const a = three(wrap(x) + k * 57, wrap(y) + k * 57),
                    b = three(wrap(x) + 19 + k * 31, wrap(y) + 19 + k * 31),
                    turn = 0.3 + (a[2] - 0.5) * 1.5;
                dabs.push({ x: x + a[0], y: y + a[1], cos: Math.cos(turn), sin: Math.sin(turn), over: b[0], tone: b[2] * 2 - 1, seed: b[1] * 90 });
            }
    dabs.sort((a, b) => a.over - b.over); // the last one drawn lies on top
    const data = new Uint8Array(size * size * 4).fill(128),
        scale = size / CELLS;
    for (const dab of dabs)
        for (let py = Math.max(0, Math.floor((dab.y - 1) * scale)); py < Math.min(size, (dab.y + 1) * scale); py++)
            for (let px = Math.max(0, Math.floor((dab.x - 1) * scale)); px < Math.min(size, (dab.x + 1) * scale); px++) {
                const dx = (px + 0.5) / scale - dab.x,
                    dy = (py + 0.5) / scale - dab.y,
                    along = dab.cos * dx + dab.sin * dy,
                    across = dab.cos * dy - dab.sin * dx,
                    hair = three(Math.floor(across * 26), dab.seed)[0] - 0.5,
                    edge = Math.hypot(along * 1.05, across * 2.5) + hair * 0.3 * smooth(0, 0.8, Math.abs(along));
                if (edge > 0.85) continue;
                const at = (py * size + px) * 4;
                data[at] = 255 * clamp01(dab.tone * 0.5 + 0.5);
                data[at + 1] = 255 * clamp01((hair * smooth(0.1, 0.8, edge) + across * 1.2) * 0.5 + 0.5);
            }
    tile = new THREE.DataTexture(data, size, size);
    tile.wrapS = tile.wrapT = THREE.RepeatWrapping;
    tile.magFilter = THREE.LinearFilter;
    tile.minFilter = THREE.LinearMipmapLinearFilter;
    tile.generateMipmaps = true;
    tile.anisotropy = 4;
    tile.needsUpdate = true;
    return tile;
}

// Brush dabs in world space, the same size on every asset. dab: metres across one stroke
export function paintedMaterial(air, { dab = 0.42, strength = 1, ...rest } = {}) {
    const material = air(
            new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82, ...rest }),
        ),
        before = material.onBeforeCompile;
    material.onBeforeCompile = (s, renderer) => {
        before(s, renderer);
        s.uniforms.brushTile = { value: brushTile() };
        s.uniforms.brush = { value: new THREE.Vector2(1 / (dab * CELLS), strength) };
        s.vertexShader = s.vertexShader
            .replace('#include <common>', '#include <common>\nvarying vec3 vWall;')
            .replace(
                '#include <beginnormal_vertex>',
                '#include <beginnormal_vertex>\nvWall=mat3(modelMatrix)*objectNormal;',
            );
        s.fragmentShader = s.fragmentShader
            .replace(
                '#include <common>',
                `#include <common>
        varying vec3 vWall; uniform vec2 brush; uniform sampler2D brushTile;`,
            )
            .replace(
                '#include <color_fragment>',
                `#include <color_fragment>
        vec3 wn=abs(vWall); vec2 wp=wn.y>max(wn.x,wn.z)?vAir.xz:wn.x>wn.z?vAir.yz:vAir.yx;
        vec2 da=texture2D(brushTile,wp*brush.x).xy*2.-1.,db=texture2D(brushTile,wp.yx*brush.x*2.3+.37).xy*2.-1.; float tone=da.x*.62+db.x*.38,hairs=da.y*.6+db.y*.4;
        diffuseColor.rgb*=1.+brush.y*(tone*.24+hairs*.2); diffuseColor.rgb*=mix(vec3(1.),tone>0.?vec3(1.07,1.,.9):vec3(.92,.98,1.12),abs(tone)*brush.y);`,
            )
            .replace(
                '#include <normal_fragment_maps>',
                `#include <normal_fragment_maps>
        normal=normalize(normal+brush.y*vec3(tone*.1,hairs*.16,0.));`,
            );
    };
    return material;
}
