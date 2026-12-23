# What went wrong, and what we did

An AI agent finished a play that Federico García Lorca left unfinished, and we made a film of it with AI. This is what failed on the way, from October to December 2026. Each lesson has four parts: the problem, its cause, the fix and the cost.

These are cases from one production, not experiments. They describe the models of those months, and other versions may behave differently.

**How to read the figures**

- **Noted** means that the figure comes from our notes of the day and has not been measured again. The others were checked in December against the code, the run logs or the files, or come from [the method](film/method/README.md), written during the production (mild spoilers).
- **Credits** are the unit of Higgsfield, the paid service that gave us most of the image and video models. All the costs in credits are noted.
- When we don't know a cause, it says so.
- Unless a lesson names another one, "the video model" is Seedance 2.5.

**Spoilers:** the ending is not told here. Links that lead to one say so.

**Where to look**

- [The agent and its rules](#the-agent-and-its-rules)
- [Verse and fine-tuning](#verse-and-fine-tuning)
- [Script and space](#script-and-space)
- [Continuity](#continuity)
- [Faces and acting](#faces-and-acting)
- [Asking for pictures and takes](#asking-for-pictures-and-takes)
- [Light and movement](#light-and-movement)
- [Sound](#sound)
- [Upscaling and editing](#upscaling-and-editing)
- [Machines, money and records](#machines-money-and-records)
- [Working with an agent that cannot hear](#working-with-an-agent-that-cannot-hear)

Some of the biggest lessons are told in other places: one-frame jumps in [film/review](film/review/README.md), Topaz against SeedVR2 in [film/editing](film/editing/README.md), the mix in [film/sound](film/sound/README.md), and a ball that had to fall in the [ball simulation](film/review/ball-simulation/README.md) (spoiler: act II).

## The agent and its rules

### L01 · An agent cannot finish if your rules do not let it

**Problem.** In the first three simulations the agent asked to stop 13 times: once to call the play finished, 12 times to set it aside. The program refused 11.

**Cause.** Our rules. The play could be set aside only on the last day, and to count as finished it needed a minimum length. Early in the pilot there was a worse one: every piece had to change by at least 3% in one revision. Removing a stage direction changes about 1.8%, and Lorca's own sheets could not be rewritten at all.

**Fix.** Changes now add up across versions, and his sheets are exempt ([condiciones.py](agent/agente_lorca/condiciones.py)). The agent sees the length but does not have to reach one. It may set the play aside on any day, though for the play to count as finished, it still has to be day 15 or later ([agente.toml](agent/config/agente.toml)).

**Cost.** Those three runs cost $22.74. In the next two the agent closed the play at the first request, on days 16 and 22. Other things changed too, so this is not proof.

### L02 · Fourteen strict tools were too many for the API

**Problem.** The API rejected our requests when all 14 tools asked for strict input.

**Cause.** In strict mode the tool definitions are compiled into one grammar, and ours went over the limit.

**Fix.** We turned strict mode off. The program checks each input against its schema and returns the error to the model as the result of the tool ([herramientas.py](agent/agente_lorca/herramientas.py)).

**Cost.** A change of a few lines. The time was not measured.

### L03 · A search tool can go almost unused

**Problem.** We gave the agent two tools to reread and search Lorca's plays. In five simulations it used them 10 times out of 2,071 tool calls. In the published one, it did not use them.

**Cause.** We don't know. The prompt says that it can reread them to remember how it solved something, never to copy itself.

**Fix.** We left them as they were. What changed is what we say: before you write that an agent consulted something, count the calls in its log.

**Cost.** Not measured.

### L04 · A word filter has to guard every door

**Problem.** The agent writes a notebook in character, and words of the program got in. In the pilot it noted that "the evaluator" was asking for eight thousand words.

**Cause.** The list of forbidden words was short. And it was applied to the notes, but not to the summary of the day or to the reasons for finishing, which end up in the same notebook.

**Fix.** More words, and the same check at the three entrances ([cuaderno.py](agent/agente_lorca/cuaderno.py), [herramientas.py](agent/agente_lorca/herramientas.py)).

**Cost.** Two rounds of fixes. The notes already written are still in the records of those runs.

### L05 · A wrong price gives a precise and wrong total

**Problem.** Our log said that the five simulations had cost $35.89. They cost $31.93.

**Cause.** The price table had cache reads of Sonnet 5.5 at $0.20 per million tokens, and the official price is $0.10. We don't know how the wrong figure got there.

**Fix.** We corrected [precios.py](agent/agente_lorca/precios.py) and computed the total again from the tokens in the logs.

**Cost.** $3.96 that we never paid, on paper from October to December. The published play ran on Opus 5.5, so its $7.52 did not change.

### L06 · Count the words before you guess the length

**Problem.** The coding agent said that the play would last more than an hour. The director had read it and did not believe it.

**Cause.** The agent had not measured anything.

**Fix.** Counting. The play has 1,357 spoken words in 218 lines. That gave 9 to 10 minutes of talk, and 15 to 20 on stage (noted). In the film it lasts 20 min 23 s.

**Cost.** No money, as far as we noted. Our estimate of credits had to be made again.

## Verse and fine-tuning

The whole story, with its tables, is in [experiments](experiments/README.md).

### L07 · Training on an author can make the verse worse

**Problem.** We trained Gemma 4 31B on Lorca's texts to get better ballads. Lines of eight syllables went from 89% to 32%, and to 58% with a second training.

**Cause.** We don't know. Both trainings made the model better at predicting Lorca and worse at doing what the prompt asked.

**Fix.** On another version of the same weights, two of his poems in the prompt raised it from 56% to 88% (18 and 28 of 32 lines), with no training. Only two of the four ballads got them. We did not use any of it in the play.

**Cost.** 4 h 52 min and 3 h 30 min of training. The test is small: four ballads per model.

### L08 · A scrap of page layout comes back in every poem

**Problem.** After the first training, the model put the ornament "…oooOOOooo…" in all 8 test poems and all 12 blind prompts.

**Cause.** One edition used it to separate poems. Our cleaning did not remove it, and it was in 349 of the 848 training examples.

**Fix.** The cleaning removes it ([limpieza.py](experiments/ajuste_fino/limpieza.py)). After the second training it was in none of the 20.

**Cost.** One training of 4 h 52 min was done with the dirty texts.

### L09 · An answer cut off by the token limit looks like an answer

**Problem.** A model wrote the requests for our training pairs. 47 of 659 stopped in the middle of a sentence, and we trained with them.

**Cause.** The model's reasoning used up the tokens, and nobody looked at why each answer had ended.

**Fix.** An answer that ends because of the limit is now an error. It is logged, and asked for again in the next run ([encargos.py](experiments/ajuste_fino/encargos.py)).

**Cost.** The 47 requests were made again for the second training. The effect of the cut ones was not measured.

### L10 · Test a chat model in its chat format

**Problem.** On plain text, Gemma 4 31B got a perplexity of 812,064. Qwen 3.8 27B got 9.8. It looked broken.

**Cause.** That Gemma works only inside its chat format. On the same tokens, its loss was 6.29 as plain text and 4.39 as chat.

**Fix.** All the training text went in as chat turns.

**Cost.** Not measured. The comparison used six passages.

## Script and space

### L11 · Draw the path and you find the sets nobody could walk through

**Problem.** Mannequins walked through tables. When we made them go around, some could not get where the script sent them.

**Cause.** Nobody had checked that a body fitted. An armchair was too close to a desk, the gallery was too narrow, and some marks were inside the furniture (noted).

**Fix.** [navegacion.py](film/animatic/navegacion.py) keeps walkers 25 cm from furniture where it can. We moved the armchair 35 cm and made the gallery 2.5 m deep instead of 2 (noted).

**Cost.** 55 of the 139 walks take a detour, and the animatic went from 20:14 to 20:43 (noted).

### L12 · Two people end up on the same mark

**Problem.** In the ironing room, the Mother and the Sister stood in exactly the same place for several shots, and 7 cm apart in another (noted).

**Cause.** The script sent both to the same mark, and nothing compared their positions.

**Fix.** [choques.py](film/animatic/choques.py) looks every 0.125 s and warns when two people are closer than 0.45 m, center to center. In [calendario.py](film/animatic/calendario.py), whoever arrives at an occupied mark stands 0.55 m to the side.

**Cost.** Not measured. The check does not see arms or gestures.

### L13 · The timing of an animatic is a minimum

**Problem.** Our first cut of a scene swallowed the ends of sentences.

**Cause.** We trimmed every take to the length of its shot in the animatic. The video model does not say the line at the same second, or at the same pace.

**Fix.** [recortes.py](film/editing/recortes.py) finds the words with Whisper and leaves at least 0.4 s before and 0.6 s after. If the take is long enough, the shot is never shorter than in the animatic.

**Cost.** The scene went from 3:20 to 3:50 (noted).

### L14 · A wide camera from above can turn a room into a dollhouse

**Problem.** In our first take of the sitting room, Carlos looked like a doll in a video game.

**Cause.** We think that it was the camera, copied from the 3D set: a 24 mm lens at 2 m, looking down (noted).

**Fix.** A 26 mm lens at 1.60 m, about eye level ([gabinete.py](film/animatic/decorados/gabinete.py)). We also asked for film grain and real textures, so we cannot tell how much each change did. Other sets of ours kept a 24 mm camera above 2 m.

**Cost.** One take thrown away, 42 credits.

### L15 · Write down what the empty set must always have

**Problem.** We made 13 views of the Casino (noted). They showed three bowls instead of two, another street behind the window and a floor of another material.

**Cause.** The image model invents whatever a new camera sees and the reference does not show.

**Fix.** A list of things that never change, checked view by view on enlarged crops. As reference, crops of the approved wide shot instead of the whole picture. The rule is in [the method](film/method/SKILL.md) (mild spoilers).

**Cost.** 72 credits for the views of the Casino.

### L16 · Cut the close shot out of the approved wide shot

**Problem.** One shot of a table from above went through six versions. Each fixed something and broke something else (noted).

**Cause.** That view was in no approved picture, so every version invented the whole table again.

**Fix.** We gave up the view from above, cropped the table from an approved shot and asked for a sharper copy. Position, light and objects come with it. And every candidate went through the same list of checks, not just the last fault.

**Cost.** 6 credits for the one that worked. The six versions were not added up.

### L17 · Work out where a thing is before you move it

**Problem.** In a shot of the study a hand bell seemed to be on the wrong side. We moved it, and then it was.

**Cause.** We corrected by eye. The 3D set had the answer.

**Fix.** Project the point onto the camera before touching anything; the formula is in [the method](film/method/SKILL.md) (mild spoilers). In another scene, six faults of gaze or position were reported, and the set showed that four were right (noted).

**Cost.** 36 credits for the take with the bell. In act II, 30 more to redo a shot that was right.

### L18 · Check that the action makes sense in the room

**Problem.** In the ironing room, the Mother turned off the light with both women still inside.

**Cause.** We followed the stage direction, and did not think about the room.

**Fix.** She now turns it off from the door, on the way out. Before making frames, walk through the action in the space.

**Cost.** We paid for it twice. The first correction, in October, was 101 credits, and it also fixed a wall. In November we made the scene again with the same fault. That was part of 488 credits, for three shots.

## Continuity

### L19 · An object that moves between the first and the last frame shows up twice

**Problem.** In the sitting room there were two vases from second 1.9 to 2.6 of a take (noted).

**Cause.** We gave the video model a first and a last frame. The vase was about 80 pixels further left in the last one, and the model blended both places (noted).

**Fix.** Compare every object in the two frames at full size before paying for video. [restar.py](film/review/restar.py) subtracts one from the other and marks what changed.

**Cost.** 24 credits for the take, and about 17 in frames.

### L20 · A bad last frame is worse than none

**Problem.** At the end of a take, a vase stretched and a hat went flat. In another the camera moved in, and nobody had asked for it (noted).

**Cause.** The last frame had been made apart, with another framing or with those objects drawn differently. The video model changes whatever it has to in order to reach it.

**Fix.** Make the last frame from the first, with one edit. If you cannot, leave it out and describe the final posture. And don't give two identical frames: people stand still (noted).

**Cost.** 133 credits to redo the first take.

### L21 · A take can start from its last frame and run backward

**Problem.** Twice, in the same shot of the ironing room, the action happened in reverse.

**Cause.** One time the video model used our last frame as the first. The other time it had only a first frame, and chose the direction (noted). We don't know why.

**Fix.** Put the first frame of every take next to the one you sent. It is a rule of [the method](film/method/SKILL.md) (mild spoilers). It also catches takes that ignore the framing.

**Cost.** Not measured.

### L22 · Hide two legs and you may get three

**Problem.** In a take of act II, the Father had three legs.

**Cause.** In the first frame a bellboy stood in front of him. When he stepped aside, the video model had to invent what was behind.

**Fix.** A new first frame with nobody in front. Repeating the take three times had not helped (noted).

**Cost.** About 25 to 30 credits for the good one.

### L23 · Write down what each hand is holding

**Problem.** In the study, a newspaper was open, then closed, then open again, and came back after it had been put away.

**Cause.** Each shot was asked for on its own, and no prompt said where the newspaper was.

**Fix.** A continuity sheet: for each shot, who is where, what is on the table and what is in each hand. A summary goes into every prompt. Also check that the hands are enough: the Sister once opened a door with both hands on her hat.

**Cost.** 126 credits to redo the first eight shots.

### L24 · The video model does not count

**Problem.** We asked for about eight mothballs and got four. We asked for about fourteen and got eight. The third time we asked for fourteen, "not seven or eight", in three tight rows, and got about fourteen.

**Cause.** We don't know. A number in the prompt was not enough.

**Fix.** Count by eye, frame by frame, on an enlarged crop, and repeat until it is right. We have no script that counts.

**Cost.** 54 credits for the last two drafts, and 144 to finish the good one.

### L25 · A silent face hides a flaw for free

**Problem.** In a good take, a hat and some branches passed through a basket.

**Cause.** The video model does not keep solid objects apart.

**Fix.** A cutaway. For those two seconds we showed Carlos listening, from another take, and left the sound of the first one running. His mouth has to be closed all the time. In the [edit lists](film/editing/README.md) these are the `insertos`.

**Cost.** 0 credits. Doing the take again was 48.

## Faces and acting

### L26 · A chain of edits turns a photo into a watercolor

**Problem.** After several edits in a row, walls had stains and the joints between tiles were blurred.

**Cause.** The image model draws the whole picture again every time, even if you ask for one change. We measured a chain of five steps. In the first, the model composed the scene with the clean set as a reference, and a patch of wall came out a little cleaner: its stains went from 2.8 to 2.2. In the other four it edited the previous picture, and they rose to 5.3. The fine grain stayed between 3.4 and 4.2 and gave no warning.

**Fix.** The rule was already written: one pass from the clean set, with one retouch at most. We broke it here, and act II had a chain of eight edits (noted). Before you edit a frame, count the passes it already has, and compare the same patch of wall along the chain. Later we retouched with FLUX 3, which left the rest of the picture almost as it was.

**Cost.** Many frames of act II were made again. The total was not measured. The figures are of one chain and one patch.

### L27 · Edit after edit, the face moves away

**Problem.** The Father ended up with a thick dark mustache and a quiff that his character sheet does not have.

**Cause.** Each frame came from the one before, and each edit changed the face a little. Frames made from a changed face inherit it.

**Fix.** Edit only the head, with the face of an approved close-up as reference. Compare a crop of the face with the character sheet every time, in wide shots too. [identidad.py](film/review/identidad.py) gives a number, if the face is large enough.

**Cost.** 8 credits in pictures. No take had been made from them yet.

### L28 · Two faces at the two ends melt into each other

**Problem.** In one take the Mother became another woman.

**Cause.** The first and the last frame came from different chains of edits, with two slightly different faces. The video model went from one to the other.

**Fix.** Give both frames the same reference: a crop of the head from an approved shot. The whole shot would also bring its framing.

**Cost.** 23 credits, 8 for the frames and 15 for the take.

### L29 · Look at each eye on its own

**Problem.** Three takes of the sitting room had crossed eyes.

**Cause.** The frame already had them. With the head turned, the near eye looked to the side and the far one looked at the camera. The video model kept that for the whole take. We had checked the gaze, not each eye.

**Fix.** Enlarge both eyes in the frame, and again in 16 frames of the take. The two irises have to be on the same side.

**Cost.** 135 credits.

### L30 · "Without emotion" switches off the face too

**Problem.** In a take of the Father, his eyes had the same expression for 14 seconds (noted).

**Cause.** Our prompts said "flatly, without emotion". The model did that with the voice and with the face.

**Fix.** Say what the face does: when he frowns, when he looks down at the letter and when he looks up.

**Cost.** Two more takes, to compare two models. We did not note their credits apart.

### L31 · A reference passes on more than you want

**Problem.** We gave a second picture to fix a face or a detail. The result copied its framing and its light. Twice, it added a man seen from behind.

**Cause.** The image model does not know which part of the reference matters.

**Fix.** Say what to take and what to leave: "take only the face and the hair; do not inherit its framing, light or background". Better still, send a crop with nothing else in it. Then check the size of the head, which can come along too. [The method](film/method/SKILL.md) has the sentences we used (mild spoilers).

**Cost.** Not measured.

### L32 · Mark the place instead of describing it

**Problem.** In rooms with six or seven people, the image model sat them wherever it liked.

**Cause.** It does not tell "the second armchair from the left" from the others.

**Fix.** Draw a numbered colored mark at each place and ask for one person per number, and for the marks to be erased. For a seat half hidden behind another, that failed too. There we used a model that accepts a mask, and left open only the place of that person.

**Cost.** Not measured.

## Asking for pictures and takes

### L33 · The default quality was the lowest

**Problem.** Some frames had speckles. The takes made from them had speckles too, and upscaling made them stronger (noted).

**Cause.** We had not set the quality of GPT Image 2.5 on that service. By default it gave low quality, at 1344 by 752 pixels.

**Fix.** Ask for high quality and 2K: 2688 by 1520 pixels. Check the size of the first file you get from any model.

**Cost.** From 0.25 to 2.75 credits per image.

### L34 · To approve a cheap draft, the model must be able to repeat it

**Problem.** With Seedance 2.0 we chose a take at 480p and asked for it at 1080p. A different take came back (noted).

**Cause.** That version could not repeat a take.

**Fix.** Seedance 2.5 makes a draft at 480p and can finish that same draft at 1080p. It keeps action and positions, and draws the detail again. A draft could be finished only within 7 days (noted).

**Cost.** 3 credits per second for a draft, and 16 to finish it.

### L35 · A content filter can refuse an innocent picture

**Problem.** The service refused ordinary frames, such as a father at a desk or an old lady coming in.

**Cause.** We don't know the rules of the filter. One pattern: an uploaded frame sent together with a character sheet was refused, and images already in the service passed. The old lady was refused with every text we tried.

**Fix.** Don't send an uploaded frame together with a character sheet: use images already in the service. For the old lady the opposite worked: we uploaded the frame as a file. If neither works, use another frame of the same shot. Two shots of act II were made with other video models, one with Kling 3.0 Turbo and one with Kling 3.0.

**Cost.** Failed jobs were refunded. One shot of the ironing room was refused five times (noted).

### L36 · The video model says words that nobody wrote

**Problem.** In takes with no dialogue there was a voice. Whisper read it as «¡Gracias!» or «¡Suscríbete!» ("Thank you!", "Subscribe!").

**Cause.** We don't know. Other takes read a word of the stage direction aloud.

**Fix.** Run Whisper on every take, also on the silent ones ([palabras.py](film/review/palabras.py)), and mute those stretches.

**Cost.** 0 credits.

### L37 · A patch pasted with code shows its edges

**Problem.** We pasted people into frames and changed the color of sleeves with a script. There were halos and seams, and marks like tattoos on the wrists (noted).

**Cause.** Probably that the patch did not have the light, the shadow or the grain of the picture around it.

**Fix.** From October 14 on, the image models made the changes, and code was for measuring, cutting and editing. The dial of a clock was an exception (L40).

**Cost.** Not measured.

## Light and movement

### L38 · Light travels from the first frame to the last

**Problem.** In one take the room got darker, as if a cloud were passing.

**Cause.** The first frame had a mean lightness of 110.6 and the last one 97.2, on a scale from 0 to 255. The video model went from one to the other. Asking for constant light did not help.

**Fix.** We made the first frame again at 94.4, and the new take stayed between 91.3 and 94.5. Our rule: no more than 4 of difference. It comes from two cases.

**Cost.** 24 credits for the draft that did not work, and about 152 to make the shot again.

### L39 · A slow zoom trembles if the window moves by whole pixels

**Problem.** A slow zoom on a clock advanced in small jerks.

**Cause.** The zoom filter of ffmpeg rounds its window to whole pixels on every frame.

**Fix.** [zoom_lento.py](film/editing/zoom_lento.py) moves by fractions of a pixel. The change from one frame to the next went from between 0.61 and 2.24 gray levels to between 0.51 and 0.77.

**Cost.** 0 credits.

### L40 · The hands of a clock run on their own

**Problem.** In a take of 17 seconds, the clock on the wall went from 4:55 to 5:10. In another it went backward (both noted).

**Cause.** The video model moves them on its own. We don't know why at that speed.

**Fix.** We pasted a still dial over the clock, following the small movements of the camera, and left the pendulum alone. One attempt put a second dial on the wall. That script is not published.

**Cost.** Not measured apart.

## Sound

### L41 · A voice sample leaks its own sentences

**Problem.** A character said a sentence that was not in the line. It came from the recording we had given as a sample of the voice.

**Cause.** The samples were made with sentences from the play itself (noted).

**Fix.** Check every line with Whisper and repeat the bad ones. Next time we would record the samples with other words.

**Cost.** 12 bad lines. Repeating them once fixed 8 (noted).

### L42 · The metric chose the accent, not the actress

**Problem.** Some of the first voices spoke Spanish with an English accent.

**Cause.** They were English voices from a catalog, reading Spanish.

**Fix.** We measured how sure Whisper was that it was hearing Spanish: 0.92, 0.74 and 0.47 for three of those voices, and 0.99, 0.95 and 1.00 for three others (noted). The director turned down those three too, for lack of expression. In the end the sample was a take of the video model itself.

**Cost.** 18 samples, about 230 credits.

### L43 · Synthetic voices leave holes inside a sentence

**Problem.** The lines of one scene had strange pauses, of up to 2 seconds (noted).

**Cause.** The pauses were inside the generated audio, not in the edit.

**Fix.** We looked for silences longer than 0.6 s and cut them to 0.45 s. That changed 17 of 27 lines (noted).

**Cost.** The scene went from 162 to 146.7 s (noted).

### L44 · Whisper invents words in silence, and is right when you stop believing it

**Problem.** In silent stretches Whisper wrote sentences like "Thanks for watching". So when it heard an extra «no» of 20 ms or less in a line (noted), the coding agent called it another invention. It was there: the director heard an extra syllable.

**Cause.** Whisper always tries to write something. A strange word can be its mistake or the mistake of the take.

**Fix.** Treat every odd word as a place to listen to. Whisper points, and a person decides.

**Cost.** One take repeated, 15 credits.

### L45 · Cleaning the voice also removes the sounds you wanted

**Problem.** Bells and a piano were gone after we separated the voices from the noise.

**Cause.** The separator keeps voices. In one test it lowered the background from −35 to −68 dB, and kept the 75 words (noted). A bell is background to it. Laughter is not, and stays.

**Fix.** Put the sounds that matter on a track of their own, and add them after the cleaning. The mix is explained in [film/sound](film/sound/README.md).

**Cost.** About a minute of computing per minute of audio (noted).

### L46 · A file called "chimes" had no chimes

**Problem.** The clock had to strike four. The file with that name held 13 clicks, one every 0.33 s.

**Cause.** The sound model had made something else, and nobody had looked inside the file.

**Fix.** Count the strokes. The new file has four, one every 1.2 s.

**Cost.** Not measured. The wrong file came from the animatic.

### L47 · Choose the dullest background, and measure it

**Problem.** A background that repeats every minute gives itself away if something stands out in it.

**Cause.** The same prompt gives very different results. Of five seeds, one had 13 sudden sounds and two had none.

**Fix.** Measure the sudden sounds and the changes of level, and keep the one with the fewest surprises. The chosen one had no sudden sounds, and its loudest moment was only 2.2 dB over the median. The others reached from 3.3 to 14.1.

**Cost.** Five passes of 34 to 37 s of computing.

### L48 · Read the level again after you normalize

**Problem.** Takes came at very different levels: some at −20 LUFS, one at −31.6. After our first mix, the peaks of one of the three scenes we measured went over 0 dBFS, by 0.3 dB (noted).

**Cause.** The video model sets a level for each take. And our first limiter looked at the samples, not at the wave between them.

**Fix.** Normalize in two passes with a true peak limit of −1.5 dBTP ([mezclar_sonido.py](film/sound/mezclar_sonido.py)). We asked for a constant gain. In one scene it still moved between −0.8 and +3.4 dB, and we don't know why.

**Cost.** Not measured.

### L49 · Sometimes a real recording is the short way

**Problem.** We needed a knock on a door. We generated eight, and the director turned them all down (noted).

**Cause.** We don't know why the sound model could not do it.

**Fix.** A second of a public domain recording from Wikimedia Commons. It is the only real recording in the film. Its credit is in [film/sound](film/sound/README.md).

**Cost.** 0 credits, and eight attempts.

## Upscaling and editing

### L50 · Two black rows can fool a quality score

**Problem.** 16 of 30 takes of act II enlarged with Topaz have two black rows at the bottom. In our comparison of upscalers, those rows made the better one lose in some takes.

**Cause.** Probably that 854 by 480 is not exactly 16:9, so the enlarged picture does not fill the last rows. We have not proved it.

**Fix.** For the comparison, we left out the outer 8 pixels. Look at the edges of the frame before you deliver.

**Cost.** Not measured.

### L51 · Tiny errors add up along an edit

**Problem.** In one scene the voices fell behind the lips: 0.03 s at 0:18, and 0.71 s at 3:46 (noted). In another, the sound ran ahead by about 0.34 s (noted).

**Cause.** We joined the pieces with the `concat` list of ffmpeg. The sound of each piece was a few hundredths of a second longer than its picture, or shorter.

**Fix.** [montar.py](film/editing/montar.py) rounds every shot to whole frames, cuts picture and sound to the same length and joins them with the `concat` filter. The difference was then 0.000 s at the 58 cuts we could detect (noted).

**Cost.** 0 credits. The sitting room and the study were joined again. The ironing room, where the sound ran ahead, got a fix of its own.

### L52 · Cut before the other voice starts, not where the words end

**Problem.** A shot ended with the first sound of the next character, who then said the whole line again in the following shot.

**Cause.** Whisper places the edges of words a few tenths of a second early or late. In that case the voice started at 11.0 s, and our cut was at 11.14 (noted).

**Fix.** Find the start of the second voice in the energy of the sound, and cut before it.

**Cost.** 0 credits.

## Machines, money and records

### L53 · Count what you generate for every minute you keep

**Problem.** The length of the film says little about the video you will pay for.

**Cause.** Many takes are drafts, or attempts that fail.

**Fix.** We counted the files: about 2.5 hours in 1,023 different takes, for a play of 20 min 23 s. That is some 7 minutes for each one on screen. Only 76 of the takes were made at 1080p.

**Cost.** This is the cost. It leaves out what we did not keep as a file.

### L54 · Put a limit on a machine before you leave it alone

**Problem.** One machine froze. Another set off the alarm of its battery backup.

**Cause.** On the first, a second process loaded the same model again, about 47 GB each time, and filled its 121 GB of memory (noted). On the second, the computer drew an estimated 700 to 800 W with both graphics cards at full power (noted).

**Fix.** One process at a time, a memory limit of 70 GB and a watchdog that stops the job if less than 25 GB are free (noted). For the cards, a power limit: 200 W each when both work, later 240 W (noted).

**Cost.** Not measured.

### L55 · A long job can stop without telling you

**Problem.** Sound effects for a scene stopped at shot 15, and we noticed hours later. Another night, an evaluation stood still from 4:00 to 7:30 (noted).

**Cause.** An upload had been cut off, and the next program hung on half a file. The other time, the laptop had gone to sleep.

**Fix.** Compare the size of every file after copying it. Keep the computer awake while a job runs. And watch for progress, not only for errors.

**Cost.** Hours of waiting, and no credits.

### L56 · Save the prompts from the first day

**Problem.** Until October 8 we kept the number of each job, but not what we had asked for.

**Cause.** Nobody had set it as a rule.

**Fix.** We recovered 102 from the session logs (noted), and [registrar_peticiones.py](film/editing/registrar_peticiones.py) did it from then on. Today there are 2,336 prompts in [film/prompts](film/prompts/README.md) (spoilers for every act). The ones for two scenes made on October 7 were not logged.

**Cost.** One script, and a gap that we cannot fill.

## Working with an agent that cannot hear

### L57 · Say what was measured, not how it sounds

**Problem.** The coding agent told the director that a sound was like a hand bell. It cannot hear.

**Cause.** It had not measured the file. When it did, there was a low thud at second 5.0, and the tinkle was 13 dB below it (noted).

**Fix.** The agent gives figures, such as level, strokes, pitch and words, and prepares several candidates. The director listens and chooses.

**Cost.** Four candidates, and one more round with the director.

### L58 · Burn the time into the picture and the comments become exact

**Problem.** A comment about a moment of the film could point to several shots.

**Cause.** The director watched a video, and the agent worked with files and seconds.

**Fix.** [minutaje.py](film/sound/minutaje.py) writes on every frame the time, the shot and the time within the shot. It also makes a spreadsheet with a row per shot and a column for comments. [marcar_nuevos.py](film/sound/marcar_nuevos.py) puts a red frame around what changed since the last version.

**Cost.** 0 credits. With comments like that, one round took 8.6 s out of act II in four cuts (noted).

## About tools.csv

[tools.csv](tools.csv) lists the 114 tools we used, tested or considered, one per row. The 26 with the status `film` were used for something that is in it.

- **Licenses and prices** are as we read them on December 22, 2026. Check them again before you rely on one. `unconfirmed` means that we did not check it.
- **`access`** says whether using the tool costs money: `paid` or `free`. It does not say how open the license is. For that, read the license columns.
- **`step`** is the step of our work where the tool was used.

This text is under CC BY 4.0. See [LICENSE-texts.md](LICENSE-texts.md) and [RIGHTS.md](RIGHTS.md).
