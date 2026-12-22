---
name: escena-seedance
description: Producir (o rehacer) una escena de «La bola negra» a calidad final con Seedance 2.5 en Higgsfield, fragmento a fragmento y con continuidad estricta. Cubre fotogramas con Nano Banana, tomas agrupadas por cámara con voz de referencia, revisión con Whisper y hojas de contacto, cortes, montaje rotulado, segunda pasada, escalado con SeedVR2 y control del presupuesto de créditos. Úsala para I-1, I-3, II o III-1, o para retocar planos de I-2, III-2 o III-3.
---

# Producir una escena con Seedance, fragmento a fragmento

Es el método con el que se produjo el I.2 (51 planos, 3:44) el 2026-10-08, después de que un intento de hacerlo todo de una vez saliera «fatal», con personajes inconsistentes y cortes rotos. Todo está en `ejecuciones/20261004-115906-s1929/video/`:

| Qué | Dónde |
|---|---|
| Escaletas | `animatica/escaleta/<cuadro>-*.txt` |
| Animática (Blender) | `animatica/` (`animatica.py`, `construir.py`, `decorados/*.py`); el calendario, en `animatica/salida/<cuadro>/calendario.json` |
| Producción | `final/<cuadro>/` (`planos.json`, `tomas/`, `candidatos/`, `voces/`) |
| Herramientas | `final/*.py` (`planos`, `montar`, `rotular`, `inspeccion`, `cobertura`, `recortes`, `oir`, `registrar_peticiones`) |
| Hojas de personaje | `referencias/personajes/*-hoja-a.png`; job ids en `referencias/personajes/trabajos.json` |
| Lo que ve el director | `animatica/salida/revision/` |
| Ayudantes de esta skill | `.claude/skills/escena-seedance/scripts/` |

## Reglas del director (no negociables)

1. **Siempre fragmento a fragmento.** Un fragmento son unos 8–18 planos con el mismo estado de escena (quién está de pie o sentado, qué hay en la mesa). No pasar al siguiente sin su «aprobado».
2. **Fotogramas antes que vídeo, siempre.** Enséñale los fotogramas exactos que vas a usar y espera su visto bueno. Si después de su «adelante» retocas un fotograma, aunque sea solo una mirada, vuelve a enseñárselo. Un «adelante» aprueba solo lo que vio.
3. **Enséñale también el diálogo del fragmento**, en una tabla Plano | Cámara | Qué pasa / quién dice qué, junto con el plan de tomas y su coste.
4. **Sé estricto en la inspección.** Antes de enseñarle nada, revisa tú: caras contra la hoja, objetos y su posición, sillas de más, miradas, color de paredes y trajes. Él lo detecta todo («sé más estricto»), y cada fallo que se le escapa a la IA y ve él cuesta confianza.
5. **El presupuesto es justo.** Los créditos tienen que llegar para toda la obra. Calcula el coste antes de lanzar, lanza lo mínimo, prefiere arreglar en local (audio, cortes) a regenerar, y no gastes en vídeo sin estar seguro.
6. **Vídeo acumulado** de lo aprobado en `animatica/salida/revision/<cuadro>-aprobado.mp4`.
7. **Segunda pasada:** lo aprobado con defectos menores va a `final/<cuadro>/segunda-pasada.md`, y se decide al final si se regenera, según el presupuesto que quede.
8. **Registra todos los prompts**: después de cada tanda, `uv run python registrar_peticiones.py <cuadro> <sesión.jsonl> <AAAA-MM-DD>`.
9. Commit después de cada fragmento aprobado, solo con los JSON y los .md (sin vídeos), en castellano y sin emojis.

## Costes (Higgsfield, plan Ultra)

| Uso | Coste |
|---|---|
| Seedance 2.5 `omni_reference`, borrador 480p | 3 cr/s (de 4 a 30 s por toma) |
| Seedance 2.5 a 1080p | 12 cr/s (no se usa: se escala en local) |
| Nano Banana Pro, una imagen | 2 cr |
| Trabajo fallido | se devuelve |

