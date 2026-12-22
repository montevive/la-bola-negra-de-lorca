# A ball falls off a table

**Spoiler:** this shot is in the middle of the vote in act II.

In shot 53 of act II, Don Pancracio counts the balls of the vote, turns and walks away. His hip brushes the table and a black ball falls. The video model could not do it alone: the ball rolled off by itself, or ended up where it could not be. In the second pass we left the fall out of the picture: you heard it and did not see it. In the third pass we redid the shot, with this Blender simulation as the motion guide for the model. In the finished film one ball falls, and you can see it on the floor.

The take is not a copy of the simulation.

## How it works

1. `calib.py` works out the camera from the frame: it takes three corners of the tabletop as we measured them in the picture, searches for the fourth, and assumes a table of 1.80 by 0.893 m. It writes `camara.json`.
2. `puntos.py` uses that camera to turn points marked in the picture (hands, feet, balls, bowl, ballot box) into places on the table or the floor. It writes `puntos.json`. The simulation takes only the balls from it.
3. `claves2.py` writes the walk: where each foot lands, how the hips rise and fall, how the arms swing. Its first argument is how close the walker passes: the nearest point of the path of the hips, in meters across the table, on the scale where the edge is at 0.893. So 0.98 is about 9 cm from the edge.
4. `escena.py` builds the scene and lets it run. The walker is the mannequin of the [animatic](../../animatic/README.md), and is animated. The table and the balls are not: they move only if something pushes them.
5. `medir2.py` says how far the table moved, which balls fell and the most that any other ball moved.

Not everything comes from the camera. `claves2.py` sets by hand the path of the walk and where the hands rest on the table, and it moves the fifth black ball: the camera put it 1 cm outside the table, and we placed it 2 cm inside the edge.

| In the simulation | Value |
|---|---|
| Table | 18 kg |
| Balls | 5 black and 2 white, 12 g each, 1.6 cm radius |
| Physics engine | Bullet, inside Blender, 40 steps per frame and 60 iterations |
| Length | 120 frames at 24 fps: 5 seconds |

The size of the table and the weights are assumptions.

## Run it

You need uv, Python 3 and Blender (we used 5.2). If Blender is somewhere else, set `BLENDER`. From the root of your clone:

```bash
cd film/review/ball-simulation
BLENDER=${BLENDER:-/Applications/Blender.app/Contents/MacOS/Blender}
uv run --no-project --with numpy --with opencv-python-headless python calib.py
uv run --no-project --with numpy --with opencv-python-headless python puntos.py
python3 claves2.py 0.98 walk.json
mkdir -p out
"$BLENDER" -b -P escena.py -- walk.json out
python3 medir2.py out
```

On our Mac it took about 12 seconds, most of it drawing the frames. The last line is:

```text
out mesa 5.5 cm caen [('negra5', [1.24, 0.97])] otras se mueven máx 3.2 cm
```

The table moved 5.5 cm. One ball fell, the fifth black one, and the numbers are where it was in the last frame, still rolling, in meters from a corner of the tabletop. In that last frame, the others were at most 3.2 cm from where they started, relative to the table. Along the way, one got as far as 3.9 cm.

`out/` also holds `registro.json`, with the position of everything in each frame, and two sets of images: `cam`, from the camera of the shot, and `cen`, from above. With these numbers our copy gave the same `registro.json` as the original run, byte for byte. Another version of Blender may not.

`corre2.sh` runs steps 3 and 4 for one distance and prints which balls fell. It needs `camara.json` and `puntos.json`, zsh, `timeout` and Blender at the macOS path. It deletes the output folder you name and makes it again.

## What it does not prove

The ball that falls is the one we placed by hand, near the edge. And the result depends on how close the walker passes. We ran twelve distances with this code:

| First argument of `claves2.py` | Balls that fall |
|---|---|
| 0.94, 0.95 | 1 |
| 0.955, 0.96, 0.965, 0.97, 0.975 | 2 |
| 0.98, 0.985 | 1 |
| 0.99, 1.00, 1.03 | 0 |

Half a centimeter changes the ending. We did not predict what would happen: we picked 0.98 because one ball fell, as the scene needed. The simulation shows a way the ball can fall that obeys physics. It does not show that it would.

## License

Any file that imports `bpy` is offered under Apache-2.0 OR GPL-3.0-or-later, at your choice. The rest of the code is Apache-2.0. The texts: [Apache-2.0](../../../LICENSE) and [GPL-3.0](../../animatic/LICENSE-GPL-3.0.txt).
The prompts and shot lists of the film are CC BY 4.0 ([LICENSE-texts.md](../../../LICENSE-texts.md)). [RIGHTS.md](../../../RIGHTS.md) covers what is not ours.
