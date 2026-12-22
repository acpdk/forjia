// Voxel world kit for three.js: one grid, hidden faces culled, corner shade and lamp light baked per vertex.
import * as THREE from 'three';
import { rng } from './world-kit.js';

const FACES = [
    [1, 0, 0],
    [-1, 0, 0],
    [0, 1, 0],
    [0, -1, 0],
    [0, 0, 1],
    [0, 0, -1],
].map((n) => {
    const axis = n.findIndex(Boolean),
        u = [0, 0, 0],
        v = [0, 0, 0];
    u[(axis + 1) % 3] = 1;
    v[(axis + 2) % 3] = 1;
    return { n, u, v, turn: n[axis] > 0 };
});
// How much light a corner keeps with 0, 1, 2 or 3 of its neighbours filled
const CORNER = [0.42, 0.62, 0.81, 1];

export class Voxels {
    // materials: name -> { tones: [hex, ...], glow: 0..15 }; a voxel takes one tone, so no wall is one flat colour
    constructor(width, height, depth, materials, seed = 1) {
        Object.assign(this, { width, height, depth, random: rng(seed) });
        this.cells = new Uint8Array(width * height * depth);
        this.names = Object.keys(materials);
        this.materials = this.names.map((n) => ({
            glow: materials[n].glow ?? 0,
            tones: materials[n].tones.map((t) => new THREE.Color(t)),
        }));
    }
    inside(x, y, z) {
        return x >= 0 && y >= 0 && z >= 0 && x < this.width && y < this.height && z < this.depth;
    }
    index(x, y, z) {
        return x + this.width * (z + this.depth * y);
    }
    get(x, y, z) {
        return this.inside(x, y, z) ? this.cells[this.index(x, y, z)] : 0;
    }
    set(x, y, z, name) {
        [x, y, z] = [x, y, z].map(Math.round);
        if (!this.inside(x, y, z)) return this;
        const id = name === null ? 0 : this.names.indexOf(name) + 1;
        if (name !== null && !id) throw new Error(`no voxel material ${name}`);
        this.cells[this.index(x, y, z)] = id;
        return this;
    }
    box(a, b, name) {
        for (let y = a[1]; y <= b[1]; y++)
            for (let z = a[2]; z <= b[2]; z++)
                for (let x = a[0]; x <= b[0]; x++) this.set(x, y, z, name);
        return this;
    }
    // size: radii per axis; holes: the share of its outer cells left empty, for leaves
    ball(at, size, name, holes = 0) {
        const [rx, ry, rz] = size;
        for (let y = -Math.ceil(ry); y <= ry; y++)
            for (let z = -Math.ceil(rz); z <= rz; z++)
                for (let x = -Math.ceil(rx); x <= rx; x++) {
                    const d = (x / rx) ** 2 + (y / ry) ** 2 + (z / rz) ** 2;
                    if (d > 1 || (d > 0.55 && this.random() < holes)) continue;
                    this.set(
                        at[0] + x,
                        at[1] + y,
                        at[2] + z,
                        typeof name === 'function' ? name(x / rx, y / ry, z / rz) : name,
                    );
                }
        return this;
    }
    line(a, b, thick, name) {
        const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2])) * 2;
        for (let i = 0; i <= n; i++) {
            const p = a.map((v, k) => v + ((b[k] - v) * i) / n),
                r = Array.isArray(thick) ? thick[0] + ((thick[1] - thick[0]) * i) / n : thick;
            if (r < 1) this.set(...p, name);
            else this.ball(p.map(Math.round), [r, r, r], name);
        }
        return this;
    }
    // The first free cell above the ground at x, z
    top(x, z) {
        for (let y = this.height - 1; y >= 0; y--) if (this.get(x, y, z)) return y + 1;
        return 0;
    }
    // Light levels that spread from glowing voxels, one step weaker per cell, stopped by solid ones
    flood() {
        const level = new Uint8Array(this.cells.length),
            queue = [];
        for (let i = 0; i < this.cells.length; i++) {
            const id = this.cells[i];
            if (id && this.materials[id - 1].glow) {
                level[i] = this.materials[id - 1].glow;
                queue.push(i);
            }
        }
        const { width: w, depth: d, height: h } = this;
        for (let q = 0; q < queue.length; q++) {
            const i = queue[q],
                x = i % w,
                z = Math.floor(i / w) % d,
                y = Math.floor(i / (w * d));
            if (level[i] < 2) continue;
            for (const { n } of FACES) {
                const a = x + n[0],
                    b = y + n[1],
                    c = z + n[2];
                if (a < 0 || b < 0 || c < 0 || a >= w || b >= h || c >= d) continue;
                const j = this.index(a, b, c);
                if (this.cells[j] || level[j] >= level[i] - 1) continue;
                level[j] = level[i] - 1;
                queue.push(j);
            }
        }
        return level;
    }
    // floor: faces under this height are never seen (a lake bed under a mirror) and are left out
    geometry({ size = 1, shade = '#4b3f86', floor = 0 } = {}) {
        const level = this.flood(),
            dark = new THREE.Color(shade),
            position = [],
            normal = [],
            colour = [],
            lamp = [],
            index = [],
            c = new THREE.Color();
        for (let y = floor; y < this.height; y++)
            for (let z = 0; z < this.depth; z++)
                for (let x = 0; x < this.width; x++) {
                    const id = this.get(x, y, z);
                    if (!id) continue;
                    const { tones, glow } = this.materials[id - 1],
                        tone = tones[Math.floor(this.random() * tones.length)];
                    for (const { n, u, v, turn } of FACES) {
                        const a = x + n[0],
                            b = y + n[1],
                            d = z + n[2];
                        if (!this.inside(a, b, d) ? b < this.height : this.get(a, b, d)) continue;
                        const first = position.length / 3,
                            keep = [];
                        for (const [i, j] of [
                            [-1, -1],
                            [1, -1],
                            [1, 1],
                            [-1, 1],
                        ]) {
                            const near = [
                                [0, 0],
                                [i, 0],
                                [0, j],
                                [i, j],
                            ].map(([p, q]) => [
                                a + u[0] * p + v[0] * q,
                                b + u[1] * p + v[1] * q,
                                d + u[2] * p + v[2] * q,
                            ]);
                            const [, s, t, k] = near.map((p) => (this.get(...p) ? 1 : 0)),
                                open = s && t ? 0 : 3 - s - t - k;
                            let light = 0;
                            for (const p of near)
                                if (this.inside(...p)) light += level[this.index(...p)];
                            keep.push(open);
                            position.push(
                                (x + 0.5 + (n[0] + u[0] * i + v[0] * j) / 2) * size,
                                (y + 0.5 + (n[1] + u[1] * i + v[1] * j) / 2) * size,
                                (z + 0.5 + (n[2] + u[2] * i + v[2] * j) / 2) * size,
                            );
                            normal.push(...n);
                            const f = glow ? 1 : CORNER[open];
                            c.copy(tone).lerp(
                                new THREE.Color(tone.r * dark.r, tone.g * dark.g, tone.b * dark.b),
                                1 - f,
                            );
                            colour.push(c.r, c.g, c.b);
                            lamp.push(glow ? 1.1 : (light / 60) ** 1.7 * 2.6 * f);
                        }
                        // split along the lighter diagonal, or the corner shade streaks
                        const o = keep[0] + keep[2] >= keep[1] + keep[3] ? 0 : 1,
                            q = [0, 1, 2, 3].map((i) => first + ((i + o) % 4));
                        index.push(
                            ...(turn
                                ? [q[0], q[1], q[2], q[0], q[2], q[3]]
                                : [q[0], q[2], q[1], q[0], q[3], q[2]]),
                        );
                    }
                }
        const g = new THREE.BufferGeometry();
        g.setAttribute('position', new THREE.Float32BufferAttribute(position, 3));
        g.setAttribute('normal', new THREE.Float32BufferAttribute(normal, 3));
        g.setAttribute('color', new THREE.Float32BufferAttribute(colour, 3));
        g.setAttribute('lamp', new THREE.Float32BufferAttribute(lamp, 1));
        g.setIndex(index);
        return g;
    }
}

// A lit material that adds the baked lamp light; air is what atmosphere() returned
export function voxelMaterial(air, lamp = '#ffc27a') {
    const material = air(new THREE.MeshLambertMaterial({ vertexColors: true })),
        before = material.onBeforeCompile;
    material.onBeforeCompile = (s) => {
        before(s);
        s.uniforms.lampColour = { value: new THREE.Color(lamp) };
        s.vertexShader = s.vertexShader
            .replace(
                '#include <common>',
                '#include <common>\nattribute float lamp; varying float vLamp;',
            )
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nvLamp=lamp;');
        s.fragmentShader = s.fragmentShader
            .replace(
                '#include <common>',
                '#include <common>\nvarying float vLamp; uniform vec3 lampColour;',
            )
            .replace(
                '#include <emissivemap_fragment>',
                'totalEmissiveRadiance+=diffuseColor.rgb*lampColour*vLamp;',
            );
    };
    return material;
}
