extends Node
# Lo que cierra el paso a cada region y como se abre, la maquina que baja el lago, los circulos de la puerta del crater
# y el clima propio de cada lugar. Donde cruza cada camino: datos/pasos.json (lo escribe tools/gen_terreno.py).
# Que se necesita en cada region: "pasos" de datos/isla_lugares.json. Los lugares y sus jefes: scripts/parajes.gd.

const ROJO := Color("b8382c")
const MORADO := Color("7b4fa0")
const NIEBLA_A := 0.72
const CIRCULOS := ["ruina", "templo", "ciudad"]
# cuanto pesa cada clima en cada region, respecto a lo normal (scripts/cielo.gd)
const CLIMA := {
	Terreno.PANTANO: {"niebla": 5.0, "viento": 0.4},
	Terreno.SELVA: {"lluvia": 4.0, "viento": 0.5},
	Terreno.MONTES: {"viento": 4.0, "lluvia": 0.6},
	Terreno.SAL: {"viento": 3.0, "lluvia": 0.3, "niebla": 0.6},
	Terreno.CRATER: {"lluvia": 0.0, "niebla": 0.6},
}

var main: Node
var pide := {}                    # region -> cosas
var costo := {}                   # materiales de la maquina
var pasos: Array = []             # {id, clave, p, dir, normal, abierto, n: Node3D, solido, mats}
var abiertos := {}
var leidos := {}
var maquina := false
var todo := false                 # tecla de prueba: todo abierto, sin guardar
var calzada: Node3D
var calzada_mat: Array = []
var ceniza: CPUParticles3D
var region := -1
var region_t := 0.0
var lado := {}                    # de que lado de la niebla viene
var volviendo := false
var t := 0.0
var salto := -1                   # F6

func preparar(m: Node) -> void:
	main = m
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://datos/isla_lugares.json"))
	pide = d.pasos
	for k: String in pide.maquina:
		costo[k] = int(pide.maquina[k])
	for q: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://datos/pasos.json")):
		var dir := Vector3(q.rumbo[0], 0, q.rumbo[1])
		var clave: String = q.a if q.a != "" else q.de
		if q.a == "":
			dir = -dir                # siempre hacia adentro de la region
		pasos.append({"id": q.camino, "clave": clave, "p": Vector3(q.x, 0, q.z), "dir": dir, "normal": Vector3(-dir.z, 0, dir.x), "abierto": false, "n": null, "solido": null, "mats": []})
	for q: Dictionary in pasos:
		_accion(q)
		if q.clave == "crater":      # los pilares quedan aunque se abra
			for e: int in [-1, 1]:
				main.solidos_fijos.append([Vector2(q.p.x + e * 3.5, q.p.z - 0.4), 0.8, Vector2(q.p.x + e * 4.3, q.p.z - 0.4), null])
	main.recoleccion.accion({"id": "leer_ruina", "p": main.RUIN_POS + Vector3(0, 0, 0.6), "r": 2.2, "alto": 3.4, "verbo": "Leer", "nombre": "el círculo", "si": func() -> bool: return tiene("lupa") and not leidos.has("ruina"),
		"hacer": func() -> void: leer("ruina", main.RUIN_POS)})
	_hacer_calzada(d)
	_hacer_ceniza()
	aplicar()

func tiene(id: String) -> bool:
	return main.bolso.hecho.has(id)

func le_falta(clave: String) -> String:
	for id: String in pide.get(clave, []):
		if not tiene(id):
			return id
	return ""

func abierta(clave: String) -> bool:
	return todo or pasos.any(func(q: Dictionary) -> bool: return q.clave == clave and abiertos.has(q.id))

