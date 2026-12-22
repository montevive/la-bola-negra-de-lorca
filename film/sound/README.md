# Sound

This folder holds the prompts of the sound effects and the scripts that cleaned and mixed the soundtrack. The audio is not published. We say here what was measured, not how it sounds.

## What the soundtrack is made of

- **Voices.** Most are those of the takes: the video model speaks the lines. MelBand-RoFormer separates them from the rest of the sound.
- **Effects.** MMAudio watches each shot, reads a short prompt and makes the sound that goes with it.
- **Ambience.** One continuous room tone per place, so the background does not change at every cut.
- **One real recording.** The knock on the study door in scene I-2 is ["Knocking on wood or door"](https://commons.wikimedia.org/wiki/File:Knocking_on_wood_or_door.ogg), by stephan, in the public domain on Wikimedia Commons. Everything else is AI-generated.

**The film has no composed music.** The piano in scene I-1 is played on stage, and its sound comes from the take. `musica.py` made three pieces with MusicGen for a trailer, and that trailer was dropped.

## The prompts

One entry per cut, written in English. Two scenes have two files.

| File | Cuts |
|---|---|
| [I-1-v3](I-1-v3/sonido-prompts.json) | 62. In three of them the sound was prepared separately (`disenados`), and two of those have no prompt. |
| [I-2-v3](I-2-v3/sonido-prompts.json) | 51 |
| [I-3-v2](I-3-v2/sonido-prompts.json) | 39. Versions 3 and 4 of the scene are patches on this one. |
| [II](II/sonido-prompts.json) (spoiler: the vote) | 71 |
| [III-1, the first 18 cuts](III-1/sonido-prompts-A.json) (spoiler) | 18, and the ambience. The prompt of the first is in two `pieces`. |
| [III-1, the other 26](III-1/sonido-prompts-BC.json) (spoiler) | 26. Only the prompts, with no settings. |
| [III-2](III-2/sonido-prompts.json) (spoiler) | 10 |
| [III-2, second version](III-2/sonido-v2-prompts.json) (spoiler) | 4 entries that replace three of those cuts |
| [III-3](III-3/sonido-prompts.json) (spoiler) | 12 |

The entries of II are numbered by the final edit, so they do not match the older shot list in [editing/](../editing/README.md) one to one. Each says which shot it covers in `plano`. The names in III-1 say it too: `B-P24-P26a` goes from shot 24 to part of shot 26. The first files of III-1 and III-2 and the III-3 file also record the seed, the settings and checks for voices. The `mix` note of the last two mentions a limiter at −1 dBFS: that was the first recipe. The current one is below.

## The mix

`mezclar_sonido.py` puts everything together:

| Track | Level | While someone speaks |
|---|---|---|
| Voice | as it comes | |
| Effects | −30 LUFS | 20 dB lower |
| Ambience | −40 LUFS | 6 dB lower |

"Someone speaks" means the voice track is above −45 dB, plus 0.3 s before and after. The result is normalized in two passes, aiming at −16 LUFS with peaks under −1.5 dBTP.

It works with any audio at 44.1 kHz. This makes a fake voice (a tone from second 2 to 5), two effects and an ambience with ffmpeg, and mixes them. From the root of your clone:

```bash
mkdir -p sound-demo/effects && cd sound-demo
ffmpeg -v error -y -f lavfi -i "sine=frequency=220:sample_rate=44100:duration=8" \
  -af "volume=0:enable='not(between(t,2,5))'" voice.wav
ffmpeg -v error -y -f lavfi -i "anoisesrc=color=white:sample_rate=44100:duration=4:seed=1" effects/P01.wav
ffmpeg -v error -y -f lavfi -i "anoisesrc=color=white:sample_rate=44100:duration=4:seed=2" effects/P02.wav
ffmpeg -v error -y -f lavfi -i "anoisesrc=color=pink:sample_rate=44100:duration=6:seed=3" ambience.wav
printf 'P01.mp4 4\nP02.mp4 4\n' > cuts.txt
uv run --no-project --with numpy --with scipy --with soundfile --with pyloudnorm \
  python ../film/sound/mezclar_sonido.py voice.wav cuts.txt effects ambience.wav mix.wav
```

It prints `mix.wav 8.0 s; voz en el 45 %`: eight seconds, and the other tracks are lowered for 45% of them. That is the 3 seconds of voice plus 0.3 on each side. It also leaves `mix.wav.crudo.wav`, the mix before normalizing. `cuts.txt` has one line per cut, a file name and its seconds, and each one needs a `.wav` of the same name in the effects folder.

## Voices nobody recorded

When MMAudio sees moving lips, it can invent a murmur, even with "speech, voices" in the negative prompt. `sonido-vad.py` lists the stretches where a detector (Silero) hears a voice, in the effects or in the voice track. `sonido-limpiar.py` reads those lists. In the effects, it lowers those stretches by 24 dB. In the voice track, it removes all the voice from shots with no line, and scraps under 0.3 s at the edges of the others: the end of someone else's line.

The detector can miss a voice, and it can take another sound for one. We also ran Whisper over the effects of I-1.

## What you can run

| Script | State |
|---|---|
| `mezclar_sonido.py`, `sonido-vad.py` | Run alone, with your own audio. The second needs faster-whisper, which brings the detector. |
| `efectos.py`, `musica.py` | Need an NVIDIA GPU and the models. `efectos.py` has the prompts of the 27 shots of the dropped trailer (spoiler: some describe act III). |
| `sonido-limpiar.py` | Needs your folders laid out like ours. Read its first lines. |
| `preparar.py`, `sonido-preparar.py`, `sonido.py`, `marcar_nuevos.py`, `minutaje.py`, `rehacer.sh` | Only to be read. They belong to version 3 of scene I-1 and need its takes and audio. |

## Before you use the models

The code of MMAudio and MusicGen is under the MIT license. **Their weights are under CC BY-NC 4.0, which does not allow commercial use.** Neither is included here.
