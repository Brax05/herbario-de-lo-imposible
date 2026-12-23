# Animaciones pendientes

Lista de tareas para Gemini, según el planteamiento del juego (PDF del 16 de diciembre). Marca con `[x]` lo que ya esté listo.

**Dónde va cada tira:** `entrada/<personaje>/<animación>/<dirección>.png`. Las de Malva siguen en `entrada/<animación>/`.
**Direcciones:** `abajo`, `abajo_derecha`, `derecha`, `arriba_derecha`, `arriba`. Las tres de la izquierda se sacan por reflejo.
**En el juego hoy:** Malva, los zorros, el Jabalí de Musgo y los animales chicos tienen animación por cuadros. Salvo Malva, son dibujos hechos por código. Cuando lleguen las tiras de un personaje hay que programar su carga.

## Orden sugerido
1. Malva con proporciones de caricatura (15 tiras).
2. Zorro: quieto, caminar y correr. Ya sale en la demo.
3. Lentejo: hoja de personaje y reposo.
4. Jabalí de Musgo: primero su diseño.
5. Garza de Añil: primero su diseño.
6. Jefes propuestos y habitantes de las aldeas: cuando se confirme cuáles van.

---

## 1. Malva, ropa de llegada
Prompts en `PROMPTS_GEMINI.md`, sección 1.

Mientras llegan, `tools/tinta_malva.py` redibuja las tiras actuales en tinta y acuarela, con la cabeza más grande. Sirven de guía de proporción y de color: adjunta a Gemini un cuadro de `arte/malva_quieta.png` junto a la hoja de personaje.

- [ ] `quieta`, 8 cuadros, 5 direcciones
- [ ] `caminar`, 12 cuadros, 5 direcciones
- [ ] `correr`, 8 cuadros, 5 direcciones. La cabeza, del mismo tamaño que en `quieta` y `caminar`

Para el tutorial, más adelante:
- [ ] `despertar`: se levanta de la arena (10 cuadros, solo `abajo`). Hoy hay una provisional de 40 cuadros, de lado: `textures/anim/malva_orilla.png`
- [ ] `recolectar`: se agacha y tira de una planta (8 cuadros, 5 direcciones). Hoy hay una provisional, de lado, en `textures/anim/malva_gestos.png`
- [ ] `libreta`: saca la libreta del bolso, la abre y lee (10 cuadros, solo `abajo`). Hoy hay una provisional hecha con recortes; el orden de los cuadros está en `PROMPTS_GEMINI.md`, sección 10
- [ ] `escribir`: anota en la libreta (8 cuadros, solo `abajo`)
- [ ] `golpe`: recibe un golpe y se recupera (6 cuadros, 5 direcciones)

Malva con poncho (después del salto de tiempo) necesita todas sus tiras aparte. Hoy hay unas provisionales en `arte/meses/` y `textures/anim/meses/`, que el juego todavía no usa. Incluye además voltereta, tallar, romper rocas, marcar criaturas con el pelo, celebrar y los ataques de las 4 familias de armas.

## 2. Zorro bípedo (`entrada/zorro/`)
Referencia: el zorro de `diseno/escena-camara-alta.jpg`.

- [ ] `quieto`, 8 cuadros, 5 direcciones: respira, mueve la cola y una oreja
- [ ] `caminar`, 12 cuadros, 5 direcciones
- [ ] `correr`, 8 cuadros, 5 direcciones: huye erguido en dos patas, con la cola estirada
- [ ] `asomarse`, 8 cuadros, `abajo_derecha`: mira desde atrás de una planta y se esconde
- [ ] `hablar`, 8 cuadros, `abajo` y `abajo_derecha`: gestos con las manos (para la aldea)

## 3. Lentejo, el caracol (`entrada/lentejo/`)
No sale en la demo: aparece en la primera ruina, después del salto de tiempo. Va en el hombro derecho de Malva, así que necesita las mismas 5 direcciones.

- [ ] Hoja de personaje (el prompt está en el PDF, "Hoja de personaje de Lentejo")
- [ ] `reposo`, 8 cuadros, 5 direcciones: se acomoda los lentes con una antena
- [ ] `lectura`, 8 cuadros, 5 direcciones: estira las antenas y los lentes brillan
- [ ] `esconderse`, 6 cuadros, 5 direcciones: se mete en la concha
- [ ] `empanado`, 8 cuadros, solo `abajo`: los lentes se ponen blancos y los limpia
- [ ] `celebrar`, 8 cuadros, solo `abajo`: aplaude con las antenas
- [ ] `arrastrarse`, 8 cuadros, solo `derecha`: para la escena de la estela

