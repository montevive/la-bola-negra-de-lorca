# The writing agent

This program lived a simulated summer of 1936 as Federico García Lorca and finished his unfinished play. The result, «La bola negra de Lorca», is not a play by Lorca. It starts from his sheets, and the agent wrote the rest.

The code, the prompts and the settings are the ones we used, with two exceptions. The published run changed the model, the seed and the budget (see level 3). And one value changed in the code afterwards: `precios.py` priced Sonnet 5.5 cache reads at twice the official rate. It affects only the cost shown and counted against the budget, not what the agent did. The published play ran on Opus 5.5, and its cost is unchanged.

Identifiers, file names and messages are in Spanish; code comments are translated. The agent reads Spanish, and writes the play, the notebook and the plan in Spanish; the model's reasoning summaries are mostly in English.

See [the play](../play/) and [the simulation records](../simulations/).

## What the agent is

A loop around a language model. Each simulated day is one new conversation. The program tells the model the day, the place, who is around and, in words, how much time it has. It is not told the day's word quota unless it goes over. It then acts through 14 tools until it closes the day.

The prompt gives it the theme, what Lorca had planned and the wish to finish. It does not give it a plot beyond the first scene, a schedule or a required length. On any day it can reread, revise, take a note, write a letter, read aloud to family and friends, or do nothing.

It has no memory between days. What carries over is the manuscript, the plan, the notebook and a short summary of yesterday. The letters, poems and other papers it writes are saved too, but no tool lets it reread them.

The story runs in a 1936 without the war. The agent is not told what happened next. Its profile stops in July 1936; the calendar runs on into 1938, with invented events. The model itself was trained on later data.

## A day, step by step

```mermaid
flowchart TD
    A[Save a snapshot of the state] --> B[Set the day's circumstances]
    B --> C[System prompt plus the day's message]
    C --> D[Model call with 14 tools]
    D --> E{Tool calls?}
    E -- yes --> F[Run each tool and return the result]
    F --> G{Day closed?}
    G -- no --> L{25 steps used?}
    L -- no --> D
    E -- no --> H{Already reminded twice?}
    H -- no --> R[Remind it to close the day]
    R --> L
    H -- yes --> X[The program closes the day]
    L -- yes --> X
    X --> I
    G -- yes --> I[Save state, notebook and log]
    I --> J{Play finished or set aside?}
    J -- no --> A
    J -- yes --> K[Compile obra_final.md]
```

1. **Snapshot.** The program copies the mutable state. Resuming an interrupted day repeats it from this copy.
2. **Circumstances.** It picks the date, the kind of day, the weather, who is present and any event.
3. **Prompts.** The system prompt is the same every day and is cached. The day's message adds the circumstances, yesterday's summary, mood and intention, the plan, the manuscript index, the last 8 notebook entries and the open to-dos.
4. **Work.** The model calls tools, for up to 25 steps. Three steps before the limit, it is told that the light is fading.
5. **Close.** `terminar_jornada` saves a summary, a mood and a plan for tomorrow. Without it, the program closes the day.

A run also stops at its dollar budget.

## The 14 tools

| Tool | What it does |
|---|---|
| `leer_obra` | Opens a play: its sections, or one section in parts of about 3,000 words. |
| `buscar_en_obras` | Searches the plays by words or regular expression. |
| `ver_manuscrito` | Shows the manuscript index, some pieces or everything. |
| `escribir_pieza` | Writes or rewrites a piece (a scene), in full once a day per piece. |
| `revisar_pieza` | Makes exact replacements in a piece. All apply, or none. |
| `organizar_pieza` | Moves, archives or restores a piece. |
| `actualizar_plan` | Rewrites the plan: title, subtitle, argument, structure, characters. |
| `anotar_en_cuaderno` | Adds a short note: idea, doubt, decision, to-do and so on. |
| `ver_cuaderno` | Rereads the notebook, filtered by type, text or day. |
| `escribir_otra_cosa` | Writes something else: a poem, letter, prose or project. |
| `leer_en_voz_alta` | Reads pieces to people present and returns their reactions, twice a day at most. |
| `evaluar_estado` | Reports on the play and what is missing to finish. |
| `dar_por_terminada` | Declares the play finished, or sets it aside. |
| `terminar_jornada` | Closes the day. |

The tools enforce rules and return errors:

- The sheets Lorca left cannot be changed or archived. They can be continued.
- Writing or revising a scene, and writing letters, prose, project ideas or long poems, needs a day at the desk. The words added count against that day's quota. Notes, the plan and poems of up to 150 words need neither.
- One piece holds 2,500 words at most.
- A notebook note holds 150 words at most, and cannot use words such as «simulación», «IA» or «prompt».

## Circumstances

Set in `config/calendario.toml` and `config/agente.toml`:

- Some dates fix the kind of day. Among them are his arrival, visits from friends, his saint's day and Christmas Eve. On the rest it is a weighted draw that depends on yesterday (a Markov chain).
- Each kind has a quota of new words: `trabajo` (work) 1,500, `racha` (inspired day) 3,000, `visitas` (visitors) 500, `abatimiento` (low spirits) 300, `calor` (heat) 700, `frio` (cold) 700, and `fuera` (away) 0.
- Fixed dates hold birthdays, holidays, arrivals and letters. Each records its source: Ian Gibson's biography of Lorca, the church calendar, local tradition or our own invention, marked «ucronía».
- Chance decides the rest: a 30% chance of a random event, not repeated within 10 days; weather by month; and each person's probability of being there.

The draw is seeded, so circumstances are reproducible.

## Listeners

`config/oyentes.toml` describes 12 people who may hear a reading: parents, sisters, a brother-in-law and friends. Each has a profile: who they are, what they know about Federico, what they like, what makes them uneasy, how blunt they are (0 to 3) and how they talk.

Each listener is a separate model call. It gets the text read aloud, what the agent says before reading, the date and that profile. It does not get the agent's system prompt or earlier readings. It answers with a reaction, an objection, a question and a discomfort level (0 to 3).

## The right to stop

The system prompt says a day without writing is fine, and that a play forced to an end is worse than one set aside.

The agent can set the play aside on any day (`aparcar_solo_ultimo_dia = false`). It can declare it finished only when all of this holds:

- the title is decided;
- every new piece has been revised, with at least 3% cumulative change;
- the whole play has been read aloud after the last change of 10% or more;
- no to-do is open;
- it is day 15 or later.

No minimum length is required. A run that reaches 730 days ends as unfinished.

## What else is here

| Path | Contents |
|---|---|
| `agente_lorca/` | The program; the prompts are in `plantillas/`. |
| `config/` | `agente.toml` (models, limits, quotas, finishing rules), `calendario.toml`, `oyentes.toml`. |
| `analisis/perfil-ucronico.md` | The profile of Lorca the agent read. |
| `sample/`, `tests/` | A scripted day on an invented corpus, and the tests. |

### The prompts

- **`sistema.md`**, the system prompt, tells the model it is Federico García Lorca at the start of the summer of 1936. It gives the theme and what Lorca has in hand: four sheets, what he told a friend, an undecided title. It explains days, writing habits, manuscript format and notebook, with three sample notes about scenes and characters. It tells him he wants to finish, and leaves how, when and under what title to him. The profile and the catalog of plays go inside.
- **`dia.md`** is the message that opens each day. It asks the agent to do with the day what it would do, and to close it.
- **`oyente.md`** asks for one listener's reaction, in character and without flattery.

### The profile

`analisis/perfil-ucronico.md` is about 7,300 words, in Spanish: life up to July 1936, personality, style, working habits and keys to his manner. It is written from outside, in the third person, and given to the agent as what it knows about itself.

Its sources are Ian Gibson's biography and Lorca's works. Neither is included here, apart from the fragment. Details are in [RIGHTS.md](../RIGHTS.md).

The file does not name the biographer, on purpose. `agente_lorca/perfil.py` derives it from the research version and rejects anachronisms. It deletes the bracketed references to his book. Where the prose names him, it says «quien mejor lo ha estudiado» ("the person who has studied him best").

## Run it

