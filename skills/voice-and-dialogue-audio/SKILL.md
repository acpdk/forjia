---
name: voice-and-dialogue-audio
description: >
  Produces a game's spoken voice, recorded or synthetic: how much to voice, a line list with ids
  shared by audio, subtitles and translations, casting and direction notes, home or remote
  recording, an open-tool cleanup chain, TTS with consent and store disclosure, invented
  syllable voices for small games, lip sync with Rhubarb, subtitle cues from the files, bark variation and
  localised voice folders. Use for voice acting, VO, barks, "record dialogue", TTS or AI voices,
  lip sync. Not for writing the lines (use dialogue-writing) or the full mix (use audio-mix).
---

# Voice and dialogue audio

Deliver every spoken line the game plays: a line list whose ids name the WAV, the subtitle and
the string, audio recorded or generated and cleaned to one standard, a checker report proving
every voiced line has a readable, mono, unclipped file long enough for its subtitle, subtitle
cues written from the real durations, lip-sync data where faces are visible, and the lines
playing in the engine through a dialogue bus with barks that do not repeat.

## When to use

- The game needs voice acting, barks, grunts, a narrator or radio chatter.
- Recording lines at home or remotely, or cleaning recordings that sound roomy or noisy.
- Using TTS or AI voices as placeholders or for release.
- Subtitles drift from the audio, barks repeat, or faces need lip sync.
- Adding voices in another language.

**Not this skill:** writing the lines and the voice sheet (`dialogue-writing`); string tables and
translation (`localization`); subtitle presentation and options (`accessibility`,
`ui-hud-design`); bus levels, ducking and final loudness (`audio-mix`); sound effects
(`audio-sfx`); import settings per file (`audio-to-engine`); 3D placement of voices
(`spatial-audio`); the conversation runtime (`dialogue-systems`).

## Inputs

- `game.yaml`: `scope`, `targets`, `languages`, `genre`.
- The line table from `dialogue-writing` (`id`, `speaker`, `text`, `context`) and its voice
  sheet; character looks and personality from `character-design`.
- The string table from `localization` and its voice-language decision.
- The dialogue working level and ducking from `audio-mix` (its Defaults and mix sheet).
- The subtitles-on-at-first-launch decision from `accessibility`, if recorded.
- `.forjia/decisions.json`: read it first; ask only the cards below not recorded there.
- Decide yourself and say what you chose: file format (WAV, mono, 48 kHz PCM), folder layout
  (`audio/vo/<lang>/<id>.wav`), cleanup filter settings, cue file format, bark selector code.

## Decision points

Ask each as a decision card (`decision-cards`): the options below, recommended first, and always a
free "Other" option.

In a one-shot run (`collaboration.mode: oneshot` or `phased`) ask none of these: take the option the
brief or the pillars imply, else the recommended one, and record it with `"auto": true`.
Any step that waits on the person (a confirmation, a listen or play test, a second
reviewer) is done by a fresh reviewer agent or a bot run instead (autonomy contract in
`game-orchestrator`).

| Question | Options (recommended first) | Ask when |
|---|---|---|
| How much of the game is spoken aloud? | key scenes and barks voiced, the rest text (most feeling for the cost) / every line voiced (more cost per line and per language) / only barks and grunts (cheap, keeps character) / invented syllables while the text shows (charming in small stylised games, any language, free) / no voice, text only | *Always*, before step 2 |
| Who gives the characters their voices? | TTS placeholders now, actors later (build timing early, then replace) / friends or actors you record and give me (real acting, needs a quiet room) / licensed TTS voices in the release (cheapest, weaker acting, store disclosure) | *Always*, before step 3 |
| What should each main character sound like? | play 2–3 short samples (recorded reads or TTS voices) with the card and pick one / describe the voice in words (age, pitch, accent, energy) and record a test | before step 3, once per main character |
| How should mouths move when characters talk? | Rhubarb mouth shapes timed to speech (6–9 drawings or blend shapes per face) / simple open-and-close flaps from loudness / none (portraits, distant cameras) | before step 8, when talking faces are visible |

## Workflow

1. **Set the scope.** Ask the how-much card. Count voiced lines and barks from the line table;
   for each language, multiply. Record the count with the decision.
2. **Export the line list.** Copy [the example](assets/vo-lines.csv) to `docs/vo-lines.csv` and
   fill it from the `dialogue-writing` line table: same ids, plus `voice` (`none`, `actor`,
   `tts`, `babble`), direction columns and `placeholder`. Format:
   [line list format](assets/vo-lines-format.md).
   Run `python scripts/check_vo_lines.py docs/vo-lines.csv` until it passes.
   For invented syllables set `voice` to `babble`, write each character's pitch, size and speed in
   `docs/voices.json` (`python scripts/voice_babble.py example --out docs/voices.json`), then
   `python scripts/voice_babble.py lines docs/vo-lines.csv --voices docs/voices.json --out
   audio/vo/<lang>`, or `blips` for one short syllable per few letters of a text box. They need no
   licence, actor or lip sync: go to step 7.