## 4. Jabalí de Musgo, minijefe (`entrada/jabali/`)
El PDF lo nombra, pero todavía no tiene diseño. Lo que sigue es una propuesta.

- [ ] Hoja de personaje
- [ ] `quieto`, 8 cuadros, 5 direcciones: resopla y rasca el suelo
- [ ] `caminar`, 12 cuadros, 5 direcciones
- [ ] `aviso`, 6 cuadros, 5 direcciones: baja la cabeza antes de embestir
- [ ] `embestir`, 8 cuadros, 5 direcciones
- [ ] `aturdido`, 8 cuadros, solo `abajo`: choca y se marea
- [ ] `golpe`, 4 cuadros, 5 direcciones
- [ ] `vencido`, 10 cuadros, solo `derecha`: se echa y el musgo florece

## 5. Garza de Añil, jefa (`entrada/garza/`)
Tampoco tiene diseño todavía. También es una propuesta.

- [ ] Hoja de personaje
- [ ] `quieta`, 8 cuadros, 5 direcciones: parada en una pata
- [ ] `caminar`, 12 cuadros, 5 direcciones: zancadas largas
- [ ] `aviso`, 6 cuadros, 5 direcciones: recoge el cuello antes de picar
- [ ] `picotazo`, 8 cuadros, 5 direcciones
- [ ] `aletazo`, 10 cuadros, solo `abajo`: abre las alas y salpica añil
- [ ] `volar`, 8 cuadros, 5 direcciones: despega, planea y cae
- [ ] `golpe`, 4 cuadros, 5 direcciones
- [ ] `vencida`, 10 cuadros, solo `derecha`

## 6. Fauna chica (`entrada/fauna/`)
Hoy son dibujos simples hechos por código.

- [ ] Mariposa, 3 colores, aleteo de 6 cuadros, vista desde arriba
- [ ] Pájaro, aleteo de 8 cuadros, visto desde arriba

---

**Los números 7 a 12 son propuestas para el mapa.** No salen en el PDF. Haz primero la hoja de personaje y confirma la idea antes de pedir tiras. Su lugar está en `diseno/mapa-isla-completo.png`.

## 7. Sapo Vidriero, minijefe (`entrada/sapo/`)
Pantano de las Lentes. Sopla burbujas de vidrio y tapa el paso.

- [ ] Hoja de personaje
- [ ] `quieto`, 8 cuadros, 5 direcciones: infla la garganta
- [ ] `saltar`, 8 cuadros, 5 direcciones
- [ ] `soplar`, 10 cuadros, 5 direcciones: sopla una burbuja de vidrio
- [ ] `golpe`, 4 cuadros, 5 direcciones
- [ ] `vencido`, 10 cuadros, solo `derecha`

## 8. Pantera de Tinta, jefa (`entrada/pantera/`)
Selva Tinta. Se esconde dentro de las manchas.

- [ ] Hoja de personaje
- [ ] `quieta`, 8 cuadros, 5 direcciones: la cola gotea tinta
- [ ] `caminar`, 12 cuadros, 5 direcciones: agazapada
- [ ] `hundirse`, 8 cuadros, solo `abajo`: se deshace en una mancha (al revés, para salir)
- [ ] `zarpazo`, 8 cuadros, 5 direcciones
- [ ] `golpe`, 4 cuadros, 5 direcciones
- [ ] `vencida`, 10 cuadros, solo `derecha`

## 9. Carnero de Laja, minijefe (`entrada/carnero/`)
Montes de Pizarra. Embiste a quien sube por el paso.

- [ ] Hoja de personaje
- [ ] `quieto`, 8 cuadros, 5 direcciones
- [ ] `caminar`, 12 cuadros, 5 direcciones
- [ ] `aviso`, 6 cuadros, 5 direcciones: raspa la pizarra con la pata
- [ ] `embestir`, 8 cuadros, 5 direcciones
- [ ] `golpe`, 4 cuadros, 5 direcciones
- [ ] `vencido`, 10 cuadros, solo `derecha`

## 10. El Centinela, jefe (`entrada/centinela/`)
Ciudad Antigua. Guardián de piedra.

