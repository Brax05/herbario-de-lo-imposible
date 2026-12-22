extends RefCounted
# Los lugares de las regiones nuevas: lo que hay en cada uno, lo que hace y sus jefes (scripts/criatura.gd).
# Sus nombres y notas estan en datos/isla_lugares.json y lo que se dice, en datos/dialogos.json.
# Dibujos: arte/<nombre>.png o textures/lugares/<nombre>.png (tools/gen_lugares.py).

const SAPO := Vector3(-76.5, 0, -143)
const CRISTAL := Vector3(-4.5, 0, -239)
const NIEBLA := Vector3(-146, 0, -363)
const GARZA := Vector3(-246, 0, -258.5)
const LLUVIA := Vector3(-194, 0, -99.5)
const TEMPLO := Vector3(-282, 0, -10.5)
const PANTERA := Vector3(-354.5, 0, 86)
const CARNERO := Vector3(69.5, 0, -301)
const MINA := Vector3(42, 0, -400)
const MAQUINA := Vector3(255, 0, -429.5)
const CIUDAD := Vector3(256, 0, -153.5)      # la estela, en medio de la ciudad
const CENTINELA := Vector3(322, 0, -207)
const CANGREJO := Vector3(550.5, 0, 61)
const ARCHIVO := Vector3(639, 0, -79.5)
const SALINAS := Vector3(727, 0, -9.5)
const CORAZON := Vector3(690.5, 0, -324.5)
const ECO_S := 6.5
# lo que no cabe en la vista normal: [donde, alto]
const GRANDES := [[Vector3(65.6, 0, 326.9), 6.2], [SAPO, 4.0], [CRISTAL, 4.4], [GARZA, 5.6], [TEMPLO, 9.2], [PANTERA, 3.4], [CARNERO, 4.0], [MINA, 8.4], [MAQUINA, 6.6], [Vector3(244, 0, -156), 13.0], [Vector3(231.5, 0, -131.5), 8.4], [Vector3(264, 0, -172), 6.2],
	[Vector3(284, 0, -185), 6.6], [CENTINELA, 8.0], [CANGREJO, 4.2], [ARCHIVO, 10.8], [Vector3(564, 0, -366.2), 9.0], [CORAZON, 8.2]]

var main: Node
var fijos: Node3D
var rng := RandomNumberGenerator.new()
var jefes := {}
var luces: Array = []             # [dibujo, material, fuerza de dia]
var maquina_mi: Array = []        # dormida, despierta
var burbujas: Array = []
var bancos: Array = []            # niebla que repite
var lluvia: CPUParticles3D
var eco_t := 0.0
var eco := ""
var dijo := ""
var golpe_t := 2.0
var latido := false
var ficha_n := 0
var t := 0.0
var cuanto := 0.0                 # metros de mas que se aleja la camara

func _init(m: Node) -> void:
	main = m
	rng.seed = 2204
	fijos = Node3D.new()
	main.add_child(fijos)
	for q: Array in [[SAPO, 5.0], [CRISTAL, 4.4], [GARZA, 6.5], [LLUVIA, 5.0], [TEMPLO + Vector3(0, 0, -1), 8.5], [PANTERA, 6.5], [CARNERO, 4.6], [MINA + Vector3(0, 0, -1), 8.0], [MAQUINA, 6.5], [CIUDAD, 5.0], [Vector3(244, 0, -159), 6.0], [Vector3(231, 0, -150), 5.0], [Vector3(231.5, 0, -131.5), 5.5],
			[Vector3(262, 0, -173), 5.5], [Vector3(284, 0, -187), 5.5], [Vector3(259, 0, -133), 5.5], [Vector3(286, 0, -150), 5.0], [CENTINELA, 5.5], [CANGREJO, 4.6], [ARCHIVO, 7.0], [SALINAS, 8.0], [CORAZON, 7.0]]:
		main.reserved.append({"p": q[0], "r": q[1]})
	for q: Dictionary in JSON.parse_string(FileAccess.get_file_as_string("res://datos/pasos.json")):
		main.reserved.append({"p": Vector3(q.x, 0, q.z), "r": 6.5 if q.camino == "crater" else 3.5})
	_pantano()
	_selva()
	_montes()
	_ciudad()
	_sal()
	_crater()

