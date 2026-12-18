---
name: music-production
description: >
  Produces game music files with open tools: composing in LMMS, rendering full tracks and
  stems from the command line, sample-accurate loops at the right tempo length, export formats
  and loudness for delivery, and a check script that catches clicks at the loop seam, render
  tails and drifting lengths. Use when the user asks for a soundtrack, a menu or level theme,
  "make a loop", stems or "the music clicks when it repeats". Not for designing how music reacts
  to gameplay (use adaptive-music) or the game's overall mix (use audio-mix).
---

# Music production

Deliver music as files the game can use directly: full tracks and stems rendered from LMMS
project files kept in the repository, loops whose length is an exact number of bars, no click
at the seam, consistent loudness, and the loop points written down for the engine.

## When to use

- Writing or arranging a menu theme, level music, combat or ambient tracks.
- Rendering stems for vertical layering, or segments for horizontal re-sequencing, that
  `adaptive-music` planned.
- Fixing loops that click, drift or have a gap; converting and delivering music files.

**Not this skill:** the interactive music design, cue sheet and transition rules
(`adaptive-music`), mixing the whole game (`audio-mix`), sound effects (`audio-sfx`), engine
import and streaming (`audio-to-engine`).

## Inputs

- The music brief or cue sheet from `adaptive-music` (cues, mood, tempo, length, layers,
  transitions). Without one, read `.forjia/decisions.json`, ask the open cards in Decision points
  plus one or two reference tracks, then decide the rest.
- `game.yaml`: `game.genre`, `game.art_style` (chiptune, orchestral, synth), `targets`.
- LMMS on the machine (`forjia env detect`); exit 3 → `tool-setup`.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| What style of music? | Match the art style: chiptune for pixel art, orchestral or synth for others (consistent) / Chiptune (like *Shovel Knight*) / Orchestral / Synth and electronic | *Always*, before step 1, when the brief does not say; render a short sketch in LMMS to play with the card |
| What energy should this piece have? | Steady, mid tempo (fits exploration) / Calm and slow / Fast and driving (combat, chases) | Before step 1, for each cue the brief leaves open |
| How long before the music repeats? | Shorter loop (less to compose, repeats sooner) / longer loop (repeats less often, more composing) | Before step 1, when the brief gives no length |

## Workflow

1. **Fix tempo, metre and length per cue** before writing, from the style, energy and length cards:
   e.g. 120 BPM, 4/4, 16 bars = 32 s. Lengths in whole bars make loops and transitions land on the
   beat.
2. **Compose in LMMS** (`music/src/<cue>.mmp`): one track per instrument; name tracks for
   their stem group (`drums`, `bass`, `harmony`, `melody`, `fx`). The agent can write and edit
   the `.mmp` XML for patterns and notes; the user listens and steers. Guidance:
   [LMMS guide](references/lmms-guide.md).
3. **Loop-ready arrangement**: the last bar leads into the first; reverb and delay tails that
   should continue across the seam are written into the start of the loop (the "tail wrap").
4. **Render the full mix.** `lmms render music/src/level1.mmp -f wav -o music/render/level1_loop.wav -l -s 48000`
   (`-l` stops exactly at the song end, no tail).
5. **Render stems** when layering: `lmms rendertracks music/src/level1.mmp -f wav -o music/render/level1_stems/ -l -s 48000`
   (the output folder must exist). Every stem has the same length as the full mix.
6. **Check every loop and stem.**
   `python skills/music-production/scripts/loop_check.py music/render/level1_loop.wav --bpm 120 --bars 16`.
   Fix seam jumps (crossfade end into start, cut on zero crossings) and length errors (song
   end marker on the bar line), then render again.
7. **Loudness for delivery.** `forjia audio normalize music/render/level1_loop.wav --target -18 --peak -1 --out music/level1_loop.wav --no-trim`
   (never trim loops: silence at the start is part of the timing). Stems are not normalised
   individually: apply one gain to all stems of a cue so their balance stays.
8. **Encode** for the engine: OGG Vorbis for music (`ffmpeg -i in.wav -c:a libvorbis -q:a 6 out.ogg`),
   then run `loop_check.py` again on the OGG (encoders can add padding).
9. **Write loop data** into the cue sheet: BPM, bars, beats per bar, loop length in samples
   (from `loop_check.py`), intro length if the loop starts after an intro. Hand off to
   `audio-to-engine` and `adaptive-music`; then `verify` by listening in the game.

## Defaults

