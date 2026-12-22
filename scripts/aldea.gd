extends RefCounted
# El camino y la aldea de los zorros: puente del jabali, zorro guia, puesto de vigia, casas, vecinos, trueques y encargos.
# Lo que se dice esta en datos/dialogos.json. El paso de la historia lo lleva scripts/historia.gd; esto muestra lo que toca.

const PUENTE := Terreno.PUENTE
const ESPERA := Vector3(258.6, 0, 73.4)          # donde el explorador encuentra a Malva
const JABALI_COME := Vector3(255.5, 0, 88.0)      # donde termina, fuera del camino
const BAYAS := [Vector3(264.2, 0, 76.4), Vector3(260.2, 0, 80.4), Vector3(257.4, 0, 85.6)]
const REJA_Z := -104.0
const PUERTA_X := 513.6
const VIGIA := Vector3(513.6, 0, -103.4)
const PLAZA := Vector3(454, 0, -261)
const LIDER := PLAZA + Vector3(0.7, 0, -7.2)
const ENCARGO := {"fibra": 4, "resina": 2}
# lo que cambia el comerciante: [da Malva, cuanto, recibe, cuanto]. Cada dia ofrece tres
const TRUEQUES := [["baya", 3, "tela", 1], ["concha", 2, "cuarzo", 1], ["fibra", 5, "gota_luz", 1], ["piedra", 3, "coco", 1], ["resina", 2, "tela", 1], ["rama", 4, "hoja_ancha", 3]]
const RUMORES := ["mina_tejones", "archivo_buhos", "cangrejo_sal", "cristal_rio", "sapo_vidriero"]
# nombre: [donde, por donde pasea]
const GENTE := {
	"lider": [LIDER, []],
	"comerciante": [PLAZA + Vector3(7.5, 0, 0.3), []],
	"rastreador": [PLAZA + Vector3(-8.2, 0, -0.6), []],
	"vecina": [PLAZA + Vector3(-3, 0, 4), [Vector3(-3, 0, 4), Vector3(-8, 0, 7), Vector3(-3, 0, -2.6), Vector3(3, 0, 5)]],
	"vecino": [PLAZA + Vector3(10, 0, 8), [Vector3(8.5, 0, 9.4), Vector3(3, 0, 10), Vector3(6, 0, 4.5), Vector3(1.5, 0, 14)]],
	"cria": [PLAZA + Vector3(-5, 0, 8), [Vector3(-5, 0, 8), Vector3(2, 0, 7.5), Vector3(-1, 0, 12), Vector3(5, 0, 10.5), Vector3(-8, 0, 2.5)]],
}

var main: Node
var fijos: Node3D
var z := {}                        # zorros por nombre
var jabali: Node3D
var jabali_mi: MeshInstance3D
var jabali_mat: ShaderMaterial
var jabali_ani: Animado
var jabali_tex: Texture2D
var jabali_mov: Texture2D           # su caminata; null si arte/jabali.png viene sin ella
var jabali_fase := 0.0
var jabali_anda := false
var jabali_solido: Array
var jabali_estado := "duerme"      # duerme, despierta, come
var bayas_n := 0
var baya_mi := {}
var puerta: Array                  # el tope que cierra el paso junto al vigia
var puerta_mi: Array = []
var luces: Array = []              # [dibujo, material] de las ventanas de noche
var conocidos := {}                # con quienes hablo: salen en la agenda
var guia_i := 0
var ruta: Array[Vector3] = []
var t := 0.0
var pozo_con_cuerda := false
var ofertas: Array = []

func _init(m: Node) -> void:
	main = m
	for q: Array in [[PLAZA + Vector3(0, 0, -2), 19.0], [PLAZA + Vector3(0, 0, 14), 6.0], [VIGIA, 7.0], [Vector3(259, 0, 80), 9.0], [Vector3(286, 0, 76), 4.0]]:
		main.reserved.append({"p": q[0], "r": q[1]})
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://datos/isla_lugares.json"))
	for c: Dictionary in d.caminos:
		if c.id == "vuelta_lago":
			for q: Array in c.puntos:
				ruta.append(Vector3(q[0] - d.origen[0], 0, q[1] - d.origen[1]))

func _cosa(n: String, p: Vector3, alto: float, topes: Array = [], espejo := false, tipo := "") -> void:
	main.playa._cosa(n, p, alto, topes, espejo, tipo)

