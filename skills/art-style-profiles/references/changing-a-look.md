# Changing a look that exists

A new look can pass every check of the skill and still lose what the person liked. When they have
already seen scenes of the game, the look it has now is the one to beat. No second scene changes
before the commit, the two captures of the same view and the answer in `.forjia/decisions.json` exist.

1. **Keep a way back.** Commit the playable game, tag it (`git tag forjia/look-<n>`) and make the new
   look on a branch of its own, which holds nothing else.
2. **Capture what it has.** The same scene, camera and resolution that the new look will use, and
   one more scene. Name in one line each what the person has praised, from the chat and
   `.forjia/decisions.json`; those traits stay unless they say otherwise.
3. **Read how far they want to go.** "Polish it", "more detail" and "improve the art" keep the
   family, the palette and the proportions. Only words about another look ask for another look; in
   doubt, the smaller change.
4. **Change one scene, in the game.** Playable, not a mock-up, and nothing else in the same change:
   no new rules, room sizes or camera, or nobody can tell what they liked.
5. **Show both captures side by side and ask the card** (`gamedev-router`, Decision points, "The
   game already has a look"). In guided work wait for the answer: meanwhile work, on the main line,
   on something that does not depend on the look, never on the other scenes. Silence is not a yes.
   In a one-shot or phased run ask nothing: a fresh reviewer compares the two against the brief, and
   the look it has now wins a tie.
6. **Record the answer on the main line** (`decision-cards`), also a no; the second time the question
   is asked, with `"reopen": true`.
   - After a yes, merge the branch and write the new look in `docs/art-direction.md`, the style bible
     and `style_family`, before the second scene: the later tasks and checks read it there.
   - After a no, leave the branch unmerged. Never reset the main line to the tag: it would erase the
     answer and the other work. Ask what they miss from the look they had before you draw another one.

Two looks refused in a row: stop proposing new ones, and improve the one they had one trait at a time
(common practice).
