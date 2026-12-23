# Herbario de lo Imposible: demo en tinta y acuarela

Proyecto de Godot 4.7 (la palanca táctil necesita esa versión o una más nueva). Todo el arte, la música y los efectos de esta demo están hechos por código, para probar el estilo y el ritmo. La carpeta `arte/` deja cambiar cualquier dibujo por arte pintado (Gemini o a mano) sin tocar el código.

## Cómo abrirlo
1. Descarga Godot 4.7 o más nuevo (versión estándar, no .NET) desde godotengine.org.
2. Abre Godot, pulsa Importar y elige el archivo `project.godot` de esta carpeta.
3. Pulsa F5 para jugar.

## Controles
- Menú: mouse o flechas y Enter.
- WASD, flechas o mando: mover a Malva. Shift o botón B: correr.
- En celular: palanca en la mitad izquierda (hasta el borde corre) y botones Agenda, Vista y Tomar (este aparece cuando hay algo cerca). Para probarlo en el computador: `godot --path . -- --tactil`.
- E, espacio o botón A: tomar lo que está al lado, o usar la mesa de trabajo.
- J, clic izquierdo o RB: pintar (atacar). K, clic derecho o LB: rodar. R o pulsar la palanca izquierda: giro, si ya lo aprendió. En celular: botones Pintar, Rodar y Giro.
- C: cambiar de vista. F3: ver FPS.
- Tab, M o clic en el minimapa: abrir y cerrar la agenda. Q / E, flechas o tocar una hoja: pasar página; las pestañas de arriba saltan a cualquier pliego. Esc: cerrar.
- En el mapa de la agenda: rueda, dos dedos o los botones + y − para acercar, arrastrar para mover, clic en un lugar para leer su nota.
- F4: mostrar u ocultar todos los lugares de la isla (para el equipo). También se puede abrir así: `godot --path . -- --mapa-completo`.
- Solo al ejecutar desde Godot, con la ventana del juego activa (no están en el juego exportado): **F5** abre o cierra todas las regiones y **F6** salta al siguiente de los 26 lugares. Al usarlas se guarda la partida como estaba y deja de guardarse hasta cerrar el juego y volver a abrirlo.
- 1 a 4: cámara Exploración (55°, 24 m), Recolección (51°, 15 m), Jefe (58°, 30 m) y Vista de prueba (60°, 42 m).

