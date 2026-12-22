// Paths for enemies and allies in a 3D level (Recast navigation mesh). Copy to src/lib/nav-map.js.
// npm install recast-navigation@~0.44.0 @recast-navigation/three@~0.44.0
import { NavMeshQuery, init } from 'recast-navigation';
import { threeToSoloNavMesh } from '@recast-navigation/three';
import { Vector3 } from 'three';

// `root` holds the static level. radius, height, climb and slope describe who walks, in metres
// and degrees: use the largest walker, or build one map per size.
export async function createNavMap(root, { radius = 0.4, height = 1.8, climb = 0.35, slope = 50,
  cell = 0.15 } = {}) {
  await init();
  const meshes = [];
  root.updateWorldMatrix(true, true);
  root.traverse((mesh) => { if (mesh.isMesh) meshes.push(mesh); });
  // Recast counts sizes in cells, not metres.
  const { success, navMesh, error } = threeToSoloNavMesh(meshes, {
    cs: cell, ch: cell / 2, walkableRadius: Math.ceil(radius / cell),
    walkableHeight: Math.ceil(height / (cell / 2)), walkableClimb: Math.floor(climb / (cell / 2)),
    walkableSlopeAngle: slope,
  });
  if (!success) throw new Error(`No navigation mesh: ${error}`);
  const query = new NavMeshQuery(navMesh);
  return {
    navMesh,
    // Corners to walk through, start and end included; [] when there is no complete way.
    path(from, to) {
      const { success: found, path } = query.computePath(from, to);
      if (!found || !path.length) return [];
      const points = path.map((p) => new Vector3(p.x, p.y, p.z));
      const end = points[points.length - 1];
      return Math.hypot(end.x - to.x, end.z - to.z) <= radius * 2 ? points : [];
    },
    dispose() {
      query.destroy();
      navMesh.destroy();
    },
  };
}
