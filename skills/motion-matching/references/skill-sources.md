# Sources of motion-matching

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Simon Clavet, "Motion Matching and The Road to Next-Gen Animation", GDC 2016.
- Daniel Holden, Oussama Kanoun, Maksym Perepichka, Tiberiu Popa, "Learned Motion Matching",
  ACM SIGGRAPH 2020.
- David Bollo, "Inertialization: High-Performance Animation Transitions in Gears of War",
  GDC 2018.
- Unreal Engine documentation, "Motion Matching in Unreal Engine" (Pose Search plugin, Pose
  Search Schema and Database, Character Trajectory component, root motion requirement,
  Brute Force and PCAKDTree search):
  https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-matching-in-unreal-engine
- Patents near the variants, status read 2026-12-28 on Google Patents, claims not compared:
  https://patents.google.com/patent/US11562523 (local bone phases) and
  https://patents.google.com/patent/US12403400 (periodic autoencoders).
- Last verified: 2026-12-19 against the Unreal Engine 5.9 documentation.
  `mm_database_check.py` is tested on fixtures.
