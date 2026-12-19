# Compute recipes

Contents: GLSL kernel · Godot 4 RenderingDevice · Unity ComputeShader · three.js TSL compute ·
barriers and shared memory · indirect drawing.

## GLSL kernel (Vulkan, Godot, OpenGL 4.3, GLES 3.1)

A particle integrator: one invocation per particle, an early return past the count. Saved as
`particles.comp`, it compiles with `glslangValidator -V particles.comp` (Vulkan target).

```glsl
#version 450
layout(local_size_x = 64, local_size_y = 1, local_size_z = 1) in;

struct Particle {
    vec4 position;   // xyz position, w age in seconds
    vec4 velocity;   // xyz velocity, w lifetime in seconds
};

layout(set = 0, binding = 0, std430) restrict buffer Particles {
    Particle items[];
} particles;

layout(push_constant, std430) uniform Params {
    vec4 gravity_dt;   // xyz gravity, w delta time
    uint count;
} params;

void main() {
    uint id = gl_GlobalInvocationID.x;
    if (id >= params.count) {
        return;          // the dispatch rounds up to a whole group
    }
    Particle p = particles.items[id];
    float dt = params.gravity_dt.w;
    p.velocity.xyz += params.gravity_dt.xyz * dt;
    p.position.xyz += p.velocity.xyz * dt;
    p.position.w += dt;
    if (p.position.w > p.velocity.w) {
        p.position = vec4(0.0);   // respawn at the emitter; a real emitter seeds velocity
    }
    particles.items[id] = p;
}
```

## Godot 4 RenderingDevice

Godot compiles `.glsl` files that start with `#[compute]` followed by `#version 450`. Compute
runs only under the Forward+ and Mobile renderers.

```gdscript
extends Node

const COUNT := 100000
var rd: RenderingDevice
var shader: RID
var pipeline: RID
var buffer: RID
var uniform_set: RID

func _ready() -> void:
    rd = RenderingServer.create_local_rendering_device()
    var spirv: RDShaderSPIRV = load("res://gpu/particles.glsl").get_spirv()
    shader = rd.shader_create_from_spirv(spirv)
    pipeline = rd.compute_pipeline_create(shader)
    var data := PackedFloat32Array()
    data.resize(COUNT * 8)                   # two vec4 per particle
    var bytes := data.to_byte_array()
    buffer = rd.storage_buffer_create(bytes.size(), bytes)
    var binding := RDUniform.new()
    binding.uniform_type = RenderingDevice.UNIFORM_TYPE_STORAGE_BUFFER
    binding.binding = 0
    binding.add_id(buffer)
    uniform_set = rd.uniform_set_create([binding], shader, 0)

func step(dt: float) -> void:
    var push := PackedFloat32Array([0.0, -9.81, 0.0, dt]).to_byte_array()
    push.append_array(PackedInt32Array([COUNT, 0, 0, 0]).to_byte_array())  # pad to 16 bytes
    var list := rd.compute_list_begin()
    rd.compute_list_bind_compute_pipeline(list, pipeline)
    rd.compute_list_bind_uniform_set(list, uniform_set, 0)
    rd.compute_list_set_push_constant(list, push, push.size())
    rd.compute_list_dispatch(list, ceili(COUNT / 64.0), 1, 1)
    rd.compute_list_end()
    rd.submit()
    # rd.sync() two or three frames later, then rd.buffer_get_data(buffer) if the CPU needs it.

func _exit_tree() -> void:
    for rid in [uniform_set, buffer, pipeline, shader]:
        rd.free_rid(rid)
    rd.free()
```

A local device cannot be inspected with RenderDoc; to draw the result without a readback,
use the main device (`RenderingServer.get_rendering_device()`) inside a `CompositorEffect`.
RIDs are not freed automatically, hence `_exit_tree`.

## Unity ComputeShader (HLSL)

```hlsl
#pragma kernel Integrate

struct Particle { float4 position; float4 velocity; };
RWStructuredBuffer<Particle> _Particles;
float4 _GravityDt;
uint _Count;

[numthreads(64, 1, 1)]
void Integrate(uint3 id : SV_DispatchThreadID)
{
    if (id.x >= _Count) return;
    Particle p = _Particles[id.x];
    p.velocity.xyz += _GravityDt.xyz * _GravityDt.w;
    p.position.xyz += p.velocity.xyz * _GravityDt.w;
    _Particles[id.x] = p;
}
```

```csharp
int kernel = shader.FindKernel("Integrate");
var buffer = new ComputeBuffer(count, sizeof(float) * 8);   // created once
shader.SetBuffer(kernel, "_Particles", buffer);
shader.SetInt("_Count", count);
// each frame:
shader.SetVector("_GravityDt", new Vector4(0, -9.81f, 0, Time.deltaTime));
shader.Dispatch(kernel, Mathf.CeilToInt(count / 64f), 1, 1);
// draw with Graphics.RenderPrimitives / RenderMeshIndirect reading the same buffer;
// read back on the CPU only with AsyncGPUReadback.Request(buffer, callback).
```

Release the buffer in `OnDestroy`. `GraphicsBuffer` with `Target.Structured` is the newer
equivalent and also serves as an indirect-argument buffer.

## three.js TSL compute

```js
import * as THREE from 'three/webgpu';
import { Fn, instancedArray, instanceIndex, uniform, vec3, If } from 'three/tsl';

const count = 100000;
const positions = instancedArray(count, 'vec3');
const velocities = instancedArray(count, 'vec3');
const dt = uniform(0);

const integrate = Fn(() => {
  const p = positions.element(instanceIndex);
  const v = velocities.element(instanceIndex);
  v.addAssign(vec3(0, -9.81, 0).mul(dt));
  p.addAssign(v.mul(dt));
  If(p.y.lessThan(0), () => { p.y.assign(0); v.y.assign(v.y.negate().mul(0.5)); });
})().compute(count, [64]);

// each frame, after `await renderer.init()`:
dt.value = delta;
renderer.compute(integrate);
// draw: material.positionNode = positions.toAttribute(); on an InstancedMesh or Sprite of count.
```

`compute(count, workgroupSize)` computes the group count itself. `instanceIndex` is the
global invocation index inside compute. On the WebGL 2 fallback backend compute runs as a
transform-feedback pass: keep kernels to one write per invocation at its own index.

## Barriers and shared memory

| Need | GLSL | HLSL |
|---|---|---|
| Group-shared array | `shared float tile[64];` | `groupshared float tile[64];` |
| Wait for the group's writes | `barrier();` (with `memoryBarrierShared()`) | `GroupMemoryBarrierWithGroupSync();` |
| Between two dispatches | The API inserts it for buffers written then read (Godot, Unity, three.js do this) | Same |

A barrier inside a branch that not every invocation reaches hangs or is undefined: keep
barriers in uniform control flow.

## Indirect drawing

Write the visible instance count into an indirect-arguments buffer from a culling kernel, then
draw with it (Unity `Graphics.RenderMeshIndirect`, Godot `MultiMesh` with a buffer written by a
`CompositorEffect`, WebGPU `drawIndirect`). The CPU never learns the count, so nothing stalls.
