# Verse experiments that did not make it into the play

Could an open model write the agent's verse, in fixed meter, instead of a commercial one? These are the tests, made on October 4 and 5, 2026. **Nothing from this folder is in the published play:** the agent wrote it with Claude Opus 5.5 and no help from these models.

## What we tried

1. **Open models as they come.** Each got four prompts, twice, with seeds 1 and 2: a ballad of 16 lines, the same ballad with one by Lorca as an example, a short song, and an 8-line popular verse.
2. **Two fine-tunes of Gemma 4 31B** (QLoRA) on Lorca's poetry, prose and theater. The training pairs are reversed: Claude Sonnet read a real passage and wrote the request that could have produced it.
3. **Two Lorca poems in the prompt,** chosen by likeness to the request with BM25. No training.

`pruebas/modelos/metrica.py` counts syllables the way Spanish verse does and checks assonance, the rhyme of vowels only. It is approximate: of the 38 lines of a ballad by Lorca, it gives eight syllables to 36.

## What came out

Over the four ballads of each model:

| Model | Lines of eight syllables | Pairs that rhyme as asked |
|---|---|---|
| ALIA 40B, NVFP4 | 25% (21 of 84) | 14% (6 of 42) |
| ALIA 40B, Q8_0 | 22% (28 of 128) | 21% (13 of 63) |
| Qwen 3.8 27B, reasoning off | 36% (26 of 72) | 11% (4 of 36) |
| Gemma 4 12B, NVFP4 | 38% (24 of 64) | 9% (3 of 32) |
| Gemma 4 31B, Q4 | 64% (41 of 64) | 50% (16 of 32) |
| Gemma 4 31B, Q4, two Lorca poems in the prompt | 80% (51 of 64) | 88% (28 of 32) |
| Gemma 4 31B, NF4 | 89% (57 of 64) | 84% (27 of 32) |
| Gemma 4 31B, NF4, first fine-tune | 32% (21 of 65) | 28% (9 of 32) |
| Gemma 4 31B, NF4, second fine-tune | 58% (34 of 59) | 31% (9 of 29) |

A note on the row with two Lorca poems. Only two of these four ballads got the poems. The other two kept their single example and came out identical. On the two that got them, lines of eight syllables went from 18 to 28 of 32, and rhyming pairs from 4 to 16 of 16.

Compare within one kind of weights. Q4 and NF4 are two ways of storing a model in 4 bits. The Q4 rows ran on llama.cpp and the NF4 rows on transformers, and the same untrained model scores very differently on each.

- **Both fine-tunes made the verse worse.** They got better at predicting Lorca: the loss on texts kept apart went from 4.71 to 2.30, and from 4.73 to 2.31. They got worse at doing what the prompt asked.
- **Two poems in the prompt beat both fine-tunes,** for the price of a longer prompt. On the plain ballad, which got them with both seeds, 28 of 32 lines had eight syllables, against 10 of 37 and 18 of 30 for the fine-tunes. The poems ran on Q4 and the fine-tunes on NF4, so this comparison breaks the rule above. The training took 4 h 52 min the first time and 3 h 30 min the second.
- **Untrained Gemma on NF4 came close in meter without the poems:** 27 of 32 lines. In rhyme it did not: 11 of 16 pairs, against 16. So part of the gain on Q4 may be making up for the weights, not learning from Lorca. We did not test the poems on NF4.
- **Qwen with reasoning on** spent its 6,000 tokens in six of the eight prompts and returned nothing. No ballad came out.

These are small samples: four poems of each kind, two seeds.

## Why none of it is in the play

The counter measures meter and rhyme, not whether a poem is good. For that we built two blind sheets, each with 12 prompts answered by four models. We have no record that anyone scored them. The play was already finished, and we moved on to the film.

## What is here

| Path | What it does |
|---|---|
| `pruebas/modelos/` | The meter counter, the verse test and the choice of example poems. |
| `ajuste_fino/` | Cleaning the corpus, building the training pairs, training, comparing models, finding copied lines and making the blind sheet. |
| `pruebas/ajuste_fino/` | Speed and memory tests, and the server that runs the fine-tuned model on transformers. |
| `scripts/ajuste_fino/` | The training and serving commands for the GPU machine. |
| `tests/` | 43 tests of all this. |

Code comments are translated. Names, messages and the prompts to the models are in Spanish.

## What you can run

Both commands run from this folder and need [uv](https://docs.astral.sh/uv/). They use the environment of [the agent](../agent/README.md). The tests:

```bash
uv run --project ../agent pytest -q
```

The counter, on two lines by untrained Gemma. It prints each line, its syllables and its rhyme:

```bash
PYTHONPATH=pruebas/modelos uv run --project ../agent python -c '
from metrica import asonancia, silabas
for verse in ("El mediodía es un perro", "que muerde la persiana"):
    print(verse, silabas(verse), asonancia(verse))'
```

```text
El mediodía es un perro 8 e-o
que muerde la persiana 7 a-a
```

## What is missing

- **The training data and the example poems.** They come from protected editions. With your own converted corpus in `LORCA_DATOS` and an Anthropic API key, the code can build them again.
- **`luna.txt`,** the ballad used as an example in the verse test. It goes next to `prueba_versos.py`, which stops without it.
- **The weights** of the two fine-tunes, and the base models. Training needs an NVIDIA GPU. In our speed test, Gemma 4 31B in 4 bits peaked at 22.3 GB.
- **The result files.** The table above is what they add up to. A test in our own repository checks it against them.

Texts here are under CC BY 4.0 and code under Apache-2.0. See [LICENSE](../LICENSE), [LICENSE-texts.md](../LICENSE-texts.md) and [RIGHTS.md](../RIGHTS.md).
