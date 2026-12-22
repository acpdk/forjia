// Papercraft kit for three.js: cards with a thickness, a pale cut edge and fibre, and a shallow focus.
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { rng } from './world-kit.js';

// A card outline from points; smooth runs a curve through them, holes are lists of points
export function outline(points, { smooth = true, holes = [] } = {}) {
    const line = (list) =>
        smooth
            ? new THREE.SplineCurve(
                  [...list, list[0]].map((p) => new THREE.Vector2(...p)),
              ).getPoints(list.length * 8)
            : list.map((p) => new THREE.Vector2(...p));
    const shape = new THREE.Shape(line(points));
    shape.holes = holes.map((h) => new THREE.Path(line(h)));
    return shape;
}
export const disc = (r, ry = r, n = 48) =>
    new THREE.Shape(
        [...Array(n)].map(
            (_, i) =>
                new THREE.Vector2(Math.cos((i / n) * 6.2832) * r, Math.sin((i / n) * 6.2832) * ry),
        ),
    );

export class Paper {
    constructor({ seed = 1, core = '#fff6e6' } = {}) {
        this.random = rng(seed);
        this.core = new THREE.Color(core);
        this.parts = [];
    }
    between(a, b) {
        return a + (b - a) * this.random();
    }
    // slack: how far, in radians, a hand would have glued it out of true
    card(
        shape,
        colour,
        {
            at = [0, 0, 0],
            turn = [0, 0, 0],
            thick = 0.05,
            glow = 0,
            slack = 0.015,
            flip = 1,
            size = 1,
            parent,
        } = {},
    ) {
        const g = new THREE.ExtrudeGeometry(shape, {
            depth: thick,
            bevelEnabled: false,
            curveSegments: 10,
        });
        return this.add(g, colour, {
            at,
            turn: turn.map((t) => t + this.between(-slack, slack)),
            glow,
            edge: true,
            size: [size * flip, size, 1],
            parent,
        });
    }
    // Any other geometry as folded paper: flat faces
    add(
        geometry,
        colour,
        { at = [0, 0, 0], turn = [0, 0, 0], size = [1, 1, 1], glow = 0, edge = false, parent } = {},
    ) {
        const g = geometry.index ? geometry.toNonIndexed() : geometry.clone();
        g.computeVertexNormals();
        const p = g.attributes.position,
            n = g.attributes.normal,
            count = p.count,
            tint = new THREE.Color(colour),
            shift = this.between(0, 90);
        const c = new Float32Array(count * 3),
            grain = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) {
            const col =
                edge && Math.abs(n.getZ(i)) < 0.5 ? tint.clone().lerp(this.core, 0.62) : tint;
            c.set([col.r, col.g, col.b], i * 3);
            grain.set([p.getX(i) + shift, p.getY(i) + (edge ? 0 : p.getZ(i)), glow], i * 3);
        }
        const m = new THREE.Matrix4().compose(
            new THREE.Vector3(...at),
            new THREE.Quaternion().setFromEuler(new THREE.Euler(...turn)),
            new THREE.Vector3(...size),
        );
        if (parent) m.premultiply(parent);
        g.applyMatrix4(m);
        if (m.determinant() < 0)
            for (const a of [p, n])
                for (let i = 0; i < count; i += 3)
                    for (let k = 0; k < 3; k++) {
                        const t = a.getComponent(i + 1, k);
                        a.setComponent(i + 1, k, a.getComponent(i + 2, k));
                        a.setComponent(i + 2, k, t);
                    }
        for (const name of Object.keys(g.attributes))
            if (!['position', 'normal'].includes(name)) g.deleteAttribute(name);
        g.setAttribute('color', new THREE.BufferAttribute(c, 3));
        g.setAttribute('grain', new THREE.BufferAttribute(grain, 3));
        this.parts.push(g);
        return this;
    }
    mesh(material = paperMaterial()) {
        const mesh = new THREE.Mesh(mergeGeometries(this.parts), material);
        mesh.castShadow = mesh.receiveShadow = true;
        return mesh;
    }
}

