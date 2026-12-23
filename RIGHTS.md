# Rights

What in this repository is not ours, where it is, and who it belongs to. Our own material is under the licenses in [LICENSE](LICENSE) (code), [LICENSE-texts.md](LICENSE-texts.md) (texts, prompts and data) and [LICENSE-media.md](LICENSE-media.md) (generated media).

## Lorca's fragment

Federico García Lorca died in August 1936. He left four handwritten sheets of «La bola negra», from 1935 and 1936: the list of characters and the opening of act one. They were first published in 1987.

- **In Spain** his text is in the public domain. His moral rights do not expire there: he has to be credited, and his text has to be left intact. [play/README.md](play/README.md#what-is-lorcas) says where his words end and the agent's begin.
- **In other countries,** the United States among them, the rules are different. We have not had the status of the fragment confirmed there. If you want to reuse it outside Spain, check first.

We claim no right over the fragment, and no license of this repository covers it. This is where it appears:

| Where | What there is of it |
|---|---|
| [play/fragment/](play/fragment/34-la-bola-negra.md) | The sheets alone, as the agent received them. |
| [play/](play/README.md) | The list of characters and the opening, 248 words, at the start of the finished play: `obra_final.md`, the PDF and the EPUB. |
| [simulations/](simulations/README.md) | The same, in the five runs: manuscripts, conversations, logs, finished plays, books and web pages. Plans and notebooks quote parts of it, and some later scenes repeat a line. |
| [film/](film/README.md) | Its lines, in the files of scene I-1: the shot list, the timeline, the edit list and some rows of `prompts.csv`. |
| [agent/](agent/README.md) and `film/animatic/pruebas/` | A few lines, as examples in the system prompt and as test data. |
| [README.md](README.md) and [play/README.md](play/README.md) | Its last two lines. |
| `media/book.webp` | Most of the opening, on yellow paper: a picture of two pages of the PDF. |

`agent/sample/` has a file with the same name, `34-la-bola-negra.md`. That one is an invented text, not Lorca's.

## Sources we consulted

Three volumes of Lorca's works in modern editions, and the biography by Ian Gibson, *Federico García Lorca*, published in two volumes in 1985 and 1987. **None of them is here.**

- **The agent's profile of Lorca,** [perfil-ucronico.md](agent/analisis/perfil-ucronico.md), was written from notes on them. It quotes about 40 phrases of Gibson's own prose, from that biography. They have from 2 to 14 words each. About a hundred more of its quotations, from Lorca, his family, his friends and his critics, are also in the biography. The profile does not name Gibson, on purpose: the phrases that it credits to «quien mejor lo ha estudiado» ("the person who has studied him best") are his. [agent/README.md](agent/README.md#the-profile) says how it was made.
- **The agent's system prompt,** `agent/agente_lorca/plantillas/sistema.md`, tells the first scene of act one as Lorca imagined it in the fall of 1935. The account is that of Cipriano Rivas Cherif, to whom he told it in Barcelona. It is about 60 words, nearly verbatim, and the file names him.
- **The tests,** in `agent/tests/` and `experiments/tests/`, use lines from other works by Lorca as test data, among them *Romance sonámbulo*, *Bodas de sangre* and *Los títeres de Cachiporra*. The longest has 20 words.
- **The calendar of the simulation,** `agent/config/calendario.toml`, takes dates and facts from the biography, and cites the chapter.
- **One tool result** in the five runs quoted other plays by Lorca. We removed that text and marked each place: see [simulations/README.md](simulations/README.md#what-we-changed).
- **The fine-tuning experiments** used poems, prose and plays by Lorca from those editions. The training data and the trained weights are not here either.

## Third-party resources in the film workshop

Our Blender animatic uses models and textures made by other people. **None of them is in this repository as a file.** The scripts in `film/animatic/` download them or expect them installed. If you run those scripts, these are the authors and licenses.

### MakeHuman: the character models

`film/animatic/personas/instalar.sh` downloads the packs, and `personas/generar.py` uses these pieces. Authors and licenses are those written inside each file.

| Piece | Author | License |
|---|---|---|
| `mindfront_f_dress_09`, `mindfront_f_dress_11` | Mindfront (Sweden) | CC BY 4.0 |
| `elvs_wavy_bob` | Elvaerwyn | CC BY (the file says "CC_by", with no version) |
| `toigo_male_suit_3`, `toigo_mj_cloth_shoes` | MRT | CC0 |
| `rehmanpolanski_hair_bun_brown` | Rehman Polanski | AGPL3 |
| `shoes04`, `short02`, `eyebrow001`, `eyelashes01`, `low-poly` (eyes), `teeth_base`, `tongue01`, and the skins `middleage_caucasian_female`, `young_caucasian_female` and `young_caucasian_male` | No author in the file. They come from the MakeHuman system pack, `makehuman_system_assets`. | CC0 |

The hair under AGPL3 is not included here, and neither is any model made with it. The character of the mother uses it: read that license before you share a model you build.

### Poly Haven: furniture and fabrics

`film/animatic/assets/polyhaven.py` downloads these from [Poly Haven](https://polyhaven.com), all under CC0:

- models: `wooden_table_02`, `painted_wooden_chair_01`, `wooden_stool_01`;
- textures: `stretch_poplin`, `rough_linen`, `knitted_fleece`.

In `film/animatic/decorados/plancha.json`, the outlines of the table, the chairs and the stool on the floor are the space those models take up.

### The study

Our own code and commands built every mesh in `film/animatic/study.glb`. The mannequins follow the skeleton of the "Basic Human" of Rigify, an add-on that ships with Blender: the names, positions and proportions of its bones. The skeleton itself is not in the file.

### The knock on the study door

It is the only sound in the film that was not generated with AI: ["Knocking on wood or door"](https://commons.wikimedia.org/wiki/File:Knocking_on_wood_or_door.ogg), by stephan, in the public domain on Wikimedia Commons. The recording is not in this repository.

### The typefaces of the books

The PDFs embed parts of three typefaces, Spectral, IBM Plex Mono and, in two of them, Liberation Serif. They are not ours, and each keeps its own license.

## Code adapted from other projects

**MMAudio.** `film/sound/efectos.py` and `film/animatic/efectos/efectos.py` load the model and generate the sound the way MMAudio's example script does, [demo.py](https://github.com/hkchengrex/MMAudio/blob/main/demo.py), and that part is adapted from it. MMAudio's code is under the MIT license:

```text
MIT License

Copyright (c) 2024 Sony Research Inc.

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

**VGGT.** `film/review/vggt_run.py` calls VGGT's public functions as its [README](https://github.com/facebookresearch/vggt) shows. The rest of the script is ours, and no file of VGGT is here.

## Models with non-commercial or special licenses

We used these models, among others. **None of their weights is in this repository.** The licenses are as we read them on December 22, 2026, and [tools.csv](tools.csv) has the rest.

| Model | License of the code | License of the weights | What we used it for |
|---|---|---|---|
| MMAudio, `large_44k_v2` | MIT | CC BY-NC 4.0 (non-commercial) | Most of the sound effects of the film, and its ambience. |
| MusicGen, `facebook/musicgen-medium` | MIT | CC BY-NC 4.0 (non-commercial) | Three pieces of music for a trailer that was dropped. It is not in the film. |
| Depth Anything V2, ViT-L | Apache-2.0 | CC BY-NC 4.0 (non-commercial) | A test that we rejected. It is not in the film. |
| VGGT, `VGGT-1B` | VGGT License | CC BY-NC 4.0 (non-commercial) | Checking that the frames of a scene fit in the same room. |
| InsightFace, `buffalo_l` | MIT | Non-commercial research only | Comparing faces with the character sheets. |
| LTX-2.3 | Apache-2.0 | LTX-2 Community License | The pendulum of the clock, in two shots of the film. |

Some scripts here load MMAudio, MusicGen, VGGT and InsightFace, and may download their weights. Read each license before you run them.

## Trademarks and other works

*La bola negra* is also the title of a Spanish film, in cinemas in 2026, that starts from the same unfinished play. Its production company registered that title as a trademark. This project has no connection with that film or with that company. We call the finished play and our film «La bola negra de Lorca». The files of the play that we sealed in October still say «La bola negra» inside.

## How to tell us about a rights problem

Open an [issue](https://github.com/montevive/la-bola-negra-de-lorca/issues) in this repository, or use the contact in the [legal notice of the site](https://lorca.montevive.ai/aviso-legal), which is in Spanish. Say which file it is and what right is affected.
