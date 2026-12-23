extends Node
# La historia, paso a paso: cinematica, tutorial, primera noche, "Unos meses despues" y el encuentro con Lentejo.
# Cada paso avanza solo cuando el jugador lo hace. "libre" = sin pasos (pruebas con --sinmenu).

const PASOS := ["camina", "corre", "maleta", "agenda", "junta", "agua", "flores", "fogata", "refugio", "noche", "duerme", "meses", "cuchillo", "ruina", "pincel", "borrones", "puente", "vigia", "aldea", "libre"]
# cada obra se arma por partes: que hace, que gasta. La ultima de la fogata se hace manteniendo el boton.
const PARTES := {
	"fogata": [
		{"verbo": "Despejar", "nombre": "el suelo", "tarea": "Despeja el suelo del claro", "con": {}},
		{"verbo": "Poner", "nombre": "las piedras", "tarea": "Pon piedras en círculo", "con": {"piedra": 3}},
		{"verbo": "Cruzar", "nombre": "las ramas", "tarea": "Cruza las ramas", "con": {"rama": 4}},
		{"verbo": "Frotar", "nombre": "", "tarea": "Frota hasta que prenda", "con": {}, "manten": true}],
	"refugio": [
		{"verbo": "Clavar", "nombre": "dos palos", "tarea": "Clava dos palos", "con": {"rama": 2}},
		{"verbo": "Amarrar", "nombre": "el travesaño", "tarea": "Cruza una rama y amárrala", "con": {"rama": 2, "fibra": 2}},
		{"verbo": "Tender", "nombre": "la vela", "tarea": "Tiende la tela de la vela", "con": {"tela": 1}},
		{"verbo": "Hacer", "nombre": "la cama", "tarea": "Haz la cama de hojas", "con": {"rama": 2, "fibra": 2}}],
}
const PIDE := {"rama": 4, "piedra": 3, "fibra": 4, "tela": 1}

var main: Node
var paso := "libre"
var con_libreta := true
var dichos := {}                  # pensamientos que se dicen una sola vez
var andado := 0.0
var corrido := 0.0
var t := 0.0                      # segundos en este paso
var bebio := false
var comio := false
var flores_n := 0
var clima_visto := ""
var b_saltar: Button
var marca := Vector3.INF          # a donde apunta la mano de tinta

func preparar(m: Node, ui: CanvasLayer) -> void:
	main = m
	main.dialogos.hecho.connect(_hecho)
	main.necesidades.bebio.connect(func() -> void: bebio = true)
	main.necesidades.comio.connect(func(_i: String) -> void: comio = true)
	main.bolso.fabricado.connect(func(id: String) -> void:
		if id == "cuchillo" and paso == "cuchillo":
			main.dialogos.pensar("cuchillo")
			ir("ruina"))
	main.lugares.descubierto.connect(func(l: Dictionary) -> void:
		una_vez("lugar_" + l.id)
		una_vez("lugar_" + l.id + "_2"))
	main.playa.enc.encendida.connect(func() -> void: _lista("fogata"))
	b_saltar = Button.new()
	b_saltar.text = "Saltar tutorial"
	b_saltar.flat = true
	b_saltar.focus_mode = Control.FOCUS_NONE
	b_saltar.position = Vector2(18, 142)
	b_saltar.add_theme_font_override("font", load("res://fonts/AmaticSC-Bold.ttf"))
	b_saltar.add_theme_font_size_override("font_size", 27)
	for c: String in ["font_color", "font_hover_color", "font_pressed_color"]:
		b_saltar.add_theme_color_override(c, Color("2b2520", 0.8) if c == "font_color" else Color("7b4fa0"))
	b_saltar.add_theme_color_override("font_outline_color", Color("f5f1e8"))
	b_saltar.add_theme_constant_override("outline_size", 9)
	b_saltar.pressed.connect(func() -> void: main.dialogos.charla("saltar_tutorial"))
	b_saltar.visible = false
	ui.add_child(b_saltar)

func numero(p := "") -> int:
	return PASOS.find(p if p != "" else paso)

func en_tutorial() -> bool:
	return numero() < numero("meses")

