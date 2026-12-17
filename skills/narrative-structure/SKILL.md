---
name: narrative-structure
description: >
  Chooses and builds the branching shape of a story using Sam Kabo Ashwell's standard patterns
  (time cave, gauntlet, branch and bottleneck, quest, open map, sorting hat, floating modules,
  loop and grow), priced by writing cost and scope, and verifies the story graph has no
  unreachable nodes or dead ends. Use for choices that matter, routes, story branches or a
  choice-based game. Not for writing the lines (use dialogue-writing), the endings themselves
  (use endings) or Ink/Yarn code (use dialogue-systems).
---

# Narrative structure

Delivers a story graph (`story-graph.json`) in a branching pattern the project can afford, plus a
note explaining the choice. The graph is the contract between writers, designers and the
implementation: every node is a scene or beat, every edge a way to get there, endings are marked,
and `forjia review narrative-graph` proves every node is reachable and none is a trap.

## When to use

- The user wants choices that matter, multiple routes, branching dialogue or a choice-based game.
- A branching story already exists and players get stuck, miss content or hit dead ends.
- Budget planning: "how many scenes will this story need?".

**Not this skill:** the world and themes (`worldbuilding-and-story`), how endings are planned and
delivered (`endings`), writing lines (`dialogue-writing`), quest chains in an open world
(`quest-design`), Ink/Yarn/JSON runtime (`dialogue-systems`), VN reader features (`visual-novel`).

## Inputs

1. `game.yaml` (`scope`, `genre`, `milestone`) and the story bible from `worldbuilding-and-story`.
2. Ask the user only:
   - how much the player's choices should change the story: "flavour", "the route" or "the
     world and the ending";
   - whether players should replay to see other branches.
3. Decide the pattern yourself from the table below and say why in one sentence.

## Workflow

1. **Estimate the budget.** Count scenes the team can write and implement: a scene is one node
   with its lines, art and logic. Use the scope table; if the user gave a word or time budget,
   convert it with their pace.
2. **Pick a pattern** from the table in `references/patterns.md`. Default by ambition and scope:
   - flavour choices, small budget → **gauntlet** or **branch and bottleneck**;
   - route choices, medium budget → **branch and bottleneck** with state, or **sorting hat**;
   - world-changing choices, large budget → **quest** or **open map** with heavy state;
   - systemic or sandbox games → **floating modules** (quality-based narrative);
   - time loops, roguelikes, daily routines → **loop and grow**;
   - short, replayable, surreal → **time cave**.
3. **Sketch the graph** from `assets/story-graph.json`: nodes with `id`, `ending: true` on
   endings, `sets` for flags a node records and `requires` for flags needed to enter it. Edges
   are `[from, to]`. Name nodes `act_scene_purpose` (common practice) so the graph reads as an
   outline.
4. **Count cost.** Total nodes, nodes per playthrough, and the ratio. A ratio below about one
   half means most content is seen only on replays; keep it only if replay is a goal (common
   practice).
5. **Run the gate**: `forjia review narrative-graph story-graph.json`. Fix every unreachable node,
   dead end and loop with no way out.
6. **Track state deliberately.** Every flag that a later node reads must be set by an earlier
   node; prefer a few meaningful flags over many. Hand flag logic to `dialogue-systems` for
   implementation.
7. **Hand off** endings to `endings` (run its flag check on the same file), lines to
   `dialogue-writing`, and the runtime to `dialogue-systems` or `visual-novel`.

## Defaults

| Decision | Default | Source |
|---|---|---|
| Pattern for a first project | Branch and bottleneck: branches rejoin at shared events, state carries the differences | Ashwell; manageable plot while choices still shape the character |
| Pattern with the lowest authoring cost | Gauntlet | Ashwell calls it perhaps the easiest structure to author |
| Patterns that need a large amount of content | Quest, open map, floating modules | Ashwell: minimum size is relatively large; floating modules collapse into linear without a lot of content |
| Choices per scene | 2–3 options | Common practice: more options multiply writing cost and slow reading |
| Meaningful choice | Every choice either changes state, changes the next node, or is labelled as flavour | Common practice |
| Graph format | JSON with `start`, `nodes`, `edges`, readable by `forjia review narrative-graph`; compiled Ink JSON also works | Forjia toolkit |

## Depth by scope

| Scope | Pattern ceiling | Graph |
|---|---|---|
| jam | Gauntlet or a tiny time cave | ≤ 15 nodes, ≤ 2 endings |
| indie | Branch and bottleneck, sorting hat, loop and grow | Graph per act; flags listed in one table |
| aa | Quest or open map with state; combinations of patterns | Graph per act and per major branch; writers own subgraphs; second reviewer |
| aaa | Any, including floating modules / quality-based narrative | Graph generated from the script tool and checked in CI on every change |

## Review gate

- **Graph integrity** (always): `forjia review narrative-graph story-graph.json` (or the compiled
  Ink `.json`). Pass: `"ok": true`, every node reachable from the start, no node without an exit
  that is not an ending, no loop without a way out, at least one ending.
- **Endings tied to choices** (when there is more than one ending): run the `endings` skill's
  check on the same file.
- **Coverage** (aa/aaa): the graph is regenerated from the shipping script and the gate runs in
  CI; a failing graph blocks the merge.

## Gotchas

- Choices multiply into an unwritable tree → time cave by accident → add bottlenecks every 2–3
  choices and carry differences as flags.
- A choice that changes nothing feels like a lie → players notice on the second playthrough →
  echo it later (a line, a prop, a flag check) or label it as flavour.
- Flag read but never set → branch is unreachable → the `endings` check reports it; set it or
  delete the branch.
- One giant graph file edited by several writers → merge conflicts → split by act or chapter and
  check each file.
- Ink graph checked from source → the gate needs compiled JSON → compile with inklecate first.
- Open map without state → the player can wander forever → give the map a goal and an ending
  node; the gate reports loops with no way out.

## Explain to the user

"I chose a story shape your budget can carry: choices split the story and then meet again at key
moments, and what you chose is remembered so it matters later. I ran a check that walks every
path, so no player can get stuck or miss an ending by accident."

## Resources

- `assets/story-graph.json`: starter graph (branch and bottleneck with two endings).
- `references/patterns.md`: read when choosing or combining patterns; it lists each pattern with
  cost, agency and the games that used it.

## Related skills

- `worldbuilding-and-story`: premise, themes and the bible this graph realises.
- `endings`: planning endings and the flag check.
- `quest-design`: quest-shaped content inside a larger game.
- `dialogue-writing`: the lines inside each node.
- `dialogue-systems`: Ink, Yarn or JSON runtime for the graph.
- `visual-novel`: reader features for choice-driven stories.

## Sources

- Sam Kabo Ashwell, "Standard Patterns in Choice-Based Games" (2015), mirrored at
  https://www.ifwiki.org/Standard_Patterns_in_Choice-Based_Games
- Last verified: 2026-12-17.
