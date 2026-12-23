# Editing

The edit lists of the seven scenes and the scripts that turned takes into a film. Without the takes, most of these scripts are here to be read.

## The edit lists

Each `planos.json` lists the shots of a scene in order.

| List | Shots | Compared with the released scene |
|---|---|---|
| [I-1-v3](I-1-v3/planos.json) | 63, one left out | Same length: 224.5 s. |
| [I-2-v3](I-2-v3/planos.json) | 51 | The release adds 1.4 s of black at the start. |
| [I-3-v4](I-3-v4/planos.json) | 39 | Same length, within 0.1 s. |
| [II](II/planos.json) (spoiler: the vote) | 67 | **Not the final edit.** It is the first complete one, of October 15. The release is a later edit, of November 24, and its list is not here. |
| [III-1](III-1/planos.json) (spoiler) | 56, two left out | Within 0.6 s, adding up the clips in `cortes`. |
| [III-2](III-2/planos.json) (spoiler) | 12 | Within 0.1 s. |
| [III-3](III-3/planos.json) (spoiler) | 13, one left out | Within 0.1 s. |

The main fields:

| Field | Meaning |
|---|---|
| `n`, `camara` | Shot number and camera. |
| `inicio`, `duracion` | Start and length in the animatic, in seconds. |
| `replicas` | The lines spoken in the shot. |
| `elegida` | The chosen take. The path points to a file that is not published. |
| `recorte` | The part of the take that is used, from and to. In II, only where it starts; in III-1 too, and just in 18 shots. If it is missing in III-2 or III-3, the shot uses the start of the take and lasts `duracion`. |
| `corte`, `duracion_corte` | In II and III-1: the clip cut from the take, and its length. If a shot has several clips, use `cortes`: in II, `corte` is just the first and `duracion_corte` adds them all. In I-3 both are left over from its first version: use `recorte`. |
| `cortes` | The clips that make up a shot, each with its take (`toma`), start, end and length. In 25 shots of II and 52 of III-1. One clip can cover several shots. In two shots of II, `plan` lists the same takes. |
| `insertos` | Another take covers the picture for a while, and the sound goes on. |
| `fuera`, `suprimido` | The shot was left out. |
| `audio` | `nativo`: `montar.py` uses the sound of the take. `ninguno`: it uses only the sounds of the animatic. The clips of II and III-1 keep the take's sound either way, with a few stretches muted. |
| `efectos` | `nativos`: the sound effects of the animatic are not added. |

`prompt` is empty in all seven lists. The prompts are in [../prompts/](../prompts/README.md) (spoilers for every act).

## What each script does

| Script | What it does | Needs |
|---|---|---|
| `planos.py` | Starts the edit list of a scene from its animatic timeline. | Nothing else. |
| `recortes.py` | Finds the first and last word of each take with Whisper and trims around them, at least 0.4 s before and 0.6 s after. If the take is long enough, the shot is never shorter than in the animatic. Takes with no dialogue are left whole. | Takes |
| `cobertura.py` | For a passage filmed whole by several cameras. It finds the lines and gives each shot its part of its camera's take. | Takes |
| `montar.py` | Joins the chosen takes: 1080p, 24 fps, −16 LUFS. If a take is too short, its last frame is held. | Takes, animatic audio |
| `montar_cortes.py` | Joins the clip in `corte` of each shot (II, III-1, first version of I-3), with its own sound. In II that leaves out seven clips that only `cortes` lists. It uses the clip upscaled with SeedVR2, or enlarges the 480p one if there is none. | Clips |
| `montar_1080.py` | Rebuilds a 480p edit at 1080p, frame by frame, to keep the finished sound in sync. | The 480p edit, the list of clips, the clips (480p and SeedVR2) and the soundtrack |
| `inspeccion.py` | A sheet with three frames of each shot (near the start, middle, near the end), to check continuity across cuts. | An edit made by `montar.py`, Arial Bold of macOS |
| `rotular.py`, `rotular_1080.py` | Burn in shot, take and camera, for the director. The second adds the minute and writes a table. | An edited scene, Arial Bold of macOS |
| `rotular_lista.py` | Burns in the text you give for each clip. | An edit and its clips, Arial Bold of macOS |
| `zoom_lento.py` | A slow zoom on a still or a clip, without the shake of the ffmpeg zoom filter. | Any image or video |
| `oir.py` | Prints what Whisper hears in a take and when the first word starts. For every word, `palabras.py` in [review/](../review/README.md). | Any video |
| `registrar_peticiones.py` | Recovers the image and video prompts from the log of a Claude Code session. | A session log |

Why trim by words? Our first edits used the timing of the animatic, and cut lines off.

## Start an edit list

From the root of your clone:

```bash
python3 film/editing/planos.py nuevo I-3
```

It writes `film/editing/I-3/planos.json` with 37 shots and no take chosen. It never overwrites a list, and the other six timelines already have one.

## Topaz or SeedVR2

Many takes were made at 480p, which costs less, and enlarged to 1080p with SeedVR2, on our own machines, or Topaz, a paid service.

We adopted SeedVR2 on October 7, 2026, because the director liked what it did to one face. On November 21, watching all of act II, the director saw that it altered the originals, faces included. We redid the upscaled takes of act II with Topaz, and used it from then on. Other scenes kept SeedVR2, among them all 51 takes in the I-2 list.

On December 22 we measured both on 27 takes of act II that had been through the two:

| | PSNR against the 480p take |
|---|---|
| Topaz | 41.0 dB |
| SeedVR2 | 34.5 dB |

Topaz was closer in all 27. We took up to 24 frames per take, one in four, reduced them to 480p, aligned them, and compared brightness only, without the outer 8 pixels.

We compared the two to choose a tool for this film, not as a general test.

**What this measures:** likeness to the original picture, not quality. In an earlier test on three shots, a plain enlargement with no AI scored higher than either, and it was the softest. Whether a face became another person was judged by eye.