# de pie, con sombra, tope y sello en el minimapa
func _cosa(n: String, p: Vector3, alto: float, topes: Array = [], espejo := false, tipo := "") -> MeshInstance3D:
	var tx: Texture2D = main.playa.dibujo(n)
	var mi: MeshInstance3D = main._poner(tx, fijos, p, alto, 0.0, 0.0, espejo)
	main.plano_cosas.append([tx, tipo if tipo != "" else n, p, alto, espejo])
	for o: Array in topes:
		main.solidos_fijos.append([Vector2(p.x + o[0], p.z + o[1]), o[2], Vector2(p.x + o[3], p.z + o[4]) if o.size() > 3 else null, null])
	return mi

# el mismo dibujo con las luces, encima: se enciende de noche (y un poco de dia, si se pide)
func _encendido(n: String, de: MeshInstance3D, p: Vector3, dia := 0.0, radio := 5.0, alto_luz := 1.5) -> void:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/ventana.gdshader")
	m.set_shader_parameter("tex", main.playa.dibujo(n))
	var mi := MeshInstance3D.new()
	mi.mesh = de.mesh
	mi.transform = de.transform
	mi.position += Vector3(0, 0.02, 0.02)
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	fijos.add_child(mi)
	luces.append([mi, m, dia])
	_luz(p + Vector3(0, alto_luz, 0.6), radio, 0.75)

func _luz(p: Vector3, radio: float, fuerza: float, en: Node3D = null) -> Node3D:
	var l := Node3D.new()
	l.position = p
	l.set_meta("radio", radio)
	l.set_meta("fuerza", fuerza)
	l.add_to_group("luz_noche")
	(en if en != null else fijos).add_child(l)
	return l

func _jefe(id: String, dibujo: String, p: Vector3, alto: float, nombre: String, o := {}) -> void:
	var c: RefCounted = load("res://scripts/criatura.gd").new(main, dibujo, p, alto, o)
	jefes[id] = c
	main.recoleccion.accion({"id": "mirar_" + id, "nodo": c.n, "r": 7.5, "alto": alto, "verbo": "Mirar", "nombre": nombre, "propio": true,
		"si": func() -> bool: return c.n.visible and not c.yendo, "hacer": func() -> void: main.pensar("mira_" + id)})

func _aguada(p: Vector3, tam: Vector2, col: String) -> void:
	main._mancha(fijos, p, tam, Color(col), rng)

func _plantas(c: Vector3, l: Array) -> void:
	for q: Array in l:
		var p := c + Vector3(q[1], 0, q[2])
		if q[0] == "brillo":
			main._glow_plant(fijos, p, rng)
		else:
			main._pieza(q[0], fijos, p, q[3], rng)

func _accion(id: String, p: Vector3, r: float, alto: float, verbo: String, nombre: String, hacer: Callable, mas := {}) -> void:
	var d := {"id": id, "p": p, "r": r, "alto": alto, "verbo": verbo, "nombre": nombre, "propio": true, "hacer": hacer}
	d.merge(mas)
	main.recoleccion.accion(d)

func _tocar(p: Vector3, que: String) -> void:
	main.gestos.hacer(main.gestos.ALCANZAR, p, true, func() -> void: main.pensar(que))

# leer un circulo tallado: con la lupa, una sola vez
func _circulo(cual: String, p: Vector3, alto: float) -> void:
	_accion("leer_" + cual, p, 2.6, alto, "Leer", "el círculo", func() -> void: main.regiones.leer(cual, p),
		{"si": func() -> bool: return not main.regiones.leidos.has(cual), "aviso": func() -> String: return "" if main.regiones.tiene("lupa") else "Necesito: lupa"})

