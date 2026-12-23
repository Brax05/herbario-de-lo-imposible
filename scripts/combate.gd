extends RefCounted
# El pincel de Malva: tres golpes que se encadenan, la voltereta, el remolino (habilidad), la vida y lo que pasa al recibir un golpe.
# Sus movimientos: textures/anim/malva_combate.png y datos/pincel_poses.json (tools/gen_combate.py). El pincel es un dibujo aparte
# que sigue la mano; los Borrones estan en scripts/enemigos.gd.

const MORADO := Color("7b4fa0")
const FILA := {"barrido": 0, "reves": 1, "brochazo": 2, "voltereta": 3, "golpe": 4, "remolino": 5, "guardia": 6, "frena": 7}
# t: segundos de cada cuadro; pega: entre que cuadros toca; corta: desde cual se puede encadenar; paso: metros que avanza
const GOLPES := [
	{"fila": "barrido", "t": [0.05, 0.05, 0.06, 0.035, 0.045, 0.06, 0.08, 0.09], "pega": [3, 5], "corta": 5, "paso": 0.55, "alcance": 1.85, "abre": 1.25, "lado": 1.0, "dano": 1.0, "empuja": 4.2, "sfx": "golpe_aire_1"},
	{"fila": "reves", "t": [0.04, 0.045, 0.055, 0.035, 0.045, 0.06, 0.08, 0.09], "pega": [3, 5], "corta": 5, "paso": 0.6, "alcance": 1.85, "abre": 1.3, "lado": -1.0, "dano": 1.0, "empuja": 4.2, "sfx": "golpe_aire_2"},
	{"fila": "brochazo", "t": [0.05, 0.06, 0.07, 0.08, 0.035, 0.09, 0.11, 0.10], "pega": [4, 6], "corta": 7, "paso": 0.95, "alcance": 2.1, "abre": 0.75, "lado": 1.0, "dano": 2.0, "empuja": 7.0, "sfx": "golpe_aire_1", "fuerte": true},
]
const REMOLINO := {"fila": "remolino", "t": [0.07, 0.09, 0.05, 0.05, 0.05, 0.05, 0.10, 0.10], "pega": [2, 6], "corta": 7, "paso": 0.0, "alcance": 2.9, "abre": 3.1, "lado": 1.0, "dano": 2.0, "empuja": 8.0, "sfx": "especial", "fuerte": true}
const RUEDA_S := 0.50
const RUEDA_M := 3.1
const RUEDA_ESPERA := 0.75
# Aliento: cuanto gasta cada cosa (1 = todo). Golpear siempre se puede, aunque no quede
const CORRER_S := 20.0            # segundos corriendo sin parar
const GASTA := {"rueda": 0.22, "golpe": 0.05, "fuerte": 0.10, "remolino": 0.20}
const VUELVE_QUIETA := 3.0        # segundos en llenarse, quieta y caminando
const VUELVE_ANDANDO := 5.0
const REPUESTA := 0.30            # con esto ya puede correr y rodar otra vez
const REMOLINO_ESPERA := 9.0
const LARGO := 1.06               # metros del pincel
const AGARRE := 0.42              # donde lo toma, de la cola a la punta
# en la espalda, por direccion: x, y en la celda, giro en grados (0 = punta a la derecha, 90 = abajo), si queda detras de ella
const ESPALDA := [[116, 170, -46, 1], [102, 172, -56, 1], [88, 190, -76, 0], [100, 190, -64, 0], [112, 190, -56, 0], [124, 190, -116, 0], [136, 190, -104, 0], [122, 172, -124, 1]]