func lugares_fijos() -> void:
	fijos = Node3D.new()
	main.add_child(fijos)
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	# ---- puente: el piso acostado y dos barandas
	var mp: ShaderMaterial = main._mat_pintado(main.playa.dibujo("puente")).duplicate()
	mp.set_shader_parameter("tapa", 0.0)
	var piso: MeshInstance3D = main._flat(fijos, PUENTE, Vector2(14.6, 3.9), 0.0, mp)
	piso.position.y = 0.03
	piso.sorting_offset = -22.0
	main.plano_cosas.append([main.playa.dibujo("puente"), "puente", PUENTE + Vector3(0, 0, 2.0), 5.6, false])
	for x: float in [-3.4, 3.4]:
		main._upright(fijos, PUENTE + Vector3(x, 0, -1.72), Vector2(6.8, 1.35), main._mat_pintado(main.playa.dibujo("baranda")))
		main._upright(fijos, PUENTE + Vector3(x, 0, 1.78), Vector2(6.8, 1.35), main._mat_pintado(main.playa.dibujo("baranda")))
	for q: Array in [[-13.0, 8.0], [-17.5, 3.6], [-24.0, -5.0]]:
		main.recoleccion.poner("bayas", fijos, PUENTE + Vector3(q[0], 0, q[1]))
	_hacer_jabali()
	# ---- puesto de vigia: cerco de orilla a orilla, torre y paso
	var x := 469.0
	while x < 576.0:
		if absf(x - PUERTA_X) > 3.0 and Terreno.costa(Vector3(x, 0, REJA_Z)) > 0.2:
			main._upright(fijos, Vector3(x, 0, REJA_Z), Vector2(3.25, 1.34), main._mat_pintado(main.playa.dibujo("cerco")))
		x += 3.05
	main.solidos_fijos.append([Vector2(436, REJA_Z), 0.25, Vector2(PUERTA_X - 1.7, REJA_Z), null])
	main.solidos_fijos.append([Vector2(PUERTA_X + 1.7, REJA_Z), 0.25, Vector2(580, REJA_Z), null])
	puerta = [Vector2(PUERTA_X - 1.7, REJA_Z), 0.25, Vector2(PUERTA_X + 1.7, REJA_Z), null]
	_cosa("torre", VIGIA + Vector3(5.6, 0, -1.6), 8.6, [[-1.3, -0.2, 0.5, 1.3, -0.2]])
	_cosa("letrero", VIGIA + Vector3(-3.4, 0, 1.2), 1.7, [[0, 0, 0.2]])
	_farol(VIGIA + Vector3(3.0, 0, 0.5))
	for e: int in [-1, 1]:
		puerta_mi.append(main._upright(fijos, Vector3(PUERTA_X + e * 0.85, 0, REJA_Z + 0.05), Vector2(1.7, 1.34), main._mat_pintado(main.playa.dibujo("cerco"))))
	# ---- la aldea
	var p := PLAZA
	for q: Array in [[-5.5, 0, 14, 12], [5.5, 1, 14, 12]]:
		main._mancha(fijos, p + Vector3(q[0], 0, q[1]), Vector2(q[2], q[3]), Color("dcc695"), rng)
	_casa(3, p + Vector3(0.0, 0, -10.6), 8.8)
	_casa(1, p + Vector3(-11.0, 0, -6.2), 7.6)
	_casa(2, p + Vector3(11.2, 0, -6.8), 7.8)
	_casa(2, p + Vector3(-13.2, 0, 5.2), 7.4, true)
	_casa(1, p + Vector3(14.0, 0, 6.4), 7.4, true)
	_cosa("pozo", p + Vector3(-0.3, 0, -1.6), 2.7, [[-0.35, -0.35, 0.75, 0.35, -0.35]])
	_cosa("puesto", p + Vector3(7.6, 0, -1.3), 3.1, [[-1.5, -0.2, 0.45, 1.5, -0.2]])
	for e: float in [-5.1, 5.1]:
		main.solidos_fijos.append([Vector2(p.x + e, p.z - 5.6), 0.15, null, null])
	var ci: Texture2D = main.playa.dibujo("cintas")
	main._upright(fijos, p + Vector3(0, 0, -5.6), Vector2(3.5 * ci.get_width() / ci.get_height(), 3.5), main._mat_pintado(ci))
	for q: Array in [[-5.6, -3.4], [4.6, 2.2], [-5.4, 5.4], [6.2, 8.6], [3.5, 14.2]]:
		_farol(p + Vector3(q[0], 0, q[1]))
	for q: Array in [[-4.9, 15.0], [-8.1, 15.2], [-11.3, 14.6], [7.4, 15.2], [10.6, 14.8], [13.8, 14.0]]:
		_cosa("cerco", p + Vector3(q[0], 0, q[1]), 1.34, [[-1.4, 0, 0.2, 1.4, 0]])
	_cosa("letrero", p + Vector3(-2.2, 0, 15.6), 1.7, [[0, 0, 0.2]])
	_cosa("cajas", p + Vector3(10.6, 0, 0.6), 1.5, [[-0.5, -0.2, 0.5, 0.5, -0.2]])
	_cosa("cajas", p + Vector3(-15.8, 0, -3.6), 1.6, [[-0.5, -0.2, 0.5, 0.5, -0.2]], true)
	main.fisica.poner("barril", p + Vector3(-7.4, 0, -4.6))
	main.fisica.poner("barril", p + Vector3(3.6, 0, -9.2))
	main.fisica.poner("cajon", p + Vector3(9.8, 0, 8.2))
	for q: Array in [["heno", -6.6, -10.4, 1.6], ["heno", 5.8, -11.6, 1.5], ["heno", 10.0, 11.0, 1.6], ["heno", -9.0, 9.6, 1.5], ["otono", -18.0, -2.0, 6.4], ["otono", 18.4, -1.0, 6.2], ["florcita", -9.6, 6.6, 0.9], ["florcita", 4.4, -8.6, 0.9],
			["florcita", 10.8, 7.8, 0.9], ["florcita", -8.2, -4.6, 0.8], ["espiga", -17.0, 7.6, 1.9], ["espiga", 17.4, 8.4, 1.9], ["espiga", -4.8, -12.6, 2.0], ["otono", -6.6, -15.0, 6.0], ["otono", 7.4, -15.8, 6.2], ["mata", -3.9, -8.2, 1.0], ["arbusto", 15.6, -5.6, 2.0]]:
		main._pieza(q[0], fijos, p + Vector3(q[1], 0, q[2]), q[3], rng)
	var r: Node = main.recoleccion
	var pz := p + Vector3(-0.3, 0, -1.9)
	r.accion({"id": "beber_pozo", "p": pz, "r": 1.9, "alto": 1.6, "verbo": "Beber", "nombre": "del pozo",
		"aviso": func() -> String: return "" if pozo_con_cuerda else "El balde no tiene cuerda", "hacer": func() -> void: main.necesidades.beber(pz)})
	# beber del rio o del lago, en cualquier orilla
	r.accion({"id": "beber_orilla", "donde": _orilla, "r": 1.6, "alto": 0.3, "verbo": "Beber", "si": func() -> bool: return main.necesidades.sed < 0.85,
		"hacer": func() -> void: main.necesidades.beber(_orilla())})

