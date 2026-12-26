# Making files with each service

Each command spends money inside the cap. Add `--dry-run` for the price. All write a `.service.json`
beside the file with its origin.

## Tripo: 3D models

`forjia services make tripo --image <approved picture> --out art-source/<id>` or `--prompt TEXT`.
`--image` repeats for up to four sides of the same object. `--faces N`, `--no-texture`, `--rig`.

## ElevenLabs: speech, sound effects and music

`forjia services make elevenlabs --kind KIND --prompt TEXT --out FILE.mp3`

| `--kind` | Needs | Also |
|---|---|---|
| `voice` | `--voice ID` from `options`; the prompt is what it says | `--language es`; `--model eleven_flash_v2_5` at half the price |
| `sound-effects` | `--seconds` 0.5 to 30 | `--loop` repeats with no seam |
| `music` | `--seconds` 3 to 600 | `--vocals`; without it, instruments only |

- Every character of a line is paid, tags such as `[whispers]` included. The v4 and v3 models act
  such a tag; the others read it aloud.
- One file for each line of dialogue: a change then pays for that line and not for the scene.
- The game needs one loudness for all: `forjia audio normalize` (`audio-sfx`). MP3 leaves silence at
  both ends, which breaks a loop: convert from WAV when the plan gives it (`--format wav_48000`,
  Pro plan; music has no WAV), or cut the loop points.
- No names of artists, songs or labels in a music prompt: its terms forbid it.

## Retro Diffusion: pixel art

`forjia services make retro-diffusion --style STYLE --size WxH --prompt TEXT --out FILE.png`

- The style says the sizes, how many pictures and if it needs one of yours: read it in `options`,
  because each has its own limits.
- The prompt describes the subject. The style already asks for pixel art; for `--transparent`, ask
  for a plain background that contrasts with the subject.
- `--size` is the real size in the game. Never make it large to shrink it: the pixels stop matching.
- `--reference PNG` keeps a character or a look the same between pictures. `--palette PNG` keeps the
  colours of the style bible.
- Animations start from a picture you already approved: `--input PNG`, the same `--size`,
  `--frames`, and `--sheet` for a sheet instead of a GIF.
- Look at it on a dark and on a light background before accepting it: a light edge shows only on the
  dark one.
- It keeps what it made for 24 hours, under API Activity on its site, if an answer was lost.