var main: Node
var poses := {}
var tiene := false                # ya encontro el pincel
var vida := 5.0
var aliento := 1.0                # 0 a 1: correr, rodar y golpear lo gastan; vuelve solo
var sin_aliento := false          # se quedo en cero: no corre ni rueda hasta recuperar un poco
var niega := 0.0                  # 1 cuando pide algo para lo que no le alcanza (la ficha lo muestra)
var respira_t := 0.0              # espera antes de empezar a recuperar
var accion := ""                  # "", golpe, rueda, dolor, frena
var g := {}                       # el golpe en curso
var f := 0                        # cuadro
var ft := 0.0
var combo := 0
var combo_t := 0.0                # cuanto queda para seguir la cadena
var pedido := ""                  # lo que apreto durante el golpe anterior
var pedido_dir := Vector3.ZERO
var pedido_t := 0.0
var dir := Vector3(0, 0, 1)
var izq := false
var imp := Vector3.ZERO           # envion que se gasta
var ya := {}                      # a quien toco este golpe
var rueda_t := 0.0                # espera de la voltereta
var remolino_t := 0.0
var invul := 0.0
var pausa := 0.0                  # el instante en que todo se detiene al tocar
var pelea := 0.0                  # 0 tranquila, 1 con Borrones encima
var calma := 0.0                  # segundos sin pelear
var gotea_t := 0.0
var guardia_t := 0.0
var seguro := Vector3.INF         # ultimo lugar tranquilo
var seguro_t := 0.0
var desmayada := false
var pincel: MeshInstance3D
var pincel_mat: ShaderMaterial
var arcos: Array = []
var arco_n := 0
var polvos: Array = []
var polvo_n := 0
var gotas: Node2D                 # salpicaduras en la pantalla
var esquivas := 0

func _init(m: Node) -> void:
	main = m
	var j: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://datos/pincel_poses.json"))
	poses = j if j is Dictionary else {}
	pincel_mat = ShaderMaterial.new()
	pincel_mat.shader = load("res://shaders/character_sprite.gdshader")
	var tx: Texture2D = main._art("pincel_malva")
	if tx == null:
		tx = main._sheet("res://textures/pincel/pincel_malva.png")
	for k: Array in [["tex", tx], ["noise_tex", main.noise_tex], ["hair_top", 0.0], ["cloth_from", 2.0], ["frames", 1.0], ["rows", 1.0]]:
		pincel_mat.set_shader_parameter(k[0], k[1])
	pincel = main._upright(main.player, Vector3.ZERO, Vector2.ONE, pincel_mat)
	pincel.visible = false
	pincel.set_meta("prop", float(tx.get_height()) / tx.get_width())
	for i in 3:
		var am := ShaderMaterial.new()
		am.shader = load("res://shaders/arco.gdshader")
		am.set_shader_parameter("noise_tex", main.noise_tex)
		var mi: MeshInstance3D = main._flat(main, Vector3.ZERO, Vector2.ONE, 0.0, am)
		mi.visible = false
		mi.sorting_offset = 12.0
		arcos.append({"mi": mi, "mat": am, "t": 9.0, "barre": 0.12})
	for i in 10:
		var pm := ShaderMaterial.new()
		pm.shader = load("res://shaders/soft_sprite.gdshader")
		pm.set_shader_parameter("tex", main._tex("suave"))
		var mi: MeshInstance3D = main._upright(main, Vector3.ZERO, Vector2.ONE, pm)
		mi.visible = false
		polvos.append({"mi": mi, "mat": pm, "t": 9.0, "p": Vector3.ZERO, "v": Vector3.ZERO, "s": 0.4})
	gotas = Node2D.new()
	gotas.set_script(load("res://scripts/salpicaduras.gd"))
	gotas.noise = main.noise_tex
	gotas.espera = 1e9
	main.capa_ui.add_child(gotas)

func vida_max() -> float:
	return 7.0 if main.habilidades.tiene("cuero_duro") else 5.0

func ocupada() -> bool:
	return accion != ""

func puede() -> bool:
	return tiene and main.anims.has("combate") and not main.parada() and not main.leyendo and main.libreta_f < 0.0

# ---------- lo que pide el jugador ----------
# hacia: con el mouse, el punto del suelo que toco; si no, INF
func pedir(que: String, hacia := Vector3.INF) -> void:
	if que == "rueda":
		if not main.anims.has("combate") or main.parada() or main.leyendo:
			return
	elif not puede():
		return
	if que == "remolino" and not main.habilidades.tiene("salpicon"):
		return
	pedido = que
	pedido_t = 0.28
	var d: Vector3 = hacia - main.player.position if hacia != Vector3.INF else Vector3.ZERO
	d.y = 0.0
	pedido_dir = d.normalized() if d.length() > 0.2 else Vector3.ZERO
	_atender()

