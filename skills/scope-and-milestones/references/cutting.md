# Cutting scope by pillar

1. List every feature not yet done with: whether the brief or the person asked for it, the pillar it
   serves (or none), its estimated cost (from measured slice costs), and the risk it carries. A
   one-shot run never cuts a feature that was asked for; a guided one only when the person says so.
2. Order: features serving no pillar first, then those serving the lowest pillar, then the most
   expensive per unit of player value.
3. Cut whole features, not quality across the board. A smaller game that meets its pillars is
   better than a bigger one that meets none.
4. Prefer, in order: cut a feature → reduce content count (fewer levels, enemies) → simplify a
   feature → move the date. Never cut tests, saves safety or accessibility basics to save time.
5. Present to the person as a decision card: the question, 2–4 options with consequences in
   player terms, and one recommendation with its reason. Continue with the recommended option
   if it can be undone while they decide.
6. Record every cut in `docs/milestones.md` (feature, reason, pillar) so it is not silently
   rebuilt later, and remove its rows from the asset list (state `cut`).