3. **Cast and direct.** Ask the who and voice-style cards; play samples with the style card.
   Write per line: context, emotion, intensity 1–5, pronunciation of names. Use
   [TTS and consent](references/tts-and-consent.md) for any synthetic voice: licence chain in
   `voice_licence`, written consent for any cloned voice in `consent_ref`.
   `audio_route.py` (`audio-sourcing`) says which voices fit the look; its `ai_audio.py voice` makes
   the lines with Kokoro or Qwen3-TTS when the person agreed.
4. **Placeholder pass** (when chosen): generate every voiced line with TTS, name files
   `<id>.wav`, mark `placeholder` `yes`. Build timing and subtitles on them.
5. **Record or generate the release voices** with
   [recording and cleanup](references/recording-and-cleanup.md): treated small room, mic at a
   hand span with a pop filter, 48 kHz 24-bit, room tone each session, slated takes, raw takes
   kept outside the game folder.
6. **Clean and level.** Apply the chain in order (high-pass, noise reduction, de-click,
   de-ess, gentle compression) with ffmpeg or sox, then
   `forjia audio normalize IN --target -18 --peak -1 --out audio/vo/<lang>/<id>.wav`: the one
   dialogue working level `audio-mix` owns (-18 LUFS unless its mix sheet says otherwise).
   Listen to every line.
7. **Run the checker on the audio and write cues:**
   `python scripts/check_vo_lines.py docs/vo-lines.csv --audio-dir audio/vo/en --write-cues
   audio/vo/en/cues.json`. Fix every problem: missing or orphan WAVs, stereo, wrong rate,
   silence, clipping, clips too short for their subtitle. Whether subtitles start on is
   `accessibility`'s card; hand it over if it is not recorded.
8. **Lip sync.** Ask the mouths card. For Rhubarb, run it per line with the line's text as the
   dialog file, output named by id per language, as in
   [lip sync and subtitles](references/lip-sync-and-subtitles.md).
9. **Wire it in the engine** with [engine playback](references/engine-playback.md): a dialogue
   bus, one dialogue player keyed by id, cues and lip sync driven by playback position, bark
   variations with no immediate repeat and cooldowns. Run the `audio-to-engine` import plan on
   the voice folders (barks in memory, long lines streamed). Hand levels and ducking to
   `audio-mix`.
10. **Localise voice** per the `localization` voice card: one folder, one cue file and one
    lip-sync set per language; run step 7 per language with that language's line list (same
    ids, translated `text`), because the reading-speed check reads the `text` column.
11. **Check in the engine and before release.** Play every conversation and bark set with
    subtitles on and capture it. Before release the checker shows no placeholders, and every
    line in `ai_disclosure` is declared in the store's AI disclosure (`release-checklist`).

## Defaults

| Item | Default | Source |
|---|---|---|
| Line id | lowercase letters, digits, dots, underscores; same key for WAV, subtitle, string | `dialogue-writing` id rule |
| File | `<id>.wav`, mono, 48 kHz (44.1 kHz accepted), PCM | `audio-to-engine`; common practice |
| Recording | 24-bit, normal speech peaks around -12 dBFS, mic 15–25 cm with pop filter | common practice |
| Cleanup order | high-pass 80 Hz, noise reduction, de-click, de-ess, compression ~3:1, level | common practice; ffmpeg filter docs |
| Dialogue level per file | -18 LUFS integrated, -1 dBTP, one level for every line | `audio-mix` owns it (common practice) |
| Silent take | peak below -60 dBFS | common practice |
| Reading speed | 17 characters per second (`--cps`); adults up to 20 | Netflix English (USA) Timed Text Style Guide |
| Subtitle shape and default | owned by `accessibility` and `ui-hud-design` (XAG 104); text length by `dialogue-writing` | XAG 104 |
| Bark variations | 3–5 per event, no immediate repeat, cooldown per event | common practice |
| Takes | 2–3 per line, chosen take marked in the line list | common practice |
| TTS voice | licence chain read to the root; commercial-use list first | Piper LICENSING and COMMERCIAL_USE |
| TTS engine | Piper; Kokoro-82M (Apache-2.0) or Chatterbox v3 (MIT, GPU, watermarked) when Piper's voices fall short; never XTTS or F5-TTS weights in a sold game | Kokoro and Chatterbox model cards; CodeSOTA licence guide |
| Cloned voice | never without written consent | ForjIA rule; SAG-AFTRA IMA 2025 for union performers |