func _atender() -> void:
	if pedido == "" or accion == "dolor":
		return
	match pedido:
		"rueda":
			# corta cualquier golpe, salvo el instante en que pega
			if rueda_t <= 0.0 and accion != "rueda" and not (accion == "golpe" and f >= g.pega[0] and f <= g.pega[1]):
				if sin_aliento:
					pedido = ""
					niega = 1.0
					main._sfx("frena")
				else:
					_rodar()
		"golpe":
			if accion in ["", "frena"] or accion == "golpe" and f >= g.corta or accion == "rueda" and f >= 6:
				_golpear(GOLPES[combo % 3])
				combo = (combo + 1) % 3
		"remolino":
			if remolino_t <= 0.0 and (accion in ["", "frena"] or accion == "golpe" and f >= g.corta):
				remolino_t = REMOLINO_ESPERA
				combo = 0
				_golpear(REMOLINO)

func _quiere() -> Vector3:
	var q: Vector2 = main.controles.direccion()
	return Vector3(q.x, 0, q.y)

func _golpear(cual: Dictionary) -> void:
	g = cual
	gastar(GASTA.remolino if cual == REMOLINO else GASTA.fuerte if cual.has("fuerte") else GASTA.golpe)
	accion = "golpe"
	pedido = ""
	f = 0
	ft = 0.0
	ya = {}
	combo_t = 0.0
	var q := _quiere()
	dir = pedido_dir if pedido_dir != Vector3.ZERO else q.normalized() if q.length() > 0.3 else Vector3(sin(main.face_yaw), 0, cos(main.face_yaw))
	# ayuda de punteria: el Borron mas cercano hacia ese lado
	# (si no apunta a ningun lado, el que tenga mas cerca)
	var libre := pedido_dir == Vector3.ZERO and q.length() <= 0.3
	var b: Dictionary = main.enemigos.apuntar(main.player.position, dir, g.alcance + 1.5, PI if libre else 1.25)
	if not b.is_empty():
		var d: Vector3 = b.n.position - main.player.position
		d.y = 0.0
		if d.length() > 0.05:
			dir = d.normalized()
	if absf(dir.x) > 0.12:
		izq = dir.x < 0.0
	main.gestos.soltar()
	main.face_yaw = atan2(dir.x, dir.z)
	imp = main.vel * 0.35
	main._sfx(g.sfx)

# ---------- el aliento ----------
func gastar(n: float) -> void:
	aliento = maxf(0.0, aliento - n * (0.7 if main.habilidades.tiene("pies_ligeros") else 1.0))
	respira_t = 0.55
	if aliento <= 0.0 and not sin_aliento:
		sin_aliento = true
		respira_t = 0.8
		main.historia.una_vez("sin_aliento")

func respirar(n: float) -> void:
	aliento = minf(1.0, aliento + n)

# main.gd pregunta esto antes de dejarla correr
func puede_correr() -> bool:
	return not sin_aliento

func _respirar(delta: float) -> void:
	niega = maxf(0.0, niega - delta * 2.5)
	var v: float = main.vel.length()
	if main.running and accion == "" and v > main.walk_speed * 1.1:
		gastar(delta / CORRER_S)
		return
	respira_t -= delta
	if respira_t > 0.0 or accion != "":
		return
	var n: Node = main.necesidades
	var mal: float = 0.5 if n.visibles and minf(n.hambre, n.sed) <= 0.0 else 1.0
	respirar(delta * mal / (VUELVE_QUIETA if v < 0.3 else VUELVE_ANDANDO))
	if aliento >= REPUESTA:
		sin_aliento = false

func _rodar() -> void:
	gastar(GASTA.rueda)
	accion = "rueda"
	pedido = ""
	f = 0
	ft = 0.0
	combo = 0
	var ligera: bool = main.habilidades.tiene("pies_ligeros")
	rueda_t = RUEDA_ESPERA * (0.6 if ligera else 1.0)
	var q := _quiere()
	dir = q.normalized() if q.length() > 0.2 else Vector3(sin(main.face_yaw), 0, cos(main.face_yaw))
	if absf(dir.x) > 0.12:
		izq = dir.x < 0.0
	main.gestos.soltar()
	main.face_yaw = atan2(dir.x, dir.z)
	main._sfx("rodar")
	polvo(main.player.position, -dir, 3)

