# «La bola negra de Lorca»

<a href="https://www.youtube.com/watch?v=-jYjD5iQm6c">
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/film-still.webp">
  <img src="media/film.webp" alt="Eight shots of the film: a young man walks across a sitting room in sepia; a young woman by a wall; a wall clock; the same woman at a piano; an older man at his desk; a woman in black with a white shirt; a man in a bowler hat comes into a club; hands on a green table with two bowls of black and white balls." width="960">
</picture>
</a>

*Eight shots of the film, all of them generated with AI. [Watch it on YouTube](https://www.youtube.com/watch?v=-jYjD5iQm6c) (25 minutes, in Spanish).*

Federico García Lorca (1898–1936), one of Spain's most celebrated modern poets and playwrights, left a play unfinished: four handwritten sheets of «La bola negra» ("The Black Ball"), from 1935 and 1936. An AI agent built by Montevive AI lived a simulated summer of 1936 as him and wrote the rest, and we made a film of the result with AI. This repository holds the finished play, the agent, the records of its five runs, and the tools and prompts of the film.

**It is not a play by Lorca.** Of its 4,344 words, 248 are his. The agent wrote the other 4,096.

- [Watch the film](https://www.youtube.com/watch?v=-jYjD5iQm6c) (25 minutes, in Spanish)
- [Visit the site](https://lorca.montevive.ai/en/), also [in Spanish](https://lorca.montevive.ai/), and [try the 19 demos](https://lorca.montevive.ai/en/learned)
- [Read the play as a PDF](play/la-bola-negra-20261004-115906-s1929.pdf) (in Spanish). It starts on page 4: skip the editor's note before it, which gives away the plot
- [Read the play as an EPUB](play/la-bola-negra-20261004-115906-s1929.epub) (in Spanish). Skip the editor's note here too: it gives away the plot

Three things we did not expect:

1. **It hardly looked at Lorca.** The agent had two tools to reread and search his plays. Over five runs it used them 10 times in 2,071 actions. It opened a play only twice, and both times it was this same fragment. In the run we published, it did not use those tools once. What sounds like Lorca has to come from the model's training, a profile of him and the prompt.
2. **Two poems in the prompt beat two fine-tuning runs.** We tried to make an open model write ballads in the meter Lorca used. Two of his poems, given as examples, did more for the meter than either of two fine-tunes on his work. [The test is small](#experiments-with-open-models), and the two sides did not run at the same precision.
3. **It finished when we took the rules away.** With a deadline and a minimum length, three runs did not finish the play. Without them, two runs did, in 16 and 22 simulated days. That is five runs, two models and more than one change at once: an observation, not a controlled experiment.

## Contents

1. [What this is](#what-this-is)
2. [The results in figures](#the-results-in-figures)
3. [What Lorca left and what the agent wrote](#what-lorca-left-and-what-the-agent-wrote)
4. [The rules of the experiment](#the-rules-of-the-experiment)
5. [How the agent works](#how-the-agent-works)
6. [The five simulations](#the-five-simulations)
7. [How to read the play and check its seal](#how-to-read-the-play-and-check-its-seal)
8. [The film](#the-film)
9. [Nineteen demos in your browser](#nineteen-demos-in-your-browser)
10. [Experiments with open models](#experiments-with-open-models)
11. [Run it yourself](#run-it-yourself)
12. [Map of the folders](#map-of-the-folders)
13. [What is not here, and why](#what-is-not-here-and-why)
14. [Ten lessons](#ten-lessons)
15. [What it cost](#what-it-cost)
16. [Limits](#limits)
17. [Glossary of the code](#glossary-of-the-code)
18. [Licenses, citation and contact](#licenses-citation-and-contact)

## What this is

This is an experiment about what an AI agent can do with a text its author never finished, and about what it cannot do. Montevive AI, a Spanish company, made it between October and December 2026. The film premiered on December 25, 2026, at 1 p.m. in Madrid.

The play, the notebook, the film and most names in the code are in Spanish. The READMEs, the lessons and the comments in the code are in English. Every translation here is ours.

## The results in figures

| What | How much |
|---|---|
| Words by Lorca in the finished play | 248, cast list included |
| Words by the agent | 4,096 |
| Acts and scenes | 3 and 7 |
| Simulated time | 22 days, from July 14 to August 4, 1936 |
| Real time it took to write | 39 minutes, on October 4, 2026 |
| What the agent did in that run | 220 actions, each one a call to a tool |
| Cost of writing it | $7.52, and $31.93 for all five runs |
| The film | 25 minutes, of which the play is 20 min 23 s |
| Plan of the film, with mannequins | 299 shots, 218 spoken lines |
| Video generated | about 2.5 hours, in 1,023 distinct takes |
| Prompts kept | 2,336 prompts for image, video and sound |
| Tools we used, tested or considered | 114 tools; 26 of them were used for something that is in the film |
| What went wrong, written down | 58 lessons |

## What Lorca left and what the agent wrote

In August 1936, weeks after the Civil War broke out, Lorca was arrested in Granada and killed by Franco's supporters. He was 38, and he was gay. His remains have never been found.

Of this play he left the list of 26 characters and the opening of act one: a talk between Carlos and his sister. The sheets were first published in 1987. We know the premise from what he told a friend, the theater director Cipriano Rivas Cherif. A young man wants to join the Casino, the gentlemen's club of his town. The members reject him with a black ball. Asked why, he says: «Porque soy homosexual» ("Because I am homosexual").

Lorca's part ends when the sister asks «¿No quieres tocar el piano?» ("Don't you want to play the piano?") and Carlos answers «No.» Everything after that line is the agent's. It brought 20 of his 26 characters on stage, among them some skiers, an old woman and the Snow.

<img src="media/book.webp" alt="Two pages of the book, in Spanish. The first is all on yellow paper. On the second, the yellow ends after two lines, with Carlos's «No.», and the rest is on white." width="880">

*Two pages of the PDF. On yellow paper, what Lorca wrote. On white, what the agent wrote.*

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/color-still.webp">
  <img src="media/color.webp" alt="The sister, in sepia and between black bars, asks a question. Carlos answers from a couch. The bars open and the picture turns to color: the couch is red." width="800">
</picture>

*The same line in the film. Lorca's part is in sepia, between black bars. After Carlos's «No.» the bars open and the color comes in.*

Nobody edited the result. We did not change a comma of what the agent wrote, and the program let the agent add to Lorca's sheets, not change them. [play/](play/README.md#what-is-lorcas) shows how to tell the two apart.

<details>
<summary>The rest of the plot and the ending (spoilers)</summary>

**Act one.** Carlos waits for a letter from the Casino. It goes to his father, who asks about debts and women and does not want to hear the reason. He says that Carlos is ill, sends him to a house for the sick in the mountains, and asks the Casino to vote again. The mother packs the suitcase.

**Act two.** The members vote, while Carlos waits outside in the car. This time there are more black balls. Afterward, several members tell the father that theirs was white.

**Act three.** In the mountains there are two other young men, Enrique and Lorenzo. At night, alone in front of the frozen laundry, Carlos says what he was going to tell his father: «Porque soy homosexual.» He walks off into the dark, it snows, and the Snow covers his footprints. In the morning his place is empty. Lorenzo takes Carlos's temperature chart off the wall and says: «No tiene más que una letra» ("It has only one letter on it"). Enrique answers: «Se llama Carlos» ("His name is Carlos").

The play does not say what happened to him.

</details>

## The rules of the experiment

These are the rules of the run we published. [The first ones were stricter.](#the-five-simulations)

**What it knows.** The prompt tells the model that it is Lorca, at his family's summer house near Granada, in the summer of 1936. It gets a profile of about 7,300 words, his sheets, and what he told his friend. It also has a wish: to finish. It can look up his plays with a tool, the way you take a book off a shelf. We do not put them in front of it.

**What it cannot know.** What we tell it about the real world stops in July 1936. There is no war in its summer, and nobody tells it about Lorca's death. But the model was trained on later texts, and we cannot take that out. On the simulated July 18 and 19, the people it reads to mentioned news from Morocco on the radio. Those are the days when the real war began. Nothing the program wrote had mentioned it.

**Bad days.** The calendar fixes some days. In the published run it fixed five of the 22 days, among them the arrival at the house, Lorca's saint's day and the day his sister Isabel came. A weighted draw decides the rest: work, an inspired day, visitors, low spirits, heat, cold or away from home. Each kind of day has a limit of new words, from 3,000 to none, and the agent is not told that limit unless it goes over it. In the published run, 9 days were ordinary working days. The agent added new words on 10 days, and on 4 it did not touch the manuscript.

**Listeners.** It can read aloud to family and friends. There are 12 possible listeners, each a separate call to the model, with a profile: what they like, what makes them uneasy, how blunt they are. They object, and sometimes the agent changes the text. [One example](simulations/README.md#three-things-worth-looking-at) starts with Lorca's mother.

**The right to stop.** The agent may write nothing on any day, and it may set the play aside for good. Nobody tells it when to finish. Before the play counts as finished, the program checks five things:

- the title is decided;
- every new scene has been revised, with changes that add up to at least 3%;
- the whole play has been read aloud since the last big change;
- no to-do is open in the notebook;
- it is day 15 or later.

They check procedure, not quality. There is also a limit of 730 days, which neither finished run came near.

## How the agent works

It is a loop around a language model. Each simulated day is a new conversation, and the model remembers nothing from the day before. What carries over is on disk: the manuscript, the plan, the notebook and a short summary of yesterday.

```mermaid
flowchart TD
    A[Save a copy of the state] --> B["Set the day: kind, weather, people"]
    B --> C[Tell the model what day it is]
    C --> D[The model chooses a tool]
    D --> E[The program runs it and answers]
    E --> F{Is the day closed?}
    F -- no --> D
    F -- yes --> G{Play finished or set aside?}
    G -- no --> A
    G -- yes --> H[Write out the play]
```

A day has 25 steps at most. If the agent does not close it, the program does.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/days-dark.svg">
  <img src="media/days-light.svg" alt="Chart of the 22 days of the published run. There is new text on ten of them, with the most, 1,322 words, on day 12. Revisions appear on most days from day 5 and pile up at the end. There are ten readings aloud." width="880">
</picture>

*The published run, day by day. From day 19 on, the agent wrote nothing new: it revised the play and finished it.*

The names of the tools are in Spanish. The last column says how often the agent used each one in the published run, and how many of those times the program rejected it.

| Tool | In English | What it does | Uses |
|---|---|---|---|
| `anotar_en_cuaderno` | note in the notebook | Adds a short note: an idea, a doubt, a decision, a to-do. | 95 (15 rejected) |
| `revisar_pieza` | revise a piece | Makes exact replacements in a scene. | 29 |
| `ver_manuscrito` | see the manuscript | Shows the index or some pieces. | 24 |
| `terminar_jornada` | end the day | Closes the day, with a summary and a mood. | 22 |
| `actualizar_plan` | update the plan | Rewrites the title, argument, structure and characters. | 13 |
| `leer_en_voz_alta` | read aloud | Reads to those present and returns what they say. | 10 |
| `escribir_pieza` | write a piece | Writes a scene, or writes it again. | 9 (1 rejected) |
| `ver_cuaderno` | see the notebook | Rereads the notes. | 9 |
| `evaluar_estado` | assess the state | Says what is missing to finish. | 5 |
| `escribir_otra_cosa` | write something else | A letter, a poem, prose or a project. | 3 |
| `dar_por_terminada` | call it finished | Declares the play finished, or sets it aside. | 1 |
| `leer_obra` | read a play | Opens a play by Lorca. | 0 |
| `buscar_en_obras` | search the plays | Searches them by words. | 0 |
| `organizar_pieza` | organize a piece | Moves, archives or restores a scene. | 0 |

The program checks every call and returns the error if a rule is broken. For example, long writing needs a day at the desk, and Lorca's sheets cannot be changed.

**Models and cost.** The published run used Claude Opus 5.5, for the agent and for the listeners, and cost $7.52. The other four used Claude Sonnet 5.5. Every call to a tool is in the logs. Many replies also have a summary of the model's reasoning, which comes from the API. [agent/](agent/README.md) has the code, the prompts, the calendar and the listeners, explained piece by piece.

## The five simulations

| Run | What changed | Model | How it ended | Days | Words | Cost |
|---|---|---|---|---|---|---|
| [Pilot](simulations/piloto-1/) | 80 days, minimum length | Sonnet 5.5 | set aside | 80 | 3,657 | $5.07 |
| [1898](simulations/20261003-214343-s1898/) | the same | Sonnet 5.5 | set aside | 80 | 5,794 | $5.34 |
| [1931](simulations/20261004-092638-s1931/) | up to 730 days, minimum length | Sonnet 5.5 | we stopped it | 278 | 4,430 | $12.33 |
| [1927](simulations/20261004-104256-s1927/) | up to 730 days, no minimum length | Sonnet 5.5 | finished | 16 | 4,199 | $1.68 |
| [1929](simulations/20261004-115906-s1929/), the published one (spoilers) | the same | Opus 5.5 | finished | 22 | 4,344 | $7.52 |

The years are not dates: they are the numbers we used as random seeds. The pilot's was 1936. The same seed gives the same summer, not the same play. The words include Lorca's.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/runs-dark.svg">
  <img src="media/runs-light.svg" alt="Chart of the five runs on one scale. The three with a publisher's rules go on for 80, 80 and 278 days, with long stretches without new text. The two without them end on days 16 and 22." width="880">
</picture>

**The records are fiction.** A language model invented the letters in them, and everything that real people say. None of that is by Lorca or by those people, and it can be false.

The first three runs had a publisher's rules: a minimum of about 8,400 words, and a last day before which the play could not be set aside. In those three runs the agent asked to stop 13 times: once to call the play finished, 12 times to set it aside. The program refused 11. In the 1931 run it had two simulated years, and it wrote new words on only 33 of 278 days. The director removed those rules for the last two runs. There the agent closed the play at the first request.

**Why the 1929 run?** It was the last one, the only one with Opus 5.5, and the only one that uses the skiers, the old woman and the Snow from Lorca's list. There was no jury and no blind comparison, so we cannot say that it is the best of the five. All five are here for you to judge.

The logs of the Sonnet runs show a higher cost, because our price table had an error. [simulations/](simulations/README.md) explains it, and also how to read a run day by day.

## How to read the play and check its seal

The play is in Spanish only, in three formats: [PDF](play/la-bola-negra-20261004-115906-s1929.pdf), [EPUB](play/la-bola-negra-20261004-115906-s1929.epub) and [Markdown](play/obra_final.md). **Spoilers:** what comes before the play gives away the plot in all three. In the PDF and the EPUB it is the editor's note, and in the Markdown file it is the header, which quotes the agent's reasons to finish. In the PDF, start on page 4. The books also have the agent's notebook, which tells everything, and its letters.

On October 5, 2026, we sealed the texts and books of the five runs. We wrote a list with the SHA-256 hashes of 14 files: the books of the five runs, and the final text of the four that have one. Then we anchored the hash of that list in the Bitcoin blockchain with [OpenTimestamps](https://opentimestamps.org), in block 970063. That proves that these files existed that day and have not changed since. It does not prove who wrote them.

You can check the files with [one command](#check-the-seal). [play/](play/README.md#check-the-timestamp) says how to check the date too. The sealed files keep the title they had then, «La bola negra».

## The film

The film lasts 25 minutes: an introduction, the play, the credits and some takes that went wrong. Lorca's text appears in sepia, between black bars, and the color comes back when the agent's text begins. The film takes liberties with the staging, not with the words.

We planned it with an animatic: a rough version of the film, with mannequins in place of the actors. Most of the voices come with the takes, because the video model also speaks the lines.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/mannequins-still.webp">
  <img src="media/mannequins.webp" alt="The same scene twice, side by side: on the left, two mannequins in a plain 3D study; on the right, the film. In both, Carlos listens, and his father gets up from the desk and walks to the barometer." width="880">
</picture>

*The scene in the father's study: our 3D plan on the left, the film on the right. The plan settles where each character stands, what each camera sees and when each line starts.*

```mermaid
flowchart TD
    A[Shot list] --> B["Animatic in Blender, with mannequins"]
    B --> C["Frames, made by image models"]
    C --> D{Director approves?}
    D -- no --> C
    D -- yes --> E["Takes, made by a video model"]
    E --> F[Checks by script]
    F --> G{Director approves?}
    G -- no --> C
    G -- yes --> H[Edit and upscale]
    H --> I["Clean the voices, add effects and ambience"]
    I --> J[Film]
```

| Stage | Tools | What failed | What we did about it |
|---|---|---|---|
| [Animatic](film/animatic/README.md) | Blender, and our own code | Mannequins walked through tables, or stood on the same spot. | The program finds paths around furniture and warns when two people are closer than 0.45 m. |
| Frames | Nano Banana, GPT Image, FLUX 3 | Objects moved from one shot to the next. After several edits, a photo looked like a watercolor. | A list of what the set must always have, and `restar.py`, which marks what changed between two pictures. |
| Takes | Seedance 2.0 and 2.5 for the two scenes we shot first, before we kept a log. After that, Seedance 2.5 in 752 of the 759 video requests we logged. Wan made 20 shots; Kling and LTX, 2 each. | Extra words, doubled objects, a man with three legs. | Whisper writes down what is said, and we compare it with the script. |
| [Editing](film/editing/README.md) | ffmpeg, SeedVR2, Topaz | Lines cut at the ends. Voices that fell behind the lips. | `recortes.py` cuts around the words. `montar.py` rounds each shot to whole frames. |
| [Sound](film/sound/README.md) | MelBand-RoFormer, MMAudio, ffmpeg | The background changed at every cut. Murmurs that nobody asked for. | One continuous ambience per place, and a voice detector that finds the murmurs. |

### Six takes we threw away

The orange boxes are ours.

<table>
  <tr>
    <td width="33%" valign="top">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/mistake-1-still.webp">
  <img src="media/mistake-1.webp" alt="A chair and a suitcase, see-through and doubled, while a seated woman fades in" width="280">
</picture>

The chair turns see-through and the suitcase appears double. We gave the model the first picture and the last one, and it dissolved one into the other.

</td>
    <td width="33%" valign="top">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/mistake-2-still.webp">
  <img src="media/mistake-2.webp" alt="A door opens and a woman comes in, holding her hat with both hands" width="280">
</picture>

The door opens by itself. She has both hands on her hat.

</td>
    <td width="33%" valign="top">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/mistake-3-still.webp">
  <img src="media/mistake-3.webp" alt="A pair of scissors, handed over blades first, that the other woman holds by the handles" width="280">
</picture>

The scissors flip around in the hand. The sister holds them out blades first and, a moment later, the mother has them by the handles.

</td>
  </tr>
  <tr>
    <td width="33%" valign="top">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/mistake-4-still.webp">
  <img src="media/mistake-4.webp" alt="A wall clock with the pale outline of a second dial next to it" width="280">
</picture>

There is one dial too many. This time it was us: to stop the hands, we pasted in the dial from another shot, and it landed on the wall.

</td>
    <td width="33%" valign="top">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/mistake-5-still.webp">
  <img src="media/mistake-5.webp" alt="Four mothballs on a sheet of brown paper" width="280">
</picture>

There are only four mothballs. The AI wrote down about eight; the director counted them.

</td>
    <td width="33%" valign="top">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/mistake-6-still.webp">
  <img src="media/mistake-6.webp" alt="A basket that goes through a woman's forearm" width="280">
</picture>

The basket goes through her arm as it changes hands.

</td>
  </tr>
</table>

### A sheet for each character

A video model remembers nobody: every take starts from scratch. So we made 17 character sheets, single pictures with the face and the body from several angles. More than 170 image and video requests carried one, out of the roughly 1,650 whose reference pictures we logged. When in doubt about a shot, we put it next to the sheet.

<img src="media/sheets.webp" alt="Three rows, one per character. In each, the character sheet and two shots. Don Pancracio: the same take with his sheet, where it is him, and without it, where it is a younger man with a thick mustache. The Mother: the first version, with many more wrinkles, and the remake. Carlos: in the light gray suit of the sheet, and in the dark suit of the film." width="880">

- **Don Pancracio: the sheet decides.** We asked for one take twice, from the same frame. Without his sheet, another man walked in. It is one pair, not a fair test: that prompt also asked for "black hair combed back."
- **The Mother: the sheet catches a slow drift.** She passed ArcFace but looked some 15 years older. We remade the whole scene, also because of its set.
- **Carlos: the reference changed.** A dark suit replaced the light gray one. From December 6, we compared his face with an approved close-up instead.

A sheet only looks after its own character. In Don Pancracio's good take, the model made up a bellboy whose sheet we had not given it, and we threw the take away. [Try it yourself](https://lorca.montevive.ai/en/learned#hojas).

### How we measured

The scripts are in [film/review/](film/review/README.md) and [film/sound/](film/sound/README.md).

**Continuity.** For each fragment of a scene, a sheet says who is where, what is on the table and what each hand holds. `restar.py` subtracts one picture from another and marks what changed.

<img src="media/subtract.webp" alt="The first and the last picture of a take in the Casino, and the last one again with 55 orange boxes around everything that differs: the man who came in, but also armchairs, the table and the light on the floor." width="880">

*The first and the last picture of one take. We asked for one change: the man in the brown suit walks in. The program marks 55 areas. When a model joins two pictures, whatever does not match shows up halfway through.*

**The room in 3D.** VGGT rebuilds the room from the frames, and flags a camera or a character in an impossible place.

<img src="media/room-frames.webp" alt="Two frames of one scene. In the first, Carlos sits at a table by a window, with an orange dot on his shoulder. In the second, seen from behind him, there is a blue dot on his shoulder." width="880">

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="media/room-still.webp">
  <img src="media/room.webp" alt="A cloud of points that sways: the same room in 3D. The orange dot is by the window and the blue one in front of the table. A white line between them says 2.11 m." width="800">
</picture>

*Is Carlos in the same place in these two frames? No: VGGT puts him 2.11 m (7 feet) apart. We made the second frame again, and the distance went down to 0.26 m (10 inches). The director spotted it, and VGGT confirmed it.*

**Words.** Whisper large-v3 writes down what is said in a take, word by word, with the times. We compare it with the script and look for words that are missing, repeated or extra ([palabras.py](film/review/palabras.py)). The same times place the cuts, with at least 0.4 s before the first word and 0.6 s after the last, if the take is long enough ([recortes.py](film/editing/recortes.py)).

It also found voices that nobody wrote. In takes with no dialogue it read «¡Gracias!» ("Thank you!") or «¡Suscríbete!» ("Subscribe!"), and we muted them. But Whisper makes up sentences in silence, its times can be a few tenths of a second off, and it does not judge how a line is said. It points, and a person decides.

**Faces.** ArcFace compares each face with the character sheet. We took 0.40 or more as the same person, for faces at least 100 pixels wide. That is our own rule, not a standard. A mother who looked some 15 years older still passed, with 0.43.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/faces-dark.webp">
  <img src="media/faces-light.webp" alt="A table of twelve faces against each other, in two groups of six. Within each group the numbers go from 0.36 to 0.90, in blue. Between the two groups they go from minus 0.07 to 0.17, almost without color." width="620">
</picture>

*How many women are there? These twelve faces all play the sister, in one scene. ArcFace tells two women apart: within each group, the likeness goes from 0.36 to 0.90, and between the two, from −0.07 to 0.17. We remade the shots of one of them.*

**Jumps.** `saltos.py` reports a frame that changes by more than 2.5 gray levels and by more than four times the median of its take. We wrote it after two jumps got past our sheets of still frames.

<img src="media/jump.webp" alt="Two consecutive frames of the scene in the study, almost the same, and a third picture where the outlines of the furniture and the two men glow: everything has moved a little." width="880">

*Two frames in a row, 1/24 of a second apart. In this take, one frame usually differs from the next by 0.55 gray levels. Here, by 11.03.*

**Copies of copies.** An image model asked for one small change draws the whole picture again.

<img src="media/copy.webp" alt="The same patch of wall six times: the original and five copies in a row. The stains get larger and darker from one copy to the next." width="880">

*The same patch of wall, with three times the contrast: the original, and five AI steps in a row. The figure is how much the brightness varies across the patch, from 0 to 255. In the first step the wall gets cleaner. Then the stains go up, from 2.2 to 5.3.*

**Upscaling.** Many takes were made at 480p, which is cheaper, and enlarged. On 27 takes, Topaz stayed closer to the original than SeedVR2: 41.0 against 34.5 dB of PSNR. This measures likeness, not quality. We compared the two to choose a tool for this film, not as a general test.

<img src="media/upscale.webp" alt="Three faces, each one three times: the 480p draft, enlarged with Topaz, and enlarged with SeedVR2. The third is much sharper, with wrinkles, hair and eyes that the draft does not show." width="700">

*SeedVR2 looks sharper, but it makes some of the detail up: wrinkles, eyes, teeth. In a whole scene, the face changes from shot to shot.*

**Sound.** Effects drop by 20 dB and the ambience by 6 dB while someone speaks. The mix aims at −16 LUFS, with peaks under −1.5 dBTP.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/mix-dark.svg">
  <img src="media/mix-light.svg" alt="Three sound tracks over 23 seconds: voices, effects and ambience. Each time someone speaks, the effects go almost flat and the ambience shrinks." width="880">
</picture>

The ArcFace and VGGT weights we used are licensed for non-commercial use only. This project is an experiment.

A clean report does not mean a good take. No script counts balls, and one take had three where there should be two. The director saw it.

### Who decided what

- **The director,** a person, set the rules of the experiment and removed the deadline. The director also chose between takes and between sounds, and found many of the mistakes. From October 8 on, the director approved the frames before we paid for video. That became the rule after a first try at a scene of 51 shots failed.
- **The agent** wrote the play. It had no part in the film.
- **Claude Code,** a coding agent, ran the production: it prepared the prompts, called the services, ran the checks and put the edits together. It followed [written instructions](film/method/README.md) (mild spoilers) that grew with our mistakes until November 11. It cannot hear, so it measured the sound and the director listened.
- **The image and video models** made the pictures of the play, apart from what we patched by script, such as a still clock dial. Our own code drew the introduction, the titles and the credits.
- **The video and sound models** made everything you hear, except the knock on the study door: a real recording, in the public domain.

## Nineteen demos in your browser

The page [What we learned](https://lorca.montevive.ai/en/learned) explains all this with 19 demos. You can use them without installing anything, and their code is in [web-demos/](web-demos/README.md). These are six of them:

<table>
  <tr>
    <td width="33%" valign="top">

<a href="https://lorca.montevive.ai/en/learned#dias"><img src="media/demo-dias.webp" alt="A grid with a square for each action of the agent, and a slider to go through them" width="280"></a>

**[22 days in 1936](https://lorca.montevive.ai/en/learned#dias).** Step through the 220 actions of the published run.

</td>
    <td width="33%" valign="top">

<a href="https://lorca.montevive.ai/en/learned#azar"><img src="media/demo-azar.webp" alt="A calendar of 22 days colored by kind of day, and the sliders that set the chances" width="280"></a>

**[Roll the dice](https://lorca.montevive.ai/en/learned#azar).** Change the seed, or the chances, and get another summer.

</td>
    <td width="33%" valign="top">

<a href="https://lorca.montevive.ai/en/learned#despacho"><img src="media/demo-despacho.webp" alt="The study in 3D next to the same shot of the film, with a play button" width="280"></a>

**[First, we shot it with mannequins](https://lorca.montevive.ai/en/learned#despacho).** Walk around the study in 3D while the scene plays.

</td>
  </tr>
  <tr>
    <td width="33%" valign="top">

<a href="https://lorca.montevive.ai/en/learned#rodear"><img src="media/demo-rodear.webp" alt="The floor plan of the study, with the path of a mannequin around the table" width="280"></a>

**[Move the table](https://lorca.montevive.ai/en/learned#rodear).** Drag the furniture and see how the mannequin gets through.

</td>
    <td width="33%" valign="top">

<a href="https://lorca.montevive.ai/en/learned#eje"><img src="media/demo-eje.webp" alt="A floor plan with two characters, a camera and the line that joins them" width="280"></a>

**[Cross the line](https://lorca.montevive.ai/en/learned#eje).** Move the camera until the two characters switch sides.

</td>
    <td width="33%" valign="top">

<a href="https://lorca.montevive.ai/en/learned#mezcla"><img src="media/demo-mezcla.webp" alt="A player with a slider to guess how much of the sound is voice" width="280"></a>

**[Mixing board](https://lorca.montevive.ai/en/learned#mezcla).** Guess how much of a scene is voice, then turn the tracks on and off.

</td>
  </tr>
</table>

## Experiments with open models

Could an open model write the agent's verse? On October 4 and 5, 2026, we tried several. **Nothing from these tests is in the play.**

- **As they come.** ALIA 40B, the open model funded by the Spanish government, wrote about one line in four with the eight syllables of a Spanish ballad. Gemma 4 31B, from Google, did better: 64% or 89%, depending on which 4-bit version we ran.
- **Two fine-tunes** of Gemma on Lorca's poems, prose and plays made the verse worse. Lines of eight syllables fell from 89% to 32%, and to 58% the second time. The training took more than eight hours in all.
- **Two poems by Lorca in the prompt,** with no training, made it better. On the two ballads that got them, pairs that rhyme went from 4 to 16 of 16, and lines of eight syllables from 18 to 28 of 32.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="media/verse-dark.svg">
  <img src="media/verse-light.svg" alt="Bar chart of the lines with eight syllables. On two ballads, with Q4 weights: 56% as the model comes and 88% with two poems by Lorca in the prompt. On four ballads, with NF4 weights: 89% as it comes, 32% after the first fine-tune and 58% after the second." width="880">
</picture>

To compare the two methods, take the one ballad prompt that both were given. With the poems, 28 of 32 lines had eight syllables. With the fine-tunes, 10 of 37 and 18 of 30. One caveat matters: the poems ran on one 4-bit version of the model (Q4) and the fine-tunes on another (NF4), and the same model scores differently on each. These are four ballads per model. The script counts syllables and rhymes. It does not know whether a poem is good.

The full tables, the code and what is missing are in [experiments/](experiments/README.md).

## Run it yourself

There are three levels. The first two need no API key and cost nothing. Install these first:

- `git`;
- [`uv`](https://docs.astral.sh/uv/), a recent version. It downloads the packages and, if you lack it, Python 3.14. If yours cannot find that version, update it;
- `ffmpeg`, with `ffprobe`, for the tests of the film. On Linux they also need a font: `fonts-dejavu-core`, which comes with `ffmpeg` on Debian and Ubuntu, or `fonts-liberation`;
- Blender, only if you want seven more of those tests. They look for it where macOS installs it.

It works on macOS and Linux. Start here, and run everything else from this folder:

```bash
git clone https://github.com/montevive/la-bola-negra-de-lorca
cd la-bola-negra-de-lorca
```

### Check the seal

```bash
awk 'length($1) == 64 { sub(/^ejecuciones\//, "simulations/", $2); print $1 "  " $2 }' \
  play/seals/2026-10-05-manifiesto.txt | shasum -a 256 -c
```

You should see 14 lines that end in `OK`. Where there is no `shasum`, use `sha256sum -c`.

### Level 1: the tests

The agent:

```bash
(cd agent && uv run pytest -q)
```

You should see `46 passed, 1 skipped`. The one skipped needs a file that we do not publish. The experiments:

```bash
(cd experiments && uv run --project ../agent pytest -q)
```

You should see `43 passed`. The film's animatic:

```bash
(cd film/animatic && ./pruebas.sh)
```

You should see `175 passed, 7 skipped`, or `182 passed` if it finds Blender.

### Level 2: a sample day

This runs one day of the agent with answers written in advance. No model is called. The three plays it searches are short texts that we invented, not Lorca's.

```bash
demo=$(mktemp -d)
cp -R agent/sample/. "$demo"
(cd agent && LORCA_DATOS="$demo" uv run python -m agente_lorca nueva --dias 1 --simular sample/guion)
cat "$demo"/ejecuciones/*/cuaderno.md "$demo"/ejecuciones/*/manuscrito/a1-relojero/v002.md
```

You should see this, with another run name and another folder. The lines with `...` stand for text we left out here:

```text
Ejecución 20261222-232729-s1936 en /tmp/.../ejecuciones/20261222-232729-s1936
Día 1 (1936-07-14, visitas): cerrada, 112 palabras nuevas, 0.000 $ (total 0.00 $)
Ejecución 20261222-232729-s1936 (claude-sonnet-5-5, semilla 1936)
Día 1 (1936-07-14)
Manuscrito: 134 palabras en 3 piezas, 4 versiones, 0 lecturas en voz alta
Días con escritura: 1 · palabras nuevas: 112 · días perdidos: 0
Coste: 0.00 $ (entrada 0, caché leída 0, salida 0)
Estado: en curso
Resultado: pausa
# Cuaderno de trabajo
...
- *(idea)* Un reloj parado en la sala. Que nadie diga desde cuándo: que se sepa por las macetas.
...
TERESA. Anda. Anda hasta las cinco menos diez.
...
```

In English: day 1, a day with visitors, closed with 112 new words at no cost. The note in the notebook says: "A stopped clock in the room. Let nobody say since when: let the flowerpots tell it." This shows how the program works, not what a model would write.

### Level 3: a real simulation

This one needs an Anthropic API key and costs money. The fragment and the profile are here, so you can start without any other text by Lorca. The steps are in [agent/](agent/README.md#3-a-real-simulation-your-api-key). You will not get the same play.

## Map of the folders

| Folder or file | What is in it |
|---|---|
| [play/](play/README.md) | The finished play in three formats, Lorca's fragment alone, and the seal. |
| [agent/](agent/README.md) | The program that wrote it: code, prompts, settings, tests and a sample. |
| [simulations/](simulations/README.md) | The full records of the five runs: conversations, notebooks, every version of every scene. |
| [film/](film/README.md) | The workshop of the film. |
| [film/animatic/](film/animatic/README.md) | The shot lists, the timelines and the Blender code (spoilers for every act). |
| [film/editing/](film/editing/README.md) | The edit lists and the scripts that cut and join (spoilers for every act). |
| [film/sound/](film/sound/README.md) | The sound prompts and the scripts that clean and mix. |
| [film/review/](film/review/README.md) | The scripts that look for faults in frames and takes. |
| [film/method/](film/method/README.md) | The instructions Claude Code followed (mild spoilers). |
| [film/prompts/](film/prompts/README.md) | The table with the prompts we kept (spoilers for every act). |
| [experiments/](experiments/README.md) | The verse tests and the fine-tunes. |
| [media/](media/README.md) | The pictures and charts of this page. |
| [web-demos/](web-demos/README.md) | The code of the demos on the page [What we learned](https://lorca.montevive.ai/en/learned). |
| [lessons.md](lessons.md) | What went wrong, why, and what we did. |
| [tools.csv](tools.csv) | The 114 tools, with licenses, uses and reasons to reject. |

## What is not here, and why

- **The film itself,** with its frames, takes, voices and sound, and with them the voice samples, the `.blend` files of the sets and the character sheets, except [three small ones](#a-sheet-for-each-character). This repository holds code, texts and data. The pictures on this page are a small sample, in [media/](media/README.md). The rest is too big, and it has other terms: see [LICENSE-media.md](LICENSE-media.md). So you can follow how the film was made, but not rebuild it.
- **Lorca's other plays and poems, and Ian Gibson's biography.** We used modern editions, and they are not ours. In the one place where a log quoted them at length, we replaced the text with a mark. The short quotations that remain are listed in [RIGHTS.md](RIGHTS.md#sources-we-consulted).
- **The training data, the example poems and the result files of the experiments.** The first two come from those editions. For the third, [experiments/](experiments/README.md) has the totals.
- **The weights** of our two fine-tunes, and of every other model.
- **Some prompts.** We did not start to log them until October 8, 2026. The requests for two scenes made the day before are lost.
- **The full profile of Lorca** that we wrote for our own research. The version the agent read is here.

We also took out the names of our team and of our machines, job numbers, and the signatures the API adds to the model's reasoning.

## Ten lessons

Ten of the [58 lessons](lessons.md). Each one has a problem, a cause, a fix and a cost.

1. [Count the calls before you say that an agent consulted something](lessons.md#l03--a-search-tool-can-go-almost-unused). Ours had Lorca's plays at hand and opened none of them, apart from this fragment.
2. [A wrong price gives a precise and wrong total](lessons.md#l05--a-wrong-price-gives-a-precise-and-wrong-total). Our log said $35.89. The real cost was $31.93.
3. [Training on an author can make the verse worse](lessons.md#l07--training-on-an-author-can-make-the-verse-worse). Try examples in the prompt first.
4. [The timing of an animatic is a minimum](lessons.md#l13--the-timing-of-an-animatic-is-a-minimum). Our first cut swallowed the ends of sentences.
5. [The video model does not count](lessons.md#l24--the-video-model-does-not-count). We asked for about eight mothballs and got four.
6. [A chain of edits turns a photo into a watercolor](lessons.md#l26--a-chain-of-edits-turns-a-photo-into-a-watercolor). Make each frame in one pass, from the clean set. We had that rule in writing, and broke it.
7. [Light travels from the first frame to the last](lessons.md#l38--light-travels-from-the-first-frame-to-the-last). If those two differ, the room gets darker or brighter as you watch.
8. [Whisper invents words in silence](lessons.md#l44--whisper-invents-words-in-silence-and-is-right-when-you-stop-believing-it), and is right when you stop believing it. It points, and a person decides.
9. [Save the prompts from the first day](lessons.md#l56--save-the-prompts-from-the-first-day). We did not, and that gap cannot be filled.
10. [Say what was measured, not how it sounds](lessons.md#l57--say-what-was-measured-not-how-it-sounds). An agent that cannot hear should give figures.

## What it cost

**Time.** From October 3 to December 18, 2026. The five simulations ran in the first two days. The film took the rest.

**Money.** Besides the simulations, we spent about 36,700 credits, about €1,350, on Higgsfield, the paid service that gave us most of our images, video and voices. Both figures come from our notes and were not measured again. We did not count our subscription to Claude Code, the tests with other models, our own computers and graphics cards, or the hours of the team.

**Takes.** We kept about 2.5 hours of video for a play of 20 min 23 s: about 7 minutes generated for every minute on screen. The rest are drafts, attempts that failed and ends that were trimmed. Only 76 of the 1,023 takes were made at 1080p.

The film is an experiment. It is free to watch, it is not sold and it is not monetized.

## Limits

What we do not claim:

- **That Lorca would have written this.** Nobody can know. It is what a language model wrote with a profile, a fragment and a set of rules.
- **That it is good.** We did not measure that. The program checks procedure, and its listeners are a language model too.
- **That the runs can be compared.** They differ in rules, seed, model and version of the program.
- **That the acting is good.** At times the characters look like robots, largely because of what we asked for. [Causes and errata](https://lorca.montevive.ai/en/learned#limitaciones).
- **That the sound is good.** We say what we measured. Listen and judge.
- **That the model did not know what came later.** It did.
- **That you can repeat it.** The same settings will give another play, and the video models change.

**The rejection.** We announced the project on Instagram before the premiere, with €98 in ads. Through December 24, the two posts got 380 likes and 16 comments, none of them in favor: 13 reject using AI with Lorca, two ask questions in disbelief and one has no visible text. The criticism comes back to three ideas: that AI has no place in art, that this disrespects Lorca given the way he was killed, and that it is done for money.

We understand it, and we respect it. Lorca was murdered at 38. He could not finish this play, and he cannot say whether anyone else should. You can read all of this and still think that we should not have done it. [The site](https://lorca.montevive.ai/en/) tells how the project was received.

## Glossary of the code

File names, variables and messages are in Spanish. The list has the ones you will meet most.

<details>
<summary>Spanish names in the code, and what they mean in English</summary>

| Spanish | English |
|---|---|
| `obra`, `acto`, `cuadro` | play, act, scene |
| `pieza` | piece: a scene, or part of one |
| `manuscrito`, `cuaderno`, `plan` | manuscript, notebook, plan |
| `jornada`, `dia` | the agent's day |
| `circunstancias` | the conditions of a day |
| `trabajo`, `racha`, `visitas`, `abatimiento`, `calor`, `frio`, `fuera` | kinds of day: work, inspired day, visitors, low spirits, heat, cold, away |
| `oyentes`, `lecturas` | listeners, readings aloud |
| `perfil` | profile |
| `ejecucion`, `semilla` | run, seed |
| `bitacora` | technical log |
| `aparcar` | set aside |
| `reanudar` | resume |
| `escaleta` | shot list |
| `calendario` | calendar in the agent; timeline in the film |
| `plano`, `toma` | shot, take |
| `replica` | a spoken line |
| `decorado`, `reparto` | set, cast |
| `gabinete`, `despacho`, `plancha`, `galeria` | sitting room, study, ironing room, glass gallery |
| `montar`, `recorte`, `corte` | join, trim, cut |
| `inserto` | cutaway |
| `saltos`, `choques` | one-frame jumps, collisions |
| `hoja` | sheet of frames, or character sheet |
| `rotular` | burn a label into the picture |
| `voces`, `efectos`, `ambiente` | voices, sound effects, ambience |
| `pruebas` | tests; in web-demos, the demos |
| `ajuste_fino`, `metrica` | fine-tuning, meter |

</details>

## Licenses, citation and contact

Code © 2026 Montevive AI.

| What | License |
|---|---|
| Code: every `.py`, `.mjs`, `.sh`, `.toml` and `.lock` file | Apache-2.0: [LICENSE](LICENSE) |
| Any file that imports `bpy`, Blender's Python module | Apache-2.0 OR GPL-3.0-or-later, at your choice: [LICENSE](LICENSE) or [LICENSE-GPL-3.0.txt](film/animatic/LICENSE-GPL-3.0.txt) |
| Texts, prompts and data, with the agent's part of the play and the records of the runs | CC BY 4.0: [LICENSE-texts.md](LICENSE-texts.md) |
| The film, its frames, voices and sounds, and the pictures in [media/](media/README.md) that come from them | You can watch, quote and share them with credit, not train models with them: [LICENSE-media.md](LICENSE-media.md) |
| Lorca's fragment, wherever it appears | Not ours, and under no license of this repository: [RIGHTS.md](RIGHTS.md#lorcas-fragment) |

Some models we used have licenses of their own. The weights of MMAudio, which made most of the sound effects and the ambience of the film, are under CC BY-NC 4.0, for non-commercial use. No weights are in this repository. [RIGHTS.md](RIGHTS.md) lists the others, and [tools.csv](tools.csv) has the licenses as we read them on December 22, 2026. [About tools.csv](lessons.md#about-toolscsv) explains its columns.

This project has no connection with *La bola negra*, the Spanish film that was in cinemas in 2026 and starts from the same fragment.

**How to cite it:**

> Montevive AI (2026). «La bola negra de Lorca»: a fragment by Federico García Lorca, finished by an AI agent, and its film. https://github.com/montevive/la-bola-negra-de-lorca

```bibtex
@misc{labolanegradelorca2026,
  author = {{Montevive AI}},
  title  = {{La bola negra de Lorca}: a fragment by {Federico García Lorca}, finished by an {AI} agent, and its film},
  year   = {2026},
  url    = {https://github.com/montevive/la-bola-negra-de-lorca}
}
```

Please do not cite the finished play as a work by Lorca.

**How to report a problem.** Open an [issue](https://github.com/montevive/la-bola-negra-de-lorca/issues). If it is about rights, [RIGHTS.md](RIGHTS.md#how-to-tell-us-about-a-rights-problem) says what to include and gives another way to reach us.