| Item | Default | Source |
|---|---|---|
| Sample rate / depth for renders | 48 kHz, 16-bit WAV masters | common practice for games; LMMS `-s` accepts 44100–192000 |
| Delivery format | OGG Vorbis q6 (≈ 190 kbit/s) for music | common practice; Godot recommends Ogg Vorbis for music |
| Music level (per file) | −18 LUFS integrated, −1 dBTP before the game mix | common practice; the game's mix target is set in `audio-mix` |
| Loop length | Whole bars; ±2 ms of the tempo grid | `loop_check.py` |
| Cue length | Exploration 1–3 min loop; combat 1–2 min; menu 1–2 min | common practice |
| Stems | 3–5 per cue (drums, bass, harmony, melody, fx) | common practice; match `adaptive-music` layers |
| Tails | Wrapped into the loop start, not rendered after the end | common practice |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | One looping track (or a CC0/licensed track); `loop_check.py` once. |
| indie | A cue per area plus menu and combat; LMMS projects in the repo; loops checked; stems for one or two layered cues. |
| aa | Full cue sheet, stems for every adaptive cue, stingers and transitions rendered per key, live instruments recorded where needed, music review in context. |
| aaa | Composer and orchestration pipeline, middleware integration (beat-synced transitions), per-platform encodes, licensing and publishing paperwork, music director review. |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Seamless loop, right length | `loop_check.py FILE --bpm B --bars N` | exit 0 |
| Stems aligned | `loop_check.py` on each stem | same `samples` value for all stems of a cue |
| Delivery loudness | `forjia audio report music/*.ogg` | within ±1 LU of −18 LUFS per file (stems excepted) |
| Encoded file still seamless | `loop_check.py FILE.ogg ...` | exit 0 |
| In game | play the level past two loop repetitions | no click, gap or drift (user confirms) |

## Gotchas

- **Gap when the music repeats** → render tail of reverb or silence after the song end → render
  with `-l`; `loop_check.py` reports trailing silence.
- **Click at the loop point** → waveform jumps at the seam → crossfade or cut on zero
  crossings; seam jump over 0.05 of full scale fails the check.
- **Loop drifts against the beat** → song end not on a bar line, or tempo with long decimals →
  set the end marker on a bar; keep tempos whole numbers.
- **OGG loop has a tiny gap** → encoder or engine adds priming samples → check the OGG with
  `loop_check.py`; set the loop in the engine by samples; for Godot set Loop on import.
- **Stems drift apart** → rendered with different lengths or start offsets → render all stems
  with `rendertracks` in one run.
- **Trimming silence from a loop** breaks the timing → always `--no-trim` on music.
- **Open question "what music do you want?"** → a non-expert stalls → ask the style card with a
  short sketch and example games, plus "Other".
- **Renders differ between machines** → missing samples, SoundFonts or VST plug-ins → use LMMS's
  built-in instruments and project-relative sample paths; keep samples in the repository.

## Explain to the user

"I wrote the music in LMMS, a free music program, and rendered it so it loops perfectly: a
checker confirmed there is no click or gap where it repeats and that it stays in time. I also
rendered separate layers so the game can add drums or melody as things get tense."

## Resources

- [LMMS guide](references/lmms-guide.md): read at steps 2–5 (project structure, editing `.mmp`,
  instruments, render commands, version differences).
- `scripts/loop_check.py`: seam, length against tempo, tail silence, clipping; reads WAV, and
  OGG/other formats through ffmpeg.

## Related skills

- `adaptive-music`: cue sheet, layers, transitions, stingers.
- `audio-mix`: music level against dialogue and effects, ducking.
- `audio-to-engine`: streaming, loop points and formats in each engine.
- `audio-sfx`: ambience loops use the same check.
- `decision-cards`: how every question here is asked.

## Sources

- LMMS command line (`render`, `rendertracks`, `-f`, `-o`, `-l`, `-s`, `-b`): https://manpages.opensuse.org/Tumbleweed/lmms/lmms.1.en.html
  (1.3 development: wav, flac, ogg, mp3) and https://manpages.ubuntu.com/manpages/jammy/man1/lmms.1.html (1.2.2: wav, ogg, mp3)
- LMMS documentation: https://docs.lmms.io/
- Godot audio import (Ogg Vorbis for music, loop and loop offset): https://docs.godotengine.org/en/stable/tutorials/assets_pipeline/importing_audio_samples.html
- EBU R 128 loudness: https://tech.ebu.ch/publications/r128
- Last verified: 2026-12.
