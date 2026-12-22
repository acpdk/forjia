// Anime background kit for three.js: clouds painted on a canvas, and the soft light of the camera stage.
import * as THREE from 'three';
import { rng } from './world-kit.js';

// Clouds built like a painter does: big masses, then puffs on puffs, shaded together in four tones.
// towers: [{ at: [x, y], size: [w, h], seed }] in 0..1 of the canvas; at is the middle of the flat base
export function paintClouds({
    width = 1536,
    height = 768,
    towers,
    light = [-0.55, 0.62, 0.56],
    tones = ['#7ea3dd', '#a9c6ef', '#dfeefc', '#ffffff'],
    haze = '#c4e8f7',
}) {
    const canvas = Object.assign(document.createElement('canvas'), { width, height }),
        g = canvas.getContext('2d'),
        image = g.createImageData(width, height),
        paint = tones.map((t) => parse(t)),
        air = parse(haze);
    const smooth = (a, b, x) => {
        const t = Math.min(1, Math.max(0, (x - a) / (b - a)));
        return t * t * (3 - 2 * t);
    };
    for (const { at, size, seed = 1 } of towers) {
        const random = rng(seed),
            between = (a, b) => a + (b - a) * random(),
            cx = at[0] * width,
            base = at[1] * height,
            w = size[0] * width,
            h = size[1] * height,
            near = new Float32Array(width * height).fill(-1e9),
            shade = new Float32Array(width * height),
            cover = new Float32Array(width * height);
        const ball = (x, y, z, r, mass) => {
            for (
                let j = Math.max(0, Math.floor(y - r));
                j <= Math.min(height - 1, y + r, base);
                j++
            )
                for (let i = Math.max(0, Math.floor(x - r)); i <= Math.min(width - 1, x + r); i++) {
                    const u = (i - x) / r,
                        v = (y - j) / r,
                        q = u * u + v * v,
                        o = i + j * width;
                    if (q > 1) continue;
                    cover[o] = Math.max(cover[o], Math.min(1, (1 - Math.sqrt(q)) * r * 0.8));
                    const n = Math.sqrt(1 - q),
                        d = z + n * r;
                    if (d < near[o]) continue;
                    near[o] = d;
                    // the light of the puff, bent towards that of the mass it sits on
                    const m = [(i - mass[0]) / mass[2], (mass[1] - j) / mass[2]],
                        own = u * light[0] + v * light[1] + n * light[2],
                        whole = m[0] * light[0] + m[1] * light[1] + 0.35;
                    shade[o] = own * 0.36 + whole * 0.5 + ((base - j) / h) * 0.34;
                }
        };
        const grow = (x, y, z, r, level, mass) => {
            ball(x, y, z, r, mass);
            if (level > 1 || r < 5) return;
            for (let i = 0; i < [22, 11][level]; i++) {
                const a = between(0, 6.2832),
                    up = between(-0.25, 1),
                    q = Math.sqrt(1 - up * up),
                    s = r * between(0.26, 0.5);
                grow(
                    x + Math.cos(a) * q * r * 0.88,
                    y - up * r * 0.85,
                    z + Math.abs(Math.sin(a)) * q * r * 0.8,
                    s,
                    level + 1,
                    mass,
                );
            }
        };
        for (let i = 0; i < 26; i++) {
            const high = (i / 25) ** 0.9,
                wide = (1 - high) ** 1.4 * 0.42 + 0.09,
                r = h * between(0.13, 0.21) * (1.1 - high * 0.35),
                x = cx + [0.15, -1, 0.95, -0.45, 0.5][i % 5] * between(0.7, 1) * wide * w,
                y = base - high * h * 0.84;
            grow(x, y, -high * h * 0.4, r, 0, [x, y, r]);
        }
        for (let o = 0; o < near.length; o++) {
            if (!cover[o]) continue;
            const y = Math.floor(o / width),
                t = shade[o],
                foot = smooth(h * 0.42, 0, base - y);
            for (let c = 0; c < 3; c++) {
                let v = paint[0][c];
                for (const [k, edge] of [
                    [1, 0.36],
                    [2, 0.52],
                    [3, 0.7],
                ])
                    v += (paint[k][c] - v) * smooth(edge - 0.045, edge + 0.045, t);
                v += (air[c] - v) * foot * 0.92;
                image.data[o * 4 + c] +=
                    (v - image.data[o * 4 + c]) * (image.data[o * 4 + 3] ? cover[o] : 1);
            }
            image.data[o * 4 + 3] = Math.max(
                image.data[o * 4 + 3],
                cover[o] * 255 * (1 - smooth(h * 0.07, 0, base - y)),
            );
        }
    }
    g.putImageData(image, 0, 0);
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 8;
    return texture;
}
const parse = (hex) => [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));

