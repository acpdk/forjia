// Drawn look for three.js: banded light and an outline of steady width from depth and normals.
import * as THREE from 'three';

export function toonMaterial({ bands = [0.42, 0.75, 1], ...rest } = {}) {
    const ramp = new THREE.DataTexture(
        new Uint8Array(bands.map((b) => b * 255)),
        bands.length,
        1,
        THREE.RedFormat,
    );
    ramp.minFilter = ramp.magFilter = THREE.NearestFilter;
    ramp.needsUpdate = true;
    return new THREE.MeshToonMaterial({ vertexColors: true, gradientMap: ramp, ...rest });
}

// width in pixels at 1080 lines; objects with userData.ink === false get no line
export function inkRenderer(
    renderer,
    scene,
    camera,
    { colour = '#2b1b3d', width = 1.6, fade = [40, 110] } = {},
) {
    const size = renderer.getDrawingBufferSize(new THREE.Vector2()),
        over = 2;
    const w = size.x * over,
        h = size.y * over,
        hold = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter };
    const paint = new THREE.WebGLRenderTarget(w, h, hold),
        form = new THREE.WebGLRenderTarget(w, h, {
            ...hold,
            depthTexture: new THREE.DepthTexture(w, h, THREE.FloatType),
        });
    const normals = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide });
    const screen = new THREE.Mesh(
        new THREE.PlaneGeometry(2, 2),
        new THREE.ShaderMaterial({
            depthTest: false,
            uniforms: {
                paint: { value: paint.texture },
                form: { value: form.texture },
                deep: { value: form.depthTexture },
                ink: { value: new THREE.Color(colour) },
                px: {
                    value: new THREE.Vector2(1 / size.x, 1 / size.y).multiplyScalar(
                        (width * size.y) / 1080,
                    ),
                },
                one: { value: new THREE.Vector2(0.25 / size.x, 0.25 / size.y) },
                near: { value: camera.near },
                far: { value: camera.far },
                fade: { value: new THREE.Vector2(...fade) },
            },
            vertexShader:
                'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }',
            fragmentShader: `uniform sampler2D paint,form,deep; uniform vec3 ink; uniform vec2 px,one,fade; uniform float near,far; varying vec2 v;
      float z(vec2 p){ float d=texture2D(deep,p).x; return near*far/(far-d*(far-near)); }
      float line(vec2 p){ float c=z(p); vec3 n=texture2D(form,p).xyz*2.-1.; float e=0.,g=0.,close=c;
        for(int i=0;i<4;i++){ vec2 o=i==0?vec2(px.x,0.):i==1?vec2(-px.x,0.):i==2?vec2(0.,px.y):vec2(0.,-px.y);
          float q=z(p+o*.5); close=min(close,q); e+=q; g=max(g,1.-dot(n,texture2D(form,p+o*.5).xyz*2.-1.)); }
        float tilt=1.-abs(n.z); float jump=abs(e-4.*c)/c;                       // second difference: slopes stay clean
        float a=max(smoothstep(.02+.05*tilt,.035+.07*tilt,jump),smoothstep(.45,.7,g)*.85);
        return a*(1.-smoothstep(fade.x,fade.y,close)); }
      void main(){ vec3 c=vec3(0.); for(int i=0;i<4;i++){ vec2 p=v+one*(i==0?vec2(1.,1.):i==1?vec2(-1.,1.):i==2?vec2(1.,-1.):vec2(-1.,-1.));
          c+=mix(texture2D(paint,p).rgb,ink,line(p)); } gl_FragColor=vec4(c/4.,1.);
        #include <colorspace_fragment>
      }`,
        }),
    );
    const flat = new THREE.Scene();
    flat.add(screen);
    const eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    return (to = null) => {
        renderer.setRenderTarget(paint);
        renderer.render(scene, camera);
        const hidden = [];
        scene.traverse((o) => {
            if (o.isMesh && o.visible && (o.name === 'sky' || o.userData.ink === false)) {
                o.visible = false;
                hidden.push(o);
            }
        });
        const auto = renderer.shadowMap.autoUpdate,
            clear = renderer.getClearColor(new THREE.Color()).clone();
        renderer.shadowMap.autoUpdate = false;
        scene.overrideMaterial = normals;
        renderer.setClearColor('#8080ff');
        renderer.setRenderTarget(form);
        renderer.clear();
        renderer.render(scene, camera);
        scene.overrideMaterial = null;
        hidden.forEach((o) => {
            o.visible = true;
        });
        renderer.shadowMap.autoUpdate = auto;
        renderer.setClearColor(clear);
        renderer.setRenderTarget(to);
        renderer.render(flat, eye);
    };
}
