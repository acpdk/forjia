# Hardware budget for a local model

Contents: the median Steam PC; how much is left beside the game; model sizes and CPU speeds;
picking the model; machines to leave out; sources.

## The median Steam PC (November 2026 survey)

| Part | Most common | Also common | Low tail still present |
|---|---|---|---|
| System RAM | 16 GB, 41.39% | 32 GB, 37.38% | 8 GB, 7.26% |
| CPU physical cores | 8, 29.00% | 6, 27.13% | 4, 12.14% |
| GPU VRAM | 8 GB, 35.01% | 12 GB, 20.81%; 16 GB, 17.07% | not reported per size below 8 GB |
| GPU models | RTX 5070 3.91%, RTX 3060 3.74%, RTX 4060 Laptop 3.61% | RTX 4060, RTX 3050, RTX 5060 | laptop chips about 14% of the list |
| OS | Windows 11 73.17% | Windows 10 20.28% | Linux 4.18% |

Treat the VRAM table with care: in November 2026 it moved by 8–9 points in one month while the
card list barely moved, and Valve fixed a VRAM reporting bug earlier in 2026. Size budgets from
the card list (8 GB cards lead it) rather than from one month's VRAM table.

## How much is left beside the game

- **RAM.** A 16 GB machine runs the OS, a browser or launcher and the game; plan for the model
  to have 1.5 GB at most (common practice).
- **CPU.** A 6-core machine runs the game's main, render and audio threads; two threads for the
  model leave the rest to the game (common practice). On 4 cores the model competes with the
  game, so the minimum to enable is 6 cores.
- **VRAM.** The most common card has 8 GB and the game's textures and buffers already use most
  of it; offloading layers there causes spills and frame spikes. Keep the model on the CPU unless
  the game measures free VRAM at start-up (common practice).

## Model sizes and CPU speeds

Measured with Ollama on an older Intel i5 laptop, CPU only, Q4_K_M (It's FOSS):

| Model | File | Generated tokens/s | A 40-token bark takes |
|---|---|---|---|
| Qwen 3 0.6B | ~500 MB | ~34–36 | ~1.2 s |
| TinyLlama 1.1B | ~638 MB | ~25–28 | ~1.5 s |
| Gemma 3 1B | ~815 MB | ~18.6 | ~2.2 s |
| Granite 4 3B | ~2 GB | ~8.5–9 | ~4.6 s |
| Phi 4 Mini 3.8B | ~2.5 GB | ~6.9 | ~5.8 s |
| 7–8B models | 4–6 GB | ~3–4 | 10 s or more |

These ran with every thread free; with two threads beside a running game expect less, which is
why the gate measures with `-t 2`. NobodyWho's rule of thumb for memory is parameters times bits
per weight (2B at Q4 is about 1 GB) and it suggests Q4 or Q5 as usable.

## Picking the model

1. Start with a 0.6–1B instruction-tuned GGUF at Q4_K_M.
2. Read its licence file before testing: Apache-2.0 or MIT weights are simplest; custom licences
   (for example Gemma's terms or the Llama community licence) add use policies and notices that
   ship with the game. Record the licence in the feature sheet.
3. Run the feature sheet's examples in every game language; 1B models are weakest outside
   English, so a language that fails keeps written lines.
4. Go to 3–4B only when 1B fails the examples and the person accepts 32 GB RAM and 8 cores as the
   minimum to enable it, which drops most of the 16 GB group.

## Machines to leave out

- **Web builds:** the model would be a 0.5–1 GB download per visit and runs far slower in a
  browser (common practice).
- **Phones and tablets:** memory, heat and battery (common practice).
- **Steam Deck-class handhelds and Switch-class consoles:** 4 cores shared with the game
  (common practice).

## Sources

- TechPowerUp, Steam survey November 2026 (RAM, OS, top GPU):
  https://www.techpowerup.com/355460/steam-hardware-survey-rtx-5070-retakes-top-spot-as-linux-keeps-climbing
- The FPS Review, November 2026 (GPU list, VRAM shares, 8-core share and its doubts on VRAM):
  https://www.thefpsreview.com/2026/12/02/november-steam-survey-the-rtx-5070-breaks-the-tie-and-this-time-simplified-chinese-cant-take-the-credit/
- Wccftech, VRAM shares November 2026:
  https://wccftech.com/steam-records-a-big-jump-in-8-gb-and-12-gb-gpu-share/
- BudgetLoadout, RAM 8 GB share, core shares, laptop chip tally: https://budgetloadout.com/?p=9632
- Tom's Hardware, Valve's VRAM reporting fix (February 2026):
  https://www.tomshardware.com/video-games/pc-gaming/valve-says-it-misreported-vram-capacity-on-some-graphics-cards-in-steam-hardware-surveys-latest-data-depicting-30-percent-adoption-of-8gb-gpus-now-foggy
- It's FOSS, CPU-only model tests: https://itsfoss.com/testing-local-llms-without-gpu
- NobodyWho model selection: https://nobodywho-ooo.github.io/nobodywho/model-selection/
- Last verified: 2026-12-18. Re-read the survey before release; the shares move every month.
