# Herbario de lo Imposible

*Bitter Seed* · Aventura de supervivencia y exploración pintada en tinta y acuarela, hecha en Godot 4.7.

![Menú de inicio: Malva en un claro pintado, junto a una estela antigua](docs/capturas/menu.jpg)

Malva es una botánica que solo cree en lo que se puede demostrar. Su barco naufraga en una isla gigante donde no todo sigue las reglas de la ciencia. Para sobrevivir tiene que explorar, recolectar, fabricar y anotarlo todo en su agenda de campo. La acompaña Lentejo, un caracol viejo, gruñón y con lentes.

El mundo empieza como papel en blanco. Cuando Malva llega a un lugar nuevo, un pincel lo pinta. Lo que queda atrás se destiñe y vuelve a ser un boceto a tinta.

![Un pincel pinta el bosque mientras Malva camina](docs/capturas/pincel.gif)

> **Estado:** demo jugable. La isla completa se puede recorrer y la historia llega hasta la Aldea de los Zorros. Hay enemigos pequeños, un pincel para enfrentarlos y un árbol de habilidades. Los jefes se ven y reaccionan, pero todavía no pelean. El título y varios nombres son provisionales.
>
> **Este documento cuenta la historia del juego.**

## Contenido

- [Cómo jugar](#cómo-jugar)
- [Historia](#historia)
- [Personajes](#personajes)
- [Cómo se juega](#cómo-se-juega)
- [El pincel y los Borrones](#el-pincel-y-los-borrones)
- [La isla](#la-isla)
- [Jefes y minijefes](#jefes-y-minijefes)
- [Materiales y taller](#materiales-y-taller)
- [La Aldea de los Zorros y su idioma](#la-aldea-de-los-zorros-y-su-idioma)
- [La agenda de campo](#la-agenda-de-campo)
- [Arte](#arte)
- [Cómo está hecho](#cómo-está-hecho)
- [Estado y próximos pasos](#estado-y-próximos-pasos)
- [Créditos y licencias](#créditos-y-licencias)

## Cómo jugar

1. Descarga [Godot 4.7](https://godotengine.org/download) o una versión más nueva. Sirve la versión estándar, no la de .NET.
2. Clona o descarga este repositorio.
3. Abre Godot, pulsa **Importar** y elige `project.godot`. La primera vez tarda un poco, porque prepara las imágenes.
4. Pulsa **F5**.

También se puede abrir desde la terminal, después de haberlo importado una vez:

```bash
godot --path .
```

### Controles

| Acción | Teclado y mouse | Mando | Pantalla táctil |
|---|---|---|---|
| Mover a Malva | WASD o flechas | Palanca izquierda | Palanca en la mitad izquierda |
| Correr | Shift | B | Empujar la palanca hasta el borde |
| Tomar, usar o hablar | E o espacio | A | Botón que aparece al acercarse |
| Comer | F | X | Tocar la manzana |
| Pintar (atacar) | J o clic izquierdo | RB | Botón Pintar |
| Rodar (esquivar) | K o clic derecho | LB | Botón Rodar |
| Giro, cuando se aprende | R | Pulsar la palanca izquierda | Botón Giro |
| Abrir la agenda | Tab o M, o clic en el minimapa | Y | Botón Agenda |
| Pasar página | Q y E, o flechas | LB y RB | Tocar una hoja o una pestaña |
| Cambiar la cámara | C | Pulsar la palanca derecha | Botón Vista |
| Cerrar la agenda | Esc | Back | Botón de cerrar |

El tutorial se puede saltar con el botón **Saltar tutorial**. La partida se guarda sola.

### Opciones para probar

| Comando o tecla | Qué hace |
|---|---|
| `godot --path . -- --tactil` | Muestra los controles táctiles en el computador |
| `godot --path . -- --mapa-completo` | Muestra los 26 lugares en el mapa |
| `godot --path . -- --sinmenu` | Entra directo al mundo, sin menú, sin historia y sin guardar |
| F3 | Muestra los cuadros por segundo |
| F4 | Muestra u oculta todos los lugares del mapa |
| F5, dentro del juego | Abre o cierra todas las regiones |
| F6, dentro del juego | Salta al siguiente lugar de la isla |

F5 y F6 solo funcionan al ejecutar desde Godot. Al usarlas, el juego guarda la partida como estaba y deja de guardar hasta que se cierra.

## Historia

<table>
<tr>
<td width="33%"><img src="docs/capturas/cine_charla.jpg" alt="Malva en el puerto, con su maleta y sus papeles"></td>
<td width="33%"><img src="docs/capturas/cine_laminas.jpg" alt="Una hoja de la libreta con las tres plantas de la charla. La tercera está tachada: no existe"></td>
<td width="33%"><img src="docs/capturas/cine_tormenta.jpg" alt="El barco en medio de la tormenta"></td>
</tr>
<tr>
<td><img src="docs/capturas/cine_luz.jpg" alt="Una luz morada bajo el agua y raíces que suben"></td>
<td><img src="docs/capturas/cine_isla.jpg" alt="La isla pintada en acuarela, con un sendero"></td>
<td><img src="docs/capturas/despertar.jpg" alt="Malva de rodillas en la arena, entre los restos del barco"></td>
</tr>
</table>

Malva cruzaba el mar para dar una charla de botánica: «Toda planta tiene una explicación». Trata de tres plantas de cuento:

1. **La raíz que grita** al arrancarla. Es aire que se escapa.
2. **El árbol que sangra.** Es savia roja, y mancha la ropa.
3. **La flor que se enciende si le hablas.** Esa no existe. Malva la buscó once años, y por eso está tan segura.

Al cuarto día a bordo de *La Certeza* llegó una tormenta. Bajo el agua apareció una luz morada. Malva gritó y la luz creció. Después, nada.

**La costa.** Malva despierta en la Playa del Naufragio, mojada y sola, frente a la mitad del barco. Tose arena, llama al capitán y nadie contesta. Falta un bote. En una maleta rota encuentra su libreta seca y los papeles de la charla deshechos. Después encuentra agua, bayas y unas flores que se encienden cuando ella habla: la tercera lámina, la que decía «no existe». Lo anota con un signo de pregunta, y odia los signos de pregunta. Arma una fogata y un refugio pieza por pieza, y pasa su primera noche.

**Unos meses después.** El campamento ya tiene mesa de trabajo, y Malva lleva poncho y el pelo suelto. Fabrica un cuchillo y sale hacia el bosque del norte. En la primera ruina, bajo la lluvia, encuentra un caracol con lentes que lee una estela tallada. Es Lentejo. Se sube a su hombro y le enseña su primera palabra del idioma de los zorros.

**El pincel.** Junto a la estela hay un tintero de piedra que nunca se secó, con un pincel adentro. Al tomarlo, tres manchas de tinta salen a buscar color. Malva no las mata: las termina de dibujar, y donde estaban queda una flor.

**El camino a la aldea.** Un jabalí cubierto de musgo duerme sobre el único puente. Malva no pelea con él: lo aparta con un rastro de bayas. Tilo, un zorro explorador, la guía por la orilla del lago hasta el puesto de vigía, donde solo pasa quien sabe saludar.

![Un jabalí cubierto de musgo duerme sobre el puente](docs/capturas/puente_jabali.jpg)

**La aldea.** Abuela Salvia, la líder, le pide arreglar la cuerda del pozo. A cambio le cuenta lo que sabe: la luz morada viene de donde duerme el corazón de la isla, y cada vez que sueña, el mar trae a alguien.

**Más allá.** Malva abre una por una las otras regiones. Una máquina dormida en los montes baja el agua del lago y descubre los caminos hacia una ciudad antigua. Tres círculos tallados explican cómo abrir la puerta del cráter. Adentro late El Corazón Dormido, y su energía podría encender una baliza para pedir ayuda.

**La meta** es llegar a la civilización o lograr mandar un pedido de ayuda. El final todavía no está en el juego.

El tema de la charla, el nombre del barco y el bote que falta son una propuesta. Se cambian en [datos/dialogos.json](datos/dialogos.json) y, para la cinemática, en [scripts/cinematica.gd](scripts/cinematica.gd).

## Personajes

### Malva

<table>
<tr>
<td width="33%"><img src="diseno/malva-antes-del-accidente.jpg" alt="Hoja de diseño de Malva antes del accidente"><br><b>Antes del accidente.</b> Solo aparece en la cinemática del inicio.</td>
<td width="33%"><img src="diseno/malva-llegada-isla.jpg" alt="Hoja de diseño de Malva al llegar a la isla"><br><b>Al llegar a la isla.</b> Es como se ve durante el tutorial, hasta la primera noche.</td>
<td width="33%"><img src="diseno/malva-meses-despues.jpg" alt="Hoja de diseño de Malva con poncho y bastón"><br><b>Unos meses después.</b> Es como se ve en casi todo el juego: después de la primera noche en la isla.</td>
</tr>
</table>

![Malva junto a los restos del barco, en el juego](docs/capturas/lugar_naufragio.jpg)

En el juego Malva está dibujada con la misma tinta y acuarela que las plantas: cabeza grande, contorno firme y pocas manchas de color.

- **Quién es:** una botánica joven, curiosa y terca. Solo acepta lo que puede medir, y todo lo anota.
- **Su rasgo único:** desde que llegó a la isla, las puntas de su pelo morado gotean pigmento. Para ella es una reacción química. Lentejo sospecha que es la isla misma.
- **Cómo trata a la isla:** recolecta solo lo que va a usar y deja el resto.
- **Su miedo:** encontrar algo que la ciencia nunca pueda explicar.

### Lentejo

<img src="docs/personajes/lentejo.jpg" width="200" align="right" alt="Lentejo, un caracol con lentes redondos">

Un caracol del tamaño de un puño, medio ciego y nativo de la isla. Sus lentes son fondos de botella amarrados con hilo rojo, y uno está trizado. Dice que se llama así «por lento, por lentes y porque alguien tenía hambre».

- **Lectura cercana:** si Malva se queda quieta, marca con círculos de tinta los materiales que hay cerca.
- **Lluvia:** le encanta, pero se le empañan los lentes y ve la mitad.
- **Sal:** le tiene pánico. En las salinas se mete en su concha y Malva queda sin su ayuda.
- **Traductor:** entiende el habla de los animales.

<br clear="right">

### Los zorros

| | Nombre | Rol |
|---|---|---|
| <img src="docs/personajes/explorador.jpg" width="80" alt="Tilo"> | **Tilo** | Explorador. Corre primero y pregunta después. |
| <img src="docs/personajes/vigia.jpg" width="80" alt="Cardo"> | **Cardo** | Vigía. Cuida el paso hacia la aldea. |
| <img src="docs/personajes/lider.jpg" width="80" alt="Abuela Salvia"> | **Abuela Salvia** | Líder. Contesta con otra pregunta. |
| <img src="docs/personajes/comerciante.jpg" width="80" alt="Comino"> | **Comino** | Comerciante. Cambia de todo y nunca dice de dónde lo saca. |
| <img src="docs/personajes/rastreador.jpg" width="80" alt="Enebro"> | **Enebro** | Rastreador. Lee huellas de hace una semana y marca rumores en el mapa. |
| <img src="docs/personajes/vecina.jpg" width="80" alt="Menta"> | **Menta** | Vecina. Cultiva bayas y opiniones. |
| <img src="docs/personajes/vecino.jpg" width="80" alt="Laurel"> | **Laurel** | Vecino. Techa las casas con paja nueva cada luna. |
| <img src="docs/personajes/cria.jpg" width="80" alt="Anís"> | **Anís** | La cría. Quiere saber si Malva también tiene cola. |

Los nombres de los zorros son una propuesta.

## Cómo se juega

1. **Explorar** una zona nueva, que se pinta al llegar.
2. **Recolectar** plantas, minerales y restos del naufragio.
3. **Catalogar** en la agenda, donde cada hallazgo pasa de lápiz a color.
4. **Fabricar** herramientas en la mesa de trabajo de la base.
5. **Convivir** con los zorros: saludar, cambiar materiales, ayudar y aprender palabras.
6. **Abrir** regiones nuevas con lo fabricado.

<table>
<tr>
<td width="50%"><img src="docs/capturas/base_dia.jpg" alt="El campamento de Malva de día"></td>
<td width="50%"><img src="docs/capturas/base_noche.jpg" alt="El campamento de noche, iluminado por la fogata"></td>
</tr>
<tr>
<td><img src="docs/capturas/fogata_soplar.jpg" alt="Malva de rodillas sopla la brasa para encender la fogata"></td>
<td><img src="docs/capturas/carpa_dormir.jpg" alt="Malva duerme dentro de su refugio, de noche"></td>
</tr>
</table>

- **Movimiento:** Malva patina si da la vuelta corriendo, levanta polvo, gotea pigmento y puede rodar.
- **Sonido:** cada región tiene su fondo, algunos lugares suenan al acercarse, los pasos cambian con el suelo y al pelear entran tambores.
- **Día y noche:** un día completo dura 16 minutos, de los que 4 son de noche. Malva puede dormir dentro de su refugio.
- **Clima:** hay sol, viento, lluvia y niebla, y cada región tiene el suyo. La lluvia apaga la fogata, y se vuelve a encender con una rama seca.
- **Cámara:** es alta e inclinada, con Malva pequeña en pantalla y harto paisaje alrededor. Tiene tres vistas, se acerca un poco en los diálogos y se aleja sola ante algo grande.
- **Animales:** cangrejos, ranas, conejos, cabras, lagartijas, libélulas y polillas. Comen, pasean, oyen a Malva y huyen.
- **Minimapa:** un papel redondo que se dibuja al explorar y apunta al próximo objetivo.

### La ficha de Malva

![Lámina con seis estados de la ficha de Malva: tranquila, corriendo, sin aliento, golpeada, con poca vida y al curarse](docs/capturas/ficha.jpg)

Está arriba a la izquierda y se dibuja como el resto del juego, a pinceladas.

- **Cara:** cambia según cómo está Malva: tranquila, peleando, asustada o cansada.
- **Vida:** la barra morada, con una marca por cada golpe que aguanta. Se recupera lejos del peligro o comiendo. Si se vacía, Malva se queda sin tinta y despierta en el último lugar tranquilo.
- **Aliento:** el tallo verde. Se gasta al correr, rodar y golpear, y vuelve solo en pocos segundos. Si se acaba, Malva no puede correr ni rodar hasta recuperar un tercio. Golpear siempre se puede.
- **Hambre y sed:** la manzana y la gota. Si una llega a cero, Malva camina más lento y recupera el aliento a la mitad de velocidad, pero nunca muere. Comer y beber también devuelven aliento.

## El pincel y los Borrones

<table>
<tr>
<td width="50%"><img src="docs/capturas/borrones.jpg" alt="Cuatro enemigos de tinta y papel alrededor de Malva"></td>
<td width="50%"><img src="docs/capturas/pelea.jpg" alt="Malva golpea con el pincel y deja un arco morado"></td>
</tr>
</table>

Los Borrones son lo que queda cuando alguien tacha una palabra. Se comen el color de la isla. Cada golpe los pinta un poco más, y el color que llevan muestra cuánto les falta.

| Enemigo | Cómo ataca | Dónde vive |
|---|---|---|
| **Borrón** | Avanza a saltos y se tira encima | Casi toda la isla |
| **Tintero** | Mantiene distancia y escupe tinta | Pantano, selva, lago y cráter |
| **Rasgón** | Embiste en línea recta. Si choca con algo, queda mareado | Montes, sal y cráter |
| **Pelusa** | Vuela y cae en picada | Playa, bosque, selva, montes y sal |

- **Pintar:** tres golpes que se encadenan. El tercero es más fuerte y deja al enemigo marcado: recibe más daño por unos segundos.
- **Rodar:** esquiva cualquier ataque. Todos avisan antes de atacar, y atacan de a dos como mucho.
- **Dónde no aparecen:** cerca de la base, de la aldea y de los lugares del mapa.

### Árbol de habilidades

![Pliego del árbol en la agenda, con cinco ramas](docs/capturas/agenda_arbol.jpg)

Se aprende con pigmento, que sueltan los Borrones. También lo da descubrir lugares, materiales y palabras, y fabricar.

| Rama | Nivel 1 | Nivel 2 | Nivel 3 |
|---|---|---|---|
| **Pincel** | Más alcance | Todos los golpes marcan | Giro que pinta alrededor |
| **Botánica** | Una planta rinde más | La comida llena y cura más | Las plantas vuelven antes |
| **Supervivencia** | Rodar y correr mejor | Dos golpes más de vida | Menos hambre y sed |
| **Ingeniería antigua** | Más daño | Golpes más rápidos | Devuelve la tinta escupida |
| **Idioma** | Los animales se asustan menos | Mejores trueques | Lentejo lee más lejos y avisa el ataque |

Los Borrones, el origen del pincel y las habilidades son una propuesta. Se cambian en [datos/habilidades.json](datos/habilidades.json) y [datos/dialogos.json](datos/dialogos.json).

## La isla

Mide 1.536 × 960 metros, tiene 9 regiones y 26 lugares, y se recorre entera sin pantallas de carga.

![Mapa completo de la isla, con todas las regiones y lugares](docs/capturas/mapa_isla.jpg)

La lámina en tamaño completo está en [diseno/mapa-isla-completo.png](diseno/mapa-isla-completo.png).

| Región | Qué hay | Cómo se abre |
|---|---|---|
| **Playa del Naufragio** | Restos del barco, base de Malva, poza de agua dulce y flores que brillan con la voz | Abierta desde el inicio |
| **Bosque del Sendero** | Primera ruina, claro del zorro explorador y puente del jabalí | Abierta desde el inicio |
| **Aldea de los Zorros** | Puesto de vigía y aldea | Apartar al jabalí y saludar al vigía |
| **Pantano de las Lentes** | Sapo Vidriero, cristal de río, niebla que repite sonidos y nido de la Garza de Añil | Farol, para cruzar la niebla |
| **Selva Tinta** | Lluvia que cae hacia arriba, Templo de Tinta y Pantera de Tinta | Cuchillo y farol, para pasar los espinos |
| **Montes de Pizarra** | Carnero de Laja, mina de los tejones y máquina dormida | Pico, para despejar el derrumbe |
| **Acantilados de Sal** | Cangrejo de Sal, archivo de los búhos y salinas | Suelas, para pisar la sal del lado este |
| **Lago Espejo** | Ciudad Antigua medio hundida y El Centinela | Despertar la máquina con 3 gotas de luz y 2 cuarzos |
| **Cráter Dormido** | Puerta del Cráter y El Corazón Dormido | Lupa, y leer los círculos de la ruina, el templo y la ciudad |

<table>
<tr>
<td width="50%"><img src="docs/capturas/naufragio.jpg" alt="La proa del barco La Certeza hundida en la arena"><br><b>Playa del Naufragio</b></td>
<td width="50%"><img src="docs/capturas/ruina.jpg" alt="Malva ante la estela de la primera ruina, con lluvia"><br><b>Bosque del Sendero</b></td>
</tr>
<tr>
<td><img src="docs/capturas/pantano_garza.jpg" alt="Nido de la Garza de Añil en el pantano"><br><b>Pantano de las Lentes</b></td>
<td><img src="docs/capturas/selva_templo.jpg" alt="Templo con murales que chorrean tinta"><br><b>Selva Tinta</b></td>
</tr>
<tr>
<td><img src="docs/capturas/montes_maquina.jpg" alt="Máquina de engranajes entre rocas de pizarra"><br><b>Montes de Pizarra</b></td>
<td><img src="docs/capturas/sal_archivo.jpg" alt="Torre del archivo de los búhos, rodeada de sal"><br><b>Acantilados de Sal</b></td>
</tr>
<tr>
<td><img src="docs/capturas/lago_ciudad.jpg" alt="Estela de la Ciudad Antigua entre plantas"><br><b>Lago Espejo</b></td>
<td><img src="docs/capturas/crater_corazon.jpg" alt="El Corazón Dormido entre columnas de basalto"><br><b>Cráter Dormido</b></td>
</tr>
</table>

<details>
<summary><b>Más lugares de la isla</b></summary>

<table>
<tr>
<td width="50%"><img src="docs/capturas/lugar_poza.jpg" alt="Poza de agua dulce"><br>Poza de agua dulce</td>
<td width="50%"><img src="docs/capturas/lugar_flores_voz.jpg" alt="Flores que brillan con la voz"><br>Flores que brillan con la voz</td>
</tr>
<tr>
<td width="50%"><img src="docs/capturas/pantano_sapo.jpg" alt="Sapo Vidriero, en el pantano"><br>Sapo Vidriero, en el pantano</td>
<td width="50%"><img src="docs/capturas/selva_pantera.jpg" alt="Pantera de Tinta, en la selva"><br>Pantera de Tinta, en la selva</td>
</tr>
<tr>
<td width="50%"><img src="docs/capturas/selva_lluvia.jpg" alt="Lluvia que cae hacia arriba"><br>Lluvia que cae hacia arriba</td>
<td width="50%"><img src="docs/capturas/montes_mina.jpg" alt="Mina de los tejones"><br>Mina de los tejones</td>
</tr>
<tr>
<td width="50%"><img src="docs/capturas/montes_carnero.jpg" alt="Paso del Carnero de Laja"><br>Paso del Carnero de Laja</td>
<td width="50%"><img src="docs/capturas/lago_centinela.jpg" alt="El Centinela, en el lago"><br>El Centinela, en el lago</td>
</tr>
<tr>
<td width="50%"><img src="docs/capturas/sal_cangrejo.jpg" alt="Cangrejo de Sal"><br>Cangrejo de Sal</td>
<td width="50%"><img src="docs/capturas/crater_puerta.jpg" alt="Camino a la Puerta del Cráter"><br>Camino a la Puerta del Cráter</td>
</tr>
</table>

</details>

Las regiones y los fenómenos principales vienen del documento de diseño. Qué abre cada región es una propuesta.

## Jefes y minijefes

Hoy respiran, miran a Malva y se apartan o se esconden si ella se acerca. Las peleas todavía no están hechas.

<table>
<tr>
<td width="25%" valign="top"><img src="docs/jefes/jabali.jpg" alt="Jabalí de Musgo"><br><b>Jabalí de Musgo</b><br>Minijefe del bosque. Duerme en el puente y se mueve por comida.</td>
<td width="25%" valign="top"><img src="docs/jefes/garza.jpg" alt="Garza de Añil"><br><b>Garza de Añil</b><br>Jefa del pantano. Sus plumas destiñen azul, igual que el pelo de Malva destiñe morado.</td>
<td width="25%" valign="top"><img src="docs/jefes/sapo.jpg" alt="Sapo Vidriero"><br><b>Sapo Vidriero *</b><br>Minijefe del pantano. Sopla burbujas de vidrio.</td>
<td width="25%" valign="top"><img src="docs/jefes/pantera.jpg" alt="Pantera de Tinta"><br><b>Pantera de Tinta *</b><br>Jefa de la selva. Se esconde dentro de las manchas.</td>
</tr>
<tr>
<td valign="top"><img src="docs/jefes/carnero.jpg" alt="Carnero de Laja"><br><b>Carnero de Laja *</b><br>Minijefe de los montes. Tiene cuernos de pizarra.</td>
<td valign="top"><img src="docs/jefes/centinela.jpg" alt="El Centinela"><br><b>El Centinela *</b><br>Jefe del lago. Sigue cuidando una ciudad vacía.</td>
<td valign="top"><img src="docs/jefes/cangrejo.jpg" alt="Cangrejo de Sal"><br><b>Cangrejo de Sal *</b><br>Minijefe de los acantilados. Parece una roca hasta que levanta una pinza.</td>
<td valign="top"><img src="docs/jefes/corazon.jpg" alt="El Corazón Dormido"><br><b>El Corazón Dormido *</b><br>Jefe final. Late debajo del cráter.</td>
</tr>
</table>

\* Propuesta sin confirmar. El documento de diseño solo define al Jabalí de Musgo y a la Garza de Añil. Todos los dibujos de jefes son provisionales.

## Materiales y taller

| | Material | Dónde se encuentra | Herramienta |
|---|---|---|---|
| <img src="textures/materiales/rama.png" width="44" alt=""> | Rama | En el suelo, sobre todo cerca del naufragio | A mano |
| <img src="textures/materiales/piedra.png" width="44" alt=""> | Piedra | En el suelo, junto a las rocas grandes | A mano |
| <img src="textures/materiales/fibra.png" width="44" alt=""> | Fibra | Helechos, matas y espigas | A mano |
| <img src="textures/materiales/concha.png" width="44" alt=""> | Concha | En la arena de la playa | A mano |
| <img src="textures/materiales/tela.png" width="44" alt=""> | Tela | Restos del naufragio. Hay poca y no vuelve a salir | A mano |
| <img src="textures/materiales/baya.png" width="44" alt=""> | Bayas | Arbustos bajos, cerca del agua y del sendero. Quitan el hambre | A mano |
| <img src="textures/materiales/hoja_ancha.png" width="44" alt=""> | Hoja ancha | Palmas y cocoteros | Cuchillo |
| <img src="textures/materiales/resina.png" width="44" alt=""> | Resina | Troncos de los árboles | Cuchillo |
| <img src="textures/materiales/gota_luz.png" width="44" alt=""> | Gota de luz | Plantas que brillan | Cuchillo |
| <img src="textures/materiales/coco.png" width="44" alt=""> | Coco | Al pie de los cocoteros. Quita el hambre y la sed | Cuchillo |
| <img src="textures/materiales/cuarzo.png" width="44" alt=""> | Cuarzo | Rocas grandes y rocas de sal | Pico |

Las plantas vuelven a dar material a los 5 minutos.

| | Objeto | Receta | Para qué sirve |
|---|---|---|---|
| <img src="textures/materiales/mesa.png" width="44" alt=""> | Mesa de trabajo | 4 ramas, 2 piedras, 2 fibras | Permite fabricar lo demás |
| <img src="textures/materiales/cuchillo.png" width="44" alt=""> | Cuchillo de piedra | 1 rama, 1 piedra, 2 fibras | Corta hoja ancha, resina y gotas de luz |
| <img src="textures/materiales/pico.png" width="44" alt=""> | Pico | 2 ramas, 2 piedras, 2 fibras | Saca cuarzo y abre los montes |
| <img src="textures/materiales/bolso.png" width="44" alt=""> | Bolso grande | 3 telas, 4 fibras | Lleva 20 de cada cosa, en vez de 10 |
| <img src="textures/materiales/suelas.png" width="44" alt=""> | Suelas | 2 hojas anchas, 2 resinas, 1 fibra | Malva corre un 10 % más rápido y puede pisar la sal |
| <img src="textures/materiales/farol.png" width="44" alt=""> | Farol | 1 concha, 2 gotas de luz, 1 fibra | Pinta y descubre desde más lejos, y cruza la niebla |
| <img src="textures/materiales/lupa.png" width="44" alt=""> | Lupa | 1 cuarzo, 1 rama, 1 resina | Muestra materiales en el minimapa y lee los círculos |

Los materiales y las recetas son una propuesta. Se cambian en [datos/materiales.json](datos/materiales.json), sin tocar código.

## La Aldea de los Zorros y su idioma

<table>
<tr>
<td width="50%"><img src="docs/capturas/aldea_dia.jpg" alt="La plaza de la aldea de día, con pozo, puesto y banderines"></td>
<td width="50%"><img src="docs/capturas/aldea_noche.jpg" alt="La plaza de noche, con faroles encendidos"></td>
</tr>
</table>

Comino ofrece tres cambios por día, Enebro marca rumores en el mapa y Abuela Salvia tiene un encargo. De noche se encienden los faroles y las ventanas.

Las palabras del idioma se ven como garabatos hasta que Malva las aprende. Desde entonces se leen en las conversaciones y quedan anotadas en la agenda.

| Se dice | Significa |
|---|---|
| yip-ra | hola |
| oru | amigo |
| ñam-ka | comida |
| grrek | peligro |
| mirra | gracias |
| tavú | casa |

![Conversación con Abuela Salvia: una palabra todavía se ve como garabato](docs/capturas/dialogo.jpg)

## La agenda de campo

Es el mapa, el inventario, el taller y el diario de Malva. Mientras está abierta, ella lee al lado del libro.

![Primer pliego: la isla completa y la zona actual](docs/capturas/agenda_mapa.jpg)

<table>
<tr>
<td width="50%"><img src="docs/capturas/agenda_materiales.jpg" alt="Pliego de materiales"><br><b>Materiales.</b> A lápiz hasta encontrarlos, y después a color.</td>
<td width="50%"><img src="docs/capturas/agenda_taller.jpg" alt="Pliego del taller"><br><b>Taller.</b> Recetas y lo que falta para cada una.</td>
</tr>
<tr>
<td><img src="docs/capturas/agenda_zorros.jpg" alt="Pliego de los zorros"><br><b>Zorros.</b> Palabras aprendidas y vecinos conocidos.</td>
<td><img src="docs/capturas/agenda_especies.jpg" alt="Pliego de especies"><br><b>Especies.</b> Lo visto y lo que falta por descubrir.</td>
</tr>
</table>

En el mapa, lo explorado queda pintado y lo demás se ve solo a lápiz. Cada lugar está oculto, es un rumor o está descubierto.

## Arte

El juego debe verse como un cuaderno de campo pintado a mano. Esta imagen es la meta visual:

![Escena de referencia: Malva, Lentejo y un zorro en un sendero, vistos desde arriba](diseno/escena-camara-alta.jpg)

- **Tinta suelta:** líneas finas en sepia que no cierran del todo.
- **Color que se sale:** la mancha de acuarela no calza con el contorno.
- **Papel visible:** lo que tiene más luz queda casi sin pintar.
- **Bordes que se desvanecen:** la escena termina en manchas sobre papel blanco, nunca en negro.
- **Un solo color saturado:** el morado de Malva.
- **Movimiento vivo:** nada se mueve en línea recta ni a velocidad fija, y los pies siempre apoyan en el suelo.

| Uso | Color | Hex |
|---|---|---|
| Papel | Blanco cálido | `#F5F1E8` |
| Tinta | Sepia oscuro | `#2B2622` |
| Vegetación | Verde oliva | `#8A9A5B` |
| Tierra y caminos | Ocre | `#C8A86B` |
| Rocas y ruinas | Gris azulado | `#8E9BA8` |
| Madera y techos | Siena tostada | `#8B5A3C` |
| Agua, cielo y sombra profunda | Azul ultramar | `#3F5BA9` |
| Acento de Malva | Morado | `#7B4FA0` |

## Cómo está hecho

- **Motor:** Godot 4.7 con el renderizador Compatibility, pensando en una posible versión para celular.
- **Código:** GDScript para el juego, shaders propios para la acuarela y Python para generar dibujos, terreno y sonido.
- **Pintura del mundo:** una máscara guarda el color, que se destiñe, y otra recuerda lo explorado. El pincel estampa pinceladas en celdas de 8 m.
- **Carga:** el mundo aparece en tramos de 16 m alrededor de Malva.
- **Personajes:** son dibujos planos en un mundo 3D. Malva tiene 8 direcciones, con 8 cuadros quieta, 12 al caminar y 8 al correr.

### Carpetas

| Carpeta | Contenido |
|---|---|
| `scripts/` | Código del juego. El mundo se arma en `main.gd` y la historia en `historia.gd` |
| `shaders/` | Acuarela, tinta, sombras, noche, clima y minimapa |
| `datos/` | Lugares, materiales, recetas, habilidades y diálogos |
| `arte/` | Arte pintado. Reemplaza a los dibujos hechos por código |
| `textures/` | Dibujos que usa el juego, generados en su mayoría por `tools/` |
| `audio/`, `fonts/` | Música, efectos y letras |
| `tools/` | Programas de Python que generan dibujos, terreno y audio |
| `entrada/` | Tiras originales de Malva y las piezas con que se arman sus gestos |
| `diseno/` | Hojas de personaje, escena de referencia y mapa |
| `docs/` | Imágenes de este documento |

### Cambiar cosas sin programar

- **Diálogos:** [datos/dialogos.json](datos/dialogos.json)
- **Materiales y recetas:** [datos/materiales.json](datos/materiales.json)
- **Lugares, caminos y qué abre cada región:** [datos/isla_lugares.json](datos/isla_lugares.json)

Después de mover un lugar hay que volver a generar el mapa. Las herramientas necesitan Python 3, numpy y Pillow:

```bash
python3 -m venv .venv
.venv/bin/pip install numpy pillow
.venv/bin/python tools/gen_isla.py
.venv/bin/python tools/gen_terreno.py
```

Al exportar el juego, agrega `*.json` al filtro de archivos que no son recursos.

### Más documentación

- [LEEME.md](LEEME.md): manual técnico, archivo por archivo.
- [arte/LEEME.md](arte/LEEME.md): dónde va cada dibujo nuevo.
- [ANIMACIONES_PENDIENTES.md](ANIMACIONES_PENDIENTES.md): animaciones que faltan, por personaje.
- [PROMPTS_GEMINI.md](PROMPTS_GEMINI.md) y [PROMPTS_MALVA_LISTOS.md](PROMPTS_MALVA_LISTOS.md): textos para pedir el arte a Gemini.

## Estado y próximos pasos

**Ya funciona**

- [x] Menú, cinemáticas, tutorial y primera noche
- [x] Mundo que se pinta, isla completa y regiones que se abren
- [x] Recolección, taller, hambre, sed, día, noche y clima
- [x] Lentejo, el camino a la aldea y la Aldea de los Zorros
- [x] Pincel, Borrones, vida, aliento y árbol de habilidades
- [x] Malva con poncho y pelo suelto después de «Unos meses después», también en la ficha, los diálogos y el menú
- [x] Agenda, minimapa y guardado automático
- [x] Teclado, mando y pantalla táctil

**Falta**

- [ ] Peleas con jefes y minijefes
- [ ] Arte definitivo de zorros, jefes, Borrones y lugares, de los golpes de Malva y de sus hojas con poncho
- [ ] Vida propia en la mina de los tejones y el archivo de los búhos
- [ ] Invernadero, laboratorio y baliza en la base
- [ ] Lentes nuevos para Lentejo
- [ ] El final
- [ ] Confirmar el título, los nombres y los jefes propuestos

El modo cooperativo del planteamiento original quedó fuera. El juego es para una persona.

## Créditos y licencias

- **Idea, historia y dirección de arte:** Brax ([@Brax05](https://github.com/Brax05)).
- **Hojas de personaje, escena de referencia y tiras de Malva:** generadas con Gemini. Las tiras se redibujan en tinta y acuarela con un programa de `tools/`.
- **Dibujos provisionales, música y efectos:** generados por código con los programas de `tools/`.
- **Letras:** Amatic SC y Caveat, con licencia [SIL Open Font License](fonts/OFL.txt).

El proyecto todavía no tiene una licencia de uso. Mientras no se elija una, todos los derechos quedan reservados.
