# The film workshop

**Spoilers:** the shot lists, timelines, edit lists and prompts in this folder tell the whole play, ending included. This README does not.

These are the tools and records behind the film of «La bola negra de Lorca», the [play](../play/README.md) an AI agent finished in October 2026. The film lasts 25 minutes: an introduction, the play (20 min 23 s), the credits and some failed takes. It is in Spanish. Watch it at [lorca.montevive.ai/en](https://lorca.montevive.ai/en/).

**There is no generated media here:** no frames, no takes, no voices, no sound. So you can follow how the film was made and run the parts that need only data, but you cannot rebuild it from this folder.

## How a scene was made

1. **Animatic.** We wrote a shot list for each scene. A program turned it into a timeline and Blender rendered it with mannequins and temporary voices.
2. **Frames.** Image models made the still each take starts from.
3. **Takes.** A video model turned each still into a moving shot with its spoken lines. Of the 759 video requests in our log, 752 went to Seedance 2.5.
4. **Review.** Scripts looked for jumps, wrong words, wrong faces and rooms that change shape. The director had the last word.
5. **Editing.** The chosen takes were trimmed and put in order. Those made at 480p were upscaled to 1080p.
6. **Sound.** Most voices are those of the takes. Most effects and the ambience were made apart and mixed under them.

A coding agent, Claude Code, ran the steps and followed written instructions, the skill in `method/`. Its rule: the director approves the frames before we pay for video.

## The folders

| Folder | What it holds | What runs without our media |
|---|---|---|
| [animatic/](animatic/README.md) | The Blender animatic: shot lists, sets, cast, timelines, and the study as a GLB file. | The tests and the shot list checker. |
| [editing/](editing/README.md) | Edit lists of the seven scenes, and the scripts that trim, join and label takes. | The script that starts an edit list, and a few that take any video. |
| [sound/](sound/README.md) | Prompts for the sound effects, and the scripts that clean and mix. | The mixer and the voice detector, with your own audio. |
| [review/](review/README.md) | Scripts that look for faults in frames and takes. | The ones that take any video or image. |
| [review/ball-simulation/](review/ball-simulation/README.md) | A physics simulation of one shot of act II (spoiler: it is about the vote). | All of it, with Blender. |
| [method/](method/README.md) | The skill the coding agent followed, in Spanish and in English. | Nothing: it is a text. |
| [prompts/](prompts/README.md) | 2,336 logged prompts for image, video and sound (spoilers for every act). | Any spreadsheet opens it. |

## Names you will meet

Scenes are named by act and number. A suffix such as `-v3` is the version of that scene. The number is not the same in every folder, because the timeline, the edit and the sound were redone at different times.

| Scene | Set | Set file |
|---|---|---|
| I-1 | the sitting room | `gabinete` |
| I-2 | the study | `despacho` |
| I-3 | the ironing room | `plancha` |
| II | the Casino, a private gentlemen's club | `casino` |
| III-1, III-3 | the gallery | `galeria` |
| III-2 | night exterior | `exterior-noche` |

`P23` is shot 23 of its scene.

## Language

Comments in the code are in English. Identifiers, commands and on-screen messages are in Spanish, as we wrote them. So are the shot lists and nearly all the image and video prompts. The sound prompts are in English.

## Before you run anything

The tools were written for one production, on macOS, with [uv](https://docs.astral.sh/uv/), ffmpeg and Blender 5.2. Some fonts and paths are those of a Mac. The heavy models ran on two GPU machines. Each README says what its folder needs and what will not work outside our setup.

Code is under Apache-2.0, except where a README says otherwise. Texts, prompts and data are under CC BY 4.0. See [LICENSE](../LICENSE), [LICENSE-texts.md](../LICENSE-texts.md) and [RIGHTS.md](../RIGHTS.md).
