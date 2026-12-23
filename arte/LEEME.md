# Arte pintado (Gemini / Nano Banana o a mano)

Lo que pongas en esta carpeta reemplaza al dibujo hecho por código. Si un archivo no está, el juego usa el suyo.

| Archivo | Qué es | Tamaño |
|---|---|---|
| `malva_quieta.png` | Malva quieta, 8 filas x 8 cuadros | 1792 x 3072 (celda 224 x 384) |
| `malva_caminar.png` | Malva caminando, 8 filas x 12 cuadros | 2688 x 3072 |
| `malva_correr.png` | Malva corriendo, 8 filas x 8 cuadros | 1792 x 3072 |
| `roca_1`, `helecho_1`, `arbusto_1`, `arbol_1`, `hoja_1`, `palma_1`, `rojiza_1`, `mata_1`, `brillo_1` (`.png`) | escenario, fondo transparente; hasta 6 variantes de cada uno (`roca_2.png`...) | 1024 de alto o más, recortado justo a los pies |
| `zorro.png` | zorro bípedo, fondo transparente | unos 768 x 768 |
| `ruina.png` | estela con el círculo tallado, fondo transparente | unos 1024 x 1024 |
| `suelo.png` | textura del bosque que se repite (cubre 8 x 8 m) | 1024 x 1024 |
| `sendero.png` | textura del sendero que se repite (cubre 4 x 4 m) | 1024 x 1024 |

Filas de Malva, de arriba abajo: abajo, abajo-derecha, derecha, arriba-derecha, arriba, arriba-izquierda, izquierda, abajo-izquierda. Pies a 332 px desde el borde de arriba de cada celda.

La cabeza tiene que medir lo mismo en todas las hojas: si en una sale más grande, se nota como un salto al pasar de caminar a correr. Después de cambiar cualquier hoja de Malva corre `.venv/bin/python -B tools/gen_cabezas.py`.

Malva con poncho («Unos meses después») usa los mismos nombres y medidas, pero dentro de `arte/meses/`. Sus retratos son `retrato_malva_meses_duda.png`, `_sonrisa`, `_susto` y `_enojo`. Si falta alguno, el juego usa el de la llegada.

No hace falta armar las hojas a mano: pide a Gemini una tira por dirección y usa `tools/preparar_sprites.py` (ver abajo).

## Cómo pedirlas a Gemini
Adjunta siempre la imagen de Malva con su ropa de llegada como referencia. Pide una tira por animación y dirección: 5 direcciones x 3 animaciones = 15 imágenes. Las 3 de la izquierda se sacan reflejando las de la derecha.

Guarda cada tira como `entrada/<animación>/<dirección>.png`, por ejemplo `entrada/caminar/abajo_derecha.png`, y luego corre:

```
python3 tools/preparar_sprites.py entrada/caminar caminar
```

O todo lo que haya en `entrada/` de una vez: `.venv/bin/python tools/preparar_sprites.py --todo`

### Orden de los cuadros (`montaje.json`)
`entrada/caminar/montaje.json` y `entrada/correr/montaje.json` dicen qué cuadro de la tira va en cada paso, porque Gemini los entrega desordenados y a veces cambia el bolso de lado. Los cuadros se cuentan desde 1:

- `3`: el cuadro 3 tal cual.
- `[3, 2]`: torso del cuadro 3 con piernas del 2; `corte` es la altura de la unión.
- `[3, 10, "espejo"]`: lo mismo, con las piernas reflejadas.

Cada orden vale solo para la tira con la que se hizo. Si cambias una tira, el script avisa, ignora su orden y usa los cuadros como vienen. Las tiras originales no se modifican.

### Recortes provisionales
El escenario, la ruina y el zorro de esta carpeta son recortes de `diseno/escena-camara-alta.jpg`, hechos con `tools/recortar_escena.py`. De cerca se ven algo blandos. Guarda el dibujo definitivo con el mismo nombre y queda reemplazado; el script no pisa archivos existentes, salvo con `--pisar`.

### Cabeza grande y pies firmes
En `tools/preparar_sprites.py`:
- `CABEZA` (1.22) agranda la cabeza. **Ponlo en 1.0 cuando lleguen las tiras con proporciones de caricatura.**
- `PASO_PX` (95) y `MARCHA` hacen que el pie apoyado retroceda parejo al caminar, para que Malva no patine. Si cambias `PASO_PX`, ajusta también `paso_caminar_m` en el juego (`PASO_PX / 150 * 1.15`).