# ---------- pantano ----------
func _pantano() -> void:
	_aguada(SAPO + Vector3(0, 0, 0.4), Vector2(9, 5), "8fb0a6")
	_jefe("sapo", "sapo", SAPO, 3.4, "al sapo", {"topes": [-1.3, 1.3, -0.4, 0.85], "huye_m": 4.0, "ritmo": 4.4})
	_plantas(SAPO, [["sauce", 4.6, -2.2, 6.0], ["junco", -3.6, -0.8, 2.2], ["junco", -4.3, 0.2, 1.8], ["hongo", 3.4, 0.5, 1.0]])
	var bm := StandardMaterial3D.new()
	bm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	bm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	bm.albedo_texture = main.playa.dibujo("burbuja")
	for i in 3:
		var mi: MeshInstance3D = main._upright(fijos, SAPO, Vector2.ONE, bm)
		mi.sorting_offset = 5.0
		mi.visible = false
		burbujas.append({"mi": mi, "t": -i * 3.1})
	_aguada(CRISTAL, Vector2(8, 4.4), "9fc0c4")
	var cr := _cosa("cristal_rio", CRISTAL, 4.0, [[-1.1, -0.3, 0.75, 1.1, -0.3]])
	main.recoleccion.anotar("cristal", CRISTAL, 4.0, cr)
	_plantas(CRISTAL, [["junco", -3.2, -0.6, 2.0], ["rizo", 3.0, 0.4, 1.4], ["brillo", -2.5, 1.1]])
	_luz(CRISTAL + Vector3(0, 1.4, 0.4), 3.6, 0.5)
	# el nido, y la garza que vuelve cuando Malva se aleja
	_aguada(GARZA, Vector2(11, 6), "8ea6c0")
	_cosa("nido", GARZA + Vector3(0, 0, 0.6), 3.0, [[-1.6, -0.9, 0.95, 1.6, -0.9]])
	_jefe("garza", "garza", GARZA + Vector3(0.6, 0, -1.6), 4.4, "a la garza", {"modo": "va", "vuela": 2.6, "huye_m": 4.8, "ritmo": 4.8, "topes": [-0.3, 0.3, -0.2, 0.4],
		"puntos": [GARZA + Vector3(0.6, 0, -1.6), GARZA + Vector3(-8.5, 0, -3.5), GARZA + Vector3(8.5, 0, -5.0)]})
	_plantas(GARZA, [["junco", -5.2, 0.2, 2.2], ["junco", 5.4, -0.2, 2.4], ["rizo", 4.6, 1.2, 1.4]])
	_accion("nido", GARZA + Vector3(0, 0, 0.2), 2.4, 1.0, "Mirar", "el nido", func() -> void: main.pensar("nido"))
	# la niebla que repite lo que Malva dice
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/soft_sprite.gdshader")
	m.set_shader_parameter("tex", main._tex("neblina"))
	m.set_shader_parameter("color", Color("e9eeec"))
	m.set_shader_parameter("opacity", 0.34)
	for i in 9:
		var p := NIEBLA + Vector3(rng.randf_range(-9, 9), 0, rng.randf_range(-6, 6))
		var mi: MeshInstance3D = main._upright(fijos, p, Vector2(rng.randf_range(6.5, 9.5), rng.randf_range(2.6, 3.8)), m, -0.6)
		mi.sorting_offset = 4.0
		bancos.append([mi, mi.position, rng.randf() * TAU])
	_accion("eco", NIEBLA + Vector3(0, 0, 2), 6.0, 1.6, "Decir", "algo", func() -> void:
		main.pensar("eco_%d" % (1 + ficha_n % 3))
		ficha_n += 1, {"si": func() -> bool: return eco == ""})

