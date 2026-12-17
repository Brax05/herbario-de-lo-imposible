# Prompts para Gemini (Nano Banana)

Copia y pega. Adjunta siempre la imagen de referencia de Malva con su ropa de llegada. Van en inglés porque Gemini respeta mejor los detalles técnicos así.

## 1. Malva: una tira por animación y dirección

Base (cambia las partes entre llaves):

```
Use the attached character as the reference for face, purple hair in a bun, clothes, bag and colors, but redraw her with cartoon proportions: about 4 heads tall, big head, large expressive eyes, small simple hands, chunky boots. Create ONE horizontal sprite strip with exactly {N} animation frames of her {ACTION}. Camera: high angle, about 55 degrees looking down, like an isometric adventure game. She is {DIRECTION}. Style: hand-drawn sepia ink line with loose watercolor washes, paper texture, the same style in every frame. Pure plain white background, no ground, no shadow, no text, no borders. Every frame the same size and the same scale, full body visible, feet at the same height in every frame, clear white gaps between frames. Same head height in every frame, no bouncing. The satchel stays on her right hip in every frame. Legs clearly alternate left and right, and the planted foot moves steadily backward from frame to frame. Frames in order from left to right; the last frame leads back into the first and is not a copy of it.
```

Las tres acciones:

| Archivo | N | {ACTION} |
|---|---|---|
| `quieta` | 8 | standing idle: gentle breathing, a small sway of the hair and the bag strap, a blink in one frame |
| `caminar` | 12 | walk cycle: contact, down, passing and up for each leg, arms swinging opposite to the legs |
| `correr` | 8 | energetic run cycle: forward lean, both feet off the ground in the flight frames, arms pumping, hair bouncing |

Las cinco direcciones:

| Archivo | {DIRECTION} |
|---|---|
| `abajo.png` | walking toward the camera, front view |
| `abajo_derecha.png` | in three-quarter front view, turned toward the viewer's right |
| `derecha.png` | in side profile, facing the viewer's right |
| `arriba_derecha.png` | in three-quarter back view, moving away toward the upper right |
| `arriba.png` | in back view, moving away from the camera |

Ejemplo armado (caminar hacia la derecha):

```
Use the attached character as the reference for face, purple hair in a bun, clothes, bag and colors, but redraw her with cartoon proportions: about 4 heads tall, big head, large expressive eyes, small simple hands, chunky boots. Create ONE horizontal sprite strip with exactly 12 animation frames of her walk cycle: contact, down, passing and up for each leg, arms swinging opposite to the legs. Camera: high angle, about 55 degrees looking down, like an isometric adventure game. She is in side profile, facing the viewer's right. Style: hand-drawn sepia ink line with loose watercolor washes, paper texture, the same style in every frame. Pure plain white background, no ground, no shadow, no text, no borders. Every frame the same size and the same scale, full body visible, feet at the same height in every frame, clear white gaps between frames. Same head height in every frame, no bouncing. The satchel stays on her right hip in every frame. Legs clearly alternate left and right, and the planted foot moves steadily backward from frame to frame. Frames in order from left to right; the last frame leads back into the first and is not a copy of it.
```

Si Gemini entrega menos cuadros de los pedidos, el script igual arma la hoja (repite cuadros). Si cambia la cara o la ropa entre tiras, vuelve a pedir esa tira adjuntando también una tira buena como segunda referencia.

## 2. Zorro bípedo (`arte/zorro.png`)

```
A small bipedal fox villager standing upright on two legs, curious and a bit shy, holding a tiny satchel, simple woven clothes in warm ochre and red. Seen from a high camera at about 55 degrees looking down. Hand-drawn sepia ink line with loose watercolor washes, paper texture. Full body, centered, pure plain white background, no ground, no shadow, no text.
```

## 3. Ruina (`arte/ruina.png`)

```
An ancient stone stele, taller than a person, with a large carved circle on its face, cracked edges, moss and small ferns at its base, a few tiny glowing plants. Seen from a high camera at about 55 degrees looking down. Hand-drawn sepia ink line with loose watercolor washes, paper texture, cool grey stone with green moss. Centered, pure plain white background, no ground, no shadow, no text.
```

## 4. Suelo del bosque (`arte/suelo.png`, 1024 x 1024)

```
Seamless tileable texture, straight top-down view, of a forest floor painted in watercolor: soft greens and warm ochres, loose washes, small grass strokes and a few leaves, visible paper grain. Even lighting, no shadows, no objects bigger than a leaf, no ink outlines, edges must tile perfectly. Square.
```

## 5. Sendero (`arte/sendero.png`, 1024 x 1024)

