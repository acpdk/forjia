// Temporal anti-aliasing for WebGPURenderer, three.js r187, that limits the old colour to the
// lowest and highest colour around the pixel.
//
//   const stable = steadyAntialiasing(colour, depth, velocity, camera); // same inputs as traa()
//
// three.js's own traa() builds that limit from the average and the standard deviation of the
// neighbours. A patent in force describes that step (patent-check, references/techniques.md), so
// this node keeps the camera jitter, the history and the memory of traa() and replaces the step.
// It uses private fields of TRAANode: check it again when three.js is updated.
import { Fn, convertToTexture, float, ivec2, max, texture, uv, vec2, vec4 } from 'three/tsl';
import TRAANode from 'three/addons/tsl/display/TRAANode.js';
import { flickerReduction, sampleCurrentDepth, samplePreviousDepth } from 'three/addons/tsl/utils/TAAUtils.js';

const NEIGHBOURS = [[-1, -1], [0, -1], [1, -1], [-1, 0], [1, 0], [-1, 1], [0, 1], [1, 1]];

export class SteadyAntialiasingNode extends TRAANode {
  static get type() {
    return 'SteadyAntialiasingNode';
  }

  setup(builder) {
    const result = super.setup(builder); // jitter, velocity and render targets
    this._resolveMaterial.colorNode = this._steadyResolve(); // never builds the original shader
    return result;
  }

  _steadyResolve() {
    const history = texture(this._historyRenderTarget.texture);
    return Fn(() => {
      const here = uv();
      const size = vec2(this.beautyNode.size());
      const texel = here.mul(size);

      // Move with the nearest surface around the pixel, so the edges of moving things stay clean.
      const near = sampleCurrentDepth(this.depthNode, texel, this._cameraNearFar);
      const closest = near.get('closestDepth');
      const motion = this.velocityNode.load(near.get('closestPositionTexel')).xy.mul(vec2(0.5, -0.5));
      const before = here.sub(motion);

      const oldDepth = samplePreviousDepth(this._previousDepthNode, before,
        this._previousCameraProjectionMatrixInverse, this._previousCameraWorldMatrix,
        this._cameraWorldMatrixInverse, this._cameraNearFar, this.camera);
      const onScreen = before.greaterThanEqual(0).all().and(before.lessThanEqual(1).all());
      // Something nearer than all of this was here before: its colour must not stay as a trail.
      // The limit below is wider than traa()'s, so this test holds on edges too.
      const uncovered = closest.sub(oldDepth).greaterThan(this.depthThreshold);
      const usable = onScreen.and(uncovered.not());

      const now = this.beautyNode.sample(here).max(0).toVar();
      const lowest = now.toVar();
      const highest = now.toVar();
      for (const [x, y] of NEIGHBOURS) {
        const neighbour = this.beautyNode.offset(ivec2(x, y)).load(texel).max(0).toVar();
        lowest.assign(lowest.min(neighbour));
        highest.assign(highest.max(neighbour));
      }
      const old = history.sample(before).clamp(lowest, highest);

      const speed = motion.mul(size).length().div(this.maxVelocityLength).saturate();
      const weight = usable.select(max(float(0.05), speed), float(1));
      return vec4(flickerReduction(now, old, weight));
    })();
  }
}

export const steadyAntialiasing = (colour, depth, velocity, camera) =>
  new SteadyAntialiasingNode(convertToTexture(colour), depth, velocity, camera);