func _terminar() -> void:
	if accion == "golpe":
		guardia_t = 1.4
		combo_t = 0.45
	accion = ""
	f = 0
	ft = 0.0
	_atender()

# ---------- en vivo ----------
func mover(delta: float, pausado: bool) -> void:
	if pausado:
		pedido = ""
		if accion != "" and not desmayada:
			accion = ""
		_mover_restos(delta)
		return
	_mover_restos(delta)
	_respirar(delta)
	pausa = maxf(0.0, pausa - delta)
	rueda_t = maxf(0.0, rueda_t - delta)
	remolino_t = maxf(0.0, remolino_t - delta)
	invul = maxf(0.0, invul - delta)
	guardia_t = maxf(0.0, guardia_t - delta)
	main.malva_mat.set_shader_parameter("destello", 0.0 if invul <= 0.0 else 0.30 * (0.5 + 0.5 * sin(invul * 34.0)))
	if pedido != "":
		pedido_t -= delta
		if pedido_t <= 0.0:
			pedido = ""
		else:
			_atender()
	if accion == "" and combo > 0:
		combo_t -= delta
		if combo_t <= 0.0:
			combo = 0
	var cerca: bool = main.enemigos.peleando()
	pelea = move_toward(pelea, 1.0 if cerca else 0.0, delta * (1.8 if cerca else 0.45))
	calma = 0.0 if cerca else calma + delta
	# lejos de los Borrones se recupera sola
	var tope := vida_max()
	if tiene and calma > 7.0 and vida < tope:
		vida = minf(tope, vida + delta / 6.0)
	if calma > 6.0:
		seguro_t -= delta
		if seguro_t <= 0.0:
			seguro_t = 4.0
			seguro = main.player.position
	if accion != "" and pausa <= 0.0:
		_avanzar(delta)
	_gotear(delta)

func _avanzar(delta: float) -> void:
	ft += delta * (1.2 if accion == "golpe" and main.habilidades.tiene("resorte") else 1.0)
	imp *= exp(-9.0 * delta)
	match accion:
		"golpe":
			while accion == "golpe" and ft >= g.t[f]:
				ft -= g.t[f]
				if f == 7:
					_terminar()
					return
				f += 1
				if f == g.pega[0]:
					imp = dir * g.paso * 9.0
					_trazo()
				if f == g.corta:
					_atender()
			if accion == "golpe" and f >= g.pega[0] and f <= g.pega[1]:
				_tocar()
		"rueda":
			f = mini(int(ft / RUEDA_S * 8.0), 7)
			if ft >= RUEDA_S:
				polvo(main.player.position, dir, 2)
				_terminar()
		"dolor":
			f = mini(int(ft / 0.36 * 8.0), 7)
			if ft >= 0.36:
				_terminar()
		"frena":
			f = mini(int(ft / 0.28 * 8.0), 7)
			if ft >= 0.28:
				_terminar()

# la velocidad que manda el gesto; INF = camina normal
func velocidad() -> Vector3:
	match accion:
		"golpe": return imp if pausa <= 0.0 else Vector3.ZERO
		"dolor": return imp
		"rueda":
			var u := clampf(ft / RUEDA_S, 0.0, 1.0)
			var m := RUEDA_M * (1.25 if main.habilidades.tiene("pies_ligeros") else 1.0)
			return dir * m / RUEDA_S * (1.45 - 0.9 * u)
		"frena": return imp
	return Vector3.INF

# corriendo, da la vuelta de golpe: planta el pie y patina un poco antes de salir al otro lado
func revisar_vuelta(quiere: Vector3) -> void:
	var v: Vector3 = main.vel
	if accion == "" and main.anims.has("combate") and not main.gestos.activo() and v.length() > 3.9 and quiere.length() > 3.0 and v.normalized().dot(quiere.normalized()) < -0.45:
		accion = "frena"
		f = 0
		ft = 0.0
		imp = v
		dir = v.normalized()
		if absf(dir.x) > 0.12:
			izq = dir.x < 0.0
		main._sfx("frena")
		polvo(main.player.position + dir * 0.3, dir, 3)