// Matt card: fibre in the colour and the surface; glow lets light through thin paper
export function paperMaterial({ fibre = 1, light = '#ffd58a' } = {}) {
    const m = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95 });
    m.onBeforeCompile = (s) => {
        s.uniforms.fibre = { value: fibre };
        s.uniforms.through = { value: new THREE.Color(light) };
        s.vertexShader = s.vertexShader
            .replace(
                '#include <common>',
                '#include <common>\nattribute vec3 grain; varying vec3 vGrain;',
            )
            .replace('#include <begin_vertex>', '#include <begin_vertex>\nvGrain=grain;');
        s.fragmentShader = s.fragmentShader
            .replace(
                '#include <common>',
                `#include <common>
        varying vec3 vGrain; uniform float fibre; uniform vec3 through;
        float rnd(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
        float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+vec2(1,1)),f.x),f.y); }
        float pulp(vec2 p){ return vn(p*vec2(9.,34.)+vn(p*5.)*4.)*.4+vn(p*vec2(42.,16.)+9.)*.3+vn(p*70.)*.3; }`,
            )
            .replace(
                '#include <color_fragment>',
                '#include <color_fragment>\nfloat pl=pulp(vGrain.xy); diffuseColor.rgb*=1.+fibre*((pl-.5)*.2+(vn(vGrain.xy*1.3)-.5)*.08);',
            )
            .replace(
                '#include <normal_fragment_maps>',
                `#include <normal_fragment_maps>
        { vec3 dx=dFdx(vViewPosition),dy=dFdy(vViewPosition); float h=(vn(vGrain.xy*vec2(9.,34.))*.6+vn(vGrain.xy*vec2(38.,15.)+9.)*.4)*.007*fibre; vec2 d=vec2(dFdx(h),dFdy(h));
          vec3 r1=cross(dy,normal),r2=cross(normal,dx); float det=dot(dx,r1);
          normal=normalize(abs(det)*normal-sign(det)*(d.x*r1+d.y*r2)); }`,
            )
            .replace(
                '#include <emissivemap_fragment>',
                'totalEmissiveRadiance+=diffuseColor.rgb*through*vGrain.z*(.75+.5*pl);',
            );
    };
    return m;
}

// Shallow focus: blur grows with the distance from the focus plane, so the set looks table-sized
export function miniatureRenderer(
    renderer,
    scene,
    camera,
    { focus = 20, sharp = 2, blur = 9, vignette = 0.35 } = {},
) {
    const size = renderer.getDrawingBufferSize(new THREE.Vector2());
    const paint = new THREE.WebGLRenderTarget(size.x, size.y, {
        type: THREE.HalfFloatType,
        samples: 4,
        depthTexture: new THREE.DepthTexture(size.x, size.y, THREE.FloatType),
    });
    const screen = new THREE.Mesh(
        new THREE.PlaneGeometry(2, 2),
        new THREE.ShaderMaterial({
            depthTest: false,
            uniforms: {
                paint: { value: paint.texture },
                deep: { value: paint.depthTexture },
                px: {
                    value: new THREE.Vector2(1 / size.x, 1 / size.y).multiplyScalar(size.y / 1080),
                },
                lens: { value: new THREE.Vector4(focus, sharp, blur, vignette) },
                near: { value: camera.near },
                far: { value: camera.far },
            },
            vertexShader:
                'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }',
            fragmentShader: `uniform sampler2D paint,deep; uniform vec2 px; uniform vec4 lens; uniform float near,far; varying vec2 v;
      float z(vec2 p){ float d=texture2D(deep,p).x; return near*far/(far-d*(far-near)); }
      float coc(float d){ return clamp((abs(d-lens.x)-lens.y)/lens.x*3.,0.,1.)*lens.z; }
      void main(){ float d0=z(v),c0=coc(d0); vec3 sum=texture2D(paint,v).rgb; float w=1.;
        for(int i=1;i<90;i++){ float r=sqrt(float(i)/90.)*lens.z,a=float(i)*2.39996; vec2 p=v+vec2(cos(a),sin(a))*r*px;
          float d=z(p),c=coc(d); if(d>d0) c=min(c,c0); float k=smoothstep(r-1.,r+1.,c); vec3 s=texture2D(paint,p).rgb; sum+=s*k; w+=k; }
        vec2 q=v-.5; gl_FragColor=vec4(sum/w*(1.-lens.w*smoothstep(.12,.62,dot(q,q)*1.4)),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
        }),
    );
    const flat = new THREE.Scene(),
        eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    flat.add(screen);
    return () => {
        renderer.setRenderTarget(paint);
        renderer.render(scene, camera);
        renderer.setRenderTarget(null);
        renderer.render(flat, eye);
    };
}