Referencia del I.2: los fragmentos costaron entre 68 y 418 cr, y el I.2 entero unos 1.100 cr. Calcula unos 3 cr por segundo de toma más un 10–20 % de repeticiones.

## Flujo de un fragmento

### 1. Preparar
- Lee el tramo de la escaleta. `planos.json` (creado con `python planos.py nuevo <cuadro>`) da por plano la cámara, la duración, las réplicas y `fuente_fotograma`.
- Escribe la **hoja de continuidad** del fragmento: dónde está cada personaje (de pie o sentado, y en qué sitio), qué objetos hay y dónde exactamente (por ejemplo: campanilla en el extremo izquierdo de la mesa, carta boca abajo en el centro de la carpeta verde, tintero con pluma y periódico doblado a la derecha), qué cambia dentro del fragmento y la ropa. Va, resumida, en todos los prompts.
- **Comprueba la geometría con el decorado de Blender** (`animatica/decorados/<decorado>.py`: posiciones de objetos, marcas y cámaras) antes de decidir en qué lado del encuadre va algo. En el I.2 se «corrigió» a ojo el timbre del plano hacia la puerta, se puso en el lado equivocado y hubo que rehacer una toma (36 cr). Proyecta el punto en la cámara: con el vector de avance `f` y el vector derecho `(f.y, −f.x)`, x = (derecha/avance) / (18/focal).

### 2. Fotogramas (Nano Banana Pro, 2 cr cada uno)
- **Parte siempre de un fotograma ya aprobado de la misma cámara** y edítalo: «La imagen 1 exactamente igual: mismo encuadre, …, mismos objetos en los mismos sitios. Único cambio: …». Pide un solo cambio por edición.
- Los primeros planos salen de un **recorte del plano medio aprobado** (ffmpeg crop) que se sube y se escala con «Esta misma imagen en alta calidad y nítida: mismo encuadre…».
- **Deriva de caras.** Cada edición encadenada aleja un poco la cara; el padre acabó pareciéndose a Stalin (bigote espeso y oscuro, tupé). Para arreglarlo, edita solo la cabeza con la cara del primer plano aprobado como referencia: «la cara y el pelo del señor son exactamente los del hombre de la imagen 2 (misma persona)…, pelo peinado hacia atrás, sin tupé». **Compara siempre un recorte de la cara con la hoja de personaje** (ffmpeg crop + hstack), incluso en los planos generales.
- **nsfw falso:** un fotograma **subido** junto con la hoja de personaje da falsos positivos. Las imágenes referenciadas por job id se combinan sin problema.
- Si das una referencia de composición (otra imagen con otro encuadre), Nano Banana copia la composición. Para cambiar solo un detalle, usa una sola imagen.
- **Di qué hereda y qué no hereda cada referencia** (idea de alchaincyf/seedance-skill): «de la imagen 2 toma solo la cara y el pelo; no heredes su encuadre, su luz ni su fondo»; «de la previz toma la cámara y la posición; no heredes su material ni sus colores». Sin esa frase, Nano Banana copia lo que no debe o añade lo que ve (el 2026-10-09 metió dos veces un hombre de espaldas en el borde del plano de la Hermana).
- **Calcula la mirada antes de pedirla:** con las posiciones de Blender, saca el ángulo entre «hacia la cámara» y «hacia el otro» desde los ojos del que mira. Si el otro está casi en el eje (en el I.1, Carlos sentado mirando a su hermana: 11° a un lado y 10° hacia arriba), pide «casi de frente, la cabeza apenas girada, los ojos justo al lado del objetivo»; con «mira a la izquierda», Nano Banana lo gira de perfil y la mirada se va lejos.
- **Miradas: resuélvelas con la cámara, no con el texto.** Nano Banana controla mal hacia dónde miran los ojos. Pon la cámara del lado de lo que se mira, cerca del eje de la mirada y a la altura del que es mirado (si está sentado, más baja), para que los ojos pasen junto al objetivo. Si hace falta, una línea guía renderizada en Blender desde los ojos hasta el destino, como referencia, funciona mejor que describirla.
- Fallos típicos que hay que buscar:
  - una silla de más;
  - un objeto que cambia de sitio o desaparece;
  - una pared de otro color;
  - texto visible en la carta;
  - un personaje orientado al revés (por ejemplo, Carlos de cara a la puerta en vez de a la mesa);
  - una mirada demasiado cerca del objetivo;
  - **ojos bizcos**: con la cabeza girada, el ojo cercano mira al lado pero el lejano se queda centrado, mirando a cámara. Amplía cada ojo a resolución completa (ffmpeg crop + scale) y comprueba que los dos iris están en el mismo lado; Seedance lo hereda en toda la toma (I.1, 2026-10-09: tres tomas, 135 cr, rehechas por esto).
