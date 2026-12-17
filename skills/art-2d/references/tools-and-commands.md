# Tools and commands for 2D art

Contents: choosing a tool · Krita (CLI, Python, Batch Exporter, AI diffusion) · GIMP 3 and
Batcher · Inkscape · LibreSprite · headless notes.

## Choosing a tool

| Need | Tool | Why |
|---|---|---|
| Painted sprites, illustrations, UI art, concept | Krita | Strong brushes, animation timeline, Python API, layer batch export |
| Vector icons, UI shapes that must scale | Inkscape | SVG source, exact pixel sizes on export |
| Frame-by-frame pixel animation, sprite sheets | LibreSprite | Onion skin, tags, CLI sheet export |
| Batch fixes on many existing images | GIMP 3 + Batcher | Command-line batch conversion and layer export |
| Pixel art from references | Codixel method (see the pixel art reference) | Reference-first, measured |

## Krita

Command line (from Krita's argument parser):

```bash
krita --export --export-filename out/hero.png src/hero.kra          # flatten and export
krita --export-sequence --export-filename out/run_.png src/run.kra   # animation frames
```

`--export-sequence` writes one numbered file per frame using the given name as prefix. Krita
needs a display on Linux even for exports; use `xvfb-run -a krita ...` on a headless machine
(common practice, not documented by Krita).

**Batch Exporter** (pre-installed since 4.4; enable in Settings > Configure Krita > Python Plugin
Manager): exports layers whose names carry tags.

| Tag | Meaning | Example |
|---|---|---|
| `e=` | extensions | `e=png` |
| `s=` | sizes in % | `s=50,100` |
| `p=` | output path (relative to the document) | `p=../export/ui` |
| `m=` | extra margin in px | `m=2` |
| `t=false` | do not trim to content | `t=false` (keeps a fixed canvas: use for animation frames) |

Example layer name: `Button_play e=png s=100,200 t=false`. Export All Layers exports only layers
with `e=`. Running it is a GUI action (Tools menu); give the user the step and check the files.

**Python API** (Tools > Scripts > Scripter, or a plug-in): `Krita.instance()`,
`openDocument(path)`, `doc.exportImage(path, InfoObject())`, `doc.setBatchmode(True)`. Use it for
custom batch exports the tags cannot express.

**krita-ai-diffusion** (GPL-3.0): generation, inpainting and refinement inside Krita with a
ComfyUI backend, local or remote, or its cloud service. Locally an NVIDIA GPU with at least
6 GB VRAM is recommended; AMD (ROCm), Intel (XPU) and Apple Silicon also work; CPU is very
slow. Install: download the release ZIP, Tools > Scripts > Import Python Plugin from File,
restart, Settings > Dockers > AI Image Generation, Configure to install or connect a server.
Use it from an approved reference (image-to-image, ControlNet) to keep style; record model and
licence in the asset plan.

## GIMP 3 and Batcher

Batcher adds batch conversion and layer export procedures callable from the command line:
`plug-in-batch-convert`, `plug-in-batch-export-layers`, `plug-in-batch-edit-layers`.

1. Configure once in GIMP (File > Batch Convert): actions such as scale, export format; save
   the settings to a file `tools/gimp/convert.json`. Check: the file exists.
2. List inputs (files or folders, one per line) in a UTF-8 text file `inputs.txt`.
3. Run (shape from the Batcher documentation; verify against its page for your version):

```bash
gimp -nidfs --quit --batch-interpreter python-fu-eval -b "
procedure = Gimp.get_pdb().lookup_procedure('plug-in-batch-convert')
config = procedure.create_config()
config.set_property('run-mode', Gimp.RunMode.NONINTERACTIVE)
config.set_property('inputs', Gio.file_new_for_path('inputs.txt'))
config.set_property('settings-file', Gio.file_new_for_path('tools/gimp/convert.json'))
procedure.run(config)
"
```

With a settings file, every parameter except `inputs` comes from the file. Check: the output
folder from the settings contains the converted images; run `sprite_check.py` on it.

## Inkscape

```bash
inkscape icon.svg --export-type=png --export-filename=icon_64.png -w 64 -h 64
inkscape sheet.svg --export-type=png --export-id=heart --export-id-only --export-filename=heart.png -w 32 -h 32
```

`scripts/export_icons.py` runs this for many files and sizes and checks the results. Draw icons
on a square page aligned to a pixel grid at the smallest size (e.g. 16 or 32) so they stay
sharp.

## LibreSprite

GPL-2.0 fork of the last GPL Aseprite. Batch options read from its source:

```bash
libresprite -b run.ase --save-as frames/run_{frame}.png
libresprite -b run.ase --sheet run_sheet.png --data run_sheet.json --sheet-pack
libresprite -b hero.ase --frame-tag Run --sheet run.png --data run.json
libresprite -b hero.ase --scale 2 --save-as hero_2x.png
```

`{frame}` and other filename-format placeholders follow the Aseprite 1.1 conventions this fork
inherits; confirm with `libresprite --help` on the user's machine. The JSON lists frame
rectangles and durations for engines and tools that read Aseprite-style data.

## Headless notes

Krita, GIMP (with `-i`/`-n` flags it runs without UI), Inkscape and LibreSprite (`-b`) all run
from scripts. On a Linux machine without a display, Krita needs Xvfb; Inkscape 1.x and GIMP's
batch mode run without one.
