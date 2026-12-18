---
name: local-ai-runtime
description: >
  Decides whether a game should run a small local language model while it plays, and if so
  builds it safely: PC only, opt-in, a 1B-class quantised model on the CPU within a budget set
  from the Steam Hardware Survey, flavour text only, a written fallback for every line, a
  separate download and the store disclosure. Use for "AI NPCs", "LLM in the game", llama.cpp,
  NobodyWho, LLMUnity or runtime TTS. Not for AI voices made during development (use
  voice-and-dialogue-audio) or enemy decision logic (use game-ai).
---

# Local AI inside the game

Deliver either a recorded "no" (the usual answer, with written variants instead) or a local model
feature that the median Steam PC runs beside the game without dropping frames: a feature sheet
saying what the model may and may not write, a 1B-class model on the CPU with two threads, a
written fallback for every request, a setting that turns it off, a model that downloads apart from
the game, a benchmark on a minimum-spec profile that passes `scripts/check_ai_bench.py`, and the
live-generated AI disclosure for the store.

## When to use

- The person wants NPCs that answer free text, rumours or barks that vary, or generated flavour.
- Someone proposes llama.cpp, NobodyWho (Godot), LLMUnity (Unity) or a model inside the build.
- Someone proposes text-to-speech or speech recognition running while the game plays.
- A build with a model inside is too big, stutters or answers slowly.

**Not this skill:** voices generated during development and shipped as WAV files
(`voice-and-dialogue-audio`); enemy and NPC decisions, pathfinding and perception (`game-ai`,
`ai-behavior-design`); writing the lines the fallback uses (`dialogue-writing`); the conversation
runtime (`dialogue-systems`); frame budgets in general (`performance-budgets`); cloud AI services
(out of scope: they need accounts, keys and a server).

## Inputs

- `game.yaml`: `targets`, `scope`, `languages`, `engine`, `budgets`.
- The design pillars and the dialogue line table, to see which text could vary.
- `.forjia/decisions.json`: read it first; ask only the cards below not recorded there.
- [Hardware budget](references/hardware-budget.md): the median Steam PC and the per-model costs.
- Decide yourself and say what you chose: the model file and quantisation, the thread count, the
  context length, the grammar, the integration library, the folder the model downloads to.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these. Take "No model" unless the