## Qué tiene
- **Pincel y combate** (`scripts/combate.gd`): tres golpes encadenados, voltereta, giro, vida, desmayo, patinazo y polvo. Los tiempos, alcances y daños están en `GOLPES`. El pincel es un dibujo aparte que sigue la mano según `datos/pincel_poses.json`.
- **Borrones** (`scripts/enemigos.gd`): cuatro enemigos chicos. Sus números están en `TIPOS` y quién vive en cada región, en `DONDE`. Aparecen al caminar, lejos de la base, la aldea y los lugares.
- **Árbol de habilidades** (`scripts/habilidades.gd`, `scripts/agenda_habilidades.gd`, `datos/habilidades.json`): sexto pliego de la agenda. Se paga con pigmento.
- **Sonido por lugar** (`scripts/sonidos.gd`, `tools/gen_sonidos.py`): fondo por región, lugares que suenan, pasos según el suelo y tambores al pelear.
- **Cinemática en acuarela** (`scripts/cinematica.gd`, `shaders/cine_acuarela.gdshader`, `tools/gen_cine.py`): cada lámina se dibuja a tinta, se pinta y termina en una orilla de papel. La línea tiembla como redibujada a mano. Dura unos 81 segundos y se puede saltar. Cada pintura se reemplaza con `arte/cine_<nombre>.png`. Los tiempos y las frases están en `_viaje()`: cada `_di(texto, segundos)` es una frase.
- **Despertar en la playa** (`_despertar` en `scripts/historia.gd`, `VOLVER` en `scripts/gestos.gd`): la cámara parte en el naufragio y baja hasta Malva, que respira, tose, se arrodilla, se marea y se para. Mientras tanto piensa en voz alta. Su hoja (`malva_orilla.png`) se carga al empezar y se suelta al terminar.
- **Dibujo de Malva** (`tools/tinta_malva.py`): toma los recortes de Gemini, agranda la cabeza y los vuelve a pintar en tinta y acuarela. La proporción está en `CABEZA`, los colores en `MATERIAL`.
- Dibujos del combate: `tools/gen_combate.py` (Malva) y `tools/gen_enemigos.py` (Borrones, pincel, tintero, iconos).
- **Menú de inicio**: un claro pintado y vivo. El suelo se pinta solo y las plantas brotan; se mecen y se apartan con el mouse o el dedo. Malva respira y mira hacia el menú, el zorro se asoma (y se esconde si eliges "Salir"), las plantas brillan más con "Nueva partida". Cada tanto cae una gota de acuarela morada transparente que revienta en la pantalla, chorrea despacio y se destiñe; también cae una donde se toque el fondo. El título está escrito a tinta y chorrea pigmento, los botones son etiquetas de herbario y las opciones van en una hoja rasgada (volumen de música y efectos, filtro de acuarela y cámara). Al empezar, Malva se va por la senda mientras el papel mojado cubre la pantalla. Usa los dibujos de `arte/`, así que mejora solo cuando llegan los definitivos.
- **Malva**: animación en 8 direcciones (quieta 8 cuadros, caminar 12, correr 8), giro suave entre direcciones, pasos sincronizados con la zancada y sombra proyectada que se mueve con las piernas. Lentejo no aparece: llega más adelante en la historia.
- **Luz y sombra**: sombras alargadas hacia la misma luz en árboles, rocas, zorro y pincel; lado en sombra fría y lado iluminado tibio en cada dibujo; sombra de copas con manchas de sol que se mueven como hojas; luz tibia alrededor de las plantas que brillan; sombras de nubes.
- **El pincel**: cuatro formas (redondo, plano, abanico y mopa), cada una con sus pinceladas; toma el color del lugar; salpica al cargar y al terminar; gotea mientras pinta; deja un rastro mojado que se seca; tiene su sombra y suena.
- **El mapa**: la isla mide 1.536 x 960 m, en 8 x 5 zonas de 192 m (29 con tierra) y 9 regiones. Tiene 26 lugares ya ubicados: la ciudad, aldeas, jefes, ruinas, personajes y caminos. La lámina con todo está en `diseno/mapa-isla-completo.png`. Se camina un mundo de 576 x 768 m sin cortes: la playa, el bosque, la orilla del lago, los Acantilados de Sal y la pradera de la aldea. Lo demás se ve en el mapa y por ahora lo cierra el monte.
- **La isla entera**: las 9 regiones se caminan y los 26 lugares están construidos. Cada región tiene su suelo, sus plantas, sus animales y su clima. Ante algo grande, la cámara se aleja sola.
- **Regiones cerradas**: cada una se abre con algo del Taller. Pantano: niebla, con el farol. Selva: espinos, con cuchillo y farol. Montes: derrumbe, con el pico. Este de los Acantilados: sal que corta, con las suelas. Ciudad del lago: despertar la máquina de los montes con 3 gotas de luz y 2 cuarzos. Cráter: la lupa, y leer los círculos de la primera ruina, el templo y la ciudad.
- **Jefes**: se ven, respiran, miran a Malva y se apartan o se esconden. Todavía no pelean.
- **Animales y zorros**: cada animal tiene su ciclo de 4 a 12 cuadros y su carácter: come, pasea, se detiene, levanta la cabeza al oír a Malva, huye en curvas y se calma cuando está lejos. Arrancan, doblan y frenan de a poco.
- **El camino a la aldea**: después de conocer a Lentejo, el sendero sale al este. Un jabalí duerme sobre el puente (se aparta con un rastro de bayas), un zorro guía por la orilla del lago y un vigía deja pasar a quien saluda en su idioma.
- **La Aldea de los Zorros**: líder con un encargo, comerciante que cambia materiales (tres ofertas por día), rastreador que marca rumores en el mapa y tres vecinos. De noche se encienden faroles y ventanas. El idioma tiene 6 palabras: se ven como garabatos hasta que Malva las aprende, y quedan en la página «Zorros» de la agenda. El mundo carga por tramos de 16 m y el pincel pinta celdas de 8 m.
- **Minimapa**: un papel redondo que sigue a Malva, con unos 45 m a la vista (60 al correr). Muestra las mismas plantas y rocas que hay en el juego y se pinta a medida que se explora. Se ven el zorro, los lugares descubiertos, los rumores ("?" rojo) y una flecha morada hacia el próximo objetivo.
- **Playa del Naufragio**: arena, orilla con espuma y mar. Malva llega hasta el agua, pero no entra. Tiene los restos del barco, donde empieza la partida; la base, con carpa y fogata; la poza de agua dulce y las flores que brillan. La costa y los senderos son los mismos del mapa de la isla.
- **Materiales**: 9, en el suelo, en las plantas y en las rocas. Al acercarse aparece un círculo a tinta con el nombre. Algunos piden cuchillo o pico. Las plantas se recuperan a los 5 minutos; la tela del barco no vuelve.
- **Taller**: en la base se arma la mesa de trabajo, y en ella se fabrican cuchillo, pico, bolso grande, suelas, farol y lupa. Cada cosa cambia algo: qué se puede sacar, cuánto cabe, cuánto corre, qué tan lejos pinta y qué muestra el minimapa.
- **Guardado automático**: al fabricar, al descubrir, cada minuto, al salir y cuando el celular manda el juego al fondo. El menú ofrece "Continuar"; "Nueva partida" pregunta antes de borrar. Si el archivo se daña, usa la copia anterior.
- **Agenda**: Malva saca la libreta del bolso, la abre y lee a la izquierda, mientras el libro crece desde sus manos. La primera página muestra la isla completa, con marcadores. Lo explorado queda pintado; lo bloqueado se ve solo a lápiz. Cada lugar está oculto, es un rumor o está descubierto; se descubre al pasar a menos de 12 m. Al elegir uno, la hoja derecha muestra su dibujo, su nota y la distancia. La hoja de la zona cambia entre bosque y playa según dónde esté Malva y dice qué materiales hay. Los otros pliegos son Especies, Materiales (a lápiz hasta encontrarlos, después a color, con dónde y cómo se consiguen) y Taller.
- **Fauna y flora**: mariposas que revolotean y se espantan, bandada de pájaros con su sombra grande, zorro que mira y huye, plantas y pasto que se mecen y se apartan.
- **Audio**: música del menú y de exploración, ambiente, pasos, pincel, gotas, páginas, agenda y menú.

