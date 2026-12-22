# Sources of game-math

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- lisyarus, "Exponential smoothing" (the formula and useful rates):
  https://lisyarus.github.io/blog/posts/exponential-smoothing.html
- The shot equation is Newton's motion under constant acceleration; the step term comes from
  summing semi-implicit Euler steps, and the script checks it by flying each shot.
- Last verified: 2026-12-22. `aim.gd`, the angle functions, `looking_at` and `sample_baked` were
  run on Godot 4.7.2 headless; `damp`, `lookAt` and `getPointAt` on three.js r188. The Unity and
  Unreal names come from their API and were not run.
