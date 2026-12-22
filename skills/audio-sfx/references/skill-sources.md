# Sources of audio-sfx

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- ffmpeg filters (`silenceremove`, `areverse`, `volumedetect`, `asetrate`, `aresample`, `afade`, `loudnorm`): https://ffmpeg.org/ffmpeg-filters.html
- SoX manual (`silence`, `pitch`, `fade`, `norm`, `remix`): https://sox.sourceforge.net/sox.html
- sfxr presets and parameters (wave, frequency slide, envelope, vibrato), the model for `sfx_synth.py`: https://github.com/chr15m/jsfxr
- SoX effects (`noiseprof`, `noisered`, `synth`, `-m`): https://sox.sourceforge.net/sox.html
- Unreal audio import (16-bit recommended): https://dev.epicgames.com/documentation/unreal-engine/importing-audio-files
- Audio EQ Cookbook (the kit's filters): https://www.w3.org/TR/audio-eq-cookbook/
- EBU R 128 (400 ms gating blocks for integrated loudness): https://tech.ebu.ch/publications/r128
- Last verified: 2026-12. `sfx_batch.py` tested with ffmpeg on Linux.