brief asks for local AI by name, and record the choice with `"auto": true`. When the brief asks
for it, take the recommended option of every other row. Any step that waits on the person (a
listen or play test, a second reviewer) is done by a fresh reviewer agent or a bot run instead
(autonomy contract in `game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| Should the game write some text with a local AI while it plays? | No model: written lines with 3–5 variants each (works on every machine, no extra download) / yes, flavour text only, PC only, as an optional extra / yes, and players type free text to characters (slowest, hardest to keep in character, needs a stronger filter) | *Always*, before step 1 |
| How does the model reach players? | separate optional download, the game works without it (keeps the base game small) / bundled in the build (about 0.5–1 GB more for everyone) | before step 5, when a model is used |
| What does the game do on a machine below the minimum? | turn the AI off and use the written lines, with a note in settings / let the player force it on at their own risk | before step 6, when a model is used |

## Workflow

1. **Ask the first card.** If the answer is no, hand the varied lines to `dialogue-writing`
   (3–5 variants per bark, shuffle without repeats) and stop; record the decision.
2. **Check the targets.** Local AI is for Windows, Linux and macOS desktops only. Drop it on web,
   mobile, consoles and handhelds (see Defaults); keep the written lines there.
3. **Write the feature sheet** in `docs/local-ai.md` from
   [the template](assets/local-ai-sheet.md): every request the game makes, its prompt, its
   grammar, its token limit, its written fallback and what the model must never decide.
   Gameplay state (quest flags, damage, prices, rewards, unlocks) stays in code; the model only
   returns text, or picks from a list the code gives it.
4. **Pick the model** from the [hardware budget](references/hardware-budget.md): the smallest
   instruction-tuned GGUF at Q4_K_M whose licence allows commercial redistribution and whose
   output passes the sheet's examples in the game's languages. Start at 1B; go to 3–4B only if
   the person accepts the higher minimum spec in writing.
5. **Integrate** with [engine integration](references/engine-integration.md): one worker thread
   or process, two CPU threads, GPU layers 0 by default, the grammar from the sheet, a timeout
   that falls back to the written line, and a request queue of one per speaker.
6. **Gate by hardware at start-up.** Read RAM and logical cores; below the minimum in Defaults,
   keep the model unloaded and use the written lines. Add the on/off setting with
   `settings-and-options`.
7. **Benchmark the minimum profile.** On the weakest target machine (or a VM limited to 4 cores
   and 8 GB), run
   `llama-bench -m <model>.gguf -t 2 -ngl 0 -p 256 -n 64 -o json > docs/ai-bench.json`, then
   `python scripts/check_ai_bench.py docs/ai-bench.json`. Then play a busy scene with the AI
   on and capture frame times with `performance-budgets`.
8. **Filter and log.** Run every reply through the word filter and length cap in the sheet
   before it shows; on a miss, show the fallback. Log prompt ids, not player text, so the game
   keeps no personal data.
9. **Disclose.** Fill the store's live-generated AI field with what the model writes and the
   guardrails from the sheet (`release-checklist`, `steam-publish`); ship the model's licence
   file and credit it.

## Defaults

| Item | Default | Source |
|---|---|---|
| Who it is for | PC only; the median Steam PC has 16 GB RAM, a 6–8 core CPU and an 8 GB GPU | Steam Hardware Survey, November 2026 (see reference) |
| Minimum to enable | 16 GB RAM and 6 logical cores; else written lines | common practice, from the survey's 16 GB median and 4-core share |
| Model | 1B-class instruction model, GGUF Q4_K_M, about 0.5–0.8 GB | It's FOSS CPU tests; NobodyWho model-selection page |
| Memory for the model | under 1.5 GB of RAM with context | common practice (file size plus a small context) |
| Context | 1,024–2,048 tokens; reset between requests | common practice |
| Threads | 2 CPU threads, so the game keeps its cores | common practice |
| GPU layers | 0; offload only if the game measures spare VRAM at start-up | common practice; 8 GB is the most common VRAM size |
| Speed floor | 10 generated tokens per second on the minimum profile, two threads | common practice; a 40-token line then takes about 4 s |
| Reply length | 40 tokens for a bark, 80 for a line of dialogue | common practice |
| Output shape | a GBNF grammar or a choice from a list the code supplies | llama.cpp and NobodyWho grammar docs |
| Fallback | a written line for every request, shown on timeout (3 s), filter miss or AI off | common practice |
| Download | separate, optional, checked by hash after download | common practice |
| Runtime speech | none: voices are generated during development as WAV files | licences in the integration reference |
| Not supported | web, mobile, Switch-class consoles, Steam Deck-class handhelds (4 cores) | survey and CPU tests; common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | No model. Written variants only. |
| indie | Optional flavour text on PC, 1B model, separate download, written fallback for every line. |
| aa | Same limits; per-language prompt tests; a reviewer reads 200 sampled replies per language before release. |
| aaa | Same limits plus a red-team pass on the filter, a kill switch in a patch, and a legal review of model licences. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Decision recorded | `.forjia/decisions.json` | the first card answered; "no" ends the skill here |
| Feature sheet complete | `docs/local-ai.md` | every request has a prompt, grammar, token cap, fallback and a "never decides" line |
| Speed and size on the minimum profile | `python scripts/check_ai_bench.py docs/ai-bench.json --json` | exit 0: generation at least 10 tokens/s with at most 2 threads and 0 GPU layers, model at most 1,024 MB |
| Frame time with the AI on | `performance-budgets` frame stats of a busy scene, AI on and off | the AI-on run stays inside the frame budget |
| Fallback works | a run with the model file removed | every request shows its written line; no error on screen |
| Store disclosure | the store's AI field and the credits | live-generated content and guardrails described; model licence shipped |

## Gotchas

- **The model decides quest state, damage or prices** → one bad reply breaks a save → code owns
  every rule; the model writes text or picks from a list the code supplies.
- **A 3–4B or 7B model because it "sounds better"** → 2–5 GB more memory and half the speed on
  the median PC → start at 1B and test the sheet's examples first.
- **All CPU threads given to the model** → the game stutters while NPCs talk → two threads.
- **Every layer on the GPU** → textures spill out of an 8 GB card and frame times spike → GPU
  layers 0 unless spare VRAM is measured.
- **Waiting for the reply on the main thread** → the game freezes for seconds → run it on a
  worker and stream or show the fallback.
- **No grammar** → the model breaks format or character → constrain the output with a grammar
  or a list.
- **Model inside the base download** → everyone pays 0.5–1 GB → separate optional download.
- **Runtime TTS with Piper or Kokoro shipped in the game** → GPL code (Piper's engine, espeak-ng)
  inside the build → make voices during development instead.
- **Model chosen without reading its licence** → some open weights forbid commercial use or add
  use restrictions → read the licence file and record it in the sheet.
- **Player text kept in logs** → personal data stored without consent → log prompt ids only.

## Explain to the user

"Most players' computers have 16 GB of memory and an 8 GB graphics card that the game already
uses, so a local AI has to be small, run on two processor threads and never decide anything that
matters. I made it an optional extra that writes flavour text only, with a written line ready
whenever it is slow, off or says something wrong, and I measured it on a weak machine so the game
keeps its frame rate."

## Resources

- [Hardware budget](references/hardware-budget.md): read at steps 2, 4 and 6 for the Steam
  Hardware Survey figures, model sizes and CPU speeds.
- [Engine integration](references/engine-integration.md): read at step 5 for NobodyWho,
  LLMUnity and llama.cpp, licences, grammars and why runtime speech is left out.
- [Feature sheet template](assets/local-ai-sheet.md): copy at step 3 to `docs/local-ai.md`.
- `scripts/check_ai_bench.py`: run at step 7 on `llama-bench -o json` output. `--help`, `--json`,
  `--min-tps`, `--max-threads`, `--max-model-mb`; exit 0 pass, 1 problems, 2 bad input.

## Related skills

- `voice-and-dialogue-audio`: voices made during development, including Kokoro and Chatterbox.
- `dialogue-writing`: the written lines and variants every request falls back to.
- `dialogue-systems`: the conversation runtime that calls the model or the fallback.
- `performance-budgets`: frame-time captures with the AI on and off.
- `settings-and-options`: the on/off setting and the note for machines below the minimum.
- `release-checklist`, `steam-publish`: the live-generated AI disclosure.
- `game-ai`, `ai-behavior-design`: decisions, which never go to the language model.
- `decision-cards`: how every question here is asked.

## Sources

- Steam Hardware Survey, November 2026, as reported by TechPowerUp, The FPS Review, Wccftech and
  BudgetLoadout (links and figures in the hardware reference).
- It's FOSS, CPU-only tests of small models on an Intel i5 laptop:
  https://itsfoss.com/testing-local-llms-without-gpu
- NobodyWho model selection and structured output:
  https://nobodywho-ooo.github.io/nobodywho/model-selection/,
  https://nobodywho-ooo.github.io/nobodywho/godot/chat/structured-output/
- llama-bench options and JSON fields: https://www.mintlify.com/ggml-org/llama.cpp/api/tools/llama-bench
- Steamworks Content Survey (live-generated AI and guardrails):
  https://partner.steamgames.com/doc/gettingstarted/contentsurvey
- Last verified: 2026-12-18 (Steam survey November 2026, NobodyWho v13.0.0, LLMUnity README,
  llama-bench docs, Steamworks Content Survey).
