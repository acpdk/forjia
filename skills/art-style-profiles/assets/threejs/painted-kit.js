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

// Brush dabs in world space, the same size on every asset. dab: metres across one stroke
export function paintedMaterial(air, { dab = 0.42, strength = 1, ...rest } = {}) {
    const material = air(
            new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82, ...rest }),
        ),
        before = material.onBeforeCompile;
    material.onBeforeCompile = (s) => {
        before(s);
        s.uniforms.brush = { value: new THREE.Vector2(dab, strength) };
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
        varying vec3 vWall; uniform vec2 brush;
        vec3 r3(vec2 p){ vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973)); q+=dot(q,q.yxz+33.33); return fract((q.xxy+q.yzz)*q.zyx); }
        // the top dab at p: its tone in x, its bristles in y
        vec2 dabs(vec2 p,float lay){ vec2 g=floor(p),f=p-g; float top=-1.; vec2 o=vec2(0.);
          for(int i=-1;i<=1;i++) for(int j=-1;j<=1;j++) for(int k=0;k<2;k++){ vec2 c=vec2(float(i),float(j)); vec3 a=r3(g+c+float(k)*57.),b=r3(g+c+19.+float(k)*31.);
            float t=lay+(a.z-.5)*1.5; vec2 d=f-c-a.xy; d=vec2(cos(t)*d.x+sin(t)*d.y,cos(t)*d.y-sin(t)*d.x);
            float hair=r3(vec2(floor(d.y*26.),b.y*90.)).x; float e=length(d*vec2(1.05,2.5))+(hair-.5)*.3*smoothstep(0.,.8,abs(d.x));
            if(e<.85&&b.x>top){ top=b.x; o=vec2(b.z*2.-1.,(hair-.5)*smoothstep(.1,.8,e)+d.y*1.2); } }
          return o; }`,
            )
            .replace(
                '#include <color_fragment>',
                `#include <color_fragment>
        vec3 wn=abs(normalize(vWall)); vec2 wp=wn.y>max(wn.x,wn.z)?vAir.xz:wn.x>wn.z?vAir.zy:vAir.xy; float lay=wn.y>max(wn.x,wn.z)?.4:1.15;
        vec2 da=dabs(wp/brush.x,lay),db=dabs(wp/brush.x*2.3+13.,lay+.5); float tone=da.x*.62+db.x*.38,hairs=da.y*.6+db.y*.4;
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