# pone el cuadro de Malva; false si no hay gesto de combate
func animar() -> bool:
	if accion == "" or not main.anims.has("combate"):
		return false
	var cual: String = g.fila if accion == "golpe" else {"rueda": "voltereta", "dolor": "golpe", "frena": "frena"}[accion]
	main._cuadro("combate", FILA[cual], f, f, 0.0, izq)
	return true

func fila() -> String:
	return FILA.keys()[int(main.anim_prev.r)]

# donde esta la mano (o el hombro) en el cuadro que se ve
func pose() -> Array:
	return poses[fila()][int(main.anim_prev.f)]

# ---------- el golpe ----------
func _alcance() -> float:
	return g.alcance * (1.25 if main.habilidades.tiene("trazo_largo") else 1.0)

func _trazo() -> void:
	var r := _alcance()
	var a: Dictionary = arcos[arco_n]
	arco_n = (arco_n + 1) % arcos.size()
	a.t = 0.0
	a.barre = 0.11 if g.fila != "remolino" else 0.24
	a.mi.visible = true
	a.mi.position = main.player.position + Vector3(0, 0.62, 0) + dir * 0.15
	a.mi.rotation = Vector3(-PI * 0.5, -atan2(dir.z, dir.x), 0)
	a.mi.scale = Vector3(r * 2.0, r * 2.0, 1.0)
	a.mat.set_shader_parameter("abre", g.abre)
	a.mat.set_shader_parameter("lado", g.lado * (-1.0 if izq else 1.0))
	a.mat.set_shader_parameter("dentro", 0.34 if g.has("fuerte") else 0.46)
	a.mat.set_shader_parameter("azar", randf())
	# el suelo recupera el color por donde paso el pincel
	var n := 9 if g.abre > 2.0 else 5
	for i in n:
		var an: float = atan2(dir.z, dir.x) + lerpf(-g.abre, g.abre, i / float(n - 1))
		var q: Vector3 = main.player.position + Vector3(cos(an), 0, sin(an)) * r * 0.72
		main.frame_stamps.append({"pos": Vector2(q.x, q.z) * main.PX_PER_M, "angle": an + PI * 0.5, "size": Vector2(1.7, 1.2) * main.PX_PER_M, "alpha": 0.8})
	var pie: Vector3 = main.player.position + dir * r * 0.8
	if g.has("fuerte"):
		main._ground_mark(pie, Vector2(1.7, 1.2) * (1.6 if g.abre > 2.0 else 1.0), randf() * TAU, main.gota_texs[randi() % 4], MORADO, 3.0, 0.25)
		main.fisica.salpicar(pie + Vector3(0, 0.15, 0), dir * 1.4, 7, MORADO)
	else:
		main.fisica.salpicar(main.player.position + dir * r * 0.75 + Vector3(0, 0.6, 0), dir * 1.2, 2, MORADO)
	# el pasto se sacude
	for p: Dictionary in main.recoleccion.a_la_vista():
		if p.mi != null and p.tipo in ["helecho", "mata", "rizo", "cojin", "espiga", "bayas"] and p.p.distance_to(pie) < r * 0.75:
			main.sacudir(p.mi)

func _tocar() -> void:
	var dano: float = g.dano * (1.35 if main.habilidades.tiene("virola") else 1.0)
	var marca: bool = g.has("fuerte") or main.habilidades.tiene("tinta_marca")
	var n: int = main.enemigos.golpear(main.player.position, dir, _alcance(), g.abre, dano, g.empuja, marca, ya)
	if n > 0:
		pausa = 0.075 if g.has("fuerte") else 0.045
		main._sfx("golpe_fuerte" if g.has("fuerte") else "golpe_pincel")
		temblar(0.11 if g.has("fuerte") else 0.05)

var tiembla := 0.0
func temblar(cuanto: float) -> void:
	tiembla = maxf(tiembla, cuanto)

# lo que se corre la camara
func sacude(delta: float) -> Vector3:
	tiembla *= exp(-11.0 * delta)
	if tiembla < 0.004:
		return Vector3.ZERO
	var t := Time.get_ticks_msec() * 0.001
	return Vector3(sin(t * 71.0), 0, sin(t * 57.0 + 1.0)) * tiembla