func _casa(i: int, p: Vector3, alto: float, espejo := false) -> void:
	var tx: Texture2D = main.playa.dibujo("casa_%d" % i)
	var w := alto * tx.get_width() / tx.get_height()
	_cosa("casa_%d" % i, p, alto, [[-w * 0.26, -0.75, 0.8, w * 0.26, -0.75]], espejo, "casa")
	# las ventanas, encima del mismo dibujo, se encienden de noche
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/ventana.gdshader")
	m.set_shader_parameter("tex", main.playa.dibujo("casa_%d_luz" % i))
	var mi: MeshInstance3D = main._upright(fijos, p, Vector2(w * (-1.0 if espejo else 1.0), alto), m, -alto * 0.03 + alto * 0.035)
	mi.position += Vector3(0, 0.02, 0.02)
	mi.visible = false
	luces.append([mi, m])
	_luz(p + Vector3(0, 1.0, 0.8), 4.6, 0.8)

func _farol(p: Vector3) -> void:
	_cosa("farol", p, 2.9, [[-0.1, 0, 0.14]])
	_luz(p + Vector3(0.5, 1.6, 0), 4.2, 0.9)

func _luz(p: Vector3, radio: float, fuerza: float) -> void:
	var l := Node3D.new()
	l.position = p
	l.set_meta("radio", radio)
	l.set_meta("fuerza", fuerza)
	l.add_to_group("luz_noche")
	fijos.add_child(l)

# el punto del agua mas cercano, si Malva esta en la orilla del rio o del lago
func _orilla() -> Vector3:
	var yo: Vector3 = main.player.position
	if yo.z > Terreno.BOSQUE or not Terreno.cerca_del_agua(yo, 1.7):
		return Vector3.INF
	var n := Vector3(Terreno.costa(yo + Vector3(1, 0, 0)) - Terreno.costa(yo - Vector3(1, 0, 0)), 0, Terreno.costa(yo + Vector3(0, 0, 1)) - Terreno.costa(yo - Vector3(0, 0, 1)))
	return yo - n.normalized() * 1.2