func una_vez(id: String) -> void:
	if not dichos.has(id) and main.dialogos.datos.pensamientos.has(id):
		dichos[id] = true
		main.dialogos.pensar(id)

# ---------- comienzo ----------
func nueva_partida() -> void:
	con_libreta = false
	main.combate.tiene = false
	paso = "camina"
	main.necesidades.visibles = false
	main.necesidades.con_ficha = false
	main.player.position = main.INICIO
	main.vestir_malva(false)
	main.poner_orilla(true)
	main.cine.jugar("viaje", _despertar)

func _despertar() -> void:
	main.en_escena = true
	main.cielo.poner_hora(0.05)
	main.cielo.cambiar("despejado", 200.0)
	main.llevar_a(main.INICIO)
	main.view_index = 1           # de cerca mientras despierta; al ponerse de pie la vista se abre (_mostrar_paso)
	main._apply_view(true)
	main.gestos.hacer(main.gestos.TIRADA)
	main.music.volume_db = -40.0
	main.music.play()
	create_tween().tween_property(main.music, "volume_db", -13.0, 4.0)
	# la pagina se abre sobre el naufragio y la vista baja, despacio, hasta ella
	var barco := {"p": main.playa.NAUFRAGIO + Vector3(-2.2, 0, -1.6), "lejos": Vector2(44.0, 20.0)}
	main.enfoque = barco
	main._place_camera(1.0)
	await main.cine.abrir(2.4)
	await get_tree().create_timer(1.0).timeout
	var cerca := {"p": main.INICIO + Vector3(0, 0, -2.0), "lejos": Vector2(main.cam_pitch, main.cam_dist)}
	var tw := create_tween()
	tw.tween_method(func(k: float) -> void:
		main.enfoque = {"p": barco.p.lerp(cerca.p, k), "lejos": barco.lejos.lerp(cerca.lejos, k)}, 0.0, 1.0, 3.8).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	await tw.finished
	main.enfoque = {}
	await get_tree().create_timer(0.5).timeout
	main.dialogos.aunque_escena = true           # habla mientras se levanta
	for p: String in ["despierta_1", "despierta_2", "despierta_3"]:
		main.dialogos.pensar(p)
	main.gestos.hacer(main.gestos.VOLVER, Vector3.INF, true, func() -> void:
		main.en_escena = false
		main.dialogos.aunque_escena = false
		for p: String in ["despierta_4", "despierta_5", "despierta_6"]:
			main.dialogos.pensar(p)
		ir("camina")
		await get_tree().create_timer(2.0).timeout
		main.poner_orilla(false))                # esa hoja no se vuelve a usar

# deja todo como si el tutorial ya se hubiera jugado
func sin_tutorial(nuevo := "libre") -> void:
	con_libreta = true
	main.necesidades.visibles = true
	main.necesidades.con_ficha = true
	main.playa.construir("fogata", true)
	main.playa.construir("refugio", true)
	paso = nuevo
	main.combate.tiene = nuevo == "libre"        # las pruebas empiezan con pincel
	main.enemigos.mostrar_altar()
	marca = Vector3.INF
	_mostrar_paso()

func ir(p: String) -> void:
	paso = p
	t = 0.0
	marca = Vector3.INF
	_mostrar_paso()
	main.partida.pronto()
	if p == "corre":
		main.necesidades.con_ficha = true     # su cara, la vida y el aliento: lo que se gasta al correr
	match p:
		"junta":
			main.dialogos.pensar("junta")
			main._apply_view()
		"agua":
			main.dialogos.pensar("agua_1")
			main.necesidades.visibles = true
			main.necesidades.hambre = 0.36
			main.necesidades.sed = 0.24
			bebio = false
			comio = false
		"fogata": main.dialogos.pensar("fogata_1")
		"noche":
			main.dialogos.pensar("noche_1")
		"meses": _meses()
		"borrones":
			probada = false
			main.enemigos.empezar_prueba()