# ---------- la vida ----------
# true si le dio
func recibir(dano: float, desde: Vector3) -> bool:
	if invul > 0.0 or desmayada or main.in_menu or main.en_escena or main.agenda.is_open:
		return false
	if accion == "rueda" and ft < RUEDA_S * 0.82:
		esquivas += 1
		return false
	var d: Vector3 = main.player.position - desde
	d.y = 0.0
	d = d.normalized() if d.length() > 0.02 else Vector3(0, 0, 1)
	vida = maxf(0.0, vida - dano)
	calma = 0.0
	invul = 1.1
	accion = "dolor"
	pedido = ""
	combo = 0
	f = 0
	ft = 0.0
	dir = d
	imp = d * 5.2
	izq = d.x > 0.0             # recibe el golpe de frente
	main.gestos.soltar()
	main.face_yaw = atan2(-d.x, -d.z)
	main._sfx("herida")
	temblar(0.16)
	main.fisica.salpicar(main.player.position + Vector3(0, 0.9, 0.1), d * 1.5, 9, MORADO)
	var pant: Vector2 = main.get_viewport().get_visible_rect().size
	gotas.gotear(Vector2(pant.x * (0.12 if d.x < 0.0 else 0.88), pant.y * randf_range(0.25, 0.6)), 74.0)
	main.historia.una_vez("primer_golpe")
	if vida <= 0.0:
		_desmayo()
	return true

func curar(n: float) -> void:
	vida = minf(vida_max(), vida + n)

# nunca muere: se le acaba la tinta, se sienta y despierta donde estaba tranquila
func _desmayo() -> void:
	desmayada = true
	main.en_escena = true
	accion = ""
	main.gestos.hacer([["sentar", 0, 7, 0.6, 1], ["despertar", 7, 0, 0.8, 1], ["dormir", 0, 8, 3.2, -1]])
	await main.get_tree().create_timer(1.1).timeout
	await main.fundir(1.0, 0.9, Color("f5f1e8"))
	main.enemigos.limpiar()
	main.llevar_a(seguro if seguro != Vector3.INF else main.player.position)
	vida = ceilf(vida_max() * 0.5)
	aliento = 1.0
	sin_aliento = false
	pelea = 0.0
	main.gestos.hacer(main.gestos.DESPERTAR, Vector3.INF, true, func() -> void:
		main.en_escena = false
		desmayada = false
		invul = 2.0
		main.pensar("desmayo"))
	main.fundir(0.0, 1.0)

# ---------- gotas y polvo ----------
# el pelo destine: gotea al correr, y mas si esta herida
func _gotear(delta: float) -> void:
	var v: float = main.vel.length()
	var mal := clampf(1.0 - vida / vida_max(), 0.0, 1.0)
	var ritmo := (1.5 if v > 3.4 else 0.0) + mal * 2.2
	if ritmo <= 0.05:
		return
	gotea_t -= delta * ritmo
	if gotea_t > 0.0:
		return
	gotea_t = randf_range(0.7, 1.2)
	var antes: Color = main.brush_pig
	main.brush_pig = MORADO
	main._spawn_drop(main.player.position + Vector3(randf_range(-0.12, 0.12), 1.25, -0.1), main.vel * 0.25, randf_range(0.04, 0.065))
	main.brush_pig = antes

func polvo(p: Vector3, hacia: Vector3, n: int) -> void:
	if Terreno.cerca_del_agua(p, 0.6):
		main.fisica.salpicar(p + Vector3(0, 0.05, 0), hacia, n * 2)
		return
	var c := Color("e9dcbc") if Terreno.arena(p) > 0.5 else Color("d9d3bd")
	for i in n:
		var q: Dictionary = polvos[polvo_n]
		polvo_n = (polvo_n + 1) % polvos.size()
		q.t = 0.0
		q.p = p + Vector3(randf_range(-0.2, 0.2), 0.12, randf_range(-0.1, 0.15))
		q.v = hacia * randf_range(0.5, 1.5) + Vector3(randf_range(-0.5, 0.5), randf_range(0.15, 0.5), 0)
		q.s = randf_range(0.35, 0.6)
		q.mat.set_shader_parameter("color", c)
		q.mi.visible = true