You need a recent [`uv`](https://docs.astral.sh/uv/), on Linux or macOS. The first run downloads the packages and, if you lack it, Python 3.14. An old `uv` cannot find that version; run `uv self update`, or update it with your package manager. Run the commands from this `agent/` folder.

### 1. The tests: no API key, no editions needed

```bash
uv run pytest -q
```

You should see 46 passed and 1 skipped. The tests cover circumstances and prices; the corpus; the notebook and finishing rules; tool schemas, input validation and model fallbacks; the manuscript's versions, quotas, format and untouchable fragment; the profile filter; whole scripted runs, from odd cases to resuming; and the sample below. The skipped test needs our full research profile, which is not published.

### 2. A sample day: no API key

The responses come from `sample/guion/`; no model is called. The sample is copied to a temporary folder, so nothing is written inside `sample/`.

```bash
demo=$(mktemp -d)
cp -R sample/. "$demo"
LORCA_DATOS="$demo" uv run python -m agente_lorca nueva --dias 1 --simular sample/guion
cat "$demo"/ejecuciones/*/cuaderno.md "$demo"/ejecuciones/*/manuscrito/a1-relojero/v002.md
```

The corpus is three short invented texts, none by Lorca. One is named `34-la-bola-negra.md` because the program requires that name. The scripted day searches the plays for «reloj» (clock), notes an idea, writes a short scene, revises one line and closes.

You should see something like this (path shortened; your run ID will differ):

```text
Ejecución 20261222-200809-s1936 en /tmp/.../ejecuciones/20261222-200809-s1936
Día 1 (1936-07-14, visitas): cerrada, 112 palabras nuevas, 0.000 $ (total 0.00 $)
Ejecución 20261222-200809-s1936 (claude-sonnet-5-5, semilla 1936)
Día 1 (1936-07-14)
Manuscrito: 134 palabras en 3 piezas, 4 versiones, 0 lecturas en voz alta
Días con escritura: 1 · palabras nuevas: 112 · días perdidos: 0
Coste: 0.00 $ (entrada 0, caché leída 0, salida 0)
Estado: en curso
Resultado: pausa
# Cuaderno de trabajo

### Huerta de San Vicente, martes 14 de julio de 1936

- *(idea)* Un reloj parado en la sala. Que nadie diga desde cuándo: que se sepa por las macetas.
...
TERESA. Anda. Anda hasta las cinco menos diez.
```

In English: day 1, a day with visitors, closed with 112 new words at no cost; 134 words in 3 pieces and 4 versions; the run is paused. The note says: "A stopped clock in the room. Let nobody say since when: let the flowerpots tell it." The revised line: "It runs. It runs until ten to five." The model named is the configured one; it was not called. `bitacora_tecnica.md`, in the run folder, logs every tool call.

### 3. A real simulation: your API key

The agent needs two files at startup, and both are in this repository: [the fragment](../play/fragment/34-la-bola-negra.md) and [the profile](analisis/perfil-ucronico.md). From `agent/`:

```bash
mkdir -p ~/lorca-data/obras/teatro-completo ~/lorca-data/analisis
cp ../play/fragment/34-la-bola-negra.md ~/lorca-data/obras/teatro-completo/
cp analisis/perfil-ucronico.md ~/lorca-data/analisis/
```

That is enough to run it. The other plays are optional, and we do not publish them. Without them the agent has no other plays to reread, and `evaluar_estado` tells it that its dramas have a median length of 0 words ("Tus dramas tienen de mediana unas 0 palabras"), so its run differs from ours. To give it your editions, add them as Markdown next to the fragment:

```text
~/lorca-data/
├── obras/teatro-completo/
│   ├── 34-la-bola-negra.md        required: the fragment
│   ├── 14-bodas-de-sangre.md      optional: one file per play
│   └── ...
├── analisis/
│   └── perfil-ucronico.md         required
└── ejecuciones/                   created by the program
```

Each file name without `.md` is the play's identifier. A file can start with front matter, one `key: "value"` per line:

```markdown
---
titulo: "Bodas de sangre"
tipo: "Obra teatral"
genero: "Teatro"
subtitulo: "Tragedia en tres actos"
anio: "1933"
---
```

The code reads those five fields, all optional. Values are read as JSON, so text needs quotes: unquoted text stops the program with a `JSONDecodeError` that does not name the file. Files with `tipo: "Obra teatral"` and `genero: "Teatro"` set the median length the agent is shown. Headings (`#`, `##`) become sections it can open.

A fragment of your own needs a line `Personajes`, with or without `##`, followed by the list of characters, and then a heading `## Acto primero` with the opening. The program copies both into the manuscript as they are.

To build the profile from your own research file, save it as `analisis/perfil-federico-garcia-lorca.md` and run:

```bash
LORCA_DATOS=~/lorca-data uv run python -m agente_lorca perfil
```

This overwrites `perfil-ucronico.md`. The rules in `perfil.py` were written for our research file, so another one may need changes.

Start a run:

```bash
export ANTHROPIC_API_KEY=your-key
export LORCA_DATOS=~/lorca-data
uv run python -m agente_lorca nueva --dias 1
```

`--dias 1` runs one day and pauses. Continue with: `uv run python -m agente_lorca reanudar ID`. Without `--dias`, it runs until the play ends or the budget runs out. `informe ID` prints a summary.

**Model and cost.** `config/agente.toml` sets `claude-sonnet-5-5` and a $40 cap. The published play used `claude-opus-5-5`: 22 simulated days, $7.52, with these options:

```bash
uv run python -m agente_lorca nueva --modelo claude-opus-5-5 --semilla 1929 --presupuesto-usd 30
```

`--modelo` covers agent and listeners. You will not get the same play. The cost shown is computed from the price table in `agente_lorca/precios.py`, so check it against your bill. The table lists four models. Any other is priced as Sonnet 5.5, so add its prices before you rely on the cap.

## Limits

- What the model is told about the real world stops in July 1936; its training data does not.
- The calendar mixes documented dates with invented ones.
- The listeners are a language model too, by default the same one as the agent. They show nothing about how those people would have reacted.
- The finishing rules check procedure, not literary quality.
- We ran five simulations with different settings and published the play from the last one. It is not a controlled comparison.
- The sample day says nothing about what a model would write.