# ---------- selva ----------
func _selva() -> void:
	var ch: MeshInstance3D = main._flat(fijos, LLUVIA, Vector2(7.4, 3.2), 0.0, main._mat_pintado(main.playa.dibujo("charco_reves"), 0.0, 0.0, true))
	ch.position.y = 0.025
	lluvia = CPUParticles3D.new()
	lluvia.amount = 46
	lluvia.lifetime = 1.3
	lluvia.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	lluvia.emission_box_extents = Vector3(3.1, 0.05, 1.1)
	lluvia.direction = Vector3.UP
	lluvia.spread = 0.0
	lluvia.gravity = Vector3(0, 1.6, 0)
	lluvia.initial_velocity_min = 2.2
	lluvia.initial_velocity_max = 3.4
	var g := Gradient.new()
	g.set_color(0, Color(0.36, 0.42, 0.70, 0.75))
	g.set_color(1, Color(0.36, 0.42, 0.70, 0.0))
	lluvia.color_ramp = g
	var qm := QuadMesh.new()
	qm.size = Vector2(0.045, 0.62)
	var mt := StandardMaterial3D.new()
	mt.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mt.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mt.vertex_color_use_as_albedo = true
	qm.material = mt
	lluvia.mesh = qm
	lluvia.position = LLUVIA
	fijos.add_child(lluvia)
	_plantas(LLUVIA, [["hojaza", -4.6, -1.6, 3.0], ["helecho", 4.6, -1.2, 2.4], ["flortinta", -4.2, 0.8, 1.2]])
	_accion("lluvia", LLUVIA + Vector3(0, 0, 0.4), 2.6, 1.4, "Tocar", "la lluvia", func() -> void: _tocar(LLUVIA, "lluvia_toca"))
	_aguada(TEMPLO + Vector3(0, 0, 0.6), Vector2(15, 6), "8d8aa4")
	_cosa("templo", TEMPLO, 9.0, [[-4.6, -1.5, 1.25, 4.6, -1.5]])
	_plantas(TEMPLO, [["hojaza", -7.4, -1.4, 3.4], ["tintero", 8.0, -3.0, 6.4], ["hojaza", 7.2, -0.6, 2.8], ["flortinta", -6.4, 0.9, 1.3], ["brillo", 6.3, 1.0], ["brillo", -5.0, 1.3]])
	_accion("murales", TEMPLO + Vector3(-3.1, 0, 0.5), 1.9, 2.4, "Mirar", "los murales", func() -> void:
		for i in 3:
			main.pensar("mural_%d" % (i + 1)))
	_circulo("templo", TEMPLO + Vector3(0.6, 0, 0.5), 2.6)
	# la pantera pasa de una mancha a otra
	var pt: Array = [PANTERA, PANTERA + Vector3(-7.5, 0, -4.5), PANTERA + Vector3(6.5, 0, -6.5)]
	for p: Vector3 in pt:
		_aguada(p, Vector2(6.4, 3.4), "4d4766")
	_jefe("pantera", "pantera", PANTERA, 2.7, "a la pantera", {"modo": "va", "huye_m": 5.0, "topes": [-1.2, 1.2, -0.3, 0.5], "puntos": pt, "ritmo": 4.0})