```
Seamless tileable texture, straight top-down view, of a dirt path painted in watercolor: warm ochre and light brown washes, small pebbles drawn with a thin sepia ink line, visible paper grain. Even lighting, no shadows, edges must tile perfectly. Square.
```

Para el zorro y la ruina corre `.venv/bin/python tools/preparar_sprites.py --fondo imagen.png arte/zorro.png` (o `arte/ruina.png`). El suelo y el sendero se copian tal cual a `arte/`.

## 6. Dirección exacta (importante en caminar y correr)

En "quieta", `derecha` salió en tres cuartos (casi igual a `abajo_derecha`) y `arriba` también (casi igual a `arriba_derecha`). Agrega al final del prompt:

- `derecha.png`: `STRICT side profile, exactly 90 degrees: only ONE eye visible, nose pointing to the right edge of the image, both feet pointing right. NOT a three-quarter view.`
- `arriba.png`: `STRICT back view, exactly 180 degrees: face completely hidden, spine centered, both shoulders symmetrical. NOT a three-quarter view.`

## 7. Escenario, en el estilo de `diseno/escena-camara-alta.jpg`

Adjunta esa escena como referencia de estilo. Una imagen por objeto:

```
Use the attached scene as the exact style reference. Paint ONE single object: {OBJECT}. Same camera: high angle, about 55 degrees looking down. Hand-drawn sepia ink line with fine hatching on the lower right side, loose watercolor washes, light coming from the upper left. Full object, centered, pure plain white background, no ground, no cast shadow, no text.
```

Pide las imágenes de al menos 1024 px de alto. **Hoy el juego usa recortes provisionales de esa misma escena, con estos nombres.** Al guardar el dibujo nuevo encima, se reemplaza solo. Puedes agregar hasta 6 variantes de cada uno (`helecho_1`, `helecho_2`...).

En orden de importancia:

| Archivo | {OBJECT} |
|---|---|
| `helecho_1`, `helecho_2`, `helecho_3` | a large lush fern with arching fronds, olive and dark green |
| `roca_1`, `roca_2` | a grey boulder with a thick patch of green moss on top |
| `arbol_1`, `arbol_2` | a jungle tree, full trunk and canopy of broad leaves, thick roots, moss, hanging vines |
| `hoja_1`, `hoja_2` | a tall upright jungle plant with many long pointed leaves on one stem, olive and blue-green |
| `palma_1` | a low wide plant with huge torn banana-like leaves opening from the center |
| `ruina` | an ancient leaning stone stele with an arched top and a large carved circle, cracks, moss on its right side, a small fern at its base |
| `zorro` | a small bipedal fox in a woven cloak, standing, looking to the LEFT |
| `arbusto_1`, `arbusto_2` | a dense round bush with tiny leaves, olive green with rust-red touches |
| `rojiza_1`, `rojiza_2` | a low plant with broad rust-orange leaves |
| `brillo_1`, `brillo_2` | a thin curled plant with glowing cyan teardrop bulbs at the top, no halo around them |
| `mata_1` | a small tuft of long pointed grass leaves |

Luego: `.venv/bin/python tools/preparar_sprites.py --fondo roca.png arte/roca_1.png`


## 8. Los demás personajes

La lista de tareas y sus prompts están en `ANIMACIONES_PENDIENTES.md`: zorro, Lentejo, Jabalí de Musgo, Garza de Añil, los jefes propuestos, los habitantes de las aldeas y fauna.

## 9. Mapa: dibujos de lugares y marcadores
El juego ya tiene unos hechos por código. Si guardas uno en `arte/` con el nombre exacto, se usa el tuyo.

**Dibujo de un lugar** (`arte/mapa_<id>.png`, 512 x 512, fondo transparente). Adjunta `diseno/mapa-isla-completo.png` como referencia.

```
A small hand-drawn map illustration of {PLACE}, for an explorer's field journal. Dark sepia ink outline, slightly uneven, with loose watercolor washes in muted olive, ochre, sienna and blue-grey. Simple silhouette that is still readable at 40 pixels. Seen slightly from above, centered, with empty margin around it. Pure plain white background, no ground, no shadow, no text, no border.
```

| Archivo | {PLACE} |
|---|---|
| `mapa_ciudad_antigua` | an ancient stone city half sunken in a lake, broken towers, arches and domes |
| `mapa_aldea_zorros` | a small village of straw-roofed round houses around a plaza with a flag |
| `mapa_mina_tejones` | a mine entrance in a slate mountain, wooden beams and an ore cart |
| `mapa_archivo_buhos` | a round stone tower library with a dome and an owl face carved over the door |
| `mapa_templo_tinta` | a small overgrown temple with ink-stained columns |
| `mapa_maquina` | an ancient half-buried machine with big stone gears and a glowing cyan center |
| `mapa_puerta_crater` | a huge round stone door set in a red volcanic wall |
| `mapa_ruina_lentejo` | a leaning stone stele with a large carved circle and moss |
| `mapa_base` | a canvas tent with a purple flag and a small campfire |
| `mapa_naufragio` | a broken wooden boat with a torn sail on the sand |