## Depth by scope

| Scope | What changes |
|---|---|
| jam | Barks or a few key lines; TTS or one friend; mouth flaps or none; checker passes. |
| indie | Key scenes voiced; recorded actors at home or remote; full cleanup chain; cues and Rhubarb per language. |
| aa | Full VO in the main language; casting sessions, pick-ups, union or agency contracts; voice language separate from text language. |
| aaa | Full VO in several languages; studio recording; facial animation pipeline; automated checker in CI per language folder. |

## Review gate

| Check | Artifact | Pass |
|---|---|---|
| Line list sound | `python scripts/check_vo_lines.py docs/vo-lines.csv --json` | exit 0 |
| Audio matches the list | same with `--audio-dir audio/vo/<lang>`, per language | exit 0; no orphan, silent, clipped or short files |
| Cues from real durations | `cues.json` written by `--write-cues` per language | one cue per voiced line; regenerated after the last audio change |
| Release voices | the checker's `data.placeholders` and `data.ai_disclosure` | no placeholders; each AI line in the store disclosure |
| Plays correctly | `forjia engine capture` PNGs during each conversation (subtitle on screen) plus a sound recording from the engine's movie tool or an OS recorder (`engine capture` records images only) | subtitles match audio and end with it; no bark repeats back to back; the person confirms |
| Mix | `audio-mix` loudness review of a capture with dialogue | passes its targets; dialogue intelligible over combat |

## Gotchas

- **Lines recorded in a bare room** → echo no plugin removes → record in a closet or behind
  blankets; reverb comes from the engine.
- **Files named take_07_final.wav** → lines and subtitles drift apart → name files `<id>.wav`;
  the checker rejects any other name.
- **Raw takes left in the game folder** → shipped by accident → keep them outside; the checker
  reports orphan WAVs.
- **Stereo voice files** → 3D voices do not pan, memory doubles → export mono.
- **Subtitle timed by hand** → drifts after every re-record → write cues from the files.
- **Clip shorter than its subtitle needs** → players cannot finish reading → shorten the text or
  hold the subtitle.
- **One normalise target per session** → characters jump in volume between scenes → one
  dialogue working level for every line.
- **Heavy noise reduction** → watery, robotic voice → fix the room; keep reduction mild.
- **A Piper voice chosen by its sample** → may descend from a research-only dataset → read the
  `MODEL_CARD` chain and prefer the commercial-use list.
- **A friend's voice cloned "just for placeholders"** → leaks into trailers and builds → never
  clone without written consent.
- **TTS placeholders forgotten** → shipped AI voice without disclosure → the checker lists them.
- **Same bark every time** → the game sounds broken → variations, shuffle bag, cooldowns.
- **English timing reused for German** → cut-off subtitles and lip flaps → cues and lip sync
  per language.

## Explain to the user

"Every spoken line has one id that names its sound file, its subtitle and its translation, so
nothing drifts apart. I cleaned all the recordings the same way so voices sound like they were
in the same room, checked every file is clean, mono and long enough to read its subtitle, and
made the subtitles follow the real length of each line. Any computer-generated voice is listed
with its licence so it can be declared to the store or replaced by an actor."

## Resources

- [Line list example](assets/vo-lines.csv) and [format](assets/vo-lines-format.md): copy at
  step 2; the format also describes the cue file.
- [Recording and cleanup](references/recording-and-cleanup.md): read at steps 5–6 for the
  room, microphone, takes, naming, ffmpeg/sox chain and levelling.
- [TTS and consent](references/tts-and-consent.md): read at steps 3–4 for Piper, Kokoro,
  Chatterbox, licence chains,
  commercial services, consent, union rules and store disclosure.
- [Lip sync and subtitles](references/lip-sync-and-subtitles.md): read at steps 7–8 for
  Rhubarb, mouth flaps, cue timing, reading speed and other languages.
- [Engine playback](references/engine-playback.md): read at steps 9–11 for the dialogue bus,
  player, barks, streaming and localised voice in Godot, Unity, Unreal, O3DE and CRYENGINE.
- `scripts/voice_babble.py`: step 2; invented voices per character, with nothing installed.
- `scripts/check_vo_lines.py`: run at steps 2, 7 and 11. `--help`, `--json`, `--audio-dir`,
  `--cps`, `--rates`, `--id-pattern`, `--write-cues`, `--dry-run`; exit 0 pass, 1 problems,
  2 bad input.

## Related skills