- Lanza en lote (`generate_image_batch`), hasta 2 variantes si dudas. Apunta cada job id en `final/<cuadro>/trabajos-fotogramas.json`.
- Monta la hoja rotulada para el director: `uv run --with pillow python scripts/hoja.py salida.jpg img1 "rótulo 1" img2 "rótulo 2" …` (cuadrícula de 2 columnas).

### 3. Voces de referencia
- Para el personaje que habla en cuadro, mezcla las réplicas del tramo en su sitio, con las del otro personaje fuera de cuadro: `uv run --with numpy python voces.py A B` → `voces/PAA-PBB.mp3`. Ese script está en `final/I-2/voces.py` y lee el calendario del I-2; para otro cuadro, cópialo a `final/<cuadro>/` y cambia la ruta del calendario.
- Para el que solo contesta, junta solo sus réplicas con huecos de unos 1,6 s (más largos si hay un gesto en medio): `uv run --with numpy python scripts/voces_seguidas.py <cuadro> salida.mp3 <inicio1> <inicio2> … [--huecos 1.6,2.6] [--cola 1.5]`. Los inicios son los segundos del calendario.
- Seedance rechaza referencias de menos de 3 s.
- **Pronunciación:** Seedance copia la voz de referencia, así que si la animática dice mal una palabra («azajar» por «azahar»), escribirla bien en el prompt no basta. Regenera esa réplica con `seed_audio` y la voz del personaje (`reparto.yaml`), escribiendo la palabra como suena («azaar»), compruébala con Whisper y pégala en la mezcla con `scripts/sustituir_replica.py`.

### 4. Subir a Higgsfield
`media_upload` con un solo fichero devuelve una respuesta enorme que no cabe. Pide 20 nombres (los tuyos más `relleno-N`) para que la respuesta se guarde en un fichero, recorta las primeras N entradas con python y luego:

```
python scripts/subir.py resp.json <carpeta> subidos.json nombre1 nombre2 …   # PUT de cada fichero, imprime media_id
```

Después, `media_confirm` (con `type` image o audio). Los relleno no se suben.

### 5. Tomas (Seedance 2.5)
- **Agrupa por cámara:** una toma por cámara con todas sus réplicas del fragmento, en orden, mientras el estado no cambie. Ejemplos del I.2:
  - padre P26–P32: 21 s, con las respuestas de Carlos fuera de cuadro;
  - Carlos P27/29/31/38/42: 14 s;
  - primeros planos: 9–14 s.
- **Encadena:** si una cámara necesita varias tomas, la siguiente empieza desde el último fotograma de la anterior (ffmpeg `-sseof -0.2`, subido). Si el personaje está quieto, varias tomas pueden salir del mismo fotograma en paralelo.
- Los movimientos (sentarse, levantarse, ir al barómetro) se hacen con `start_image` + `end_image`, ambos aprobados.
- Parámetros: `model: seedance_2_5`, `mode: omni_reference`, `resolution: 480p`, `draft: true`, `aspect_ratio: 16:9`, `generate_audio: true` (también en planos sin diálogo, para que suenen timbres, pasos y puertas), `use_unlim: false`, duración entera ≥ la del audio.
- Plantilla de prompt:
  > Plano fijo, continuación exacta de la imagen inicial. [Quién, dónde, postura]. Mira a [quién] (a la [izquierda/derecha] de la cámara, nunca a cámara) y dice con su voz [grave y seca…], en castellano de España: «…». [El otro], fuera de cuadro, contesta: «…». [Hoja de continuidad: qué no cambia; nadie toca nada]. Cada frase una sola vez. Las voces y el ritmo, exactamente como en el audio de referencia. Cámara fija. Sin música. Realista, cinematográfico.
