// Watercolour look for three.js: washes that darken at their edges, granulation, bleeding, pencil and paper.
import * as THREE from 'three';

const QUAD = 'varying vec2 v; void main(){ v=uv; gl_Position=vec4(position.xy,0.,1.); }';
const NOISE = `float rnd(vec2 p){ p=fract(p*vec2(.1031,.1030)); p+=dot(p,p.yx+33.33); return fract((p.x+p.y)*p.x*7.13); }
  float vn(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(rnd(i),rnd(i+vec2(1,0)),f.x),mix(rnd(i+vec2(0,1)),rnd(i+vec2(1,1)),f.x),f.y); }
  float fbm(vec2 p){ return vn(p)*.5+vn(p*2.1+7.)*.26+vn(p*4.3+3.)*.15+vn(p*8.7+5.)*.09; }
  float luma(vec3 c){ return dot(c,vec3(.3,.59,.11)); }`;

// Units are pixels at 1080 lines. The paper is fixed to the frame: for a moving camera, scroll `drift` with it.
export function watercolourRenderer(
    renderer,
    scene,
    camera,
    {
        paper = '#fbf6ea',
        pencil = '#54465c',
        line = 0.55,
        brush = 5,
        pigment = 1,
        margin = 0.05,
        drift = [0, 0],
    } = {},
) {
    const size = renderer.getDrawingBufferSize(new THREE.Vector2()),
        k = size.y / 1080,
        soft = { type: THREE.HalfFloatType };
    const target = (scale, more) =>
        new THREE.WebGLRenderTarget(Math.round(size.x * scale), Math.round(size.y * scale), {
            ...soft,
            ...more,
        });
    const paint = target(1, { samples: 4 }),
        form = target(1, { depthTexture: new THREE.DepthTexture(size.x, size.y, THREE.FloatType) }),
        wash = target(1),
        blurA = target(0.25),
        blurB = target(0.25);
    const shared = {
        page: { value: new THREE.Vector2(size.x / k, size.y / k) },
        drift: { value: new THREE.Vector2(...drift) },
    };
    const pass = (uniforms, fragment) =>
        new THREE.Mesh(
            new THREE.PlaneGeometry(2, 2),
            new THREE.ShaderMaterial({
                depthTest: false,
                uniforms: { ...shared, ...uniforms },
                vertexShader: QUAD,
                fragmentShader: `varying vec2 v; uniform vec2 page,drift; ${NOISE} ${fragment}`,
            }),
        );
    // 1. The scene in patches: each pixel takes the calmest quarter around it, along edges that wobble
    const patches = pass(
        { paint: { value: paint.texture }, brush: { value: brush } },
        `uniform sampler2D paint; uniform float brush;
      void main(){ vec2 p=v*page+drift; vec2 q=v+(vec2(fbm(p*.03),fbm(p*.03+40.))-.5)*9./page+(vec2(vn(p*.16),vn(p*.16+9.))-.5)*2.6/page;
        float away=smoothstep(.12,.6,length((v-.5)*vec2(1.,.9))); float r=brush*(1.+.8*away)/4.;
        vec3 best=vec3(0.); float low=1e9;
        for(int s=0;s<4;s++){ vec2 d=vec2(s==0||s==2?1.:-1.,s<2?1.:-1.); vec3 m=vec3(0.),n=vec3(0.);
          for(int i=0;i<5;i++) for(int j=0;j<5;j++){ vec3 c=min(texture2D(paint,q+d*vec2(float(i),float(j))*r/page).rgb,1.); c=pow(c,vec3(.4545)); m+=c; n+=c*c; }
          m/=25.; n=abs(n/25.-m*m); float e=n.x+n.y+n.z; if(e<low){ low=e; best=m; } }
        gl_FragColor=vec4(best,1.); }`,
    );
    const blur = pass(
        { from: { value: null }, way: { value: new THREE.Vector2() } },
        `uniform sampler2D from; uniform vec2 way; void main(){ vec3 s=vec3(0.); float w=0.;
        for(int i=-6;i<=6;i++){ float g=exp(-float(i*i)/14.); s+=texture2D(from,v+way*float(i)/page).rgb*g; w+=g; } gl_FragColor=vec4(s/w,1.); }`,
    );
    // 2. Pigment on paper: density changes colour the way more or less paint would
    const page = pass(
        {
            wash: { value: wash.texture },
            wide: { value: blurB.texture },
            form: { value: form.texture },
            deep: { value: form.depthTexture },
            paper: { value: new THREE.Color(paper).convertLinearToSRGB() },
            pencil: { value: new THREE.Color(pencil).convertLinearToSRGB() },
            dose: { value: new THREE.Vector3(line, pigment, margin) },
            near: { value: camera.near },
            far: { value: camera.far },
        },
        `uniform sampler2D wash,wide,form,deep; uniform vec3 paper,pencil,dose; uniform float near,far;
      float z(vec2 p){ float d=texture2D(deep,p).x; return near*far/(far-d*(far-near)); }
      float tooth(vec2 p){ return vn(p*.42)*.45+vn(p*.9+5.)*.35+vn(p*.17)*.2; }
      void main(){ vec2 p=v*page+drift; vec3 c=texture2D(wash,v).rgb,s=texture2D(wide,v).rgb;
        float flow=fbm(p*.007+11.),wet=smoothstep(.5,.75,fbm(p*.011+70.)); c=mix(c,s,wet*.38);
        float rim=clamp((luma(s)-luma(c))*2.2,0.,.6);
        vec2 e=1.6/page; float g=length(texture2D(wash,v+vec2(e.x,0.)).rgb-texture2D(wash,v-vec2(e.x,0.)).rgb)+length(texture2D(wash,v+vec2(0.,e.y)).rgb-texture2D(wash,v-vec2(0.,e.y)).rgb);
        float grit=tooth(p); float dark=1.-luma(c);
        float d=1.+dose.y*((flow-.5)*1.5+rim*1.1+min(g*.7,.45)+(grit-.5)*(.35+.9*dark));
        c=clamp(c-(c-c*c)*(d-1.),0.,1.);
        // dry brush: light strokes skip the hollows of the paper
        c=mix(c,vec3(1.),smoothstep(.6,.72,grit)*smoothstep(.55,.9,luma(c))*.35);
        // pencil from depth and normals, pressed harder in places
        vec2 w=v+(vec2(vn(p*.05),vn(p*.05+30.))-.5)*5./page; float q=z(w),jump=0.,bend=0.; vec3 n=texture2D(form,w).xyz*2.-1.;
        for(int i=0;i<4;i++){ vec2 o=(i==0?vec2(1.,0.):i==1?vec2(-1.,0.):i==2?vec2(0.,1.):vec2(0.,-1.))/page; jump+=z(w+o); bend=max(bend,1.-dot(n,texture2D(form,w+o).xyz*2.-1.)); }
        float tilt=1.-abs(n.z); jump=abs(jump-4.*q)/q; float l=max(smoothstep(.012+.05*tilt,.05+.08*tilt,jump),smoothstep(.25,.7,bend)*.7);
        l*=smoothstep(.25,.6,vn(p*.021+3.))*(.5+.7*grit)*(1.-smoothstep(far*.1,far*.45,q)); c=mix(c,pencil,clamp(l*dose.x,0.,.85));
        // the wash stops short of the sheet's edge in a ragged brush line
        vec2 b=min(v,1.-v)*page/page.y; float edge=min(b.x,b.y)+(vn(p*.011+90.)-.5)*.07+(vn(p*vec2(.03,.05))-.5)*.022+(vn(p*.2)-.5)*.004; float bare=1.-smoothstep(dose.z,dose.z+.006,edge);
        float lip=smoothstep(dose.z+.02,dose.z+.004,edge)*(1.-bare); c=clamp(c-(c-c*c)*lip*1.1,0.,1.); c=mix(c,vec3(1.),bare);
        float light=(tooth(p+vec2(1.2,-1.2))-grit)*.16; gl_FragColor=vec4(c*paper*(1.+light),1.); }`,
    );
    const normals = new THREE.MeshNormalMaterial({ side: THREE.DoubleSide }),
        flat = new THREE.Scene(),
        eye = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const draw = (mesh, to) => {
        flat.children = [mesh];
        renderer.setRenderTarget(to);
        renderer.render(flat, eye);
    };
    return () => {
        renderer.setRenderTarget(paint);
        renderer.render(scene, camera);
        const hidden = [];
        scene.traverse((o) => {
            if (o.isMesh && o.visible && (o.name === 'sky' || o.userData.ink === false)) {
                o.visible = false;
                hidden.push(o);
            }
        });
        const clear = renderer.getClearColor(new THREE.Color()).clone();
        scene.overrideMaterial = normals;
        renderer.setClearColor('#8080ff');
        renderer.setRenderTarget(form);
        renderer.clear();
        renderer.render(scene, camera);
        scene.overrideMaterial = null;
        hidden.forEach((o) => {
            o.visible = true;
        });
        renderer.setClearColor(clear);
        draw(patches, wash);
        blur.material.uniforms.from.value = wash.texture;
        blur.material.uniforms.way.value.set(4, 0);
        draw(blur, blurA);
        blur.material.uniforms.from.value = blurA.texture;
        blur.material.uniforms.way.value.set(0, 4);
        draw(blur, blurB);
        draw(page, null);
    };
}