# lo que cambia en el mundo con cada paso (tambien al cargar)
func _mostrar_paso() -> void:
	var tuto := en_tutorial()
	b_saltar.visible = tuto
	main.controles.sin_agenda = not con_libreta
	main.view_index = 0
	main._apply_view()
	main.vestir_malva(numero() > numero("meses"))       # pasan los meses y ya no es la misma ropa
	var p: RefCounted = main.playa
	p.silueta("fogata", paso == "fogata")
	p.silueta("refugio", paso == "refugio")
	var r: Node = main.recoleccion
	r.quitar_accion("maleta")
	r.quitar_accion("obra")
	match paso:
		"maleta":
			r.accion({"id": "maleta", "p": p.MALETA, "r": 1.7, "alto": 1.0, "verbo": "Revisar", "nombre": "la maleta", "hacer": func() -> void:
				main.gestos.hacer(main.gestos.TOMAR, p.MALETA, true, func() -> void: main.dialogos.charla("maleta"))})
		"fogata", "refugio":
			var id := paso
			var parte: Dictionary = PARTES[id][mini(p.obra.get(id, 0), 3)]
			r.accion({"id": "obra", "p": p.SITIO[id] + Vector3(0, 0, 0.8), "r": 2.4, "alto": 1.2, "marca": p.SITIO[id] + Vector3(0, 0, -2.2 if id == "fogata" else -0.2), "verbo": parte.verbo, "nombre": parte.nombre,
				"aviso": func() -> String: return _falta(parte.con), "hacer": func() -> void: _armar(id)})
	main.aldea.mostrar()
	main.lentejo_n.poner("no" if numero() < numero("cuchillo") else "estela" if numero() <= numero("ruina") else "hombro" if paso != "libre" else main.lentejo_n.donde)
	if paso in ["cuchillo", "ruina"]:
		r.accion({"id": "lentejo", "p": main.RUIN_POS + Vector3(0, 0, 1.0), "r": 2.4, "alto": 3.4, "verbo": "Hablar", "nombre": "¿un caracol?", "hacer": _hablar_lentejo})
	else:
		r.quitar_accion("lentejo")

func _falta(c: Dictionary) -> String:
	var l := PackedStringArray()
	for m: String in c:
		var n: int = c[m] - main.bolso.cuantos(m)
		if n > 0:
			l.append("%d %s" % [n, _plural(m, n)])
	return "" if l.is_empty() else "Me falta: " + ", ".join(l)

func _plural(m: String, n: int) -> String:
	var s: String = String(main.bolso.por_id[m].nombre).to_lower()
	return s if n == 1 or s.ends_with("s") else {"gota de luz": "gotas de luz", "hoja ancha": "hojas anchas"}.get(s, s + "s")

# ---------- que toca hacer ----------
func tarea() -> String:
	var tactil: bool = main.controles.tactil
	var usar := "el botón" if tactil else "A" if main.controles.con_mando else "E"
	match paso:
		"camina": return "Camina: apoya el pulgar a la izquierda" if tactil else "Camina: WASD o las flechas"
		"corre": return "Corre: empuja hasta el borde" if tactil else "Corre: mantén Shift"
		"maleta": return "Revisa tu maleta (%s)" % usar
		"agenda": return "Abre tu libreta (%s)" % ("botón Agenda" if tactil else "Tab") if not main.agenda.is_open else ""
		"junta": return "Junta  " + _cuenta(PIDE)
		"agua":
			if not bebio:
				return "Busca agua al norte, junto al bosque" if main.player.position.distance_to(main.playa.POZA) > 14.0 else "Bebe de la poza"
			if not main.necesidades.lleva_comida():
				return "Junta bayas de un arbusto, junto a la poza"
			return "Come una baya: toca la manzana" if tactil else "Come una baya: pulsa %s" % main.necesidades.tecla()
		"flores": return "Mira las flores que brillan"
		"fogata", "refugio":
			var n: int = main.playa.obra.get(paso, 0)
			var parte: Dictionary = PARTES[paso][mini(n, 3)]
			var s := "%s, %d de 4:  %s" % ["Fogata" if paso == "fogata" else "Refugio", n + 1, parte.tarea]
			if parte.has("manten"):
				return s + " (mantén %s)" % usar
			return s if parte.con.is_empty() else s + "  (%s)" % _cuenta(parte.con)
		"noche": return "Siéntate junto al fuego"
		"duerme": return "Duerme en el refugio"
		"cuchillo": return "Fabrica un cuchillo en la mesa"
		"ruina": return "Llega a la ruina del norte" if main.player.position.distance_to(main.RUIN_POS) > 9.0 else "Saca al caracol de la lluvia"
		"pincel": return "Mira qué hay en el tintero de piedra, junto a la ruina"
		"borrones":
			if main.player.position.distance_to(main.enemigos.ALTAR) > 13.0:
				return "Vuelve al tintero de piedra"
			var pinta := "botón Pintar" if tactil else "RB" if main.controles.con_mando else "J o clic"
			var rueda := "botón Rodar" if tactil else "LB" if main.controles.con_mando else "K o clic derecho"
			return "Pinta a los Borrones  %d/3:  %s.  Esquiva: %s" % [3 - int(main.enemigos.prueba.get("quedan", 0)), pinta, rueda]
		"puente", "vigia", "aldea": return main.aldea.tarea(paso)
	return main.regiones.tarea() if dichos.has("encargo") else main.lugares.tarea()