- Los planos de Carlos con el padre en primer término muestran solo su nuca: ni manos, ni periódico.
- Apunta cada job id en `trabajos-tomas.json`.

### 6. Revisar cada toma (antes de enseñar nada)
- **Whisper (large-v3) palabra a palabra:** `uv run --with faster-whisper --with numpy python scripts/palabras.py tomas/X.mp4 …`. Busca frases que faltan, repetidas, desordenadas o cortadas, y palabras de más. Si una palabra suena dudosa, vuelve a pasar Whisper solo por ese trozo (ffmpeg `-ss/-t` a wav).
- **Hoja de contacto** de 12 fotogramas:
  ```
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 X.mp4)
  ffmpeg -i X.mp4 -vf "fps=12/$d,scale=427:-2,tile=4x3" -frames:v 1 hoja.jpg
  ```
  Este ffmpeg no tiene `drawtext`; los rótulos van con `scripts/hoja.py`.
- Mira: la cara contra la hoja, objetos y su posición durante toda la toma, miradas, acciones pedidas (el paso, mirarse las manos, el giro de cabeza) y que nadie más entre en cuadro.
- **Primer fotograma contra el de partida:** pon el primer fotograma de la toma al lado del `start_image`. Seedance a veces no lo respeta (en el I.1, P62 empezó con Carlos el doble de grande y fuera del umbral) y la hoja de fotogramas que vio el director deja de valer. Si el personaje sale de cuadro, da también un `end_image` con el decorado vacío para atar el encuadre por los dos lados.
- **Ojos, uno a uno:** tira de 16 fotogramas recortados a los ojos y ampliados (`crop` + `scale=…:flags=lanczos,tile=8x2`). Los dos iris deben ir al mismo lado durante toda la toma.
- **Puntúa la toma** (idea de LearnPrompt/awesome-seedance) de 0 a 2 en: diálogo, identidad (cara, pelo, ropa), continuidad (objetos y posiciones), mirada y ojos, acciones pedidas, sonido y limpieza (nadie de más, sin texto). Cada fallo, con su segundo exacto y **un solo arreglo concreto**; al repetir, cambia solo esa entrada. Un 0 en cualquier apartado no se le enseña al director sin decirlo.

### 7. Arreglos en local (sin créditos)
- **Réplica fuera de cuadro adelantada o sobrante:** silénciala en la toma y deja que la diga el otro en su plano:
  ```
  ffmpeg -i X.mp4 -c:v copy -af "volume=enable='between(t,A,B)':volume=0" X-mezcla.mp4
  ```
- **Audio malo con el que habla de espaldas o fuera de cuadro:** pega el audio de otra toma.
- **Plano de recurso** (`insertos` en `planos.json`, lo monta `montar.py`): si una toma continua tiene un fallo breve (objetos que se atraviesan, un gesto raro), tapa esos segundos con otro personaje en silencio, solo en cuadro y con la misma postura que en ese momento; el sonido de la toma sigue debajo. Comprueba fotograma a fotograma que tiene la boca cerrada en todo el trozo. En el I.1 tapó el sombrero y las ramas que atravesaban el cesto en P21.
- **Reencuadre** (`encuadre` en `planos.json`): para dejar fuera a alguien del borde sin regenerar, recorta en 16:9 (fracciones de la imagen). Sale más blando; apúntalo en la segunda pasada.
- **Repeticiones o titubeos breves:** deja fuera la repetición al cortar, o apúntalos en la segunda pasada si suenan naturales.