# ---------- obstaculos ----------
func aplicar() -> void:
	for q: Dictionary in pasos:
		var si: bool = todo or abiertos.has(q.id)
		if q.n != null and q.abierto == si:
			continue
		q.abierto = si
		if q.n != null:
			q.n.queue_free()
		q.n = Node3D.new()
		q.mats = []
		main.add_child(q.n)
		_dibujar(q)
		if q.solido != null:
			main.solidos_fijos.erase(q.solido)
			q.solido = null
		if not si and q.clave != "pantano":
			var a: Vector3 = q.p + q.normal * 7.5
			var b: Vector3 = q.p - q.normal * 7.5
			if q.clave == "crater":          # la puerta mira de frente: cierra de lado a lado
				a = q.p + Vector3(9.5, 0, -0.5)
				b = q.p - Vector3(9.5, 0, 0.5)
			q.solido = [Vector2(a.x, a.z), 0.6, Vector2(b.x, b.z), null]
			main.solidos_fijos.append(q.solido)
	var agua_baja := maquina or todo
	calzada.visible = agua_baja
	Terreno.calzadas = calzada.get_meta("lineas") if agua_baja else []

func _dibujar(q: Dictionary) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(q.id)
	var u: Vector3 = q.normal
	match q.clave:
		"pantano":
			if not q.abierto:
				_niebla(q, rng)
		"selva":
			for i in range(-4, 5):
				for f in 2:
					var p: Vector3 = q.p + u * (i * 1.5 + f * 0.7) + q.dir * (f * 2.0 - 1.0 + rng.randf_range(-0.4, 0.4))
					if q.abierto and absf(p.distance_to(q.p)) < 2.6:
						continue
					_de_pie(q, "espino_%d" % rng.randi_range(1, 2), p, rng.randf_range(1.7, 2.4), rng.randf() < 0.5)
		"montes":
			for e: Array in [[-5.2, 3.0], [0.0, 3.6], [5.2, 3.2]]:
				if not q.abierto or e[0] != 0.0:
					_de_pie(q, "derrumbe", q.p + u * e[0] * (1.0 if not q.abierto else 1.12), e[1], e[0] > 0.0)
			if q.abierto:
				_de_pie(q, "laja_1", q.p + u * 2.9 + q.dir * 1.2, 0.8, false)
		"sal":
			for i in 9:
				var p: Vector3 = q.p + u * rng.randf_range(-4.4, 4.4) + q.dir * rng.randf_range(-3.0, 3.0)
				var mi: MeshInstance3D = main._flat(q.n, p, Vector2(4.2, 3.0), rng.randf() * TAU, main._mat_pintado(main.playa.dibujo("costra_1"), 0.0, 0.0, true))
				mi.position.y = 0.02
			if not q.abierto:
				for i in 14:
					_de_pie(q, "cristal_%d" % rng.randi_range(1, 2), q.p + u * (i - 6.5) * 0.75 + q.dir * rng.randf_range(-1.6, 1.6), rng.randf_range(0.45, 0.85), rng.randf() < 0.5)
		"crater":
			_de_pie(q, "puerta_1" if q.abierto else "puerta_0", q.p, 8.6, false)

func _de_pie(q: Dictionary, n: String, p: Vector3, alto: float, espejo: bool) -> void:
	main._poner(main.playa.dibujo(n), q.n, p, alto, 0.0, 0.0, espejo)

# bancos de niebla espesa que se mueven despacio; al abrirse se aclaran de a poco
func _niebla(q: Dictionary, rng: RandomNumberGenerator) -> void:
	for c: String in ["f3f3ee", "d5e0df"]:          # dos tonos, para que se lea como aguada
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/soft_sprite.gdshader")
		m.set_shader_parameter("tex", main._tex("neblina"))
		m.set_shader_parameter("color", Color(c))
		m.set_shader_parameter("opacity", NIEBLA_A)
		q.mats.append(m)
	var l: Array = []
	for i in 22:
		var p: Vector3 = q.p + q.normal * ((i % 6) * 2.6 - 6.5 + rng.randf_range(-0.8, 0.8)) + q.dir * (floorf(i / 6.0) * 2.6 - 1.2 + rng.randf_range(-0.7, 0.7))
		var mi: MeshInstance3D = main._upright(q.n, p, Vector2(rng.randf_range(7.5, 10.5), rng.randf_range(3.2, 4.6)), q.mats[i % 2], -0.9)
		mi.sorting_offset = 4.0
		l.append([mi, mi.position, rng.randf() * TAU])
	q.n.set_meta("bancos", l)