func _cuenta(c: Dictionary) -> String:
	var l := PackedStringArray()
	for m: String in c:
		l.append("%s %d/%d" % [_plural(m, 2), mini(main.bolso.cuantos(m), c[m]), c[m]])
	return " · ".join(l)

# a donde apunta el minimapa
func meta() -> String:
	return {"maleta": "naufragio", "junta": "naufragio", "agua": "poza", "flores": "poza", "fogata": "base", "refugio": "base", "noche": "base", "duerme": "base", "cuchillo": "base", "ruina": "ruina_lentejo", "pincel": "ruina_lentejo", "borrones": "ruina_lentejo", "puente": "puente_jabali", "vigia": "vigia", "aldea": "aldea_zorros"}.get(paso, "")

# ---------- en vivo ----------
func avanzar(delta: float) -> void:
	b_saltar.position.y = main.tarea.position.y + 38.0       # debajo de lo que toca hacer
	b_saltar.visible = en_tutorial() and not main.in_menu and not main.en_escena and not main.agenda.is_open
	if main.in_menu or main.en_escena:
		return
	t += delta
	var yo: Vector3 = main.player.position
	var v: float = main.vel.length()
	match paso:
		"camina":
			andado += v * delta
			if andado > 5.0:
				main.dialogos.pensar("corre")
				ir("corre")
		"corre":
			corrido += v * delta if v > 3.2 else 0.0
			if corrido > 7.0:
				ir("maleta")
		"maleta":
			marca = main.playa.MALETA
			if yo.distance_to(main.playa.MALETA) < 7.0:
				una_vez("maleta_cerca")
		"agenda":
			if main.agenda.is_open:
				dichos["abrio"] = true
			elif dichos.has("abrio"):
				ir("junta")
		"junta":
			if PIDE.keys().all(func(m: String) -> bool: return main.bolso.cuantos(m) >= PIDE[m]):
				main.dialogos.pensar("junta_lista")
				ir("agua")
		"agua":
			if yo.distance_to(main.playa.POZA) < 11.0:
				una_vez("agua_2")
			if bebio and not comio:
				una_vez("agua_3")
				marca = Vector3.INF if main.necesidades.lleva_comida() else main.playa.POZA + Vector3(5.3, 0, 1.0)
			if bebio and comio:
				ir("flores")
		"flores": _flores(yo)
		"fogata", "refugio":
			marca = main.playa.SITIO[paso]
		"noche":
			# la tarde se apura para que llegue la primera noche
			var c: Node = main.cielo
			if c.hora < c.ANOCHECE + 0.03:
				c.hora += delta * (0.030 if c.hora < c.ATARDECE else 0.011)
			marca = main.playa.SITIO.fogata
			if main.gestos.actual() == "calentar":
				marca = Vector3.INF
				una_vez("noche_2")
				una_vez("noche_3")
				if dichos.has("noche_3") and not main.dialogos.pensando() and c.hora > c.ANOCHECE - 0.03:
					ir("duerme")
		"duerme":
			marca = main.playa.SITIO.refugio
			if main.cielo.hora < 0.5:
				main.cielo.poner_hora(main.cielo.ANOCHECE + 0.02)
		"ruina":
			var d := yo.distance_to(main.RUIN_POS)
			if d < 42.0 and main.cielo.clima != "lluvia":
				main.cielo.cambiar("lluvia", 0.0)
			if d < 11.0:
				una_vez("lluvia_ruina")
				marca = main.RUIN_POS + Vector3(0, 0, 1.0)
		"pincel":
			marca = main.enemigos.ALTAR + Vector3(0, 0, 0.6)
		"borrones":
			marca = main.enemigos.ALTAR if yo.distance_to(main.enemigos.ALTAR) > 13.0 else Vector3.INF
			if not probada and main.enemigos.prueba.is_empty() and t > 4.0 and not main.dialogos.activa:      # al cargar una partida
				t = 0.0
				main.enemigos.empezar_prueba()
	if numero() >= numero("puente"):
		main.aldea.avanzar(paso)
	if not en_tutorial():
		if main.cielo.clima != clima_visto:
			clima_visto = main.cielo.clima
			una_vez("clima_" + clima_visto)
		if main.cielo.noche > 0.5:
			una_vez("noche_fuera")