### 8. Cortes, montaje y entrega
- Cortes por réplica: `uv run --with faster-whisper --with numpy python cobertura.py <cuadro> frases 26=tomas/A.mp4 28=tomas/A.mp4 27=tomas/B.mp4 …`. Busca en orden dentro de cada toma; `@t` fuerza a buscar desde el segundo t.
- **Final de un corte antes de la voz del otro:** si en la misma toma contesta el otro personaje, mide con la energía del audio dónde empieza su voz (Whisper adelanta o retrasa los bordes unas décimas) y corta antes; si no, su primera palabra se cuela y luego se repite en su plano (P22 del I.1).
- Dos planos seguidos de la misma toma (p. ej. P21 y P22 con la general) van **seguidos, sin hueco**: une el final de uno con el principio del otro a mano.
- Después, **revisa a mano** los finales: a veces cortan la última palabra (por ejemplo «y no le hice caso», «coche»). Mira también las pausas que pide la escaleta (por ejemplo «~ 2» tras «Tú estás enfermo»).
- Los planos sin réplica (manos, generales con movimiento) llevan `elegida` y `recorte` a mano en `planos.json`. Si la toma trae sus propios efectos (timbre, pasos), pon `audio: nativo` y `efectos: nativos`.
- Monta, rotula, inspecciona y comprueba:
  ```
  python montar.py <cuadro> A B
  uv run --with pillow python rotular.py <cuadro> A B
  uv run --with pillow python inspeccion.py <cuadro> A B
  ```
  Después, Whisper sobre el montaje completo. Copia `-rotulado.mp4` e `-inspeccion.jpg` a `animatica/salida/revision/<cuadro>-<frag>-PAA-PBB.*`.
- Enséñale al director el vídeo, la hoja, lo comprobado, lo que va a la segunda pasada y el coste. Con su «aprobado»:
  - `aprobado: "<frag>"` en los planos;
  - `montar.py <cuadro> 1 N` y `rotular.py` para el vídeo acumulado → `<cuadro>-aprobado.mp4`;
  - `registrar_peticiones.py`;
  - commit.

## Escalado a 1080p (SeedVR2, en local)
- **Método:** SeedVR2 **3B** (`seedvr2_ema_3b_fp16.safetensors`, implementación numz `inference_cli.py`, batch 33, `--vae_encode_tiled --vae_decode_tiled`). El director lo aprobó frente a la versión 1080p de Seedance, que costaría 12 cr/s.
- **Qué se escala:** las tomas `elegida` de `planos.json` (lista en `escalar-v2.txt`) → `tomas/X-seedvr2.mp4`, 1920×1080, 24 fps, mismos fotogramas y `-c:a copy`. Luego se cambia `elegida` a la versión escalada y se vuelve a montar (`montar.py` ya saca 1920×1080).
- **DGX Spark**:
  - montaje archivado en `<archivo en red>/seedvr2-escalado/`, con Docker `unsloth/unsloth:dgxspark-latest`;
  - **un solo proceso**, `--memory=70g --memory-swap=70g` y vigilante (memoria disponible < 25 GB → matar): ya se colgó una vez por agotar la memoria unificada;
  - no tocar contenedores ajenos.
- **la máquina de dos GPU:**
  - una sola GPU (la 0) con cualquier límite de potencia (el director, 2026-10-12: «no pasa nada que esté a 300 W si solo vas a usar una GPU»);
  - las dos GPU (confirmado el 2026-10-10) solo si `power.limit` es ≤ 200 W en las dos (`sudo nvidia-smi -pl 200` lo pone el director y se pierde al reiniciar: el SAI saltó con las dos GPU al 100 % sin límite);
  - `systemd-run --user --scope -p MemoryMax=56G …` con vigilante.
- **NAS:** NFS duro, `timeout` siempre.