- [ ] Hoja de personaje
- [ ] `dormido`, 4 cuadros, solo `abajo`: parece una estatua
- [ ] `despertar`, 12 cuadros, solo `abajo`
- [ ] `caminar`, 12 cuadros, 5 direcciones: lento y pesado
- [ ] `golpear_suelo`, 10 cuadros, 5 direcciones
- [ ] `golpe`, 4 cuadros, 5 direcciones
- [ ] `vencido`, 12 cuadros, solo `abajo`: se arrodilla y se apaga

## 11. Cangrejo de Sal, minijefe (`entrada/cangrejo/`)
Acantilados de Sal. Parece una roca blanca.

- [ ] Hoja de personaje
- [ ] `escondido`, 4 cuadros, solo `abajo`: solo se ve la roca
- [ ] `caminar`, 8 cuadros, 5 direcciones: de lado
- [ ] `pinza`, 8 cuadros, 5 direcciones
- [ ] `golpe`, 4 cuadros, 5 direcciones
- [ ] `vencido`, 10 cuadros, solo `abajo`

## 12. El Corazón Dormido, jefe final (`entrada/corazon/`)
Cráter Dormido. No camina: es parte del cráter.

- [ ] Hoja de personaje
- [ ] `latido`, 12 cuadros, solo `abajo`
- [ ] `despertar`, 12 cuadros, solo `abajo`
- [ ] `raices`, 10 cuadros, solo `abajo`: saca raíces de piedra encendida
- [ ] `golpe`, 6 cuadros, solo `abajo`
- [ ] `calmado`, 12 cuadros, solo `abajo`: se apaga y florece

## 13. Habitantes de las aldeas
Con tiras cortas alcanza: `quieto` (8 cuadros) y `hablar` (8 cuadros), en `abajo` y `abajo_derecha`.

- [ ] Zorro vigía (propuesta), puesto de vigía: lanza y capa larga
- [ ] Zorra líder, Aldea de los Zorros
- [ ] Zorro comerciante, Aldea de los Zorros
- [ ] Zorro rastreador, Aldea de los Zorros
- [ ] Tejón capataz, mina
- [ ] Tejona herrera, mina
- [ ] Búhos del archivo

## Por definir
Los tejones y los búhos del PDF son solo ejemplos. Ya tienen lugar en el mapa, pero no pidas su arte hasta decidir si van.

---

# Prompts

## Hoja de personaje
Se hace una sola vez y después se adjunta en todas las tiras.

```
Character design sheet: front, three-quarter front, side, three-quarter back and back views of {CHARACTER}, all the same size, standing. Hand-drawn dark sepia ink line with loose watercolor washes, slightly cartoonish proportions, muted olive, ochre, sienna and blue-grey palette. Match the style of the attached scene. Pure plain white background, no text.
```

## Tira de animación

```
Use the attached character sheet as the exact reference: same proportions, clothes, markings and colors. Create ONE horizontal sprite strip with exactly {N} animation frames of {CHARACTER} {ACTION}. Camera: high angle, about 55 degrees looking down. View: {DIRECTION}. Hand-drawn dark sepia ink line with loose watercolor washes. Pure plain white background, no ground, no shadow, no text, no borders. Frames in order from left to right, same scale, full body visible, feet on the same horizontal line, clear white gaps between frames. Accessories stay on the same side of the body in every frame. The last frame leads back into the first.
```

En `despertar`, `esconderse`, `golpe`, `vencido` y otras que no se repiten, cambia la última frase por: `The animation plays once and does not loop.`

| {CHARACTER} | Texto |
|---|---|
| Zorro | a small bipedal fox standing upright on two legs, orange fur, white muzzle and tail tip, dark paws, wearing a short woven straw-colored cloak |
| Lentejo | an old grumpy fist-sized snail with oversized round glasses made from bottle bottoms tied to its eye stalks with red thread, one lens cracked, cream shell with a brown spiral and a little moss, grey-green body |
| Jabalí de Musgo | a huge old wild boar covered in thick green moss and small ferns, stone-grey skin, worn ivory tusks, small mushrooms growing on its back |
| Garza de Añil | a giant elegant heron with deep indigo blue feathers that drip watercolor pigment, long thin legs, sharp ochre beak, pale grey neck |
| Sapo Vidriero | a huge squat olive-green toad with a translucent glassy throat, blowing pale blue glass bubbles, small reeds growing on its back |
| Pantera de Tinta | a sleek black-violet panther made of wet ink, its edges dissolving into watercolor stains, pale yellow eyes, tail dripping ink |
| Carnero de Laja | a sturdy mountain ram with blue-grey stone skin and huge curled horns made of stacked slate layers |
| El Centinela | a tall ancient stone guardian with a flat carved face, one horizontal eye slit glowing pale cyan, moss on its shoulder, waterlogged and cracked |
| Cangrejo de Sal | a giant crab whose shell is a white salt rock with sharp crystals, pale ochre claws, thin dark legs |
| El Corazón Dormido | an enormous heart-shaped rock half buried in a crater, dark red stone with glowing ochre cracks and thick root-like veins |

