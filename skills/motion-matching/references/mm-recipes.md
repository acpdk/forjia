# Motion matching recipes

Contents: Unreal setup, building a matcher, feature normalisation, trajectory prediction,
inertialization, search acceleration.

## Unreal (Pose Search plugin)

1. Enable the Pose Search plugin (Animation section) and restart.
2. Create a Pose Search Schema: channels for Pose (feet, pelvis positions and velocities) and
   Trajectory (sample times, for example -0.33, 0.33, 0.67, 1.0 s); keep channels few.
3. Create a Pose Search Database with the schema and the locomotion clips (root motion
   enabled); set mirroring and the search mode (Brute Force, or PCAKDTree for large databases).
4. Add the Character Trajectory component to the character Blueprint; in the Animation
   Blueprint use the Motion Matching node fed by a Pose History node with Generate Trajectory.
5. Debug with the Rewind Debugger and the pose search debugger to see the chosen pose and
   costs.

## Building a matcher (Unity, Godot, own engine)

Unity and Godot have no built-in motion matching. Steps:

1. Offline: for each frame of each clip (and its mirror), compute the feature vector in
   character space; store a flat float array plus (clip, frame) per row.
2. Compute mean and standard deviation per feature group; store normalised features.
3. Runtime: each search, build the query from the current pose and the predicted trajectory,
   normalise with the same statistics, apply weights, find the nearest row.
4. If the best row is not the current clip within a few frames, jump to it with
   inertialization.
5. Play the clip by sampling it yourself (Unity Playables API, Godot `Animation` sampling via
   `AnimationPlayer.seek` on a blend, or own sampler).

## Feature normalisation

`f_norm = (f - mean_group) / std_group * weight_group`. Normalise per group (all foot
positions share one std) so units do not dominate.

## Trajectory prediction

```text
desired_vel = stick * max_speed (in camera space)
vel = spring(vel, desired_vel, halflife = 0.2 s)   # critically damped
for t in (0.33, 0.67, 1.0): position(t), facing(t) from the closed-form spring
```

Holden's spring-damper closed forms give exact future positions without stepping.

## Inertialization

On a switch: offset = old_pose - new_pose (per bone, rotations as axis-angle), velocity
offset likewise. Each frame decay the offset with a critically damped spring (half-life about
0.1 s) and add it to the new animation. Costs one pose of memory; no second clip is evaluated.

## Search acceleration

| Method | When |
|---|---|
| Brute force with SIMD | Up to tens of thousands of poses |
| AABB or bounding-volume tree over rows | Large databases, exact results |
| KD-tree on PCA-reduced features | Very large; approximate |
| Learned motion matching | Memory-bound platforms (networks replace the database) |
