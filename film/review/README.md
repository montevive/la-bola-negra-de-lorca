# Review

A generated take can look right in a sheet of still frames and be wrong between them. An image model can move a door that nobody asked it to move. These scripts turn faults like those into numbers, so they can be found before a person watches the take, or before a video is paid for.

They point at places to look. The director decided.

The [ball simulation](ball-simulation/README.md) of act II is in its own folder (spoiler: it is about the vote).

## What each script finds, and what it misses

| Script | What it looks for | When it reports | What it misses |
|---|---|---|---|
| `saltos.py` | One-frame jumps: the picture changes all at once in the middle of a take. | The change between two frames is over 2.5 gray levels out of 255 and over four times the median of that take. | Slow changes, and objects that pass through each other. It also reports fast real movement and normal cuts. |
| `restar.py` | What changed between two stills, for instance after a retouch. | Areas that differ by more than 40 out of 255 and cover more than 0.03% of the picture. You can pass another threshold. | Dark objects on a dark background. It lines the images up by size only, so if the camera shifts a little, edges all over the picture light up. |
| `palabras.py` | Missing, repeated or extra words. It prints every word with its start and end, from Whisper large-v3. | It has no threshold: you compare with the script. | How a line is said. Whisper also mishears words. |
| `identidad.py` | A face that is no longer the character. It compares each face with the character sheets (ArcFace). | It has no threshold: it writes the similarities. We took 0.40 or more as the same person, for faces at least 100 pixels wide. That is our own rule, not a standard. | Small faces. With faces of 60 to 80 pixels we only asked which of two people they looked more like. Age too: a mother who looked some 15 years older still got 0.43. It reads only the four largest faces of each frame. |
| `vggt_run.py` | Frames of one scene that do not fit in the same room. It rebuilds the room in 3D (VGGT) and draws a floor plan. | It flags cameras in impossible places: behind a surface, beyond the side walls, under the floor or above the ceiling. | One person out of place. The overall score can be high all the same, so mark each person with `--mark` and compare. |

**No script here counts balls.** In act II each member gets two balls to vote with, and one take showed three. The director saw it. After that we counted frame by frame, by eye.

## Helpers

| Script | What it does |
|---|---|
| `hoja.py` | Puts frames in a labeled two-column sheet for the director. |
| `voces_seguidas.py` | Joins the animatic lines of one character, with pauses, as a voice reference for a take. Needs the voices, which are not published. |
| `sustituir_replica.py` | Replaces one line in a voice reference. |
| `subir.py` | Uploads files to the addresses the video service gives. |

## Try two of them

You need uv and ffmpeg. From the root of your clone, this makes a two-second clip in which a white box appears from one frame to the next:

```bash
mkdir -p review-demo && cd review-demo
ffmpeg -v error -y -f lavfi -i "color=0x606060:size=854x480:rate=24:duration=2" \
  -vf "drawbox=x=300:y=180:w=120:h=90:color=white:t=fill:enable='gte(t,1)'" jump.mp4
uv run --no-project --with numpy --with opencv-python-headless python ../film/review/saltos.py jump.mp4
```

It prints `jump.mp4 mediana 0.0 [(1.0, 4.2)]`: the median change is 0, and at second 1.0 there is a jump of 4.2.

Now take one still from before the jump and one from after, and compare them. Again from the root of your clone:

```bash
cd review-demo
ffmpeg -v error -y -ss 0 -i jump.mp4 -frames:v 1 before.png
ffmpeg -v error -y -ss 1.5 -i jump.mp4 -frames:v 1 after.png
uv run --no-project --with pillow --with numpy --with scipy \
  python ../film/review/restar.py before.png after.png difference.jpg
```

It finds one area, covering 2.71% of the picture, and draws it in `difference.jpg`. The coordinates are those of the image enlarged to 1920 pixels wide.

## What the others need

- `palabras.py`: any video with speech, and faster-whisper. It runs on the CPU. Whisper is told that the language is Spanish.
- `identidad.py`: InsightFace with the `buffalo_l` model, a folder of character sheets and folders of `.jpg` frames. Ours are not published, except [three small ones](../../README.md#a-sheet-for-each-character).
- `vggt_run.py`: an NVIDIA GPU, the VGGT code and the `facebook/VGGT-1B` weights. Its distances in meters assume that the cameras are about 1.5 m above the floor. You can give another height.
- `hoja.py`: any images.

The `buffalo_l` and `VGGT-1B` weights are licensed for non-commercial use only. This project is an experiment. Check the license of each model before you use it. None is included here.

## What we learned from using them

A clean report does not mean a good take. Two jumps in scene I-2 got past the contact sheets, and we wrote `saltos.py` because of them. No script looks for a third ball. Each check covers one kind of fault, and somebody still has to watch the film.