# ---------- zorros ----------
func preparar() -> void:
	var zorro: GDScript = load("res://scripts/zorro.gd")
	z.explorador = zorro.new(main, "explorador", ESPERA)
	z.vigia = zorro.new(main, "vigia", VIGIA)
	for q: String in GENTE:
		z[q] = zorro.new(main, q, GENTE[q][0])
		z[q].pasea = (GENTE[q][1] as Array).map(func(v: Vector3) -> Vector3: return PLAZA + v)
	for q: String in z:
		var quien := q
		main.recoleccion.accion({"id": "hablar_" + q, "nodo": z[q].n, "r": 2.1, "alto": 2.0, "verbo": "Hablar", "propio": true,
			"nombre": func() -> String: return main.dialogos.datos.personajes[quien].nombre if conocidos.has(quien) else "la cría" if quien == "cria" else "un zorro",
			"si": func() -> bool: return z[quien].a > 0.6 and z[quien].quieto() or z[quien].a > 0.6 and quien in ["vecina", "vecino", "cria", "explorador"], "hacer": func() -> void: _hablar(quien)})

func _num() -> int:
	return main.historia.numero()

func _en(p: String) -> int:
	return main.historia.numero(p)

func abierta() -> bool:
	return _num() > _en("aldea")

# deja el mundo como corresponde al paso (al cambiar de paso y al cargar)
func mostrar() -> void:
	if z.is_empty():
		return
	var n := _num()
	var con_lentejo := n >= _en("puente")
	z.explorador.mostrar(con_lentejo, true)
	if main.fox != null and con_lentejo:
		main.fox.visible = false
		main.fox_state = "fuera"
	if n > _en("puente"):
		_jabali_listo()
		bayas_n = BAYAS.size()
	else:
		jabali_estado = "duerme"
		if bayas_n >= BAYAS.size():
			bayas_n = 0
		_mover_jabali(PUENTE + Vector3(-0.4, 0, 0.4))
		for i in BAYAS.size():
			_baya(i, i < bayas_n)
	_abrir_paso(n > _en("vigia"))
	if z.vigia.quieto():
		z.vigia.poner(VIGIA + (Vector3(2.5, 0, 0.9) if n > _en("vigia") else Vector3.ZERO))
	pozo_con_cuerda = abierta()
	if n <= _en("puente"):
		z.explorador.poner(ESPERA)
	elif abierta():
		_mudar(z.explorador, PLAZA + Vector3(-4.4, 0, 1.6))
	elif n == _en("aldea"):
		_mudar(z.explorador, PLAZA + Vector3(2.6, 0, 11.6))
	_acciones_jabali()
	if n == _en("vigia"):
		guia_i = 0

# si Malva lo ve, se va caminando; si no, aparece alla
func _mudar(e: RefCounted, p: Vector3) -> void:
	var yo: Vector3 = main.player.position
	if e.n.position.distance_to(yo) > 40.0:
		e.poner(p)
	elif p.distance_to(yo) < 40.0:
		e.ir(p, 2.4)
	else:
		var de: Vector3 = e.n.position
		e.ir(de + (p - de).normalized() * 16.0, 4.6, func() -> void: e.poner(p))

func _abrir_paso(si: bool) -> void:
	main.solidos_fijos.erase(puerta)
	if not si:
		main.solidos_fijos.append(puerta)
	for mi: MeshInstance3D in puerta_mi:
		mi.visible = not si

func _hablar(q: String) -> void:
	var d: Node = main.dialogos
	var paso: String = main.historia.paso
	conocidos[q] = true
	if q == "explorador":
		main.lugares.por_id.claro_zorro.estado = "descubierto"
		main.lugares.por_id.claro_zorro.nota = "Aquí vi por primera vez a Tilo, el explorador. Corre menos cuando saludo bien."
	var id := q
	match q:
		"explorador":
			id = "explorador_puente" if paso == "puente" and not main.historia.dichos.has("exp_1") else "explorador_bayas" if paso == "puente" else "explorador_camino" if paso in ["vigia", "aldea"] else "explorador_aldea"
			main.historia.dichos["exp_1"] = true
		"vigia": id = "vigia" if paso == "vigia" else "vigia_otra"
		"lider":
			if abierta():
				id = "lider_amiga"
			elif not main.historia.dichos.has("encargo"):
				id = "lider"
			else:
				id = "lider_entrega" if main.historia._falta(ENCARGO) == "" else "lider_espera"
		"comerciante":
			if abierta():
				_ofrecer()
				id = "trueque" if main.historia.dichos.has("trueque") else "comerciante"
				main.historia.dichos["trueque"] = true
			else:
				id = "desconfia"
				_prestar_voz(id, q)
		"rastreador":
			id = ("rastreador_otra" if main.historia.dichos.has("rumores") else "rastreador") if abierta() else "desconfia"
			if id == "desconfia": _prestar_voz(id, q)
		"vecina", "vecino", "cria":
			if abierta():
				var l: Array = d.datos.charlas.keys().filter(func(k: String) -> bool: return k.begins_with(q + "_"))
				var k := int(main.historia.dichos.get("v_" + q, 0))
				main.historia.dichos["v_" + q] = k + 1
				id = l[k % l.size()]
			else:
				id = "desconfia"
				_prestar_voz(id, q)
	var medio: Vector3 = (z[q].n.position + main.player.position) * 0.5
	main.enfoque = {"p": medio, "lejos": Vector2(54.0, 14.5)}
	d.charla(id, func() -> void: main.enfoque = {})