# ---------- montes ----------
func _montes() -> void:
	_jefe("carnero", "carnero", CARNERO, 3.4, "al carnero", {"topes": [-0.9, 1.1, -0.3, 0.6], "huye_m": 4.4, "ritmo": 4.2})
	_plantas(CARNERO, [["laja", -4.0, -1.8, 2.8], ["pino", 4.2, -1.6, 4.0], ["cojin", -2.8, 0.8, 0.7]])
	var mi := _cosa("mina", MINA, 8.2, [[-4.2, -1.5, 1.3, 4.2, -1.5]])
	_encendido("mina_luz", mi, MINA, 0.55, 4.6, 1.6)
	_plantas(MINA, [["pino", -7.2, -1.4, 4.2], ["laja", 7.0, -1.2, 2.6], ["mojon", -5.6, 1.2, 1.3], ["cojin", 5.4, 1.0, 0.7]])
	_accion("mina", MINA + Vector3(0, 0, 0.4), 2.6, 2.4, "Llamar", "a la mina", func() -> void:
		main.pensar("mina_llama")
		golpe_t = 3.2)
	for i in 2:
		maquina_mi.append(_cosa("maquina_%d" % i, MAQUINA, 6.2, [[-3.2, -0.9, 1.0, 3.2, -0.9]] if i == 0 else [], false, "maquina"))
	maquina_mi[1].visible = false
	maquina_mi.append(_luz(MAQUINA + Vector3(-1.2, 2.8, 0.4), 5.0, 0.9))
	maquina_mi[2].visible = false
	_plantas(MAQUINA, [["pino", -6.4, -1.6, 4.6], ["laja", 6.2, -1.4, 3.2], ["cojin", -4.8, 1.0, 0.7]])
	_accion("maquina", MAQUINA + Vector3(0.8, 0, 0.6), 3.0, 2.6, "Despertar", "la máquina", func() -> void: main.regiones.despertar(),
		{"si": func() -> bool: return not main.regiones.maquina and not main.regiones.todo, "aviso": func() -> String: return main.regiones.falta_maquina()})

func maquina_lista() -> void:
	var si: bool = main.regiones.maquina or main.regiones.todo
	for i in 3:
		maquina_mi[i].visible = si == (i > 0)

# ---------- la ciudad del lago ----------
func _ciudad() -> void:
	for q: Array in [["arco", Vector3(231.5, 0, -131.5), 8.0, [[-3.1, -0.3, 0.75], [3.1, -0.3, 0.75]], false], ["torre_reloj", Vector3(244, 0, -158), 13.0, [[-1.2, -1.0, 1.2, 1.2, -1.0]], false],
			["torre_cupula", Vector3(231, 0, -150), 8.4, [[-1.3, -0.9, 1.1, 1.3, -0.9]], false], ["casa_hundida", Vector3(262, 0, -172), 5.6, [[-1.9, -0.8, 0.95, 1.9, -0.8]], false],
			["casa_hundida", Vector3(284, 0, -187), 6.2, [[-2.1, -0.8, 1.0, 2.1, -0.8]], true], ["casa_hundida", Vector3(259, 0, -132), 5.2, [[-1.8, -0.8, 0.9, 1.8, -0.8]], true],
			["torre_cupula", Vector3(286, 0, -150), 7.0, [[-1.1, -0.8, 0.95, 1.1, -0.8]], true]]:
		var mi := _cosa(q[0], q[1], q[2], q[3], q[4])
		_encendido(q[0] + "_luz", mi, q[1], 0.16, 4.2, 1.8)
	_cosa("estela", CIUDAD, 3.4, [[-0.5, -0.3, 0.5, 0.5, -0.3]])
	_circulo("ciudad", CIUDAD, 2.8)
	_plantas(CIUDAD, [["brillo", -2.0, 0.6], ["brillo", 2.2, 0.2], ["helecho", -2.6, -0.8, 1.8]])
	_jefe("centinela", "centinela", CENTINELA, 7.6, "al centinela", {"topes": [-1.6, 1.6, -0.4, 0.9], "mira_m": 13.0, "huye_m": 5.4, "gira": false, "ritmo": 6.0})
	_accion("torre", Vector3(244, 0, -157.6), 3.0, 2.6, "Mirar", "el reloj", func() -> void: main.pensar("reloj"))