func _accion(q: Dictionary) -> void:
	var v: Array = {"selva": ["Cortar", "los espinos", 3.6], "montes": ["Picar", "las rocas", 3.8], "crater": ["Abrir", "la puerta", 4.0]}.get(q.clave, [])
	if v.is_empty():
		return            # la niebla y la sal se abren solas al pasar con lo necesario
	var lejos: Vector3 = Vector3(1, 0, 0) if q.clave == "crater" else q.normal
	main.recoleccion.accion({"id": "paso_" + q.id, "p": q.p - lejos * 3.0, "hasta": q.p + lejos * 3.0, "r": v[2], "alto": 2.2, "verbo": v[0], "nombre": v[1],
		"si": func() -> bool: return not q.abierto, "aviso": func() -> String: return _aviso(q.clave), "hacer": func() -> void: _trabajar(q)})

func _aviso(clave: String) -> String:
	var f := le_falta(clave)
	if f != "":
		return "Necesito: " + String(main.bolso.por_id[f].nombre).to_lower()
	if clave == "crater" and leidos.size() < CIRCULOS.size():
		return "Círculos leídos: %d de %d" % [leidos.size(), CIRCULOS.size()]
	return ""

# tres golpes y el paso queda libre
func _trabajar(q: Dictionary) -> void:
	var g: RefCounted = main.gestos
	var hacia: Vector3 = q.p
	for i in 3:
		g.hacer(g.ALCANZAR, hacia)
		await get_tree().create_timer(0.28).timeout
		main.golpe_sfx(0.9, {"montes": 1.5, "selva": 2.2}.get(q.clave, 0.7))
		for k in 5:
			var a := randf() * TAU
			var antes: Color = main.brush_pig
			main.brush_pig = {"montes": Color("7f8c9a"), "selva": Color("5f7a56")}.get(q.clave, Color("96706a"))
			main._spawn_drop(main.player.position.lerp(hacia, 0.5) + Vector3(0, 0.9, 0), Vector3(cos(a) * 1.4, randf_range(1.4, 2.8), sin(a)), randf_range(0.07, 0.14))
			main.brush_pig = antes
		await get_tree().create_timer(0.5).timeout
	abrir(q)

func abrir(q: Dictionary) -> void:
	if abiertos.has(q.id):
		return
	abiertos[q.id] = true
	main._sfx("fabricar")
	if q.clave == "pantano":
		var ms: Array = q.mats
		var tw := create_tween()
		tw.tween_method(func(v: float) -> void:
			for m: ShaderMaterial in ms:
				m.set_shader_parameter("opacity", v), NIEBLA_A, 0.0, 2.4)
		tw.tween_callback(aplicar)
	else:
		aplicar()
	main.historia.una_vez("abre_" + q.clave)
	main.partida.pronto()

func leer(cual: String, p: Vector3) -> void:
	main.gestos.hacer(main.gestos.ALCANZAR, p, true, func() -> void:
		leidos[cual] = true
		main._sfx("mapa_pinta")
		main.recoleccion.flotar("Círculo leído: %d de %d" % [leidos.size(), CIRCULOS.size()], MORADO)
		main.pensar("circulo_%d" % leidos.size())
		main.partida.pronto())

# ---------- la maquina y las calzadas ----------
func _hacer_calzada(d: Dictionary) -> void:
	calzada = Node3D.new()
	main.add_child(calzada)
	var lineas: Array = []
	for c: Dictionary in d.caminos:
		if not c.get("bajo_agua", false):
			continue
		var l := PackedVector2Array()
		for q: Array in c.puntos:
			l.append(Vector2(q[0] - d.origen[0], q[1] - d.origen[1]))
		lineas.append(l)
		var sobra := 0.0
		for i in l.size() - 1:
			var largo := l[i].distance_to(l[i + 1])
			var dir := (l[i + 1] - l[i]) / largo
			var s := sobra
			while s < largo:
				var q := l[i] + dir * s
				var p := Vector3(q.x, 0, q.y)
				if Terreno.costa(p) < 1.4:
					var tx: Texture2D = main.playa.dibujo("losa_%d" % (1 + absi(hash(q)) % 2))
					var mi: MeshInstance3D = main._flat(calzada, p, Vector2(4.9, 3.0), atan2(-dir.y, dir.x) + PI * 0.5, main._mat_pintado(tx, 0.0, 0.0, true))
					mi.position.y = 0.035
				s += 2.75
			sobra = s - largo
	calzada.set_meta("lineas", lineas)