func _flores(yo: Vector3) -> void:
	var f: Vector3 = main.playa.FLORCITAS
	marca = f
	if flores_n == 0 and yo.distance_to(f) < 4.5:
		flores_n = 1
		t = 0.0
		for p: String in ["flores_1", "flores_2", "flores_3", "flores_5", "flores_4"]:
			main.dialogos.pensar(p)
	if flores_n > 0:
		marca = Vector3.INF
		# se encienden mientras ella habla
		main.playa.voz(main.dialogos.t_queda > 0.4 and main.dialogos.t_letras < main.dialogos.t_texto.get_total_character_count() + 12)
		if t > 2.0 and not main.dialogos.pensando():
			main.playa.voz(false)
			main.lugares.por_id.flores_voz.estado = "rumor"
			main._sfx("mapa_pinta")
			main.playa.interrogar()
			ir("fogata")

func _armar(id: String) -> void:
	var n: int = main.playa.obra.get(id, 0)
	var parte: Dictionary = PARTES[id][n]
	if parte.has("manten"):
		main.playa.frotar()
		return
	for m: String in parte.con:
		main.bolso.tiene[m] = main.bolso.cuantos(m) - parte.con[m]
	main.bolso.cambio.emit()
	await main.playa.hacer_parte(id)
	if n < 3:
		main.dialogos.pensar("obra_%s_%d" % [id, n + 1])
		_mostrar_paso()
		main.partida.pronto()
	else:
		_lista(id)

func _lista(id: String) -> void:
	main.playa.construir(id)
	main.dialogos.pensar(id + "_2")
	ir("refugio" if id == "fogata" else "noche")

# al dormir la primera noche, en vez de amanecer pasan unos meses
func duerme() -> bool:
	if paso != "duerme":
		return false
	_a_dormir()
	return true

func _a_dormir() -> void:
	await main.playa.acostarse()
	await get_tree().create_timer(1.6).timeout       # un rato para verla dormida
	if paso == "duerme":
		ir("meses")

func _meses() -> void:
	con_libreta = true
	main.necesidades.visibles = true
	main.necesidades.con_ficha = true
	main.en_escena = true
	await main.fundir(1.0, 0.9, Color("f5f1e8"))
	main.cine.jugar("meses", _despues)
	main.fundir(0.0, 0.5)

func _despues() -> void:
	main.playa.afuera()
	main.playa.enc.cortar()
	main.gestos.cola.clear()
	main.gestos.traba = false
	main.playa.construir("fogata", true)
	main.playa.construir("refugio", true)
	if not main.bolso.hecho.has("mesa"):
		main.bolso.hecho["mesa"] = true
		main._al_fabricar("mesa")
		main.bolso.cambio.emit()
	for l: String in ["naufragio", "base", "poza"]:
		main.lugares.por_id[l].estado = "descubierto"
	main.cielo.dias += 118
	main.cielo.poner_hora(0.09)
	main.cielo.cambiar("despejado", 200.0)
	main.cielo.ya()
	main.necesidades.hambre = 0.85
	main.necesidades.sed = 0.85
	main.playa.prender(true)
	main.face_yaw = 0.0
	main.llevar_a(main.playa.BASE + Vector3(2.6, 0, 1.6))
	main.en_escena = true
	ir("cuchillo")
	if not main.music.playing:
		main.music.play()
	main.music.volume_db = -13.0
	await main.cine.abrir(2.0)
	main.en_escena = false
	main.dialogos.pensar("meses_1")