## Errores que ya costaron caro
- Montar el cuadro entero de una vez, recortando a las duraciones de la animática, dio cortes que se comían frases. La regla: buscar la frase con Whisper y respetar como mínimo la duración de la animática.
- Fotogramas sin hoja de continuidad: periódicos que aparecen, manos que cambian, objetos de más.
- Fotogramas derivados de un fotograma con la cara ya desviada: la desviación se hereda.
- Un retoque «evidente» sin calcular la geometría (el timbre).
- Lanzar vídeo con un fotograma retocado que el director no había visto.
- Unir cortes a mano con `ffmpeg -f concat` (demuxer): el audio de cada corte dura unas centésimas menos que su vídeo y se encadena seguido, así que se adelanta un poco más en cada corte (en el I.3, fragmento B, ~0,34 s al final; el director lo notó). Une con el filtro `concat` rellenando el audio de cada corte hasta su vídeo (`apad,atrim=0:<duración del vídeo>`).
- Una cara arreglada con la de otro fotograma (imagen 2) puede traerse también el tamaño de cabeza y el volumen del pelo de esa imagen: en el P22 del I.3 la cabeza quedó grande para el cuerpo. Compara siempre la proporción cabeza/hombros con el fotograma anterior al arreglo, y en el prompt pide «sin agrandar la cabeza ni el pelo».
- En un plano con movimiento (start_image + end_image), la cara del personaje tiene que ser la misma en las dos imágenes: si cada una arrastra una cara distinta (por ediciones encadenadas), Seedance la va transformando de una a otra durante la toma (el P7 del I.3). Antes de lanzar, compara la cara del inicio con la del final y, si difieren, pon las dos con la misma referencia (un recorte de la cabeza del plano aprobado, no el plano entero, que hace copiar la composición).
- Seedance puede usar la end_image como inicio y hacer la acción al revés (P7-d del I.3): comprueba siempre el primer fotograma de la toma contra la imagen inicial.
- Un encuadre nuevo sacado de un recorte ampliado de un plano aprobado arrastra textura falsa (paredes onduladas) y otro color: corregir la pared con un plano aprobado como referencia y sacar los demás fotogramas de ese encuadre del ya corregido (I.3, planos de Carlos).
- Antes de los fotogramas, comprobar que la acción tenga sentido en el espacio, no solo en la acotación (en el I.3 la Madre apagaba la luz con las dos dentro: se cambió a apagar desde la puerta, saliendo).
- Al sacar las cámaras de un decorado nuevo desde la previz y el general aprobado, salieron muchos fallos de raccord (II, 2026-10-13): calles distintas por el ventanal, cuencos de más, urnas separadas o de otro color, el suelo de otro material, cristal hasta el suelo sin zócalo. Antes de enseñar las cámaras: escribir en la hoja de continuidad una lista de **invariantes del decorado** y comprobarla cámara por cámara, con recortes ampliados de cada objeto (no basta con la hoja a tamaño pequeño). Dar como referencia **recortes del general aprobado** (la calle, la mesa) en vez del general entero, y revisar también el general: el del II traía tres cuencos.
- **Ediciones encadenadas = pérdida de realismo** (II, 2026-10-13): cada pasada de Nano Banana recodifica la imagen y añade sobreenfoque, saturación y una trama de puntos; a partir de 3–4 ediciones seguidas se nota (el director lo vio en los generales con 6–7 personas). Los planos con mucha gente se hacen **en una sola pasada desde el fotograma limpio aprobado**, con marcas numeradas de colores (una elipse por persona en su butaca o su sitio, dibujadas con PIL y subidas) y el prompt «añade a cada persona en la marca de su número y borra las marcas». Nano Banana no distingue bien «la segunda butaca por la izquierda»; con una marca sí acierta. Como mucho, un arreglo después. Si el color se va, igualar en local con `final/II/herramientas/igualar.py` (Reinhard en Lab + nlmeans), pero la textura perdida no vuelve.
- **Objetos geométricos (las bolas de la votación):** Nano Banana y Seedance dibujan las esferas como huevos, y cada edición las vuelve a deformar. Se redibujan con **gpt-image-2** sobre un recorte de los cuencos (en 3:2, para que no los deforme) y se pegan en local: en los fotogramas con `final/II/herramientas/pegar_cuencos.py` y en las tomas de cámara fija como capa fija con ffmpeg `overlay`, después de medir el desplazamiento del reencuadre de Seedance (II, P11: −7, −21 a 854×480). Referencia: `final/II/candidatos/ref-cuencos-gpt.png`.
- **Colocar a alguien en un sitio concreto (una butaca medio tapada, una orientación):** Nano Banana no obedece ni con marcas de colores; lo coloca donde le resulta fácil. Lo que funciona es **gpt-image-2 con máscara**: recortar la zona en 3:2 o 2:3, máscara transparente solo donde va la persona, la hoja de personaje como segunda imagen, y pegar en local solo la zona de la máscara (II, P11, 2026-10-13; scripts en `final/II/herramientas/`, con nuestra clave de OpenAI). Girar un mueble: primero el mueble vacío (con una elipse que lo señale) y después la persona.
  - gpt-image-2 **reencuadra** a menudo su salida (escala y desplaza la imagen entera): antes de pegar, registrarla contra el recorte de partida con ORB + ECC usando solo la zona fuera de la máscara (`final/II/herramientas/`: `mascara.py` prepara recorte y máscara, `gptm.py` llama a gpt-image-2, `pegar_full.py` registra y pega), y pegar con la transformación en coordenadas del fotograma completo; así la cabeza o los pies que salen del recorte no se cortan.
  - Figuras pequeñas en un general: recorte pequeño ampliado (4×) alrededor de la butaca; con el recorte grande dibuja a la persona del doble de tamaño. Excluir de la máscara lo que tapa (butaca delantera, velador) y comprobar hacia dónde mira el asiento en el decorado aprobado, no en Blender.
  - Si la persona tiene que quedar delante de algo que gpt-image-2 ha borrado, recortarla con `rembg` (modelo `u2net_human_seg`) y pegar solo su silueta.
  - No darle como referencia un fotograma con otro encuadre (copia el fotograma entero): describir el objeto con palabras.
  - Para sentar a una o dos personas en un decorado vacío sencillo (primer plano, butacas grandes), Nano Banana Pro con el decorado y las hojas por job id conserva mejor muebles y encuadre que gpt-image-2, que cambia la butaca (II, fragmento B).