## Cómo mover o agregar lugares
Todo sale de `datos/isla_lugares.json`. Las posiciones van en metros desde la esquina noroeste de la isla.
1. Cambia `x` y `z` del lugar, o agrega uno nuevo. `estado` es `oculto`, `rumor` o `descubierto`; `origen` dice si viene del documento, del juego o es una propuesta.
2. Si pasa un camino por ahí, mueve también sus puntos en `caminos`.
3. Corre `.venv/bin/python tools/gen_isla.py` y `tools/gen_terreno.py`. Avisa si algo cae en el mar, fuera de su región o encima de otro lugar, y vuelve a pintar el mapa y la lámina.

Un lugar nuevo necesita además su dibujo en `tools/gen_isla.py` o en `arte/mapa_<id>.png`. La ruina y el zorro toman su lugar de `RUIN_POS` y `FOX_POS` en `scripts/main.gd`; los lugares de la playa, de las constantes de `scripts/playa.gd`.

## Cómo cambiar materiales y recetas
Todo sale de `datos/materiales.json`: nombres, herramienta que piden, textos, recetas, cuánto cabe en el bolso, cuánto tardan en volver y qué hay en cada región. Lo que hace cada objeto fabricado está en `_al_fabricar()` de `scripts/main.gd`. Qué planta da qué material, en `DE` de `scripts/recoleccion.gd`.

Los materiales, las recetas y sus efectos son una propuesta: el documento de diseño no los define.

## Arte de Gemini
Mira `ANIMACIONES_PENDIENTES.md` (lista de tareas por personaje), `PROMPTS_GEMINI.md` (lo que se pide) y `arte/LEEME.md` (dónde va cada archivo). `tools/preparar_sprites.py` convierte las tiras de Gemini en las hojas del juego.

## Dónde se ajusta
La escena se arma en `scripts/main.gd`: `RINCONES` y `ESPESURA` son los grupos de plantas y `pasto_por_tramo` la cantidad de pasto (bájalo si un celular va lento). Las manchas del borde y del suelo salen de `tools/gen_manchas.py`.

Si los pies patinan con el arte nuevo: `paso_caminar_m` y `paso_correr_m` (metros por paso).

En `scripts/main.gd`, arriba: `color_radius_m`, `explore_radius_m`, `fade_seconds`, `stroke_seconds`, `walk_speed`, `run_mult`, `empuje` (arranque: más bajo, más pesada) y `freno`.