func _hablar_lentejo() -> void:
	main.enfoque = {"p": main.RUIN_POS + Vector3(0.2, 0, 0.0), "lejos": Vector2(53.0, 18.5)}
	main.dialogos.charla("lentejo", func() -> void:
		main.enfoque = {}
		main.cielo.cambiar("lluvia", 25.0)
		una_vez("lentejo_lee")
		if main.combate.tiene:
			ir("puente")
		else:
			main.dialogos.pensar("pincel_1")
			ir("pincel"))

# recien toma el pincel del tintero
func con_pincel() -> void:
	main.dialogos.pensar("pincel_2")
	main.partida.pronto()
	if paso == "pincel":
		main.dialogos.pensar("pincel_3")
		ir("borrones")
	else:
		main.enemigos.falta = 6.0

var probada := false          # ya pinto a los tres; falta la charla
func prueba_lista() -> void:
	if paso != "borrones" or probada:
		return
	probada = true
	await get_tree().create_timer(0.9).timeout
	main.dialogos.charla("borrones", func() -> void:
		main.habilidades.sumar(2)
		ir("puente"))

func _hecho(n: String) -> void:
	match n:
		"da_libreta":
			con_libreta = true
			main._sfx("tomar")
			main.dialogos.pensar("libreta")
			ir("agenda")
		"saltar":
			main.dialogos.callar()
			ir.call_deferred("meses")      # cuando la charla ya cerro
		"sube_lentejo":
			main._sfx("tomar")
			main.lentejo_n.poner("hombro")
		_:
			if n.begins_with("aprende_"):
				if not main.dialogos.palabras.has(n.substr(8)):
					main.habilidades.sumar(1, false)
				main.dialogos.palabras[n.substr(8)] = true
				main._sfx("mapa_pinta")
				main.recoleccion.flotar("Palabra nueva: %s" % main.dialogos.datos.palabras[n.substr(8)].suena, Color("7b4fa0"))

# ---------- guardado ----------
func estado() -> Dictionary:
	return {"paso": paso, "libreta": con_libreta, "dichos": dichos, "bebio": bebio, "comio": comio, "lentejo": main.lentejo_n.donde, "hecho": main.playa.hechas(), "obra": main.playa.obra}

func poner_estado(d: Dictionary) -> void:
	paso = d.get("paso", "cuchillo")
	if paso not in PASOS:
		paso = "cuchillo"
	if paso == "meses":             # cerro el juego en plena cinematica
		d.hecho = ["fogata", "refugio"]
		d.libreta = true
		paso = "duerme"
	con_libreta = bool(d.get("libreta", true))
	dichos = d.get("dichos", {})
	bebio = bool(d.get("bebio", false))
	comio = bool(d.get("comio", false))
	for id: String in d.get("hecho", ["fogata", "refugio"]):
		main.playa.construir(id, true)
	var a_medias: Dictionary = d.get("obra", {})
	for id: String in ["fogata", "refugio"]:
		main.playa.poner_obra(id, clampi(int(a_medias.get(id, 0)), 0, 3))
	probada = false
	main.lentejo_n.poner(d.get("lentejo", "no"))
	_mostrar_paso()
	main.enemigos.mostrar_altar()
	if not main.combate.tiene and numero() > numero("borrones"):      # partidas de antes del pincel
		una_vez("pincel_rumor")

# partidas de antes de la historia: el tutorial se da por hecho
func vieja() -> void:
	if not main.bolso.hecho.has("mesa"):
		main.bolso.hecho["mesa"] = true
		main._al_fabricar("mesa")
	sin_tutorial("ruina" if main.bolso.hecho.has("cuchillo") else "cuchillo")
