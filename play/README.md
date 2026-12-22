# «La bola negra de Lorca»

**This is not a play by Lorca.** Federico García Lorca wrote four handwritten sheets of «La bola negra»: the list of characters and the opening of act one. An AI agent built by Montevive AI wrote everything else.

The agent ran on Claude Opus 5.5. It lived 22 simulated days, from July 14 to August 4, 1936, in a story where the Spanish Civil War does not happen. The play has three acts and seven scenes, 4,344 words in Spanish: 248 are Lorca's, cast list included, and 4,096 are the agent's.

The play is published in Spanish only. This README does not tell the ending.

The real July 1936 still slips into that run. On days 5 and 6 (July 18 and 19), listeners mention news from Morocco on the radio, and the agent repeats it in its diary. Nothing the program itself wrote about that summer mentions Morocco or any news on the radio: the model brought that in. On day 6 the program did add a loud political argument at a café.

## Read it

| File | What it is |
|---|---|
| [obra_final.md](obra_final.md) | The full text, in Markdown. Its header gives away the plot. |
| [PDF](la-bola-negra-20261004-115906-s1929.pdf) | A 59-page book. The play starts on page 4: the editor's note before it gives away the plot. |
| [EPUB](la-bola-negra-20261004-115906-s1929.epub) | The same parts, for e-readers. Here too, the editor's note gives away the plot. |

The book holds more than the play. In the PDF:

- pages 1 to 3: cover and editor's note;
- from page 4: the play;
- from page 26: the agent's 103 notebook notes;
- from page 57: its letters.

The notebook and the letters, in the PDF and in the EPUB, were invented by a language model, like the rest of the agent's text. Lorca did not write them, and what they say about real people can be false.

**Spoilers:** the editor's note comes before the play, and both it and the notebook give away the plot. So does the header of `obra_final.md`, which quotes the agent's reasons to finish.

The header of `obra_final.md` gives the author as «Federico García Lorca (simulación)». "Simulación" is the point: the author is the agent, playing him.

The title inside these three files is «La bola negra». They are published exactly as they were sealed (see below). The name of the finished play today is «La bola negra de Lorca», to set it apart from Lorca's fragment.

## What is Lorca's

`obra_final.md` does not mark it. The PDF and the EPUB do, and so do the manuscript records. In [the manuscript index](../simulations/20261004-115906-s1929/manuscrito/indice.json) (spoilers: its version notes give away the last scene and who speaks last), every piece has an `origen` field:

- `manuscrito-1936`: it comes from Lorca's sheets. There are two such pieces, `personajes` (the list of characters) and `a1-gabinete` (the opening of act one).
- `nueva`: the agent wrote it. That is every other piece.

The program did not let the agent change what Lorca wrote, only add to it. It added one name to the list of characters, CRIADO (a manservant), on day 6. The opening was never touched.

In the text, Lorca's part ends when the sister asks «¿No quieres tocar el piano?» ("Don't you want to play the piano?") and Carlos answers «No.» Everything after that line is the agent's.

[fragment/34-la-bola-negra.md](fragment/34-la-bola-negra.md) holds those sheets alone, as the agent received them. From the file we used we removed only three header lines naming the source edition. With it you can [run the agent yourself](../agent/README.md).

## Licenses

- **The agent's text,** that is, the finished play without Lorca's part: CC BY 4.0 ([LICENSE-texts.md](../LICENSE-texts.md)).
- **Lorca's sheets,** in `fragment/` and inside the play: not ours, and not covered by any license of this repository. See [RIGHTS.md](../RIGHTS.md).

## Check the timestamp

On October 5, 2026, we made a manifest with the SHA-256 hashes of the play texts and books of the five runs, and timestamped it with [OpenTimestamps](https://opentimestamps.org). The manifest lists 14 files: the PDF and EPUB of all five runs, and `obra_final.md` of the four that have one.

| File | What it is |
|---|---|
| [seals/2026-10-05-manifiesto.txt](seals/2026-10-05-manifiesto.txt) | The manifest, in Spanish. |
| [seals/2026-10-05-manifiesto.txt.ots](seals/2026-10-05-manifiesto.txt.ots) | Its timestamp proof. |

The manifest was written in our private repository, so it names that repository's commit and its folder `ejecuciones/`. Those files are now in [simulations/](../simulations/), with the same names inside. Run this from the root of your clone:

```bash
awk 'length($1) == 64 { sub(/^ejecuciones\//, "simulations/", $2); print $1 "  " $2 }' \
  play/seals/2026-10-05-manifiesto.txt | shasum -a 256 -c
```

You should see 14 lines ending in `OK`. Where there is no `shasum`, use `sha256sum -c`. The `obra_final.md`, PDF and EPUB in this folder are copies of those under `simulations/20261004-115906-s1929/`, byte for byte.

That shows the files match the manifest. To check the date of the manifest itself, upload it and its `.ots` file to [opentimestamps.org](https://opentimestamps.org), or use the official client with your own Bitcoin node:

```bash
uvx --from opentimestamps-client ots verify play/seals/2026-10-05-manifiesto.txt.ots
```

The manifest is anchored in Bitcoin block 970063, mined on October 5, 2026, at 18:48:58 UTC. That proves these files existed by then. It says nothing about who wrote them.
