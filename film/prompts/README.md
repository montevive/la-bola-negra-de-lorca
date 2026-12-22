# The prompts

[prompts.csv](prompts.csv) holds 2,336 prompts from the making of the film, October 8 to December 18, 2026. **Spoilers:** they describe every act, ending included.

It is mostly what we asked for, not what we kept. Rejected attempts are in it too. Many rows repeat a prompt: there are 1,792 different ones.

## The columns

The file is in Spanish, header included.

| Column | Meaning | Values |
|---|---|---|
| `cuadro` | The scene it was made for. | `I-1` to `III-3`, and `personajes` for four character sheets |
| `fecha` | The date, in Madrid time. | 2026-10-08 to 2026-12-18 |
| `herramienta` | The service or program. | Higgsfield (1,937), MMAudio (399) |
| `modelo` | The model. Empty in 193 sound rows. | `seedance_2_5` (752), `nano_banana_pro` (498), `nano_banana_2` (258) and others |
| `tipo` | What was made. | `imagen` (1,178), `vídeo` (759), `sonido` (399) |
| `plano` | The shot. Empty in 1,594 rows. | such as `P23` |
| `prompt` | The text we sent. | |

The image and video prompts are in Spanish, with very few exceptions. The sound prompts are in English.

| Scene | Image | Video | Sound |
|---|---|---|---|
| I-1 | 209 | 143 | 111 |
| I-2 | 116 | 103 | 56 |
| I-3 | 302 | 130 | 77 |
| II | 475 | 328 | 129 |
| III-1 | 72 | 55 | 0 |
| III-2 | 0 | 0 | 14 |
| III-3 | 0 | 0 | 12 |
| Character sheets | 4 | 0 | 0 |

III-1 did have sound prompts, for 44 cuts. They are not in this file but in [sound/](../sound/README.md) (spoiler).

## Read it with care

- **Image and video rows are requests.** Each is one job sent to the service. We removed the job numbers and the links.
- **Sound rows are not.** They come from the prompt files of each scene. Repeats of the same prompt for the same shot are left out, and the date is the day the file entered our repository.
- **The scene comes from our job records.** Requests of October 8 that are in no record are filed under I-2, the scene we were making that day.
- **It is not complete.** The image and video requests of III-2 and III-3, made on October 7, were not logged. The sound prompts of III-1 are in another folder. Also missing are a few images we edited with OpenAI models without going through Higgsfield, and the takes made with the video models we ran on our own machines, Wan and LTX.
- **A prompt is half of the request.** The images and voices sent with it are not published, so sending the same text will not give the same picture.

## Count them yourself

From the root of your clone:

```bash
python3 - <<'PY'
import collections, csv
with open("film/prompts/prompts.csv", encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
print(len(rows), dict(collections.Counter(r["tipo"] for r in rows)))
PY
```

It prints `2336 {'imagen': 1178, 'vídeo': 759, 'sonido': 399}`. The file starts with a byte order mark so that Excel reads the accents: that is why the encoding is `utf-8-sig`.

How the prompts were written, and what went wrong, is in [method/](../method/README.md). The settings of the sound effects are in [sound/](../sound/README.md).

## License

The prompts are under CC BY 4.0 ([LICENSE-texts.md](../../LICENSE-texts.md)). Some prompts of I-1 quote lines from Lorca's fragment. Those are not ours to license ([RIGHTS.md](../../RIGHTS.md)).