Los demás `id` están en `datos/isla_lugares.json`. Para los jefes, usa su descripción de `ANIMACIONES_PENDIENTES.md` y agrega `only the head, front view`.

**Marcadores** (`arte/mapa_pin_<tipo>.png`, 256 x 256). Tipos: `historia`, `base`, `ciudad`, `aldea`, `personaje`, `jefe`, `minijefe`, `ruina`, `fenomeno`, `recurso`.

```
A round hand-inked map marker for a field journal: off-white paper disc with a thick uneven dark sepia ink ring, a flat {COLOR} watercolor wash inside, and one very simple bold symbol of {SYMBOL} in the center. Readable at 24 pixels. Pure plain white background, no text, no shadow.
```

| Tipo | {COLOR} | {SYMBOL} |
|---|---|---|
| `historia` | ochre | an anchor |
| `base` | purple | a tent |
| `ciudad` | blue | three towers |
| `aldea` | orange | a house |
| `personaje` | sand | a person bust |
| `jefe` | red | a crown |
| `minijefe` | brown | a pair of horns |
| `ruina` | grey | a standing stone with a circle |
| `fenomeno` | pale cyan | a red question mark |
| `recurso` | olive green | a sprout |

Para quitar el fondo blanco: `.venv/bin/python tools/preparar_sprites.py --fondo ciudad.png arte/mapa_ciudad_antigua.png`

## 10. Playa, taller, materiales y Malva leyendo
Hoy son dibujos hechos por código. Guarda cada uno en `arte/` con el nombre exacto y el juego usa el tuyo.

**Cosas de la playa** (fondo transparente, 1024 px de alto, recortado justo a la base). Adjunta `diseno/escena-camara-alta.jpg` como referencia de estilo.

```
A single game prop for a hand-painted exploration game: {OBJECT}. Seen from a high three-quarter camera, the same angle as the attached scene. Confident dark sepia ink outline of uneven thickness, hatching on the shaded lower right side, flat watercolor washes with visible pigment edges in muted ochre, sienna, olive and blue-grey. Light comes from the upper left. The base is cut clean, with no ground, no cast shadow. Pure plain white background, no text, no border.
```

| Archivo | {OBJECT} |
|---|---|
| `barco` | the broken front half of a small wooden sailing boat, tilted, with a snapped mast and a torn canvas sail |
| `cajas` | a wooden cargo crate and a barrel washed ashore |
| `maleta` | an open old leather suitcase with a notebook page and a blue cloth inside |
| `carpa` | a patched canvas tent made from a sail, with a small purple flag |
| `fogata` | a ring of stones with crossed logs, without fire |
| `llama_1`, `llama_2`, `llama_3` | a small campfire flame with several pointed tongues, wide at the base, cropped exactly at its bottom edge, no logs, three different moments of the same flame |
| `mesa` | a rustic workbench made of branches, with a stone hammer, a vial of purple ink and a sheet of notes |
| `cocotero_1`, `cocotero_2` | a curved coconut palm tree with large dark green leaves |
| `deriva_1`, `deriva_2` | a bleached driftwood log with two broken branches |
| `rama_1`, `rama_2` | one dry fallen branch, small |
| `piedra_1` | two small loose stones that fit in a hand |
| `concha_1` | one pink scallop shell |
| `tela_1` | a folded piece of torn sail cloth with frayed edges |

La `poza` es distinta: cambia `Seen from a high three-quarter camera` por `Seen exactly from above` y usa `a small freshwater pond with a sandy rim` (1024 x 750).

**Materiales y objetos** (`arte/mat_<id>.png`, 512 x 512, fondo transparente).

```
A small hand-drawn illustration of {ITEM} for a botanist's field journal. Dark sepia ink outline, slightly uneven, with loose transparent watercolor washes. Centered, with empty margin around it, readable at 40 pixels. Pure plain white background, no ground, no shadow, no text, no border.
```

