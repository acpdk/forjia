# Sources and tools for sound effects

Contents: sources · sfxr/jsfxr · ffmpeg recipes · sox recipes · Audacity scripting · layering.

## Sources

| Source | Use | Licence notes |
|---|---|---|
| sfxr / jsfxr (sfxr.me) | Retro jumps, coins, lasers, explosions, power-ups, blips | Sounds you generate are yours; jsfxr code is open source |
| CC0 libraries (for example Freesound filtered by CC0, Sonniss GDC bundles under their own royalty-free licence) | Realistic impacts, ambiences, Foley | Check each file's licence; CC-BY needs credits, CC-NC is not allowed for commercial games |
| Recording with a phone or recorder | Footsteps, cloth, objects | Yours; record dry (small room, close mic) |
| Synthesis (any synth, LMMS instruments) | UI, sci-fi, magic | Yours |

Record source URL, author, licence and date in the asset plan for every downloaded file.

## sfxr / jsfxr

1. Open https://sfxr.me (jsfxr in the browser). Check: the page shows the preset buttons
   (Pickup/Coin, Laser/Shoot, Explosion, Powerup, Hit/Hurt, Jump, Blip/Select).
2. Click the preset closest to the event; click "Mutate" for variations of the same character.
   Check: the sound plays and fits the description.
3. Export WAV (the page offers WAV download; 44.1 kHz). Check: the file is in the downloads
   folder.
4. Copy the sound's settings string or permalink into the asset plan so it can be regenerated.
5. Move the WAVs to `audio/source/<category>/` and run `sfx_batch.py` (it resamples to 48 kHz).

## ffmpeg recipes

```bash
# trim leading and trailing silence below -60 dB
ffmpeg -i in.wav -af "silenceremove=start_periods=1:start_threshold=-60dB,areverse,silenceremove=start_periods=1:start_threshold=-60dB,areverse" out.wav
# 10 ms fade in and 50 ms fade out on a 0.8 s file
ffmpeg -i in.wav -af "afade=t=in:d=0.01,afade=t=out:st=0.75:d=0.05" out.wav
# stereo to mono
ffmpeg -i in.wav -ac 1 out.wav
# pitch up 200 cents (tape style: length changes too)
ffmpeg -i in.wav -af "asetrate=48000*1.122462,aresample=48000" out.wav
# pitch without changing length (rubberband filter, only in ffmpeg builds with librubberband)
ffmpeg -i in.wav -af "rubberband=pitch=1.122462" out.wav
# WAV to OGG Vorbis quality 5 (about 160 kbit/s)
ffmpeg -i in.wav -c:a libvorbis -q:a 5 out.ogg
# peak and mean level
ffmpeg -i in.wav -af volumedetect -f null -
```

## sox recipes

```bash
sox in.wav out.wav silence 1 0.01 1% reverse silence 1 0.01 1% reverse   # trim both ends
sox in.wav out.wav norm -1                                               # peak to -1 dBFS
sox in.wav out.wav pitch 150                                             # +150 cents, same length
sox in.wav out.wav fade t 0.01 -0 0.05                                   # fades (check stop-position syntax in man sox)
sox in.wav out.wav remix -                                               # mix channels to mono
sox in.wav -r 48000 -b 16 out.wav                                        # resample, 16-bit
```

sox `pitch` keeps the length (time-domain stretching); fine for small shifts.

## Audacity scripting (mod-script-pipe)

Enable once: Edit > Preferences > Modules > mod-script-pipe = Enabled, restart Audacity. Then:

```text
# edits.txt (one command per line, absolute paths)
Import2: Filename="/abs/audio/source/door.wav"
SelectAll:
Normalize: PeakLevel=-1 ApplyGain=1 RemoveDcOffset=1
FadeIn:
Export2: Filename="/abs/audio/source/door_clean.wav" NumChannels=1
RemoveTracks:
```

`python skills/audio-sfx/scripts/audacity_pipe.py --file edits.txt`. Command and parameter
names follow Audacity's Scripting Reference; check the exact parameters there for the
installed version (they change between releases). Use Audacity when the user wants to see the
waveform or when an effect exists only there (Noise Reduction profile, Spectral edits).

## Layering

A designed impact often has three layers: attack (transient click, 0–30 ms), body (the material,
50–300 ms), tail (room or debris). Mix them in Audacity or LMMS, export one file per variation,
and vary one layer per variation so the set stays coherent.