| {DIRECTION} | Texto |
|---|---|
| `abajo` | front view, facing the camera |
| `abajo_derecha` | three-quarter front view, turned toward the right |
| `derecha` | STRICT side profile facing right, only ONE eye visible, NOT three-quarter |
| `arriba_derecha` | three-quarter back view, moving away toward the upper right |
| `arriba` | STRICT back view, face completely hidden, NOT three-quarter |

## Antes de dar una tira por buena
- Cuenta los cuadros.
- Revisa que las dos piernas se alternen: es lo que Gemini más repite mal.
- En caminar, el pie apoyado debe ir quedando cada vez más atrás. Si queda quieto, el personaje parece flotar.
- Los accesorios no cambian de lado.
- El primer cuadro y el último no son iguales.

## Lo que hoy está dibujado por código y conviene reemplazar
- **Zorros** (`arte/zorro_<quien>.png`): una fila de 4 cuadros de 220 x 260: quieto, paso, paso, habla. Miran a la izquierda, pies en y = 250. Quienes: explorador, vigia, lider, comerciante, rastreador, vecina, vecino, cria. La caminata va aparte, en `arte/zorro_<quien>_mov.png`: 4 columnas x 3 filas del mismo tamaño; las dos primeras filas son 8 cuadros de caminata y la tercera es quieto con la cola arriba, al medio, abajo, y parpadeo.
- **Jabalí** (`arte/jabali.png`): una fila de 4 cuadros de 620 x 420: duerme, duerme, de pie, come. Mira a la izquierda. La caminata va en `arte/jabali_mov.png`: 8 cuadros, 4 columnas x 2 filas, con la misma proporción.
- **Casas** (`arte/casa_1.png` a `casa_3.png`, con sus ventanas encendidas en `casa_N_luz.png`, del mismo tamaño).
- **Jefes** (`arte/<nombre>.png`): una fila de 4 cuadros iguales: quieto, respira, mira a Malva, se esconde. Miran a la izquierda y todos pisan la misma línea de abajo. Nombres y tamaño de cada cuadro: `sapo` 600 x 420, `garza` 520 x 600 (cuarto cuadro: alas abiertas; el aleteo va en `garza_mov`, 4 cuadros iguales en una fila), `pantera` 660 x 390 (cuarto: hecha mancha), `carnero` 580 x 470 (cuarto: cabeza abajo), `centinela` 520 x 712 (cuarto: agachado), `cangrejo_sal` 640 x 440 (cuarto: parece una roca), `corazon` 600 x 590 (cuarto: apagado).
- **Lugares** (`arte/<nombre>.png`): `templo`, `mina`, `maquina_0` dormida y `maquina_1` despierta, `torre_reloj`, `torre_cupula`, `arco`, `casa_hundida`, `estela`, `archivo`, `puerta_0` cerrada y `puerta_1` abierta, `nido`, `cristal_rio`, `monton_1`, `monton_2`, `derrumbe`. Los que se encienden llevan además `<nombre>_luz`, del mismo tamaño y solo con las luces.
- **Plantas y rocas de las regiones nuevas**: los nombres están en `textures/regiones/`.
- **Animales chicos** (`arte/<nombre>.png`): una fila de cuadros iguales, mirando a la izquierda. `conejo` 8, `rana` 7, `cangrejo` 8, `cabra` 12, `lagartija` 9, `libelula` 4, `polilla` 4. Qué es cada cuadro está al comienzo de `tools/gen_animales.py`.
- **Combate de Malva** (`arte/malva_combate.png`) y **Borrones** (`arte/borron.png`, `tintero`, `rasgon`, `pelusa`): el orden de los cuadros está al final de `arte/LEEME.md`.

## Fuera de esta versión
Peleas con los jefes, conversaciones y encargos en las regiones nuevas, tejones y búhos como personajes (hoy hay luz, golpes y fichas, pero nadie sale), elegir dónde va el campamento, viaje rápido, invernadero, Malva caminando con poncho y voces grabadas.
