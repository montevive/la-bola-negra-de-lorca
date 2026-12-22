# The animatic

An animatic is a rough version of a film, made to settle timing and cameras before spending on the real thing. Ours covers the whole play: seven scenes, 299 shots, 218 spoken lines. It lasts 20 min 43 s, with a title card before each scene. Mannequins walk around Blender sets and speak with temporary synthetic voices.

The film kept its shots, cameras and lines as the starting point. The final edit changed the timing, and dropped or added some shots.

## From shot list to video

1. **Shot list.** A text file per scene, in `escaleta/`. It is the text of the play with the staging in between.
2. **Check.** `comprobar.py` compares it with the cast, the set, the gestures, the sound effects and the text of the play. Every line has to be in the play, word for word, unless it is marked `{libre}`.
3. **Voices.** `voces.py` lists the lines with no audio yet. They were generated with Seed Audio.
4. **Timeline.** `calendario.py` works out what happens at each second: `calendario.json`. People walk at 1.1 m/s and go around the furniture (`navegacion.py`).
5. **Scene.** `construir.py` builds the animated scene in Blender, and `render.py` renders it shot by shot at 24 fps.
6. **Edit.** `montaje.py` joins shots, voices and effects at −16 LUFS, and writes subtitles and the shot number on the picture.

`choques.py` warns when two people come closer than 0.45 m, center to center. `labios.py` and `bocas.py` turn the text and the audio of each line into nine mouth shapes for the character models.

This is how a shot list looks (scene I-2):

```text
[P1 general]
& Padre: gesto leer-periodico 8
~ 2
♪ llamar-puerta
~ 1.2
PADRE. Adelante.
> Carlos: entrar puerta; andar ante-mesa
```

Shot 1, camera `general`. The father starts reading the paper, for 8 seconds, and the rest goes on meanwhile: that is what the `&` means. At second 2, a knock on the door. After 1.2 more seconds he says "Come in". Carlos comes in and walks to the desk. `escaleta.py` holds the grammar, and `vocabulario.py` the 17 verbs.

## What is here

| File or folder | What it is |
|---|---|
| [escaleta/](escaleta/) | The seven shot lists, in Spanish (spoilers: the whole play). |
| [salida/](salida/) | One timeline per scene (spoilers: the whole play). |
| [decorados/](decorados/) | Six sets for the seven scenes, because III-1 and III-3 share the gallery: the code that finishes each one, a `.json` with its marks, cameras and obstacles, and a floor plan drawn by the code (mild spoiler: two of them belong to act III). |
| [reparto.yaml](reparto.yaml) | The cast: height, color, voice, description. Values in Spanish. The voice identifiers read `no-publicado`. |
| [personas/](personas/) | Code for the character models of three people, made with MakeHuman. |
| [study.glb](study.glb) | The study of scene I-2: 110 meshes, no textures, no animation. |
| [hornear.py](hornear.py) | The Blender script that exported it. It needs the `.blend` of the scene. |

The timelines keep the durations, positions and lines. We removed the job number of each voice.

`study.glb` was exported with Z up, so most viewers show the room lying on its back: rotate it −90 degrees around X. It is the first frame of the scene. Carlos and the servant are not on stage yet, so their pieces are there at almost zero size.

## Run the tests

From the root of your clone:

```bash
cd film/animatic && ./pruebas.sh
```

You should see `182 passed`. They need uv, ffmpeg and ffprobe, and on Linux a font: `fonts-dejavu-core`, which comes with `ffmpeg` on Debian and Ubuntu, or `fonts-liberation`. Seven of them open Blender, and look for it at `/Applications/Blender.app/Contents/MacOS/Blender`. Without it they are skipped.

## Check the shot lists

The checker reads the names of the sound effects from `efectos/*.wav`, and the audio is not published. Empty files with those names are enough for the check:

```bash
cd film/animatic
touch efectos/{bolas,campanadas-3,campanadas-4,golpecitos,interruptor,llamar-puerta}.wav \
  efectos/{motor-llega,motor-se-va,pagina,pasos-escalera,pasos-pasillo,puerta-cierra}.wav \
  efectos/{risas,timbre,timbre-cancela,timbre-despacho,vals,ventana,viento}.wav
for c in I-1 I-2 I-3 II III-1 III-2 III-3; do ./animatica.sh comprobar "$c"; done
```

It prints `escaleta correcta` ("shot list correct") seven times. Change a word in a line and it reports that line. Delete the empty files before you try anything else.

## What does not work here

- **You cannot render the animatic.** The `.blend` files of the sets are not published, and the scripts do not rebuild them completely. They start from three base scenes that the coding agent built with commands sent to Blender. We did not keep those commands as scripts.
- **The voices and the sound effects are not here.** `efectos/efectos.py` has the prompt of most effects.
- **The character models are not here.** `personas/instalar.sh` downloads the MakeHuman add-on and its packs, and `personas/generar.py` builds the models. `assets/polyhaven.py` downloads furniture and fabrics. [RIGHTS.md](../../RIGHTS.md) lists authors and licenses.

## License

Any file that imports `bpy` is offered under Apache-2.0 OR GPL-3.0-or-later, at your choice. The rest of the code is Apache-2.0. The texts: [Apache-2.0](../../LICENSE) and [GPL-3.0](LICENSE-GPL-3.0.txt).
The shot lists and the other data are CC BY 4.0 ([LICENSE-texts.md](../../LICENSE-texts.md)), except Lorca's lines in scene I-1, which are not ours to license ([RIGHTS.md](../../RIGHTS.md)).