# ---------- acantilados de sal ----------
func _sal() -> void:
	_jefe("cangrejo", "cangrejo_sal", CANGREJO, 3.5, "la roca", {"modo": "roca", "topes": [-1.1, 1.1, -0.4, 0.85], "mira_m": 8.5, "huye_m": 3.6, "gira": false, "ritmo": 3.0})
	_plantas(CANGREJO, [["sal", -4.4, -1.6, 2.8], ["cristal", 4.2, -1.2, 1.6], ["seca", 3.0, 0.9, 1.0]])
	var mi := _cosa("archivo", ARCHIVO, 10.4, [[-1.9, -1.1, 1.3, 1.9, -1.1]])
	_encendido("archivo_luz", mi, ARCHIVO, 0.0, 5.6, 2.0)
	_plantas(ARCHIVO, [["sal", -6.0, -1.6, 3.4], ["cristal", 5.6, -0.8, 2.0], ["seca", -4.0, 1.0, 1.1], ["seca", 4.4, 1.4, 1.0]])
	_accion("archivo", ARCHIVO + Vector3(0, 0, 0.5), 2.4, 2.8, "Tocar", "la puerta", func() -> void:
		main.golpe_sfx(0.6, 1.5)
		if not main.cielo.es_noche():
			_tocar(ARCHIVO, "archivo_dia")
			return
		ficha_n += 1
		main.historia.una_vez("archivo_noche")
		main.pensar("ficha_%d" % (1 + ficha_n % 4)))
	for q: Array in [["monton_1", -3.4, 0.0, 2.3], ["monton_2", 0.4, -0.6, 2.2], ["monton_1", 4.0, 0.2, 1.9], ["monton_1", -6.6, -2.4, 2.6], ["monton_1", 7.2, -2.2, 2.4]]:
		var p := SALINAS + Vector3(q[1], 0, q[2])
		if Terreno.costa(p) > 1.4:
			_cosa(q[0], p, q[3], [[-0.5, -0.2, 0.55, 0.5, -0.2]], false, "monton")
	_accion("salinas", SALINAS + Vector3(0.4, 0, 0.2), 2.6, 1.6, "Mirar", "la sal apilada", func() -> void: _tocar(SALINAS, "salinas_mira"))

# ---------- crater ----------
func _crater() -> void:
	_aguada(CORAZON, Vector2(14, 7), "a0564c")
	for q: Array in [[-5.4, 1.2, 1], [5.2, 1.8, 2], [0.4, 3.6, 1]]:
		main.pradera.acostado("grieta", q[2], fijos, CORAZON + Vector3(q[0], 0, q[1]), 5.4, rng.randf() * TAU)
	_jefe("corazon", "corazon", CORAZON, 7.2, "al corazón", {"topes": [-1.6, 1.6, -0.5, 1.0], "gira": false, "mira_m": 0.0, "huye_m": 4.8, "ritmo": 1.9})
	jefes.corazon.brillo = _luz(Vector3(0, 2.6, 0.4), 6.0, 0.9, jefes.corazon.n)
	_plantas(CORAZON, [["basalto", -6.8, -2.0, 4.2], ["basalto", 7.0, -2.2, 3.6], ["quemado", 9.4, -0.8, 3.6], ["ceniza", -4.6, 2.6, 1.0]])

# ---------- en vivo ----------
func mover(delta: float) -> void:
	if main.in_menu:
		return
	t += delta
	var yo: Vector3 = main.player.position
	for id: String in jefes:
		jefes[id].mover(delta)
	var noche: float = main.cielo.noche
	for l: Array in luces:
		var f: float = maxf(noche, l[2])
		l[0].visible = f > 0.02 and l[0].position.distance_to(yo) < 50.0
		l[1].set_shader_parameter("fuerza", f * (0.94 + 0.06 * sin(t * 2.2 + l[0].position.x)))
	_asomar(yo)
	_burbujear(delta, yo)
	_repetir(delta, yo)
	lluvia.emitting = LLUVIA.distance_to(yo) < 26.0
	# golpes de pico, muy adentro de la mina
	var d := MINA.distance_to(yo)
	if d < 24.0 and not main.parada():
		golpe_t -= delta
		if golpe_t <= 0.0:
			golpe_t = 0.42 if randf() < 0.6 else randf_range(2.0, 4.5)
			main.golpe_sfx(0.30 * (1.0 - d / 24.0), 2.8)
	# el corazon suena al latir
	var c: RefCounted = jefes.corazon
	d = CORAZON.distance_to(yo)
	var late: bool = c.cuadro == 1
	if d < 30.0 and late and not latido:
		main.golpe_sfx(0.75 * (1.0 - d / 30.0), 0.55)
	latido = late
	c.brillo.set_meta("fuerza", 0.2 if c.cuadro == 3 else 1.0 if late else 0.7)
	main.lentejo_n.metido = yo.distance_to(SALINAS) < 24.0 and main.regiones.region == Terreno.SAL