// Leaves and grass: every blade takes the light of the ground, so a field is one clean tone with a shade
export function blade(height, width, bend) {
    const g = new THREE.PlaneGeometry(width, height, 1, 4),
        p = g.attributes.position,
        n = g.attributes.normal;
    for (let i = 0; i < p.count; i++) {
        const t = p.getY(i) / height + 0.5;
        p.setXYZ(i, p.getX(i) * (1 - t * 0.92), t * height, t * t * bend);
        n.setXYZ(i, 0, 1, 0);
    }
    return g;
}

// The last stage of a drawn film: bright areas spill, light falls in from a corner, colours lift in the shade
export function filmLight(
    renderer,
    draw,
    { glow = 0.35, from = [0.12, 1.05], warm = '#fff0c4', beam = 0.22, lift = '#20306a' } = {},
) {
    const size = renderer.getDrawingBufferSize(new THREE.Vector2()),
        make = (k) =>
            new THREE.WebGLRenderTarget(Math.round(size.x * k), Math.round(size.y * k), {
                type: THREE.HalfFloatType,
            });
    const full = make(1),
        a = make(0.25),
        b = make(0.25);
    const quad = (uniforms, fragmentShader) =>
        new THREE.Mesh(
            new THREE.PlaneGeometry(2, 2),
            new THREE.ShaderMaterial({
                depthTest: false,
                uniforms,
                vertexShader:
                    'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }',
                fragmentShader,
            }),
        );
    const blur = quad(
        { t: { value: null }, d: { value: new THREE.Vector2() }, cut: { value: 0 } },
        'uniform sampler2D t; uniform vec2 d; uniform float cut; varying vec2 v; void main(){ vec3 s=vec3(0.); float w=0.; for(int i=-10;i<=10;i++){ float g=exp(-float(i*i)/40.); s+=max(texture2D(t,v+d*float(i)).rgb-cut,0.)*g; w+=g; } gl_FragColor=vec4(s/w,1.); }',
    );
    const last = quad(
        {
            t: { value: full.texture },
            s: { value: b.texture },
            k: { value: new THREE.Vector2(glow, beam) },
            from: { value: new THREE.Vector2(...from) },
            warm: { value: new THREE.Color(warm) },
            lift: { value: new THREE.Color(lift) },
        },
        `uniform sampler2D t,s; uniform vec2 k,from; uniform vec3 warm,lift; varying vec2 v; void main(){ vec3 c=texture2D(t,v).rgb+texture2D(s,v).rgb*k.x; c+=lift*.12*(1.-smoothstep(0.,.35,dot(c,vec3(.3,.6,.1))));
      float l=1.-smoothstep(0.,1.15,length((v-from)*vec2(1.2,1.))); c=1.-(1.-min(c,1.))*(1.-warm*l*l*k.y); gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
    }`,
    );
    const scene = new THREE.Scene(),
        eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const pass = (mesh, to) => {
        scene.children = [mesh];
        renderer.setRenderTarget(to);
        renderer.render(scene, eye);
    };
    return () => {
        draw(full);
        const u = blur.material.uniforms;
        u.t.value = full.texture;
        u.cut.value = 0.55;
        u.d.value.set(3 / size.x, 0);
        pass(blur, a);
        u.t.value = a.texture;
        u.cut.value = 0;
        u.d.value.set(0, 3 / size.y);
        pass(blur, b);
        pass(last, null);
    };
}
