# The demos of the page

The page [What we learned](https://lorca.montevive.ai/en/learned) has demos you can play with. This folder has the code that does their work: the modules the browser runs, and the scripts that prepared their files. The page itself (layout, buttons, 3D viewer) is not here, and neither are the pictures, videos and sounds.

Names and messages are in Spanish. A demo is a `prueba`, and [registro.mjs](registro.mjs) is the list of all of them.

## The demos

"Live" means that your browser computes it while you play. "Recorded" means that it was computed beforehand and the page shows the result.

| Demo | What it is | Code | Live or recorded |
|---|---|---|---|
| `dias` | 22 days in 1936: what the agent did in the published run, action by action. | [jornada.py](../agent/agente_lorca/jornada.py), [prompt](../agent/agente_lorca/plantillas/sistema.md), [dias.py](generadores/dias.py) | Recorded: it comes from the log of the run. |
| `versiones` | What it crossed out: any two versions of a scene of the play, compared (spoilers for every act). | [diferencias.mjs](diferencias.mjs), [versiones.py](generadores/versiones.py) | Live: it finds the words that change. |
| `ejecuciones` | Five attempts: the five runs, compared. | [simulations](../simulations/README.md), [ejecuciones.py](generadores/ejecuciones.py) | Recorded: the figures come from the logs. |
| `azar` | Roll the dice: the agent's 22 days, drawn again with your seed and your probabilities. | [circunstancias.mjs](circunstancias.mjs), [azar-python.mjs](azar-python.mjs), [porcentajes.mjs](porcentajes.mjs), [azar.py](generadores/azar.py) | Live: it repeats the rolls of the Python program, number by number. |
| `despacho` | The study in 3D, with mannequins, next to the same scene in the film. | [hornear.py](generadores/hornear.py), [pistas.mjs](pistas.mjs), [relojes.mjs](relojes.mjs), [despacho.py](generadores/despacho.py) | Live: it draws the set. The movement was baked in Blender. |
| `rodear` | Move the table: the shortest way around the furniture of the study, wherever you put it. | [navegacion.mjs](navegacion.mjs), [rodear.py](generadores/rodear.py) | Live: it looks for the path again each time. |
| `bola` | The ball that falls (spoiler: it is about the vote). | [escena.py](../film/review/ball-simulation/escena.py), [caida.mjs](caida.mjs), [bola.py](generadores/bola.py) | Recorded: the simulation ran in Blender. |
| `salto` | Did you see the jump?: four takes, and the program that looks for abrupt changes. | [saltos.mjs](saltos.mjs), [salto.py](generadores/salto.py) | Live: it compares each frame with the one before. |
| `resta` | Subtract the two pictures: what changed between two frames. | [resta.mjs](resta.mjs), [resta.py](generadores/resta.py) | Live: it subtracts them and marks the areas. |
| `eje` | Cross the line: the floor plan of a room, a camera you can move and what it sees. | [proyeccion.mjs](proyeccion.mjs), [eje.py](generadores/eje.py) | Live: it works out where each person falls in the frame. |
| `error` | Find the mistake: failed takes, and you point to what went wrong. | [acierto.mjs](acierto.mjs), [error.py](generadores/error.py), [errores.json](generadores/errores.json) (spoilers for act II), [review](../film/review/README.md) (spoilers) | Live: it picks the takes and checks where you point. |
| `lupa` | Which one is the same person?: a draft and two upscales under a magnifier. | [zona.mjs](zona.mjs), [lupa.py](generadores/lupa.py), [upscaling](../film/editing/README.md) (spoilers) | Recorded: the closeness to the draft was measured beforehand. |
| `copia` | A copy of a copy: a picture that goes through the AI five times. | [copia.py](generadores/copia.py), [zona.mjs](zona.mjs) | Recorded: the stains were measured beforehand. |
| `pendulo` | The pendulum that stops: four takes of one clock, by the frames the model was given. | [pendulo.py](generadores/pendulo.py) | Recorded: the pendulum and the hands were measured beforehand. |
| `mezcla` | Mixing board: 23 seconds of the film, track by track. | [mezclar_sonido.py](../film/sound/mezclar_sonido.py), [atenuacion.mjs](atenuacion.mjs), [mezcla.py](generadores/mezcla.py) | Live: it mixes the tracks. The share of voice was measured beforehand. |
| `fantasma` | The piano nobody was playing: five sound effects, before and after. | [fantasma.py](generadores/fantasma.py), [sound](../film/sound/README.md) | Recorded: the spectrograms were drawn beforehand. |
| `espacio` | Where is Carlos?: two frames of a scene and the space VGGT rebuilds from them. | [vggt_run.py](../film/review/vggt_run.py), [espacio.mjs](espacio.mjs), [espacio.py](generadores/espacio.py) | Recorded: VGGT had already run. |
| `hojas` | A sheet for each character: three sheets, and two shots of each character to choose from. | [hojas.py](generadores/hojas.py) | Recorded: it shows frames of takes we already had. |
| `caras` | How many actresses are there?: twelve faces, and how alike ArcFace finds them. | [identidad.py](../film/review/identidad.py), [caras.mjs](caras.mjs), [caras.py](generadores/caras.py) | Recorded: ArcFace had already compared them. |

## Try a module

The modules have no dependencies. With Node, from the root of your clone:

```bash
node --input-type=module -e "
import { diferencias } from './web-demos/diferencias.mjs';
for (const { tipo, texto } of diferencias('Entra Carlos. Se sienta.', 'Entra Carlos y se sienta en el sofá.'))
  console.log(tipo, JSON.stringify(texto));"
```

It prints what stays (`igual`), what goes (`quita`) and what comes in (`pone`):

```text
igual "Entra Carlos"
quita ". Se"
pone " y se"
igual " sienta"
pone " en el sofá"
igual "."
```

## Generate the files of a demo

[generar.py](generadores/generar.py) runs the script of one demo and leaves the files in `web-demos/salida/`. `LORCA_FUENTES` is the folder with the sources, laid out like our working repository. You need Python 3.11 or later and Node. Three demos need only what is published here, so you can generate them again:

```bash
mkdir -p web-demos/fuentes
ln -s ../../simulations web-demos/fuentes/ejecuciones
ln -s ../../agent/config web-demos/fuentes/config
export LORCA_FUENTES=web-demos/fuentes
python3 web-demos/generadores/generar.py azar
python3 web-demos/generadores/generar.py dias
python3 web-demos/generadores/generar.py versiones
```

Two more read files that are published in another form: `ejecuciones`, a Spanish table of the same runs as [simulations/](../simulations/README.md), which also counts the readings; and `rodear`, the plans and calendars of [film/animatic/](../film/animatic/README.md) under other folder names. `eje` takes the old camera from the git history of our working repository. The others need the takes, the frames, the sounds or the `.blend` files, which [are not in this repository](../README.md#what-is-not-here-and-why). You can read how each figure was measured, but not measure it again.

They share these files:

- [procedencia.py](generadores/procedencia.py) puts the "AI-generated" mark inside each file. [rotulos.mjs](rotulos.mjs) writes the label people see.
- [bitacora.py](generadores/bitacora.py) reads the log of a run for `dias` and `ejecuciones`.
- [sonido.py](generadores/sonido.py) reads and saves the sound of `mezcla` and `fantasma`.
- [rutas.py](generadores/rutas.py) finds the modules and the texts in [textos/](textos/).
- [grabar-visor.mjs](generadores/grabar-visor.mjs), [capturar-bola.mjs](generadores/capturar-bola.mjs) and [capturar-despacho.mjs](generadores/capturar-despacho.mjs) record the 3D viewer of the page for browsers without WebGL. They need that viewer, Chrome and `playwright-core`.

## License

The code is under [Apache-2.0](../LICENSE). `hornear.py` and `bola.py`, which import `bpy`, are offered under Apache-2.0 OR GPL-3.0-or-later, at your choice: here is the [GPL-3.0](../film/animatic/LICENSE-GPL-3.0.txt). The texts in `textos/` and in `generadores/errores.json` are under [CC BY 4.0](../LICENSE-texts.md). [RIGHTS.md](../RIGHTS.md) says what belongs to others.