# las mismas frases de desconfianza, en boca de cualquiera
func _prestar_voz(id: String, q: String) -> void:
	for l: Variant in main.dialogos.datos.charlas[id]:
		if l is Array and l[0] != "malva" and l[0] != "lentejo":
			l[0] = q

# ---------- jabali ----------
func _hacer_jabali() -> void:
	jabali = Node3D.new()
	jabali.position = PUENTE + Vector3(-0.4, 0, 0.4)
	main.add_child(jabali)
	jabali_mat = ShaderMaterial.new()
	jabali_mat.shader = load("res://shaders/character_sprite.gdshader")
	for k: Array in [["tex", main.playa.dibujo("jabali")], ["noise_tex", main.noise_tex], ["hair_top", 0.0], ["cloth_from", 2.0], ["frames", 4.0], ["rows", 1.0]]:
		jabali_mat.set_shader_parameter(k[0], k[1])
	jabali_ani = Animado.new(jabali_mat)
	jabali_tex = main.playa.dibujo("jabali")
	jabali_mov = main._art("jabali_mov")
	if jabali_mov == null and main._art("jabali") == null:
		jabali_mov = load("res://textures/aldea/jabali_mov.png")
	main._sombra_redonda(jabali, Vector3(0, 0, -0.1), 4.4, 1.3)
	jabali_mi = main._upright(jabali, Vector3.ZERO, Vector2(5.0, 5.0 * 420.0 / 620.0), jabali_mat, -0.07)
	jabali_solido = [Vector2.ZERO, 0.85, Vector2.ZERO, null]
	main.solidos_vivos.append(jabali_solido)
	_mover_jabali(jabali.position)

func _mover_jabali(p: Vector3) -> void:
	jabali.position = p
	jabali_solido[0] = Vector2(p.x - 1.2, p.z - 0.35)
	jabali_solido[2] = Vector2(p.x + 1.3, p.z - 0.35)

func _jabali_listo() -> void:
	jabali_estado = "come"
	_mover_jabali(JABALI_COME)
	for i in BAYAS.size():
		_baya(i, false)

func _baya(i: int, si: bool) -> void:
	if baya_mi.has(i) and not si:
		baya_mi[i].queue_free()
		baya_mi.erase(i)
	elif si and not baya_mi.has(i):
		var nodo := Node3D.new()
		fijos.add_child(nodo)
		nodo.position = BAYAS[i]
		for q: Array in [[-0.22, 0.0], [0.2, 0.05], [0.0, 0.22]]:
			main._upright(nodo, Vector3(q[0], 0, q[1]), Vector2(0.42, 0.42), main._mat_pintado(Bolso.dibujo("baya")))
		main._sombra_redonda(nodo, Vector3.ZERO, 0.8, 0.4)
		baya_mi[i] = nodo

func _acciones_jabali() -> void:
	var r: Node = main.recoleccion
	for i in BAYAS.size():
		r.quitar_accion("baya_%d" % i)
	r.quitar_accion("jabali")
	if main.historia.paso == "puente" and jabali_estado == "duerme":
		r.accion({"id": "jabali", "nodo": jabali, "r": 4.6, "alto": 3.0, "verbo": "Mirar", "nombre": "¿una loma?" if not main.historia.dichos.has("jabali") else "al jabalí", "hacer": func() -> void:
			main.enfoque = {"p": PUENTE + Vector3(-2, 0, 0), "lejos": Vector2(54.0, 16.5)}
			main.dialogos.charla("jabali_otra" if main.historia.dichos.has("jabali") else "jabali", func() -> void:
				main.enfoque = {}
				main.historia.dichos["jabali"] = true
				_acciones_jabali())})
		if main.historia.dichos.has("jabali") or main.historia.dichos.has("exp_1"):
			for i in BAYAS.size():
				if i >= bayas_n and i == bayas_n:
					var cual := i
					r.accion({"id": "baya_%d" % i, "p": BAYAS[i], "r": 2.0, "alto": 0.5, "verbo": "Dejar", "nombre": "una baya", "si": func() -> bool: return main.bolso.cuantos("baya") > 0, "hacer": func() -> void: _dejar(cual)})
	if jabali_estado == "come":
		r.accion({"id": "jabali", "nodo": jabali, "r": 2.9, "alto": 3.0, "verbo": "Acariciar", "nombre": "al jabalí", "hacer": func() -> void:
			main.gestos.hacer(main.gestos.ALCANZAR, jabali.position, true, func() -> void: main.pensar("jabali_mimo"))})

