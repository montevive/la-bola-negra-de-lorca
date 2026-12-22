---
name: escena-seedance
description: Produce (or redo) a scene of «La bola negra de Lorca» at final quality with Seedance 2.5 on Higgsfield, fragment by fragment and with strict continuity. Covers frames with Nano Banana, takes grouped by camera with a reference voice, review with Whisper and contact sheets, cuts, a labeled edit, a second pass, upscaling with SeedVR2 and control of the credit budget. Use it for I-1, I-3, II or III-1, or to retouch shots of I-2, III-2 or III-3.
---

# Producing a scene with Seedance, fragment by fragment

This is the method used to produce I.2 (51 shots, 3:44) on 2026-10-08, after an attempt to do everything in one go came out "awful", with inconsistent characters and broken cuts. Everything is in `ejecuciones/20261004-115906-s1929/video/`:

| What | Where |
|---|---|
| Shot lists | `animatica/escaleta/<cuadro>-*.txt` |
| Animatic (Blender) | `animatica/` (`animatica.py`, `construir.py`, `decorados/*.py`); the timeline is in `animatica/salida/<cuadro>/calendario.json` |
| Production | `final/<cuadro>/` (`planos.json`, `tomas/`, `candidatos/`, `voces/`) |
| Tools | `final/*.py` (`planos`, `montar`, `rotular`, `inspeccion`, `cobertura`, `recortes`, `oir`, `registrar_peticiones`) |
| Character sheets | `referencias/personajes/*-hoja-a.png`; job ids in `referencias/personajes/trabajos.json` |
| What the director sees | `animatica/salida/revision/` |
| Helpers of this skill | `.claude/skills/escena-seedance/scripts/` |

## The director's rules (non-negotiable)

1. **Always fragment by fragment.** A fragment is some 8–18 shots with the same scene state (who is standing or sitting, what is on the table). Do not move on to the next one without the director's "approved".
2. **Frames before video, always.** Show the director the exact frames you are going to use and wait for approval. If you retouch a frame after the director's "go ahead", even if it is just a gaze, show it again. A "go ahead" approves only what the director saw.
3. **Also show the dialogue of the fragment**, in a table Shot | Camera | What happens / who says what, along with the plan of takes and its cost.
4. **Be strict in the inspection.** Before showing the director anything, review it yourself: faces against the sheet, objects and their position, extra chairs, gazes, color of walls and suits. The director spots everything ("be stricter"), and every flaw that the AI misses and the director sees costs trust.
5. **The budget is tight.** The credits have to last for the whole play. Work out the cost before launching, launch the minimum, prefer fixing things locally (audio, cuts) to regenerating, and do not spend on video unless you are sure.
6. **Cumulative video** of what is approved in `animatica/salida/revision/<cuadro>-aprobado.mp4`.
7. **Second pass:** whatever is approved with minor flaws goes to `final/<cuadro>/segunda-pasada.md`, and at the end it is decided whether to regenerate it, depending on the budget left.
8. **Record every prompt**: after each batch, `uv run python registrar_peticiones.py <cuadro> <sesión.jsonl> <AAAA-MM-DD>`.
9. Commit after each approved fragment, only with the JSON and .md files (no videos), in Spanish and with no emojis.

## Costs (Higgsfield, Ultra plan)

| Use | Cost |
|---|---|
| Seedance 2.5 `omni_reference`, 480p draft | 3 cr/s (from 4 to 30 s per take) |
| Seedance 2.5 at 1080p | 12 cr/s (not used: upscaling is done locally) |
| Nano Banana Pro, one image | 2 cr |
| Failed job | refunded |

Reference from I.2: the fragments cost between 68 and 418 cr, and the whole of I.2 about 1,100 cr. Estimate about 3 cr per second of take plus 10–20 % for repeats.

## Workflow of a fragment