# cerca de algo alto: cuanto hay que alejarse, y se pinta entero aunque Malva no haya pasado por detras
func _asomar(yo: Vector3) -> void:
	cuanto = 0.0
	if main.parada():
		return
	for g: Array in GRANDES:
		var p: Vector3 = g[0]
		var dx := absf(p.x - yo.x)
		var dz := yo.z - p.z               # solo si esta delante (al norte)
		if dz < -2.0 or dz > 17.0 or dx > 17.0:
			continue
		var a: float = (1.0 - smoothstep(9.0, 16.0, Vector2(dx, dz).length())) * smoothstep(-2.0, 1.0, dz)
		if a <= 0.0:
			continue
		cuanto = maxf(cuanto, a * clampf(g[1] * 1.25 - 3.2, 0.0, 9.5))
		main.frame_stamps.append({"pos": Vector2(p.x, p.z - g[1] * 0.4) * main.PX_PER_M, "angle": 0.0, "size": Vector2(g[1] * 1.3 + 4.0, g[1] * 1.3 + 3.0) * main.PX_PER_M, "alpha": 0.05 * a, "tex": main.round_tex})

func _burbujear(delta: float, yo: Vector3) -> void:
	var c: RefCounted = jefes.sapo
	var cerca := SAPO.distance_to(yo) < 30.0
	for b: Dictionary in burbujas:
		b.t += delta
		var v: float = b.t
		b.mi.visible = cerca and v > 0.0 and v < 7.4
		if v > 9.3:
			b.t = 0.0 if c.cuadro != 3 else 9.3       # escondido no sopla
			b.h = Vector2(randf_range(-1.0, -0.5), randf_range(0.75, 1.15))
		if not b.mi.visible:
			continue
		var h: Vector2 = b.get_or_add("h", Vector2(-0.7, 0.9))
		var crece := smoothstep(0.0, 1.8, v) * h.y * (1.0 + 0.25 * smoothstep(7.2, 7.4, v))
		b.mi.scale = Vector3(crece, crece, 1.0)
		var sale := maxf(v - 1.8, 0.0)
		b.mi.position = SAPO + Vector3(-0.9, 1.5, 0.5) + Vector3(h.x * sale * 0.42 + sin(v * 0.9) * 0.12, sale * 0.26, sale * 0.06)
		if v + delta >= 7.4 and v < 7.4 and SAPO.distance_to(yo) < 14.0:
			main.golpe_sfx(0.10, 3.4)

# la niebla devuelve la ultima frase de Malva, tarde y con otra voz
func _repetir(delta: float, yo: Vector3) -> void:
	var d := NIEBLA.distance_to(yo)
	for b: Array in bancos:
		b[0].visible = d < 40.0
		b[0].position = b[1] + Vector3(sin(t * 0.2 + b[2]) * 1.4, 0, cos(t * 0.15 + b[2]) * 0.5)
	if d > 14.0:
		eco = ""
		return
	var dl: Node = main.dialogos
	if eco == "" and dl.t_queda > 0.0 and dl.t_quien == "malva" and dl.t_texto.text != dijo:
		dijo = dl.t_texto.text
		eco = dijo
		eco_t = ECO_S
	if eco != "":
		eco_t -= delta
		if eco_t <= 0.0 and not dl.pensando():
			dl.cola.append(["duda", "…%s" % eco.to_lower(), "eco"])
			eco = ""
