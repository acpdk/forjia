# Sources of inverse-kinematics

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Godot, "Inverse kinematics returns to Godot 4.6" (IKModifier3D, TwoBoneIK3D, FABRIK3D,
  CCDIK3D, JacobianIK3D, SplineIK3D): https://godotengine.org/article/inverse-kinematics-returns-to-godot-4-6/
- Unity Animation Rigging package manual (Two Bone IK, Multi-Aim, Rig Builder).
- Unreal Engine documentation, "Control Rig", "IK Rig" and the Two Bone IK and Leg IK
  Animation Blueprint nodes.
- Andreas Aristidou and Joan Lasenby, "FABRIK: A fast, iterative solver for the Inverse
  Kinematics problem", Graphical Models 73(5), 2011.
- Last verified: 2026-12-19 against Godot 4.6 release notes. `ik_check.py` is tested on
  fixtures.