func _dejar(i: int) -> void:
	main.bolso.tiene["baya"] = main.bolso.cuantos("baya") - 1
	main.bolso.cambio.emit()
	main.gestos.hacer(main.gestos.TOMAR, BAYAS[i], true, func() -> void:
		_baya(i, true)
		bayas_n = i + 1
		_acciones_jabali()
		main.partida.pronto()
		if bayas_n == BAYAS.size():
			_despertar())

# se levanta, sigue el rastro y deja libre el puente
func _despertar() -> void:
	jabali_estado = "despierta"
	main.en_escena = true
	main.recoleccion.quitar_accion("jabali")
	var arbol: SceneTree = main.get_tree()
	main.enfoque = {"p": PUENTE + Vector3(-7, 0, 4), "lejos": Vector2(55.0, 20.0)}
	await arbol.create_timer(1.1).timeout
	main.golpe_sfx(0.9, 0.7)
	main.sacudir(jabali_mi, 1.2)
	await arbol.create_timer(0.7).timeout
	_cuadro_jabali(2)
	main.fisica.hojas_desde(jabali.position + Vector3(0, 2.0, 0.2), 8)
	await arbol.create_timer(0.8).timeout
	for i in BAYAS.size():
		await _camina_jabali(BAYAS[i] + Vector3(1.9, 0, 0.2))
		_cuadro_jabali(3)
		await arbol.create_timer(0.45).timeout
		main._sfx("comer")
		_baya(i, false)
		await arbol.create_timer(0.6).timeout
		_cuadro_jabali(2)
	await _camina_jabali(JABALI_COME)
	jabali_estado = "come"
	main.enfoque = {}
	main.en_escena = false
	main.historia.ir("vigia")
	main.dialogos.pensar("jabali_paso")

func _camina_jabali(p: Vector3) -> void:
	# pesado: le cuesta arrancar, empuja en cada tranco y frena antes de llegar
	var v := 0.0
	var golpe := 0
	var arbol: SceneTree = main.get_tree()
	jabali_anda = true
	while true:
		await arbol.process_frame
		var dt: float = minf(main.get_process_delta_time(), 0.05)
		var falta := p - jabali.position
		falta.y = 0.0
		if falta.length() < 0.05:
			break
		var meta_v := 2.3 * clampf(falta.length() / 1.1, 0.16, 1.0)
		v = move_toward(v, meta_v, dt * (1.5 if meta_v > v else 5.0))
		var paso := v * (1.0 + 0.16 * cos(jabali_fase * TAU * 2.0)) * dt
		_mover_jabali(jabali.position + falta.normalized() * minf(paso, falta.length()))
		jabali_fase += paso / 1.25
		if jabali_mov != null:
			jabali_ani.ciclo(jabali_mov, 4, 2, 0, 8, jabali_fase, falta.x > 0.4, "anda", 0.28)
		if int(jabali_fase * 2.0) != golpe:
			golpe = int(jabali_fase * 2.0)
			main.golpe_sfx(0.25, 0.8)
	jabali_anda = false
	_cuadro_jabali(2)

func _cuadro_jabali(i: int) -> void:
	jabali_ani.poner(jabali_tex, 4, 1, i, -1, 0.0, false, "q%d" % i, 0.35)

# ---------- comerciante ----------
func _ofrecer() -> void:
	ofertas = []
	for i in 3:
		ofertas.append(TRUEQUES[(int(main.cielo.dias) + i * 2) % TRUEQUES.size()])
	var op: Array = []
	for i in ofertas.size():
		var o: Array = ofertas[i]
		var b: Bolso = main.bolso
		var da := _recibe(o)
		op.append(["%d %s por %d %s  (tengo %d)" % [o[1], _nom(o[0], o[1]), da, _nom(o[2], da), b.cuantos(o[0])], "trueque_%d" % i])
	op.append(["Hoy no, gracias", "trueque_fin"])
	var c: Dictionary = main.dialogos.datos.charlas
	c["trueque"] = [["comerciante", "habla", "¿Qué cambiamos hoy?"], {"opciones": op}]

