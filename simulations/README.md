# The simulation records

In five runs, an AI agent built by Montevive AI lived as Federico García Lorca, from a simulated July 1936, and tried to finish «La bola negra», the play he left unfinished. These folders hold what each run left. The play we published, «La bola negra de Lorca», comes from the last one. It is not a play by Lorca.

**Read these records as fiction.** Every letter, and everything that a named person says or does here, was invented by a language model: none of it is by Lorca or by them, and what the records say about real people can be false. There are three exceptions. Lorca's sheets are his. Our prompt tells the agent some things that he really said or did, and the agent repeats a few of them. And our program adds events to some days: some come from his biography, and we made up the others.

The records are in Spanish, as they were written. The exception is the model's reasoning summaries, mostly in English. The program is in [agent/](../agent/) and the finished play in [play/](../play/).

## The five runs

| Run | Model | Seed | Rules | Ending | Days | Words | Logged | Recomputed |
|---|---|---|---|---|---|---|---|---|
| [piloto-1](piloto-1/) | Sonnet 5.5 | 1936 | 80 days, minimum length, may be set aside only on the last day | set aside | 80 | 3,657 | $5.82 | $5.07 |
| [20261003-214343-s1898](20261003-214343-s1898/) | Sonnet 5.5 | 1898 | as above | set aside | 80 | 5,794 | $6.16 | $5.34 |
| [20261004-092638-s1931](20261004-092638-s1931/) | Sonnet 5.5 | 1931 | up to 730 days, minimum length, may be set aside only on the last day | stopped by hand | 278 | 4,430 | $14.50 | $12.33 |
| [20261004-104256-s1927](20261004-104256-s1927/) | Sonnet 5.5 | 1927 | up to 730 days, no minimum length, may be set aside on any day | finished | 16 | 4,199 | $1.89 | $1.68 |
| [20261004-115906-s1929](20261004-115906-s1929/) | Opus 5.5 | 1929 | as above | finished | 22 | 4,344 | $7.52 | $7.52 |

Words are those of the manuscript at the end, Lorca's sheets included. The model is that of the agent and of the listeners, the model-played people it reads to.

**Two cost columns.** "Logged" is what the program wrote down at the time: $35.89 in all. Its price table charged Sonnet 5.5 cache reads at $0.20 per million tokens, and the official rate is $0.10. "Recomputed" applies the corrected table to the token counts in each log: $31.93 in all. The records keep the logged figure.

**This is not a controlled comparison.** The runs differ in rules, seed, model and program version, and the pilot's code was corrected midway. Five runs cannot tell which change made the difference.

The 1931 run was stopped by hand after day 278, with day 279 half done. Do not resume it: if you copy this run into your data folder as published, the program's `reanudar` command stops with `FileNotFoundError` on `<repo>/analisis/perfil-ucronico.md` and deletes nothing, because `config.json` has placeholder paths. If you also fill in real paths, it deletes `manuscrito/`, `plan/`, `otros/`, `lecturas/`, `cuaderno.jsonl` and `estado.json`, and then crashes, because the snapshot of day 279 is not here.

## How to read a run

| File or folder | What it is |
|---|---|
| `config.json` | Settings of the run: models, limits, quotas, finishing rules. A historical record: we changed only the paths of our machine to `<repo>`. |
| `estado.json` | Where the run stands: last day, cost, counters, how it ended. Its `hash_prefijo`, a hash of the fixed part of the prompt, cannot be reproduced from this repository: that prompt includes the catalog of Lorca's plays, which is not published. |
| `bitacora_tecnica.jsonl` | The technical log, one event per line. |
| `bitacora_tecnica.md` | The same log, readable, with long entries cut. The 1931 run has none. |
| `cuaderno.jsonl`, `cuaderno.md` | The notebook: ideas, doubts, decisions, diary entries. |
| `dias/NNN/` | One day: `circunstancias.json` (date, weather, visitors, events) and `mensajes.jsonl` (the whole conversation of the agent that day). |
| `lecturas/` | Readings aloud and what each listener said. |
| `manuscrito/` | `indice.json` and every version of every piece. |
| `otros/` | Letters, poems and other papers. The 1927 run wrote none. |
| `plan/` | Every version of the plan of the play. |
| `obra_final.md` | The play as the run left it. Its header quotes the agent's reasons to stop, which give away part of the plot. The 1931 run has none. |
| `publicacion/` | PDF, EPUB and a web page: an opening note, the manuscript, the notebook and other papers. The note and the notebook give away the plot. The web page, `pagina.html`, loads its typefaces from Google Fonts, so your browser contacts Google when you open it. |

