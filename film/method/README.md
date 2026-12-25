# The method

A skill is a text file that Claude Code reads before a kind of task, so that it does the task the same way each time. This is the one it followed to make the scenes of the film. It has the director's rules, the costs, the steps for one fragment of a scene, and a long list of mistakes that already cost us money.

**Mild spoilers:** some examples come from the vote in act II and from other scenes.

| File | What it is |
|---|---|
| [SKILL.md](SKILL.md) | The English translation, made for this repository. |
| [SKILL.es.md](SKILL.es.md) | The original in Spanish, as the agent used it, in its last version (November 11, 2026). We took out personal names, the names and folders of our machines, and where a key was kept. |

There is nothing to run here.

## What it covers

1. Prepare a fragment: a run of shots with the same scene state (what is on the table, who is sitting, who is standing). The skill suggests 8 to 18 shots. In practice they ran from 3 to 22.
2. Make the frames and show them to the director.
3. Prepare the reference voices.
4. Upload everything to Higgsfield, the service that gave us the image and video models.
5. Generate the takes, grouped by camera.
6. Review each take before the director sees it.
7. Fix what can be fixed without paying.
8. Cut, edit and deliver.

If you read only one part, read "Mistakes that already cost us".

## Read it as a working document

It was written for one production and changed as we learned, so it has things that did not last:

- **Upscaling.** It explains SeedVR2, because that is what we used at first. In November 2026 we moved to Topaz. [editing/](../editing/README.md) says why, with figures.
- **Costs.** The prices are those of our plan at the time. The skill gives 12 credits a second for Seedance at 1080p. Our notes from November and December give 16, and that is what we paid.
- **Models.** It says what Nano Banana, GPT Image or Seedance did badly in October and November 2026. Other versions may behave differently.
- **Workarounds.** Several are for one computer, such as an ffmpeg without the text filter.

It does not guarantee a good scene. The director still turned down frames and takes made by following it.

## Finding the files it names

The paths are those of our private repository:

| In the skill | Here |
|---|---|
| `animatica/` | [animatic/](../animatic/README.md) |
| `final/*.py` and `final/<cuadro>/planos.json` | [editing/](../editing/README.md), except `mezclar_sonido.py`, which is in [sound/](../sound/README.md) |
| `.claude/skills/escena-seedance/scripts/` | [review/](../review/README.md) |

Some things it names are not published: the takes and frames, the character sheets (except [three small ones](../../README.md#a-sheet-for-each-character)), the job records, `voces.py` and the compositing tools in `final/II/herramientas/`. "The two-GPU machine" is a computer with two RTX 3090 Ti cards.

The prompt templates are in Spanish, because we used them in Spanish. The translation keeps them, and explains in English the ones you need to follow the text. Most of the prompts we kept are in [prompts/](../prompts/README.md), which says what is missing (spoilers for every act).