- `audio-sourcing`: which kind of voice fits the game, and the local speech models.
- `dialogue-writing`: the lines, voice sheet, barks text and subtitle length on the text.
- `localization`: string tables, translations and the voice-per-language decision.
- `accessibility`: owns subtitle options, captions and the subtitles-on card.
- `ui-hud-design`: subtitle size, lines and characters per line on screen (XAG 104).
- `audio-mix`: dialogue as mix anchor, ducking, the dialogue working level and final loudness.
- `audio-sfx`: the same ffmpeg and sox tooling for sound effects; efforts as sounds.
- `audio-to-engine`: import settings, streaming versus memory, per-engine load types.
- `spatial-audio`: placing voices and barks in 3D space, attenuation and occlusion.
- `character-design`: who each character is, which the voice must match.
- `facial-animation`: lip-sync tracks and expressions generated from these voice files.
- `local-ai-runtime`: speech or text generated while the game runs (left out by default).
- `decision-cards`: how every question here is asked.

## Sources

- Xbox Accessibility Guideline 104, subtitles and captions:
  https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/104
- Netflix English (USA) Timed Text Style Guide (17 cps children, 20 cps adults, 42 characters):
  https://partnerhelp.netflixstudios.com/hc/en-us/articles/217350977-English-USA-Timed-Text-Style-Guide
- Steamworks Content Survey (AI-generated content disclosure):
  https://partner.steamgames.com/doc/gettingstarted/contentsurvey
- PC Gamer, Steam AI disclosure form update (January 2026):
  https://www.pcgamer.com/software/ai/steam-updates-ai-disclosure-form-to-specify-that-its-focused-on-ai-generated-content-that-is-consumed-by-players-not-efficiency-tools-used-behind-the-scenes/
- Piper (GPL-3.0-or-later engine), voice licensing, commercial-use list and CLI:
  https://github.com/OHF-Voice/piper1-gpl,
  https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md,
  https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/COMMERCIAL_USE.md,
  https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/CLI.md
- Peterson and Barney (1952), vowel resonances used by `voice_babble.py`:
  https://doi.org/10.1121/1.1906875
- Kokoro-82M (Apache-2.0, voices and lang codes): https://huggingface.co/hexgrad/Kokoro-82M,
  https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md
- Chatterbox (MIT, multilingual quickstart, PerTh watermark):
  https://huggingface.co/ResembleAI/chatterbox/blob/main/README.md,
  https://www.resemble.ai/resources/chatterbox-multilingual-v3-tts-with-embedded-watermarking-for-25-languages
- CodeSOTA TTS licence guide (XTTS v2 and F5-TTS weights non-commercial):
  https://codesota.com/guides/tts-models
- Rhubarb Lip Sync (MIT; mouth shapes, recognisers, export formats):
  https://github.com/DanielSWolf/rhubarb-lip-sync and its LICENSE.md
- SAG-AFTRA 2025 Interactive Media Agreement, summary of digital replica consent:
  https://fkks.com/passle-post/new-sag-aftra-2025-interactive-media-agreement-approved-by-members/
- FFmpeg filters (highpass, afftdn, adeclick, deesser, acompressor, loudnorm):
  https://ffmpeg.org/ffmpeg-filters.html (checked against `ffmpeg -filters`, FFmpeg 6.1)
- SoX effects (`highpass`, `noiseprof`, `noisered`, `compand`): https://sox.sourceforge.net/sox.html
- Godot, internationalizing games (Remaps):
  https://docs.godotengine.org/en/stable/tutorials/i18n/internationalizing_games.html
- Unity Localization, LocalizedAudioClip:
  https://docs.unity3d.com/Packages/com.unity.localization@1.5/api/UnityEngine.Localization.LocalizedAudioClip.html
- Unreal Engine, asset localization (Dialogue Waves) and Subtitles and Closed Captions plugin:
  https://dev.epicgames.com/documentation/en-us/unreal-engine/asset-localization-in-unreal-engine,
  https://dev.epicgames.com/documentation/unreal-engine/subtitles-and-closed-captions-plugin-in-unreal-engine
- O3DE MiniAudio gem:
  https://docs.o3de.org/docs/user-guide/gems/reference/audio/miniaudio/miniaudio/
- CRYENGINE Audio Translation Layer:
  https://www.cryengine.com/docs/static/engines/cryengine-3/categories/1114113/pages/15749361
- Last verified: 2026-12-18 for Kokoro and Chatterbox; 2026-12-17 (Piper piper1-gpl docs, Rhubarb master README and licence, Steamworks
  Content Survey, XAG 104, Netflix style guide, Unreal Engine 5.9 docs, FFmpeg 6.1 filters).