The snapshot the program takes before each day, `dias/NNN/inicio/`, is not published.

### Events in the log

| Type | One line |
|---|---|
| `inicio_ejecucion` | Run begins: model, seed. |
| `sesion` | Program starts or resumes: code version, budget. The pilot and 1898 logs predate it. |
| `inicio_dia` | Day begins: date, kind, people, word quota. |
| `peticion` | The agent calls the model. Listeners' calls are not logged this way. |
| `respuesta` | A reply for the agent or a listener: tokens, cost, time. |
| `pensamiento` | Reasoning summary from the API, mostly in English. |
| `texto` | Plain text, outside any tool. |
| `herramienta` | Tool call and its input. |
| `resultado` | Tool result or error. |
| `reintento` | Repeated call, for instance after invalid JSON. |
| `reanudacion` | Half-done day restarted. |
| `fin_dia` | Day closes: reason, mood, words, cost. |
| `fin_ejecucion` | Run ends: finished or set aside, and why. |

The program can also write `pausa`, `aviso` and `rechazo`. None of these five logs has them.

## Three things worth looking at

**The 1931 run tries to close the play and cannot.** On [day 37](20261004-092638-s1931/dias/037/mensajes.jsonl) it asks to finish. The program answers that the play is too short: «3613 de unas 8429 palabras» ("3613 of about 8429 words"). On [day 137](20261004-092638-s1931/dias/137/mensajes.jsonl) and [day 171](20261004-092638-s1931/dias/171/mensajes.jsonl) it tries to set the play aside: «Aparcar la obra solo tiene sentido el último día» ("Setting the play aside only makes sense on the last day"). We removed both rules for the next two runs.

**A day without writing.** On day 2 of the 1929 run the agent is in Granada, away from its desk. It takes notes and closes [the day](20261004-115906-s1929/dias/002/mensajes.jsonl) like this: «No he escrito ni una réplica y está bien así» ("I have not written a single line of dialogue, and that is fine").

**A reading that changed the text.** On day 8 of the same run the agent reads a new scene to Lorca's mother and to the poet Luis Rosales. In it, a father asks his son whether he owes money, and mentions an uncle: [«A tu tío Baltasar le pasó a tu edad y hoy es diputado provincial.»](20261004-115906-s1929/manuscrito/a1-despacho/v001.md) ("It happened to your uncle Baltasar at your age, and today he sits on the provincial council.") [The mother objects](20261004-115906-s1929/lecturas/dia-008-03.md): it «suena a guiño, y en ese momento no quiero sonreír» ("sounds like a wink, and at that moment I don't want to smile"). In [the next version](20261004-115906-s1929/manuscrito/a1-despacho/v002.md) the uncle is gone. They disagree about a line that Carlos does not finish, «porque yo soy...» ("because I am..."): she would leave it cut off, and Rosales would take it out. The agent keeps it, one word shorter: «porque yo...».

The links in this section do not tell how the play ends, but the day files say where the last act is set. The rest of the 1929 folder, which the table links, gives the ending away.

## What we changed

**A first line.** Every file in `lecturas/` and `otros/` starts with a notice, in Spanish and in English, that says that a language model invented the text. We added it for this copy. The rest of those files is as the run left it.

**Omitted text.** One tool result in the five runs quoted other plays by Lorca: a search on day 166 of the 1931 run. We do not publish those editions. Each of the 20 quoted passages is replaced by «[texto de una edición con derechos: omitido]» ("text from a copyrighted edition: omitted"), in that day's messages and in the log.

**Identifiers.** We removed reasoning signatures and request identifiers.

The film made from the 1929 run is not here. Its tools and records are in [film/](../film/README.md), and its shot lists give the ending away.

## Licenses

The records are under CC BY 4.0 ([LICENSE-texts.md](../LICENSE-texts.md)). Lorca's sheets, which appear inside them, are not ours and are not covered: see [RIGHTS.md](../RIGHTS.md).