func falta_maquina() -> String:
	return main.historia._falta(costo)

func despertar() -> void:
	for m: String in costo:
		main.bolso.tiene[m] = main.bolso.cuantos(m) - costo[m]
	main.bolso.cambio.emit()
	main.gestos.hacer(main.gestos.TOMAR, main.parajes.MAQUINA, true, func() -> void:
		maquina = true
		aplicar()
		main.parajes.maquina_lista()
		for i in 5:
			main.golpe_sfx(0.8, 0.6 + i * 0.12)
			await get_tree().create_timer(0.32).timeout
		main._sfx("trueno")
		main.historia.una_vez("maquina_1")
		main.historia.una_vez("maquina_2")
		for id: String in ["ciudad_antigua", "centinela"]:
			if main.lugares.por_id[id].estado == "oculto":
				main.lugares.por_id[id].estado = "rumor"
		main.partida.pronto())

# ---------- ceniza del crater ----------
func _hacer_ceniza() -> void:
	ceniza = CPUParticles3D.new()
	ceniza.amount = 46
	ceniza.lifetime = 7.0
	ceniza.local_coords = false
	ceniza.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	ceniza.emission_box_extents = Vector3(13, 0.5, 9)
	ceniza.direction = Vector3(0.3, -1, 0)
	ceniza.spread = 25.0
	ceniza.initial_velocity_min = 0.35
	ceniza.initial_velocity_max = 0.7
	ceniza.gravity = Vector3(0.05, -0.02, 0)
	ceniza.scale_amount_min = 0.5
	ceniza.scale_amount_max = 1.2
	var g := Gradient.new()
	g.set_color(0, Color(0.36, 0.30, 0.30, 0.0))
	g.set_color(1, Color(0.36, 0.30, 0.30, 0.0))
	g.add_point(0.2, Color(0.36, 0.30, 0.30, 0.5))
	g.add_point(0.8, Color(0.36, 0.30, 0.30, 0.45))
	ceniza.color_ramp = g
	var qm := QuadMesh.new()
	qm.size = Vector2(0.12, 0.12)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = main._tex("suave")
	qm.material = m
	ceniza.mesh = qm
	ceniza.emitting = false
	main.add_child(ceniza)

# ---------- en vivo ----------
func mover(delta: float) -> void:
	if main.in_menu:
		return
	t += delta
	var yo: Vector3 = main.player.position
	for q: Dictionary in pasos:
		var d: Vector3 = yo - q.p
		var lejos := d.length()
		q.n.visible = lejos < 44.0
		if lejos > 24.0:
			lado.erase(q.id)
			continue
		if q.abierto or main.en_escena:
			continue
		var falta := le_falta(q.clave)
		if lejos < 8.5 and (falta != "" or q.clave == "crater"):
			main.historia.una_vez("paso_" + q.clave)
		match q.clave:
			"pantano": _en_la_niebla(q, d, falta == "")
			"sal":
				if falta == "" and lejos < 4.5:
					abrir(q)
	# cada region tiene su clima
	region_t -= delta
	if region_t <= 0.0:
		region_t = 1.0
		var r := Terreno.cual(yo)
		if r != region:
			if region >= 0 and not main.cielo.fijo and (CLIMA.has(r) or CLIMA.has(region)):
				main.cielo.clima_t = minf(main.cielo.clima_t, 14.0)
			region = r
			main.cielo.pesos = CLIMA.get(r, {})
	ceniza.emitting = region == Terreno.CRATER and main.cielo.lluvia < 0.2
	if ceniza.emitting:
		ceniza.position = yo + Vector3(0, 4.5, -2.0)