## Archivos
- `scripts/main.gd`: mundo, tramos, Malva, pincel, fauna, cámara y sonido.
- `scripts/controles.gd`: teclado, mando y pantalla táctil.
- `scripts/menu.gd`: menú de inicio y opciones.
- `scripts/menu_escena.gd`: el claro del menú. Para mover o cambiar plantas, la lista `PIEZAS`.
- `scripts/terreno.gd`: agua, senderos y regiones en metros; salen de `tools/gen_terreno.py`, que lee `datos/isla_lugares.json`.
- `scripts/pradera.gd`: lo que crece en cada región (tabla `PAISAJE`) y lo que cierra el paso entre ellas (`BORDE`).
- `scripts/regiones.gd`: lo que cierra cada región, la máquina, los círculos y el clima de cada lugar. Qué pide cada paso está en `pasos`, en `datos/isla_lugares.json`.
- `scripts/bichos.gd`: cómo se comporta cada animal chico; rapidez, susto y giro están en la tabla `TIPOS`. `scripts/zorro.gd`: los zorros de la aldea. `scripts/animado.gd`: pone los cuadros y funde un gesto con otro.
- `scripts/parajes.gd`: los lugares de las regiones nuevas, pieza por pieza. `scripts/criatura.gd`: cómo se comporta un jefe.
- `scripts/aldea.gd`: puente, jabalí, vigía, casas, vecinos, trueques y encargos (`ENCARGO`, `TRUEQUES` y `GENTE` al comienzo del archivo).
- `datos/dialogos.json`: todo lo que se dice, sin tocar código.
- `tools/gen_campamento.py`: dibuja la fogata y el refugio parte por parte. Qué gasta cada parte está en `PARTES`, en `scripts/historia.gd`.
- `tools/gen_aldea.py`: dibuja zorros, casas, jabalí, pradera y garabatos (provisionales).
- `tools/gen_regiones.py`: plantas y rocas de las regiones nuevas (`textures/regiones/`). `tools/gen_lugares.py`: sus lugares y jefes (`textures/lugares/`). Provisionales.
- `tools/gen_animales.py`: los animales chicos, con todos sus cuadros.
- `scripts/playa.gd`: lo que hay en la playa: barco, base, poza, flores, cocoteros y maderos.
- `scripts/encender.gd`: cómo Malva prende la fogata: se arrodilla, frota, sopla y la llama crece. Cuánto tarda está en `TODO_S`.
- `scripts/ficha_malva.gd`: la ficha de arriba a la izquierda: cara, vida y aliento. Medidas y colores están arriba. Las barras y el medallón se pintan en `shaders/barra.gdshader` y `shaders/medallon.gdshader`; la hoja y la gota salen de `tools/gen_hud.py`.
- `scripts/necesidades.gd`: hambre, sed y la hora del día junto al minimapa.
- `scripts/combate.gd`: también lleva el aliento. Cuánto gasta cada acción y cuánto tarda en volver: `CORRER_S`, `GASTA`, `VUELVE_QUIETA`, `VUELVE_ANDANDO` y `REPUESTA`.
- `scripts/recoleccion.gd`: qué se puede tomar cerca, el gesto y el vuelo al bolso.
- `scripts/bolso.gd`: lo que lleva, lo que ya fabricó y las recetas.
- `scripts/partida.gd`: guardado automático.
- `scripts/agenda.gd`: la agenda: isla, zona, notas y especies.
- `scripts/agenda_taller.gd`: pliegos Materiales y Taller.
- `scripts/mapa_isla.gd`: el mapa de la isla dentro de la agenda (acercar, arrastrar, marcadores).
- `scripts/minimapa.gd`: el minimapa en vivo. Tamaño y distancia a la vista están arriba.
- `scripts/lugares.gd`: qué lugares hay, qué sabe Malva de cada uno y cuál es el objetivo.
- `scripts/mask_painter.gd`: dibuja en las máscaras del mapa.
- `shaders/`: acuarela del suelo (`watercolor`), dibujos (`wc_sprite`), personajes (`character_sprite`), sombras con la silueta de cada dibujo (`sombra`), sombra de copas compartida (`luz.gdshaderinc`), arte pintado del escenario (`planta_pintada`), luz de plantas (`light_pool`), pincel (`brush_sprite`), mapa de la agenda (`agenda_map`), minimapa y plano de la zona (`minimap`), revelado a pinceladas (`paint_reveal`), acabado de acuarela y bordes (`borde`, se dibuja una sola vez).
- Ya no se usan: `cast_shadow`, `post_watercolor`, `paper_overlay` y las hojas `malva_sombra_*.png`.
- `tools/gen_textures.py`: plantas, papel y salpicaduras.
- `tools/gen_malva.py`: la primera Malva hecha por código, en 8 direcciones (`textures/anim/`). El juego solo la usa si falta la de `arte/`.
- `tools/tinta_malva.py`: el dibujo actual de Malva. Lee `entrada/malva/` y rehace todas sus hojas, también las de `gen_pasos.py`, `gen_gestos.py`, `gen_fuego.py`, `gen_combate.py` y `gen_libreta.py`. Es el único que hay que correr si se cambia su aspecto.
- `tools/gen_cabezas.py`: anota dónde está la cabeza de Malva en cada cuadro (`datos/malva_cabezas.json`). Con eso, al cambiar de pose el juego mueve una sola cabeza en vez de mezclar dos. Hay que correrlo si se cambia una hoja de Malva; `tinta_malva.py` lo hace solo.
- `tools/gen_pasos.py`: la caminata, armada por piezas para que el pie de apoyo no resbale (`arte/malva_caminar.png`).
- `tools/gen_gestos.py`: agacharse, beber, sentarse, hablar, dormir y despertar en la playa (`malva_gestos`, `malva_dormir` y `malva_orilla`, en `textures/anim/`).
- `tools/gen_fuego.py`: arrodillarse, frotar, soplar y levantarse (`textures/anim/malva_fuego.png`).
- `tools/ropa_meses.py`: el atuendo de «Unos meses después». Con `MALVA_LOOK=meses .venv/bin/python -B tools/tinta_malva.py` se dibujan sus hojas en `arte/meses/` y `textures/anim/meses/`. El juego las pone solo cuando la historia pasa ese momento (`vestir_malva()` en `scripts/main.gd`), al cargar una partida avanzada y en el menú. Los retratos `malva_meses_*.png` salen de `tools/gen_historia.py retratos_meses`.
- `tools/gen_cine.py`: las láminas de la cinemática y Malva de viaje (`textures/cine/`).
- `tools/gen_pinceles.py`: pinceles, pinceladas y gotas (`textures/pincel/`).
- `tools/gen_agenda.py`: agenda (`textures/agenda/`); también llama a `gen_isla.py`.
- `tools/gen_isla.py`: mapa de la isla, marcadores, dibujos de lugares (`textures/mapa/`) y la lámina `diseno/mapa-isla-completo.png`.
- `tools/gen_terreno.py`: costa, lagunas, arena, senderos, regiones y color del suelo de toda la isla (`textures/terreno.png`, `regiones.png`, `tinte.png`), y dónde va cada obstáculo (`datos/pasos.json`).
- `tools/gen_playa.py` (`gen_playa.py barco` rehace solo el barco): barco, carpa, cocoteros y demás cosas de la playa (`textures/playa/`), y los dibujos de materiales y objetos (`textures/materiales/`).
- `tools/gen_libreta.py`: Malva sacando y leyendo la libreta (`textures/anim/malva_libreta.png`).
- `tools/gen_menu.py`: suelo pintado del menú, etiquetas, hoja y pinceladas (`textures/menu/`).
- `tools/gen_salpicaduras.py`: formas de las manchas de pintura. Colores, lugares, transparencia (`FUERZA`) y frecuencia (`CADA`) están en `scripts/salpicaduras.gd`.
- `tools/gen_fauna.py`: mariposas y pájaro (`textures/fauna/`).
- `tools/gen_audio.py` y `tools/gen_musica.py`: ambiente, pasos, música y efectos (`audio/`).
- `tools/preparar_sprites.py`: arma las hojas de Malva desde las tiras de Gemini.
- `fonts/`: Amatic SC y Caveat, con licencia libre SIL OFL (`fonts/OFL.txt`).

Al exportar (Android, por ejemplo), agrega `*.json` en el filtro de archivos que no son recursos: el juego lee `datos/isla_lugares.json`, `datos/materiales.json` y `textures/agenda/isla.json`.

Todas las herramientas necesitan solo Python 3, numpy y Pillow.