| `id` | {ITEM} |
|---|---|
| `rama`, `piedra`, `fibra` | a dry branch / two small stones / a tied bundle of green plant fiber |
| `concha`, `tela`, `hoja_ancha` | a pink scallop shell / a folded torn sail cloth / one broad dark green leaf |
| `resina`, `gota_luz`, `cuarzo` | amber resin stuck on bark / a glowing cyan drop of light / a cluster of pale quartz crystals |
| `mesa`, `cuchillo`, `pico` | a rustic workbench / a stone knife with a wooden handle / a stone pickaxe |
| `bolso`, `suelas`, `farol`, `lupa` | a large leather satchel / a pair of leaf shoe soles / a lantern made from a shell with cyan light / a magnifying glass |

**Malva leyendo** (`arte/malva_libreta.png`). Una sola fila de 10 cuadros, de frente, misma escala y mismos pies en todos. Adjunta a Malva con su ropa de llegada.

```
The same girl from the reference, same clothes, same proportions, front view, full body, standing still with her feet in exactly the same place in every frame. A horizontal strip of 10 frames, evenly spaced, plain white background, no text:
1. one hand reaches into her shoulder bag. 2. she pulls a small brown leather notebook out of the bag. 3. she lifts it in front of her chest. 4. she holds the closed notebook with both hands. 5. she starts to open it. 6. it is half open. 7. fully open, she looks down at it. 8. reading, eyes lowered. 9. reading, she blinks. 10. one hand turns a page.
```

Luego ajusta la tira a 2240 x 384, con celdas de 224 x 384 y los pies a 332 px desde arriba.

## 11. Aldea de los zorros
Adjunta `diseno/escena-camara-alta.jpg` como referencia de estilo.

**Zorro de la aldea** (una imagen por personaje):
> Tira horizontal de 4 cuadros iguales sobre fondo blanco liso. Un zorro que camina en dos patas, estilo caricatura en tinta negra y acuarela, cabeza grande, visto de lado mirando a la izquierda, con una capa tejida de color [color]. Cuadro 1: quieto. Cuadro 2: paso con la pierna derecha adelante. Cuadro 3: paso con la izquierda adelante. Cuadro 4: quieto con la boca abierta y una mano levantada. Mismo tamaño y misma línea de suelo en los cuatro. Sin sombra y sin texto.

**Casa de paja**:
> Casa redonda de barro con techo alto de paja, puerta de madera redonda y ventanas pequeñas, vista de frente, tinta negra y acuarela ocre, sobre fondo blanco liso, sin suelo, sin sombra y sin texto.

## 12. Regiones nuevas: jefes y lugares
Adjunta `diseno/escena-camara-alta.jpg` como referencia de estilo. Los jefes son una propuesta: confirma cada uno antes de pedirlo. Los textos de {CHARACTER} están en `ANIMACIONES_PENDIENTES.md`.

**Jefe, versión sin pelea** (4 cuadros):
```
Create ONE horizontal strip with exactly 4 equal frames of {CHARACTER}, side or three-quarter view facing LEFT, seen from a high camera. Frame 1: resting. Frame 2: same pose, chest slightly expanded, breathing in. Frame 3: looking straight at the viewer, alert. Frame 4: {HIDE}. Hand-drawn dark sepia ink line with loose watercolor washes. Same scale and same ground line in all four frames, clear gaps, plain white background, no ground, no shadow, no text.
```

| Archivo | {HIDE} |
|---|---|
| `sapo` | flattened against the ground with both eyes closed |
| `garza` | wings spread, about to fly away |
| `pantera` | melted into a flat ink puddle with two yellow eyes |
| `carnero` | head lowered, horns forward |
| `centinela` | crouching, its eye slit dark |
| `cangrejo_sal` | legs and claws hidden, looking like a plain white salt rock |
| `corazon` | dark, its glowing cracks turned off |

**Lugar** (una imagen):
```
{PLACE}, seen from the front with a high camera. Hand-drawn dark sepia ink line with loose transparent watercolor washes. Whole object visible, flat bottom edge, plain white background, no ground, no shadow, no text.
```

| Archivo | {PLACE} |
|---|---|
| `templo` | a small ancient stone temple with four columns, violet ink dripping from the roof, murals of a boat, people raising their arms and a star |
| `mina` | a mine entrance framed with logs in a blue-grey slate hill, small rails coming out, two crossed pickaxes on a sign |
| `maquina_0`, `maquina_1` | an ancient machine of three huge gears on a stone base, asleep and mossy / the same machine awake, bronze, with glowing cyan centers |
| `torre_reloj`, `torre_cupula`, `casa_hundida`, `arco` | sunken city ruins in pale blue-grey stone with algae: a clock tower with a broken roof / a round tower with a fallen dome / a leaning house / an entrance arch |
| `archivo` | a white stone tower shaped like an owl, two big round windows as eyes, a wooden door |
| `puerta_0`, `puerta_1` | a giant round stone door carved with concentric circles inside a black basalt frame, closed / the same frame, door open |