func _mover_restos(delta: float) -> void:
	for a: Dictionary in arcos:
		if a.t > 1.0:
			continue
		a.t += delta
		a.mat.set_shader_parameter("p", smoothstep(0.0, 1.0, a.t / a.barre) * 1.02)
		a.mat.set_shader_parameter("seca", clampf((a.t - a.barre) / 0.34, 0.0, 1.0))
		if a.t > a.barre + 0.36:
			a.t = 9.0
			a.mi.visible = false
	for q: Dictionary in polvos:
		if q.t > 1.0:
			continue
		q.t += delta
		q.v *= exp(-4.0 * delta)
		q.p += q.v * delta
		var u: float = clampf(q.t / 0.6, 0.0, 1.0)
		q.mi.position = q.p
		q.mi.scale = Vector3(q.s, q.s * 0.7, 1.0) * lerpf(0.5, 1.5, sqrt(u))
		q.mat.set_shader_parameter("opacity", 0.42 * (1.0 - u) * minf(u * 8.0, 1.0))
		if u >= 1.0:
			q.t = 9.0
			q.mi.visible = false

# ---------- el pincel: en la mano o en la espalda ----------
const EN_GESTO := {"agachar": [22, 50, 34], "beber": [20, 54, 38], "apoyar": [5, 3, 4]}
var g_pincel := 0.0
func seguir_mano() -> void:
	var gesto: String = main.gestos.actual()
	var de_gesto: bool = main.anim_state in ["gestos", "dormir", "orilla", "fuego"]
	pincel.visible = tiene and main.anim_state != "libreta" and accion != "rueda" and (not de_gesto or EN_GESTO.has(gesto))
	if not pincel.visible:
		return
	var x: float
	var y: float
	var giro: float
	var detras: bool
	var agarre := AGARRE
	if main.anim_state == "combate" and not poses.is_empty():
		var q := pose()
		x = q[0]
		y = q[1]
		giro = q[2]
		detras = q[3] > 0.5
		if main.anim_prev.e > 0.5:
			x = 224.0 - x
			giro = 180.0 - giro
	else:
		var q: Array = ESPALDA[2 if de_gesto else main.anim_row]
		x = q[0]
		y = q[1]
		giro = q[2]
		detras = q[3] == 1
		agarre = 0.5
		if de_gesto:
			var k: float = clampf(main.anim_prev.f / 7.0, 0.0, 1.0) if gesto != "beber" else 1.0
			x += EN_GESTO[gesto][0] * k
			y += EN_GESTO[gesto][1] * k
			giro += EN_GESTO[gesto][2] * k
			if main.gestos.izquierda:
				x = 224.0 - x
				giro = 180.0 - giro
		elif main.anim_state in ["caminar", "correr"]:
			giro += sin(main.step_phase) * (3.0 if main.corre else 1.3)
	var va: Vector2 = main.corrida(main.ANIM_FEET - y)
	x += va.x
	y += va.y
	var m: float = main.MALVA_SCALE / main.ANIM_PX_PER_M
	var pr := deg_to_rad(main.UPRIGHT_PITCH)
	var arriba := Vector3(0, cos(pr), -sin(pr))
	var camara := Vector3(0, sin(pr), cos(pr))
	var an := -deg_to_rad(giro)
	var eje := Vector3(1, 0, 0) * cos(an) + arriba * sin(an)
	var base := Basis(Vector3.RIGHT, -pr) * Basis(Vector3.BACK, an)
	pincel.transform = Transform3D(base.scaled_local(Vector3(LARGO, LARGO * float(pincel.get_meta("prop")), 1.0)),
		Vector3((x - 112.0) * m, 0, 0) + arriba * ((main.ANIM_FEET - y) * m) + Vector3(0, 0, 0.05) + camara * (-0.05 if detras else 0.07) + eje * (0.5 - agarre) * LARGO)
	pincel.sorting_offset = -0.5 if detras else 0.5

# ---------- guardado ----------
func estado() -> Dictionary:
	return {"tiene": tiene, "vida": snappedf(vida, 0.01), "pintados": main.enemigos.pintados}

func poner_estado(d: Dictionary) -> void:
	tiene = bool(d.get("tiene", false))
	vida = clampf(float(d.get("vida", 5.0)), 1.0, vida_max())
	main.enemigos.pintados = int(d.get("pintados", 0))
	main.enemigos.mostrar_altar()
