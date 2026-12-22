// Rapier 3D for a ForjIA three.js game: fixed step, interpolated meshes, a character that walks
// slopes and steps, and fast picking on detailed meshes (three-mesh-bvh).
// Copy to src/lib/physics-world.js.
// npm install @dimforge/rapier3d-compat@~0.21.0 three-mesh-bvh@~0.10.1
import RAPIER from '@dimforge/rapier3d-compat';
import { Box3, Quaternion, Raycaster, Vector3 } from 'three';
import { MeshBVH, acceleratedRaycast } from 'three-mesh-bvh';

export { RAPIER };
const STEP = 1 / 60;
const MAX_STEPS = 6; // after a stall the game slows down instead of freezing in catch-up steps

export async function createPhysics({ gravity = -9.81 } = {}) {
  await RAPIER.init();
  const world = new RAPIER.World({ x: 0, y: gravity, z: 0 });
  world.timestep = STEP;
  const events = new RAPIER.EventQueue(true);
  const linked = []; // { body, object, from, to, fromTurn, toTurn }
  const owners = new Map(); // collider handle -> three.js object
  const triggers = new Map(); // sensor collider handle -> onTouch
  const steppers = new Set();
  let pending = 0;

  function own(collider, object) {
    owners.set(collider.handle, object);
    return collider;
  }

  // The body drives the object, drawn between the last two steps so motion is smooth at any
  // frame rate. The object must be a child of the scene root (its position is world space).
  function link(body, object) {
    const p = body.translation(), r = body.rotation();
    linked.push({ body, object, from: new Vector3().copy(p), to: new Vector3().copy(p),
      fromTurn: new Quaternion().copy(r), toTurn: new Quaternion().copy(r) });
  }

  const physics = {
    world,

    // Exact collision for level geometry that never moves: every mesh below `root`.
    addLevel(root) {
      root.updateWorldMatrix(true, true);
      root.traverse((mesh) => {
        if (!mesh.isMesh) return;
        const position = mesh.geometry.attributes.position;
        const points = new Float32Array(position.count * 3);
        const point = new Vector3();
        for (let i = 0; i < position.count; i += 1) {
          point.fromBufferAttribute(position, i).applyMatrix4(mesh.matrixWorld).toArray(points, i * 3);
        }
        const index = mesh.geometry.index
          ? new Uint32Array(mesh.geometry.index.array)
          : Uint32Array.from({ length: position.count }, (_, i) => i);
        own(world.createCollider(RAPIER.ColliderDesc.trimesh(points, index)), mesh);
      });
    },

    // A box-shaped object that falls, slides and is pushed. ccd stops fast ones going through walls.
    addBox(object, { mass = 1, friction = 0.6, bounce = 0, ccd = false } = {}) {
      object.updateWorldMatrix(true, true);
      const turn = object.quaternion.clone();
      object.quaternion.identity();
      object.updateWorldMatrix(false, true);
      const box = new Box3().setFromObject(object);
      const half = box.getSize(new Vector3()).multiplyScalar(0.5);
      const offset = box.getCenter(new Vector3()).sub(object.position);
      object.quaternion.copy(turn);
      const body = world.createRigidBody(RAPIER.RigidBodyDesc.dynamic()
        .setTranslation(object.position.x, object.position.y, object.position.z)
        .setRotation(turn).setCcdEnabled(ccd));
      own(world.createCollider(RAPIER.ColliderDesc.cuboid(half.x, half.y, half.z)
        .setTranslation(offset.x, offset.y, offset.z)
        .setMass(mass).setFriction(friction).setRestitution(bounce), body), object);
      link(body, object);
      return body;
    },

    // A zone that reports who enters and leaves: onTouch(otherObject, entered).
    addTrigger(position, half, onTouch) {
      const collider = world.createCollider(RAPIER.ColliderDesc.cuboid(half.x, half.y, half.z)
        .setTranslation(position.x, position.y, position.z).setSensor(true)
        .setActiveEvents(RAPIER.ActiveEvents.COLLISION_EVENTS)
        // Characters are kinematic; without this a zone never sees them.
        .setActiveCollisionTypes(RAPIER.ActiveCollisionTypes.DEFAULT
          | RAPIER.ActiveCollisionTypes.KINEMATIC_FIXED));
      triggers.set(collider.handle, onTouch);
      return collider;
    },

    // A capsule the game moves itself. The object's origin is at the feet.
    addCharacter(object, { radius = 0.35, height = 1.8, maxSlope = 50, step = 0.35 } = {}) {
      const half = height / 2 - radius;
      const body = world.createRigidBody(RAPIER.RigidBodyDesc.kinematicPositionBased()
        .setTranslation(object.position.x, object.position.y, object.position.z));
      const collider = own(world.createCollider(
        RAPIER.ColliderDesc.capsule(half, radius).setTranslation(0, height / 2, 0), body), object);
      const controller = world.createCharacterController(0.02);
      controller.setMaxSlopeClimbAngle((maxSlope * Math.PI) / 180);
      controller.enableAutostep(step, radius * 0.5, true);
      controller.enableSnapToGround(step);
      controller.setApplyImpulsesToDynamicBodies(true);
      link(body, object);
      const character = { body, collider, controller, velocity: new Vector3(), grounded: false,
        // Set velocity in onStep; forjia's gravity is not applied to a kinematic body.
        move(dt) {
          const want = { x: this.velocity.x * dt, y: this.velocity.y * dt, z: this.velocity.z * dt };
          controller.computeColliderMovement(collider, want, RAPIER.QueryFilterFlags.EXCLUDE_SENSORS);
          const got = controller.computedMovement();
          this.grounded = controller.computedGrounded();
          if (this.velocity.y > 0 && got.y < want.y * 0.5) this.velocity.y = 0; // hit a ceiling
          const p = body.translation();
          body.setNextKinematicTranslation({ x: p.x + got.x, y: p.y + got.y, z: p.z + got.z });
        } };
      return character;
    },

    // Runs before every fixed step with dt = 1/60: put movement and forces here, not in update().
    onStep(callback) {
      steppers.add(callback);
      return () => steppers.delete(callback);
    },

    // First thing hit in the physics world: ground checks, line of sight, simple shots.
    cast(origin, direction, distance, ignoreBody) {
      const hit = world.castRay(new RAPIER.Ray(origin, direction), distance, true,
        RAPIER.QueryFilterFlags.EXCLUDE_SENSORS, undefined, undefined, ignoreBody);
      return hit && { distance: hit.timeOfImpact, object: owners.get(hit.collider.handle) };
    },

    // Call once per frame, with the dt of the script's update.
    update(dt) {
      pending = Math.min(pending + dt, STEP * MAX_STEPS);
      // The small margin keeps a fixed 1/60 s frame at exactly one step.
      while (pending >= STEP - 1e-6) {
        for (const callback of steppers) callback(STEP);
        for (const item of linked) {
          item.from.copy(item.to);
          item.fromTurn.copy(item.toTurn);
        }
        world.step(events);
        for (const item of linked) {
          item.to.copy(item.body.translation());
          item.toTurn.copy(item.body.rotation());
        }
        events.drainCollisionEvents((a, b, entered) => {
          triggers.get(a)?.(owners.get(b), entered);
          triggers.get(b)?.(owners.get(a), entered);
        });
        pending = Math.max(0, pending - STEP);
      }
      const blend = Math.min(pending / STEP, 1);
      for (const { object, from, to, fromTurn, toTurn } of linked) {
        object.position.lerpVectors(from, to, blend);
        object.quaternion.slerpQuaternions(fromTurn, toTurn, blend);
      }
    },

    // Moves a body at once, with no smear between the old and the new place (respawn, teleport).
    teleport(body, position) {
      body.setTranslation(position, true);
      if (body.isDynamic()) {
        body.setLinvel({ x: 0, y: 0, z: 0 }, true);
        body.setAngvel({ x: 0, y: 0, z: 0 }, true);
      }
      const item = linked.find((entry) => entry.body === body);
      if (item) for (const place of [item.from, item.to]) place.copy(position);
    },

    remove(body) {
      for (let i = 0; i < body.numColliders(); i += 1) owners.delete(body.collider(i).handle);
      const at = linked.findIndex((entry) => entry.body === body);
      if (at >= 0) linked.splice(at, 1);
      world.removeRigidBody(body);
    },

    dispose() {
      steppers.clear();
      events.free();
      world.free();
    },
  };
  return physics;
}

// Exact hits on what the player sees (bullet marks, clicking a small part), fast on meshes with
// many triangles. Static meshes only: a skinned mesh is hit in its rest pose.
export function enablePicking(root) {
  root.traverse((mesh) => {
    if (!mesh.isMesh || mesh.isSkinnedMesh) return;
    mesh.geometry.boundsTree ??= new MeshBVH(mesh.geometry);
    mesh.raycast = acceleratedRaycast;
  });
  const ray = new Raycaster();
  ray.firstHitOnly = true;
  return (origin, direction, distance = Infinity) => {
    ray.set(origin, direction);
    ray.far = distance;
    return ray.intersectObject(root, true)[0] || null;
  };
}