### Altura de la cabeza
Gemini dibuja cada cuadro con distinta altura y Malva parecía rebotar. El script deja la cabeza a una altura fija con una oscilación suave, y al caminar apoya siempre los pies en el suelo. Se ajusta en `VAIVEN`, al principio de esa parte de `tools/preparar_sprites.py` (2 px al caminar, 4 al correr; 0 = nada).

La sombra de cada dibujo la hace el juego con su propia silueta: no hay que dibujarla.

Para el zorro, la ruina y el escenario (una imagen suelta):

```
python3 tools/preparar_sprites.py --fondo zorro_gemini.png arte/zorro.png
```

Los dibujos del mapa también se pueden cambiar: `mapa_<id>.png` para un lugar y `mapa_pin_<tipo>.png` para un marcador (lista en la sección 9 de `PROMPTS_GEMINI.md`).

Las instrucciones para Gemini están en el informe de la tarea y en `PROMPTS_GEMINI.md`.

De la playa y el taller también se puede cambiar todo (sección 10 de `PROMPTS_GEMINI.md`):
- `malva_libreta.png`: 3 filas de 8 cuadros, 1792 x 1152 (celda 224 x 384, pies a 332 px). El orden está al comienzo de `tools/gen_libreta.py`.
- `cocotero_1`, `deriva_1`, `rama_1`, `rama_2`, `piedra_1`, `concha_1`, `tela_1` (`.png`): cosas que se repiten.
- `barco`, `cajas`, `maleta`, `carpa`, `fogata`, `llama_1` a `llama_3`, `mesa`, `poza` (`.png`): cosas únicas. La poza va vista desde arriba.
- `refugio_frente.png`: la misma carpa de `refugio.png` con la puerta calada. Va delante de Malva cuando duerme adentro; si cambias una, cambia las dos.
- `malva_fuego.png`: 5 filas de 8 cuadros, 2176 x 1920 (celda 272 x 384, pies a 332 px), de lado mirando a la derecha. Filas: arrodillarse, frotar, soplar, prende y levantarse.
- `mat_<id>.png`: el dibujo de un material u objeto en la agenda. Los `id` están en `datos/materiales.json`.

Del pincel y los Borrones:
- `malva_combate.png`: 8 filas de 8 cuadros, 2304 x 3072 (celda 288 x 384, pies a 332 px), de lado mirando a la derecha, sin el pincel. Filas: barrido, revés, brochazo, voltereta, golpe recibido, giro, guardia y frenada. Si cambian las manos hay que ajustar `datos/pincel_poses.json`.
- `pincel_malva.png`: el pincel acostado, con la punta a la derecha.
- `borron`, `tintero`, `rasgon`, `pelusa` (`.png`): 9 cuadros en fila mirando a la izquierda: 2 quieto, 4 al moverse, aviso, ataque y golpeado.
- `hud_hoja.png` y `hud_gota.png`: las puntas de las barras de aliento y de vida, 96 x 96 o más, fondo transparente.
- `flor.png`: las 3 flores en fila. `altar_1.png` y `altar_0.png`: el tintero de piedra con y sin pincel.
- `<id>.png` de cada habilidad: los `id` están en `datos/habilidades.json`.

Gestos de Malva, siempre 8 cuadros por fila y mirando a la derecha. Qué es cada fila está al comienzo de `tools/gen_gestos.py`:
- `malva_gestos.png`: 6 filas, 1792 x 2304 (celda 224 x 384, pies a 332 px): agacharse, beber, sentarse, calentarse, apoyarse y hablar. Hablar va de frente.
- `malva_dormir.png`: 2 filas, 2688 x 512 (celda 336 x 256, suelo a 204 px): dormir y despertar.
- `malva_orilla.png`: 5 filas, 2816 x 1920 (celda 352 x 384, pies a 332 px): cómo despierta en la playa. Tirada, reacciona, de rodillas, marea y se para.

De la cinemática: `cine_<nombre>.png`, con los nombres de `textures/cine/`. Por ejemplo `cine_malva_viaje`, `cine_puerto`, `cine_barco`, `cine_lamina_raiz` (la raíz que grita) y `cine_lamina_sangra` (el árbol que sangra).

**Ojo:** `malva_quieta`, `malva_caminar` y `malva_correr` de esta carpeta las escribe `tools/tinta_malva.py`. Si pones ahí un dibujo definitivo, no vuelvas a correr ese programa: lo reemplazaría.