# con "Buen trato" da uno mas
func _recibe(o: Array) -> int:
	return int(o[3]) + (1 if main.habilidades.tiene("buen_trato") else 0)

func _nom(id: String, n: int) -> String:
	var s: String = String(main.bolso.por_id[id].nombre).to_lower()
	if n == 1 or s.ends_with("s"):
		return s
	return {"gota de luz": "gotas de luz", "hoja ancha": "hojas anchas"}.get(s, s + "s")

func _cambiar(i: int) -> String:
	var o: Array = ofertas[i]
	var b: Bolso = main.bolso
	if b.cuantos(o[0]) < o[1]:
		return "trueque_falta"
	if b.lleno(o[2]):
		return "trueque_lleno"
	b.tiene[o[0]] = b.cuantos(o[0]) - o[1]
	b.guardar(o[2], _recibe(o))
	b.cambio.emit()
	main._sfx("tomar")
	_ofrecer()
	return "trueque_listo"

# avisos de las charlas: {"haz": "..."}; si devuelve texto, la charla sigue ahi
func hecho(n: String) -> String:
	match n:
		"pasa_vigia":
			z.vigia.ir(VIGIA + Vector3(2.5, 0, 0.9), 1.6)
			_abrir_paso(true)
			main._sfx("fabricar")
			main.historia.ir.call_deferred("aldea")
		"encargo":
			main.historia.dichos["encargo"] = true
		"entrega":
			for m: String in ENCARGO:
				main.bolso.tiene[m] = main.bolso.cuantos(m) - ENCARGO[m]
			main.bolso.cambio.emit()
			pozo_con_cuerda = true
			main._sfx("fabricar")
		"abre_aldea":
			main.historia.ir.call_deferred("libre")
			main.lugares.por_id.aldea_zorros.nota = "Me dejaron entrar. Hay pozo, mercado y alguien que corrige mi acento."
		"rumores":
			main.historia.dichos["rumores"] = true
			for id: String in RUMORES:
				if main.lugares.por_id[id].estado == "oculto":
					main.lugares.por_id[id].estado = "rumor"
			main._sfx("mapa_pinta")
			main.recoleccion.flotar("%d rumores nuevos en el mapa" % RUMORES.size(), Color("7b4fa0"))
		"trueque_0", "trueque_1", "trueque_2":
			return _cambiar(int(n.right(1)))
	return ""

# ---------- lo que toca hacer ----------
func tarea(paso: String) -> String:
	var yo: Vector3 = main.player.position
	var dichos: Dictionary = main.historia.dichos
	match paso:
		"puente":
			if jabali_estado != "duerme":
				return ""
			if yo.distance_to(PUENTE) > 26.0 and bayas_n == 0:
				return "Sigue el camino al este, hasta el río"
			if not dichos.has("jabali") and not dichos.has("exp_1"):
				return "Mira qué tapa el puente"
			return "Deja un rastro de bayas:  %d/%d" % [bayas_n, BAYAS.size()] if main.bolso.cuantos("baya") > 0 or bayas_n == BAYAS.size() else "Junta bayas para el rastro:  %d/%d" % [bayas_n, BAYAS.size()]
		"vigia": return "Sigue al zorro por la orilla del lago" if yo.distance_to(VIGIA) > 24.0 else "Habla con quien cuida el paso"
		"aldea":
			if yo.distance_to(PLAZA) > 30.0:
				return "Sigue el camino a la aldea"
			if not dichos.has("encargo"):
				return "Habla con la líder"
			var f: String = main.historia._cuenta(ENCARGO)
			return "Para el pozo:  " + f if main.historia._falta(ENCARGO) != "" else "Llévale la cuerda a la líder"
	return ""

func avanzar(paso: String) -> void:
	var h: Node = main.historia
	var yo: Vector3 = main.player.position
	match paso:
		"puente":
			var d := yo.distance_to(PUENTE)
			if d < 24.0:
				h.una_vez("lugar_rio")
				h.marca = jabali.position + Vector3(0, 0, -0.6) if not h.dichos.has("jabali") and not h.dichos.has("exp_1") else BAYAS[mini(bayas_n, 2)] if main.bolso.cuantos("baya") > 0 and jabali_estado == "duerme" else Vector3.INF
			else:
				h.marca = Vector3.INF
		"vigia":
			if yo.distance_to(VIGIA) < 20.0:
				h.marca = VIGIA + Vector3(0, 0, -0.6)
			else:
				h.marca = z.explorador.n.position + Vector3(0, 0, -0.9) if yo.distance_to(z.explorador.n.position) > 9.0 else Vector3.INF
			if yo.x > 380.0 and yo.z < 120.0:
				h.una_vez("lugar_sal")
			if yo.x > 290.0 and yo.distance_to(Vector3(360, 0, 90)) < 70.0 and Terreno.costa(yo) < 14.0:
				h.una_vez("lugar_lago")
		"aldea":
			h.marca = z.lider.n.position + Vector3(0, 0, -0.9) if yo.distance_to(PLAZA) < 30.0 and (not h.dichos.has("encargo") or h._falta(ENCARGO) == "") else Vector3.INF
		_:
			h.marca = Vector3.INF