- Seedance mete palabras sueltas («¡Gracias!», «¡Suscríbete!») en tomas sin diálogo: pasar siempre Whisper y silenciarlas en local.

## Restar fotogramas (2026-11-10)
Antes de enseñar un par inicio/final, o un retoque, pásales `scripts/restar.py A.png B.png salida.jpg [umbral]`:
pinta en rojo lo que cambia y lista las zonas. Lo que difiera fuera de lo pedido (un mueble que aparece, una butaca
que se mueve) es lo que Seedance hará surgir a mitad de la toma. En el P43 del II (2026-11-10) se coló así una
«mesa» junto al Padre: el final aprobado tenía un bulto de cuero que no estaba en el inicio.
- Encadenar ediciones con gpt_image_2 degrada el fotograma (textura de acuarela, juntas borrosas). Restaurar con `flux_3_image` («esta misma fotografía… devuélvele calidad de fotografía real») y hacer con FLUX las ediciones sobre fotogramas aprobados: la resta da 0,0–0,1 fuera del cambio (II, 2026-11-11).
- Seedance no sabe mover una bola pequeña de forma física (cinco intentos en el P53 del II: la hace rodar hacia cámara, la duplica o la hace desaparecer). Antes de gastar, simular en Blender (`final/II/rehacer/simulacion-P53/`) y, si la acción es pequeña, dejarla fuera de cuadro: cortar en la causa y poner el sonido sobre el corte.
- Comprobar el tamaño de los objetos pequeños contra una referencia del mismo plano (bolas sueltas frente a las de los cuencos): FLUX y Seedance las agrandan o encogen.
