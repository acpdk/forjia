# Engine integration

Contents: the shape every integration follows; Godot with NobodyWho; Unity with LLMUnity; other
engines with llama.cpp; grammars; speech at runtime; licences to ship.

## The shape every integration follows

1. Load the model on a worker, never on the main thread, after the hardware gate passes.
2. One request at a time per speaker; drop a new request if one is running for that speaker.
3. Reset the context between unrelated requests so earlier text does not leak in.
4. Constrain the reply with a grammar, cap its tokens, and start a timer (3 s by default).
5. On timeout, error, empty reply or filter miss, show the written fallback line.
6. Unload the model when the player turns the feature off.
7. Show the reply as it comes or the fallback line. A second step that rewrites it to push the player to a
   goal, or a model that rewrites the story by how engaged the player is, are near patents in force
   (`patent-check`, `references/techniques.md`).

## Godot: NobodyWho

- An EUPL-1.2 plugin over llama.cpp; v13.0.0 (October 2026) needs Godot 4.5 or later (Godot
  Asset Store page). EUPL-1.2 is a copyleft licence: check what it asks of a sold game before
  release, and ship its licence text.
- Nodes: a `NobodyWhoModel` with `model_path` set to the `.gguf` file, and a `NobodyWhoChat`
  with `model_node` pointing at it, a `system_prompt`, then `start_worker()`; `say(...)` sends
  text and the `response_finished` signal returns the reply (structured output page).
- Grammar: `chat.sampler.set_preset_grammar(grammar)` or a `NobodyWhoSampler` with
  `use_grammar = true` and `gbnf_grammar` set. Non-terminal names use lowercase letters and
  dashes only; long repetition ranges such as `word{10,20}` are slow (structured output page).
- Call `reset_context()` before each unrelated request.

## Unity: LLMUnity

- Apache-2.0 package over llama.cpp; runs on CPU or on NVIDIA, AMD and Apple Metal GPUs; also
  offers embeddings and a RAG search (its README). Keep GPU layers at 0 by default for the reasons
  in the hardware reference.
- It can also target mobile and VR, but this skill leaves those out.

## Other engines: llama.cpp

- Link the library, or start `llama-server` as a child process bound to localhost and talk to it
  over HTTP; the process is easy to kill and restart if it hangs.
- Pass two threads and zero GPU layers; measure with `llama-bench -t 2 -ngl 0` as in the
  workflow.
- Grammars: llama.cpp accepts GBNF grammars; keep them small.

## Grammars

Ask for the smallest shape that works. A choice from a list the code supplies is safest:

```text
root ::= "greet" | "warn" | "joke" | "ignore"
```

Free text with a length cap:

```text
root ::= line
line ::= [A-Za-z0-9 ,.!?'-]+
```

Pair every grammar with a token cap in the feature sheet; the grammar limits shape, the cap
limits time.

## Speech at runtime

Leave it out; make voices during development with `voice-and-dialogue-audio` instead:

- Piper's maintained engine is GPL-3.0-or-later; shipping it inside the game brings GPL duties.
- Kokoro-82M weights are Apache-2.0, but its Spanish and other non-English voices fall back to
  espeak-ng, which is GPL, and need the Python stack.
- Chatterbox is a 0.5B model whose examples run on a CUDA GPU; too heavy beside a game.
- Any speech recogniser adds a microphone permission, a second model and latency for one
  feature; use buttons or typed text.

## Licences to ship

- The model's licence file and any notice it requires, next to the model.
- The integration library's licence (EUPL-1.2, Apache-2.0 or MIT) in the credits.
- The live-generated AI disclosure and its guardrails (Steamworks Content Survey).

## Sources

- NobodyWho Godot Asset Store page (EUPL-1.2, v13.0.0, Godot 4.5+):
  https://store.godotengine.org/asset/nobodywho/nobodywho/
- NobodyWho structured output: https://nobodywho-ooo.github.io/nobodywho/godot/chat/structured-output/
- LLMUnity README (Apache-2.0, GPU backends, RAG): https://github.com/undreamai/LLMUnity
- llama-bench options: https://www.mintlify.com/ggml-org/llama.cpp/api/tools/llama-bench
- Piper licensing: https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md
- Kokoro-82M (Apache-2.0, espeak-ng fallback for Spanish): https://huggingface.co/hexgrad/Kokoro-82M,
  https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
- Chatterbox README: https://huggingface.co/ResembleAI/chatterbox/blob/main/README.md
- Steamworks Content Survey: https://partner.steamgames.com/doc/gettingstarted/contentsurvey
- Last verified: 2026-12-18.