# ---------- en vivo ----------
func mover(delta: float) -> void:
	t += delta
	if z.is_empty() or main.in_menu:
		return
	if jabali_estado in ["duerme", "come"]:
		_cuadro_jabali((1 if fmod(t, 3.4) > 1.9 else 0) if jabali_estado == "duerme" else (3 if fmod(t, 6.0) < 4.2 else 2))
	elif jabali_estado == "despierta":      # la escena se ve a color aunque Malva este lejos
		main.frame_stamps.append({"pos": Vector2(PUENTE.x - 7.0, PUENTE.z + 4.0) * main.PX_PER_M, "angle": 0.0, "size": Vector2(80, 64), "alpha": 0.2, "tex": main.round_tex})
	jabali_ani.mover(delta)
	if not jabali_anda:      # respira hondo
		jabali.scale.y = 1.0 + sin(t * (1.4 if jabali_estado == "duerme" else 2.0)) * 0.010
	var noche: float = main.cielo.noche
	for q: String in ["vecina", "vecino", "cria"]:
		z[q].mostrar(noche < 0.6)
	for l: Array in luces:
		l[0].visible = noche > 0.02
		l[1].set_shader_parameter("fuerza", noche * (0.94 + 0.06 * sin(t * 3.0 + l[0].position.x)))
	for q: String in z:
		z[q].mover(delta)
	if main.historia.paso == "vigia" and not main.en_escena:
		_guiar()

# el explorador va unos metros adelante por el camino y espera si Malva se queda atras
func _guiar() -> void:
	var e: RefCounted = z.explorador
	var yo: Vector3 = main.player.position
	var p: Vector3 = e.n.position
	if guia_i >= ruta.size():
		return
	if p.distance_to(yo) > 45.0:
		# Malva cargo la partida lejos, o tomo otro camino: la espera en el punto del camino que le queda cerca
		var mejor := 1e9
		for i in range(1, 6):
			for k in 10:
				var q := ruta[i - 1].lerp(ruta[i], k / 10.0)
				var d := q.distance_to(yo)
				if d < mejor and d > 9.0:
					mejor = d
					guia_i = i
					e.poner(q)
		return
	var fin := VIGIA + Vector3(-2.4, 0, 3.2)
	if p.distance_to(fin) < 1.0:
		return
	if p.distance_to(yo) < 6.5 or not e.quieto():
		if guia_i >= 5 and p.distance_to(ruta[5]) < 12.0 or guia_i > 5:
			e.ir(fin, 3.4)
			return
		if p.distance_to(ruta[guia_i]) < 9.0:
			guia_i += 1
		# hacia el proximo punto, pegado al sendero
		var dir := (ruta[guia_i] - p).normalized()
		if absf(p.x - PUENTE.x) < 12.0 and absf(p.z - PUENTE.z) < 6.0:      # cruza por el puente
			dir = (Vector3(p.x + 3.0, 0, PUENTE.z) - p).normalized()
		var g := Vector3(Terreno.sendero(p + Vector3(1, 0, 0)) - Terreno.sendero(p - Vector3(1, 0, 0)), 0, Terreno.sendero(p + Vector3(0, 0, 1)) - Terreno.sendero(p - Vector3(0, 0, 1)))
		var lejos := Terreno.sendero(p)
		if lejos > 0.7 and g.length() > 0.1:
			dir = (dir - g.normalized() * minf(lejos * 0.6, 2.5)).normalized()
		if p.distance_to(yo) > 9.0:
			e.destino = Vector3.INF
		else:
			e.ir(p + dir * 2.0, clampf(main.vel.length() + 0.8, 2.6, 6.5))

# ---------- guardado ----------
func estado() -> Dictionary:
	return {"bayas": bayas_n, "conocidos": conocidos}

func poner_estado(d: Dictionary) -> void:
	bayas_n = clampi(int(d.get("bayas", 0)), 0, 2)
	conocidos = d.get("conocidos", {})      # lo demas lo pone mostrar(), segun el paso