func _en_la_niebla(q: Dictionary, d: Vector3, con_farol: bool) -> void:
	for b: Array in q.n.get_meta("bancos", []):
		b[0].position = b[1] + Vector3(sin(t * 0.22 + b[2]) * 1.3, 0, cos(t * 0.17 + b[2]) * 0.4)
	if abiertos.has(q.id) or volviendo:
		return
	var s: float = d.dot(q.dir)
	if con_farol:
		if d.length() < 8.0:
			abrir(q)
		return
	if s < -0.5 or s > 9.0:
		lado[q.id] = signf(s)
		return
	if absf(d.dot(q.normal)) > 9.0 or s < 2.2 and lado.get(q.id, -1.0) < 0.0 or s > 6.5 and lado.get(q.id, -1.0) > 0.0:
		return
	# sin farol, la niebla la devuelve al mismo sitio
	volviendo = true
	main.en_escena = true
	await main.fundir(1.0, 0.7, Color("eef0ec"))
	var meta: Vector3 = q.p + q.dir * (-8.0 if lado.get(q.id, -1.0) < 0.0 else 16.0)
	main.llevar_a(Terreno.fuera_del_agua(meta))
	await get_tree().create_timer(0.35).timeout
	await main.fundir(0.0, 0.9)
	main.en_escena = false
	volviendo = false
	main.pensar("niebla_vuelve")

# que conviene hacer cuando termina la historia escrita: la siguiente region cerrada
func tarea() -> String:
	if todo:
		return ""
	var r := func(id: String) -> String: return String(main.bolso.por_id[id].nombre).to_lower()
	for q: Array in [["pantano", "Cruza la niebla del pantano"], ["selva", "Ábrete paso a la Selva Tinta"], ["montes", "Despeja el derrumbe de los montes"], ["sal", "Cruza la sal de los acantilados"]]:
		if abierta(q[0]):
			continue
		var f := le_falta(q[0])
		return q[1] if f == "" else "Fabrica en la mesa: %s" % r.call(f)
	if not maquina:
		return "Busca qué duerme en lo alto de los montes" if main.lugares.por_id.maquina.estado != "descubierto" else "Despierta la máquina"
	if main.lugares.por_id.ciudad_antigua.estado != "descubierto":
		return "Cruza la calzada hasta la ciudad del lago"
	if not abierta("crater"):
		if le_falta("crater") != "":
			return "Fabrica en la mesa: %s" % r.call(le_falta("crater"))
		return "Lee los círculos tallados:  %d/%d" % [leidos.size(), CIRCULOS.size()] if leidos.size() < CIRCULOS.size() else "Abre la puerta del cráter"
	return "" if main.lugares.por_id.corazon_dormido.estado == "descubierto" else "Entra al cráter"

# ---------- teclas de prueba (solo al ejecutar desde Godot) ----------
func abrir_todo() -> void:
	main.partida.modo_prueba()
	todo = not todo
	aplicar()
	main.parajes.maquina_lista()
	main.minimapa.avisar("Todo abierto (prueba, no se guarda)" if todo else "Regiones como en la partida")

func saltar() -> void:
	main.partida.modo_prueba()
	var l: Array = main.lugares.lista
	salto = (salto + 1) % l.size()
	var p: Vector2 = main.lugares.en_juego(l[salto])
	main.llevar_a(Vector3(p.x, 0, p.y + 2.5))
	main.minimapa.avisar(l[salto].nombre + " (prueba, no se guarda)")

# ---------- guardado ----------
func estado() -> Dictionary:
	return {"abiertos": abiertos.keys(), "leidos": leidos.keys(), "maquina": maquina}

func poner_estado(d: Dictionary) -> void:
	abiertos = {}
	leidos = {}
	for id: String in d.get("abiertos", []):
		abiertos[id] = true
	for id: String in d.get("leidos", []):
		leidos[id] = true
	maquina = bool(d.get("maquina", false))
	aplicar()
	main.parajes.maquina_lista()