### 1. Prepare
- Read the stretch of the shot list. `planos.json` (created with `python planos.py nuevo <cuadro>`) gives, for each shot, the camera, the duration, the lines and `fuente_fotograma`.
- Write the **continuity sheet** of the fragment: where each character is (standing or sitting, and in which place), which objects there are and exactly where (for example: hand bell at the left end of the table, letter face down in the center of the green folder, inkwell with pen and folded newspaper on the right), what changes within the fragment, and the clothes. A summary of it goes into every prompt.
- **Check the geometry against the Blender set** (`animatica/decorados/<decorado>.py`: positions of objects, marks and cameras) before deciding which side of the frame something goes on. In I.2 the bell in the shot toward the door was "corrected" by eye, it ended up on the wrong side and a take had to be redone (36 cr). Project the point onto the camera: with the forward vector `f` and the right vector `(f.y, −f.x)`, x = (right/forward) / (18/focal length).

### 2. Frames (Nano Banana Pro, 2 cr each)
- **Always start from an already approved frame of the same camera** and edit it: «La imagen 1 exactamente igual: mismo encuadre, …, mismos objetos en los mismos sitios. Único cambio: …» ("The first image exactly the same… Only change: …"). Ask for a single change per edit.
- Close-ups come from a **crop of the approved medium shot** (ffmpeg crop), which is uploaded and upscaled with «Esta misma imagen en alta calidad y nítida: mismo encuadre…» ("This same image, sharp and in high quality…").
- **Face drift.** Each chained edit moves the face a little further away; the father ended up looking like Stalin (thick dark mustache, quiff). To fix it, edit only the head with the face of the approved close-up as reference: «la cara y el pelo del señor son exactamente los del hombre de la imagen 2 (misma persona)…, pelo peinado hacia atrás, sin tupé» ("the gentleman's face and hair are exactly those of the man in the second image…, hair combed back, no quiff"). **Always compare a crop of the face with the character sheet** (ffmpeg crop + hstack), even in wide shots.
- **False nsfw:** a frame **uploaded** together with the character sheet gives false positives. Images referenced by job id combine with no trouble.
- If you give a composition reference (another image with another framing), Nano Banana copies the composition. To change just one detail, use a single image.
- **Say what each reference passes on and what it does not** (an idea from alchaincyf/seedance-skill): «de la imagen 2 toma solo la cara y el pelo; no heredes su encuadre, su luz ni su fondo» ("from the second image take only the face and the hair; do not inherit its framing, light or background"); «de la previz toma la cámara y la posición; no heredes su material ni sus colores» ("from the previs take the camera and the position; do not inherit its material or colors"). Without that sentence, Nano Banana copies what it should not or adds what it sees (on 2026-10-09 it twice put a man seen from behind at the edge of the Sister's shot).
- **Work out the gaze before asking for it:** with the positions from Blender, get the angle between "toward the camera" and "toward the other person" from the eyes of the one who looks. If the other person is almost on the axis (in I.1, Carlos sitting and looking at his sister: 11° to one side and 10° up), ask for «casi de frente, la cabeza apenas girada, los ojos justo al lado del objetivo» ("almost facing us, the head barely turned, the eyes right next to the lens"); with «mira a la izquierda» ("looks to the left"), Nano Banana turns him to profile and the gaze goes far away.
- **Gazes: solve them with the camera, not with the text.** Nano Banana has poor control over where eyes look. Put the camera on the side of what is being looked at, close to the gaze axis and at the height of the person being looked at (lower, if that person is sitting), so that the eyes pass next to the lens. If needed, a guide line rendered in Blender from the eyes to the target, as a reference, works better than describing it.
- Typical failures to look for:
  - an extra chair;
  - an object that changes place or disappears;
  - a wall of another color;
  - visible text on the letter;
  - a character facing the wrong way (for example, Carlos facing the door instead of the table);
  - a gaze too close to the lens;
  - **cross-eyes**: with the head turned, the near eye looks to the side but the far one stays centered, looking at the camera. Enlarge each eye at full resolution (ffmpeg crop + scale) and check that both irises are on the same side; Seedance inherits it for the whole take (I.1, 2026-10-09: three takes, 135 cr, redone because of this).
- Launch in batches (`generate_image_batch`), up to 2 variants if in doubt. Write down each job id in `final/<cuadro>/trabajos-fotogramas.json`.
- Put together the labeled sheet for the director: `uv run --with pillow python scripts/hoja.py salida.jpg img1 "rótulo 1" img2 "rótulo 2" …` (a 2-column grid).

### 3. Reference voices
- For the character who speaks on screen, mix the lines of the stretch in their places, with those of the other character off screen: `uv run --with numpy python voces.py A B` → `voces/PAA-PBB.mp3`. That script is in `final/I-2/voces.py` and reads the timeline of I-2; for another scene, copy it to `final/<cuadro>/` and change the path of the timeline.
- For the one who only answers, join just that character's lines with gaps of about 1.6 s (longer if there is a gesture in between): `uv run --with numpy python scripts/voces_seguidas.py <cuadro> salida.mp3 <inicio1> <inicio2> … [--huecos 1.6,2.6] [--cola 1.5]`. The starts are the seconds in the timeline.
- Seedance rejects references shorter than 3 s.
- **Pronunciation:** Seedance copies the reference voice, so if the animatic mispronounces a word («azajar» for «azahar»), writing it correctly in the prompt is not enough. Regenerate that line with `seed_audio` and the character's voice (`reparto.yaml`), spelling the word the way it sounds («azaar»), check it with Whisper and paste it into the mix with `scripts/sustituir_replica.py`.

### 4. Upload to Higgsfield
`media_upload` with a single file returns a huge response that does not fit. Ask for 20 names (yours plus `relleno-N`) so that the response is saved to a file, trim it to the first N entries with python, and then:

```
python scripts/subir.py resp.json <carpeta> subidos.json nombre1 nombre2 …   # PUT of each file, prints media_id
```

Then, `media_confirm` (with `type` image or audio). The relleno (filler) names are not uploaded.

### 5. Takes (Seedance 2.5)
- **Group by camera:** one take per camera with all its lines of the fragment, in order, as long as the state does not change. Examples from I.2:
  - father P26–P32: 21 s, with Carlos's answers off screen;
  - Carlos P27/29/31/38/42: 14 s;
  - close-ups: 9–14 s.
- **Chain:** if a camera needs several takes, the next one starts from the last frame of the previous one (ffmpeg `-sseof -0.2`, uploaded). If the character is still, several takes can come from the same frame in parallel.
- Movements (sitting down, standing up, walking to the barometer) are done with `start_image` + `end_image`, both approved.
- Parameters: `model: seedance_2_5`, `mode: omni_reference`, `resolution: 480p`, `draft: true`, `aspect_ratio: 16:9`, `generate_audio: true` (also in shots with no dialogue, so that bells, footsteps and doors can be heard), `use_unlim: false`, whole-number duration ≥ that of the audio.
- Prompt template (it was sent in Spanish: fixed shot, exact continuation of the initial image; who, where and in what posture; whom the character looks at and what the character says; what the other one answers off screen; the continuity sheet; each sentence only once; voices and rhythm exactly as in the reference audio; no music; realistic, cinematic):
  > Plano fijo, continuación exacta de la imagen inicial. [Quién, dónde, postura]. Mira a [quién] (a la [izquierda/derecha] de la cámara, nunca a cámara) y dice con su voz [grave y seca…], en castellano de España: «…». [El otro], fuera de cuadro, contesta: «…». [Hoja de continuidad: qué no cambia; nadie toca nada]. Cada frase una sola vez. Las voces y el ritmo, exactamente como en el audio de referencia. Cámara fija. Sin música. Realista, cinematográfico.
- Shots of Carlos with the father in the foreground show only the back of the father's neck: no hands, no newspaper.
- Write down each job id in `trabajos-tomas.json`.

### 6. Review each take (before showing anything)
- **Whisper (large-v3) word by word:** `uv run --with faster-whisper --with numpy python scripts/palabras.py tomas/X.mp4 …`. Look for missing, repeated, out-of-order or cut-off sentences, and for extra words. If a word sounds doubtful, run Whisper again on that bit alone (ffmpeg `-ss/-t` to wav).
- **Contact sheet** of 12 frames:
  ```
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 X.mp4)
  ffmpeg -i X.mp4 -vf "fps=12/$d,scale=427:-2,tile=4x3" -frames:v 1 hoja.jpg
  ```
  This ffmpeg has no `drawtext`; the labels are made with `scripts/hoja.py`.
- Look at: the face against the sheet, objects and their position throughout the take, gazes, the actions asked for (the step, looking at the hands, the turn of the head) and that nobody else enters the frame.
- **First frame against the starting one:** put the first frame of the take next to the `start_image`. Seedance sometimes does not respect it (in I.1, P62 began with Carlos twice as large and outside the doorway) and the sheet of frames that the director saw is no longer valid. If the character leaves the frame, also give an `end_image` with the empty set to tie the framing at both ends.
- **Eyes, one by one:** a strip of 16 frames cropped to the eyes and enlarged (`crop` + `scale=…:flags=lanczos,tile=8x2`). Both irises must go to the same side throughout the take.
- **Score the take** (an idea from LearnPrompt/awesome-seedance) from 0 to 2 on: dialogue, identity (face, hair, clothes), continuity (objects and positions), gaze and eyes, actions asked for, sound, and cleanliness (nobody extra, no text). Each flaw, with its exact second and **a single concrete fix**; when repeating, change only that input. A 0 in any item is not shown to the director without saying so.

### 7. Local fixes (no credits)
- **Off-screen line that comes early or should not be there:** mute it in the take and let the other character say it in their own shot:
  ```
  ffmpeg -i X.mp4 -c:v copy -af "volume=enable='between(t,A,B)':volume=0" X-mezcla.mp4
  ```
- **Bad audio with the speaker seen from behind or off screen:** paste the audio of another take.
- **Cutaway** (`insertos` in `planos.json`, `montar.py` puts it in the edit): if a continuous take has a brief flaw (objects passing through each other, an odd gesture), cover those seconds with another character in silence, alone in the frame and in the same posture as at that moment; the sound of the take goes on underneath. Check frame by frame that the mouth is closed for the whole stretch. In I.1 it covered the hat and the branches that went through the basket in P21.
- **Reframing** (`encuadre` in `planos.json`): to leave out someone at the edge without regenerating, crop in 16:9 (fractions of the image). It comes out softer; write it down for the second pass.
- **Brief repetitions or stumbles:** leave the repetition out when cutting, or write them down for the second pass if they sound natural.

### 8. Cuts, edit and delivery
- Cuts by line: `uv run --with faster-whisper --with numpy python cobertura.py <cuadro> frases 26=tomas/A.mp4 28=tomas/A.mp4 27=tomas/B.mp4 …`. It searches in order within each take; `@t` forces it to search from second t.
- **End of a cut before the other's voice:** if the other character answers in the same take, use the energy of the audio to measure where that voice starts (Whisper puts word edges a few tenths early or late) and cut before it; otherwise the first word slips in and is then repeated in that character's shot (P22 of I.1).
- Two consecutive shots from the same take (e.g. P21 and P22 with the wide camera) go **back to back, with no gap**: join the end of one with the start of the other by hand.
- Afterwards, **review the ends by hand**: sometimes they cut the last word (for example «y no le hice caso», «coche»). Also look at the pauses that the shot list asks for (for example «~ 2» after «Tú estás enfermo»).
- Shots with no line (hands, wide shots with movement) get `elegida` and `recorte` by hand in `planos.json`. If the take brings its own effects (bell, footsteps), set `audio: nativo` and `efectos: nativos`.
- Edit, label, inspect and check:
  ```
  python montar.py <cuadro> A B
  uv run --with pillow python rotular.py <cuadro> A B
  uv run --with pillow python inspeccion.py <cuadro> A B
  ```
  Then, Whisper over the complete edit. Copy `-rotulado.mp4` and `-inspeccion.jpg` to `animatica/salida/revision/<cuadro>-<frag>-PAA-PBB.*`.
- Show the director the video, the sheet, what was checked, what goes to the second pass and the cost. With the director's "approved":
  - `aprobado: "<frag>"` in the shots;
  - `montar.py <cuadro> 1 N` and `rotular.py` for the cumulative video → `<cuadro>-aprobado.mp4`;
  - `registrar_peticiones.py`;
  - commit.

## Upscaling to 1080p (SeedVR2, locally)
- **Method:** SeedVR2 **3B** (`seedvr2_ema_3b_fp16.safetensors`, numz implementation `inference_cli.py`, batch 33, `--vae_encode_tiled --vae_decode_tiled`). The director approved it over the 1080p version from Seedance, which would cost 12 cr/s.
- **What is upscaled:** the `elegida` takes in `planos.json` (list in `escalar-v2.txt`) → `tomas/X-seedvr2.mp4`, 1920×1080, 24 fps, same frames and `-c:a copy`. Then `elegida` is changed to the upscaled version and the edit is made again (`montar.py` already outputs 1920×1080).
- **DGX Spark**:
  - setup archived in `<network archive>/seedvr2-escalado/`, with Docker `unsloth/unsloth:dgxspark-latest`;
  - **a single process**, `--memory=70g --memory-swap=70g` and a watchdog (available memory < 25 GB → kill): it already hung once from running out of unified memory;
  - do not touch other people's containers.
- **the two-GPU machine:**
  - a single GPU (number 0) at any power limit (the director, 2026-10-12: "it's fine if it runs at 300 W if you're only going to use one GPU");
  - both GPUs (confirmed on 2026-10-10) only if `power.limit` is ≤ 200 W on both (`sudo nvidia-smi -pl 200` is set by the director and is lost on reboot: the UPS alarm went off with both GPUs at 100 % and no limit);
  - `systemd-run --user --scope -p MemoryMax=56G …` with a watchdog.
- **NAS:** hard NFS mount, always use `timeout`.

## Mistakes that already cost us
- Editing the whole scene in one go, trimming to the durations of the animatic, gave cuts that swallowed sentences. The rule: find the sentence with Whisper and keep at least the duration of the animatic.
- Frames without a continuity sheet: newspapers that appear, hands that change, extra objects.
- Frames derived from a frame whose face had already drifted: the drift is inherited.
- An "obvious" retouch without working out the geometry (the bell).
- Launching video with a retouched frame that the director had not seen.
- Joining cuts by hand with `ffmpeg -f concat` (demuxer): the audio of each cut lasts a few hundredths of a second less than its video and is chained back to back, so it runs a little further ahead with each cut (in I.3, fragment B, ~0.34 s at the end; the director noticed). Join with the `concat` filter, padding the audio of each cut up to its video (`apad,atrim=0:<duración del vídeo>`).
- A face fixed with the one from another frame (image 2) can also bring along the head size and hair volume of that image: in P22 of I.3 the head came out large for the body. Always compare the head/shoulders proportion with the frame before the fix, and in the prompt ask for «sin agrandar la cabeza ni el pelo» ("without enlarging the head or the hair").
- In a shot with movement (start_image + end_image), the character's face has to be the same in both images: if each one carries a different face (from chained edits), Seedance morphs one into the other during the take (P7 of I.3). Before launching, compare the face at the start with the one at the end and, if they differ, give both the same reference (a crop of the head from the approved shot, not the whole shot, which makes it copy the composition).
- Seedance can use the end_image as the start and do the action backward (P7-d of I.3): always check the first frame of the take against the initial image.
- A new framing taken from an enlarged crop of an approved shot carries false texture (wavy walls) and another color: correct the wall with an approved shot as reference and take the other frames of that framing from the corrected one (I.3, Carlos's shots).
- Before the frames, check that the action makes sense in the space, not only in the stage direction (in I.3 the Mother turned off the light with both of them inside: it was changed to turning it off from the door, on the way out).
- When the cameras of a new set were taken from the previs and the approved wide shot, many continuity errors came out (II, 2026-10-13): different streets through the picture window, extra bowls, ballot boxes apart or of another color, a floor of another material, glass down to the floor with no baseboard. Before showing the cameras: write in the continuity sheet a list of **invariants of the set** and check it camera by camera, with enlarged crops of each object (the sheet at small size is not enough). Give as reference **crops of the approved wide shot** (the street, the table) instead of the whole wide shot, and review the wide shot too: the one of II had three bowls.
- **Chained edits = loss of realism** (II, 2026-10-13): each pass of Nano Banana re-encodes the image and adds oversharpening, saturation and a pattern of dots; from 3–4 edits in a row it shows (the director saw it in the wide shots with 6–7 people). Shots with many people are made **in a single pass from the clean approved frame**, with numbered colored marks (one ellipse per person on their armchair or place, drawn with PIL and uploaded) and the prompt «añade a cada persona en la marca de su número y borra las marcas» ("add each person at the mark with their number and erase the marks"). Nano Banana cannot tell well which is "the second armchair from the left"; with a mark it does get it right. At most, one fix afterwards. If the color drifts, match it locally with `final/II/herramientas/igualar.py` (Reinhard in Lab + nlmeans), but the lost texture does not come back.
- **Geometric objects (the balls of the vote):** Nano Banana and Seedance draw spheres like eggs, and each edit deforms them again. They are redrawn with **gpt-image-2** over a crop of the bowls (in 3:2, so that it does not deform them) and pasted locally: in the frames with `final/II/herramientas/pegar_cuencos.py` and in fixed-camera takes as a fixed layer with ffmpeg `overlay`, after measuring the shift from Seedance's reframing (II, P11: −7, −21 at 854×480). Reference: `final/II/candidatos/ref-cuencos-gpt.png`.
- **Placing someone in a specific spot (a half-hidden armchair, an orientation):** Nano Banana does not obey even with colored marks; it puts the person wherever is easy. What works is **gpt-image-2 with a mask**: crop the area in 3:2 or 2:3, a mask that is transparent only where the person goes, the character sheet as the second image, and paste locally only the area of the mask (II, P11, 2026-10-13; scripts in `final/II/herramientas/`, with our own OpenAI key). Turning a piece of furniture: first the empty piece (with an ellipse pointing at it) and then the person.
  - gpt-image-2 often **reframes** its output (it scales and shifts the whole image): before pasting, register it against the original crop with ORB + ECC using only the area outside the mask (`final/II/herramientas/`: `mascara.py` prepares crop and mask, `gptm.py` calls gpt-image-2, `pegar_full.py` registers and pastes), and paste with the transform in coordinates of the full frame; that way the head or feet that stick out of the crop are not cut off.
  - Small figures in a wide shot: a small enlarged crop (4×) around the armchair; with the large crop it draws the person at twice the size. Leave out of the mask whatever is in front (front armchair, side table) and check which way the seat faces in the approved set, not in Blender.
  - If the person has to be in front of something that gpt-image-2 has erased, cut the person out with `rembg` (model `u2net_human_seg`) and paste only the silhouette.
  - Do not give it as reference a frame with another framing (it copies the whole frame): describe the object in words.
  - To seat one or two people in a simple empty set (close shot, large armchairs), Nano Banana Pro with the set and the sheets by job id preserves furniture and framing better than gpt-image-2, which changes the armchair (II, fragment B).
- Seedance slips in stray words («¡Gracias!», «¡Suscríbete!») in takes with no dialogue: always run Whisper and mute them locally.

## Subtracting frames (2026-11-10)
Before showing a start/end pair, or a retouch, run `scripts/restar.py A.png B.png salida.jpg [umbral]` on it:
it paints in red what changes and lists the areas. Whatever differs beyond what was asked for (a piece of furniture that appears, an armchair
that moves) is what Seedance will make emerge halfway through the take. In P43 of II (2026-11-10) a
"table" slipped in next to the Father this way: the approved end frame had a leather bulge that was not in the start frame.
- Chaining edits with gpt_image_2 degrades the frame (watercolor texture, blurry joints). Restore with `flux_3_image` («esta misma fotografía… devuélvele calidad de fotografía real», "this same photograph… give it back the quality of a real photograph") and use FLUX for the edits on approved frames: the subtraction gives 0.0–0.1 outside the change (II, 2026-11-11).
- Seedance cannot move a small ball in a physical way (five attempts in P53 of II: it makes it roll toward the camera, duplicates it or makes it disappear). Before spending, simulate in Blender (`final/II/rehacer/simulacion-P53/`) and, if the action is small, leave it out of frame: cut on the cause and put the sound over the cut.
- Check the size of small objects against a reference in the same shot (loose balls versus those in the bowls): FLUX and Seedance enlarge or shrink them.
