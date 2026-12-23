extends RefCounted
# Malva prende la fogata (textures/anim/malva_fuego.png, tools/gen_fuego.py): camina hasta su lado, se arrodilla,
# frota un palito hasta que sale humo, sopla la brasa y la llama crece. Se mantiene el boton; si lo suelta, se para
# y la proxima vez sigue donde iba. Con una rama seca (sola = true) lo hace sin que haya que mantener nada.

const TODO_S := 5.4                # lo que tarda en total
const SOPLA := 0.55                # desde aqui ya hay brasa: deja el palito y sopla
const BRASA := Vector2(0.044, 0.42)   # donde esta la brasa en el dibujo de la fogata: metros a la derecha y hacia arriba
const PUNTA := 0.741               # de Malva a la punta del palito, en metros (gen_fuego.py: PUNTA)
const VUELTA_FROTA := 0.66
const VUELTA_SOPLA := 1.45
const SOBRA := 1.9                 # se queda mirando como crece

signal encendida

var main: Node
var playa: RefCounted
var fase := ""                     # va, baja, frota, sopla, prende, sale
var sola := false
var frota := 0.0
var suelto := 0.0
var t := 0.0
var golpe := -1
var aviva := 0.0                   # sube con cada soplo
var humo_t := 0.0
var capas := false                 # Malva esta metida entre el fondo y el frente de la fogata
var frente: MeshInstance3D
var brasa: MeshInstance3D
var soplo: MeshInstance3D
var soplo_t := 9.0
var nubes: Array[Dictionary] = []
var nubes_n := 0
var arriba := Vector3.UP
var hacia := Vector3.BACK

func _init(m: Node, p: RefCounted) -> void:
	main = m
	playa = p
	var pr := deg_to_rad(main.UPRIGHT_PITCH)
	arriba = Vector3(0, cos(pr), -sin(pr))
	hacia = Vector3(0, sin(pr), cos(pr))

# mientras hay que mantener el boton
func pide() -> bool:
	return not sola and fase in ["va", "baja", "frota", "sopla"]

func donde_brasa() -> Vector3:
	return playa.FOGATA + Vector3(BRASA.x, 0, 0) + arriba * BRASA.y

func _mat(tx: Texture2D, a := 0.0) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/humo.gdshader")
	m.set_shader_parameter("tex", tx)
	m.set_shader_parameter("opacity", a)
	return m

func _preparar() -> void:
	if brasa != null:
		return
	var tam := Vector2(1.35 * 360.0 / 244.0, 1.35)
	brasa = main._upright(playa.fijos, playa.FOGATA, tam, _mat(playa.dibujo("fogata_brasa")), -1.35 * 0.03)
	brasa.position += hacia * 0.07
	# lo que queda delante de Malva cuando se arrodilla: las piedras y las puntas de las ramas
	frente = main._upright(playa.fijos, playa.FOGATA, tam, main._mat_pintado(playa.dibujo("fogata_frente_0"), 0.0, 0.0, true), -1.35 * 0.03)
	frente.position += hacia * 0.05
	frente.visible = false
	soplo = main._upright(playa.fijos, playa.FOGATA, Vector2(0.62, 0.31), _mat(playa.dibujo("soplo")))
	soplo.visible = false

func _humos() -> void:
	for i in 14:
		var mi: MeshInstance3D = main._upright(playa.fijos, playa.FOGATA, Vector2.ONE, _mat(playa.dibujo("humo_%d" % (i % 3 + 1))))
		mi.visible = false
		mi.sorting_offset = 0.6
		nubes.append({"mi": mi, "m": mi.material_override, "u": 1.0, "dura": 1.0, "p": Vector3.ZERO, "v": Vector2.ZERO, "tam": 1.0, "a": 1.0, "giro": 0.0, "fase": 0.0})

# una nubecita que sube, se abre y se deshace
func nube(tam: float, a: float, abre := 0.12) -> void:
	if nubes.is_empty():
		_humos()
	var n := nubes[nubes_n]
	nubes_n = (nubes_n + 1) % nubes.size()
	n.u = 0.0
	n.dura = randf_range(1.5, 2.3)
	n.p = donde_brasa() + Vector3(randf_range(-abre, abre), 0, 0) + hacia * 0.05
	n.v = Vector2(randf_range(-0.05, 0.16), randf_range(0.42, 0.66))
	n.tam = tam * randf_range(0.8, 1.2)
	n.a = a
	n.giro = randf_range(-0.5, 0.5)
	n.fase = randf() * TAU
	(n.mi as MeshInstance3D).visible = true

func _mover_nubes(delta: float) -> void:
	for n in nubes:
		if n.u >= 1.0:
			continue
		n.u = minf(1.0, n.u + delta / n.dura)
		var u: float = n.u
		var mi: MeshInstance3D = n.mi
		if u >= 1.0:
			mi.visible = false
			continue
		# frena al subir, se va hacia un lado y ondula
		var s := 1.0 - (1.0 - u) * (1.0 - u)
		mi.position = n.p + arriba * (n.v.y * n.dura * s) + Vector3(n.v.x * n.dura * u * u * 1.6 + sin(n.fase + u * 4.0) * 0.07 * u, 0, 0)
		var k: float = n.tam * lerpf(0.30, 1.0, sqrt(u))
		mi.scale = Vector3(k * 1.17, k, 1.0)
		mi.rotation.z = n.giro * u
		n.m.set_shader_parameter("opacity", n.a * smoothstep(0.0, 0.14, u) * (1.0 - smoothstep(0.42, 1.0, u)))

# ---------- empezar y soltar ----------
func empezar(por_si_sola := false) -> void:
	if fase != "":
		return
	_preparar()
	sola = por_si_sola
	if sola:
		frota = 0.44
	fase = "va"
	t = 0.0
	suelto = 0.0
	var f: Vector3 = playa.FOGATA
	var lado := 1.0 if main.player.position.x > f.x else -1.0
	# el palito tiene que caer justo en la brasa
	var z: float = -BRASA.y / sin(deg_to_rad(main.UPRIGHT_PITCH))
	if main.anims.has("fuego"):
		await main.pasear(f + Vector3(BRASA.x + PUNTA * lado, 0, z))
	if fase != "va":
		return
	_capas(true)
	fase = "baja"
	main.gestos.hacer([["arrodillarse", 0, 7, 0.75, 1], _bucle()] if main.anims.has("fuego") else main.gestos.TOMAR, f)

func _bucle() -> Array:
	return ["soplar", 0, 8, VUELTA_SOPLA, -1] if frota >= SOPLA else ["frotar", 0, 8, VUELTA_FROTA, -1]

func _capas(si: bool) -> void:
	capas = si
	var fondo: MeshInstance3D = playa.fondo_fogata()
	if fondo != null:
		fondo.sorting_offset = -1.6 if si else 0.0
	frente.visible = si and not playa.fuego_vivo

func _soltar() -> void:
	fase = ""
	main.gestos.soltar([["arrodillarse", 7, 0, 0.55, 1]])

func mover(delta: float) -> void:
	_mover_nubes(delta)
	t += delta
	# se levanto y se fue: la fogata vuelve a ser un solo dibujo
	if capas and fase == "" and not main.gestos.activo() and main.player.position.distance_to(playa.FOGATA) > 1.15:
		_capas(false)
	if brasa != null:
		_brillo(delta)
	match fase:
		"va":
			_boton(delta)
		"baja":
			_boton(delta)
			if fase == "baja" and main.gestos.actual() in ["frotar", "soplar"]:
				fase = "sopla" if frota >= SOPLA else "frota"
				golpe = -1
			elif not main.gestos.activo():
				fase = "frota"
		"frota", "sopla":
			_boton(delta)
			if fase != "":
				_trabajar(delta)
		"prende":
			if t > (1.3 if sola else SOBRA):
				_salir()

func _boton(delta: float) -> void:
	suelto = 0.0 if sola or Input.is_action_pressed("tomar") else suelto + delta
	if suelto > 0.35:
		if fase == "va":
			fase = ""
			main.paseo = Vector3.INF
		else:
			_soltar()

func _trabajar(delta: float) -> void:
	if suelto == 0.0:
		frota = minf(1.0, frota + delta / (TODO_S * (0.62 if sola else 1.0)))
	if fase == "frota" and frota >= SOPLA:
		fase = "sopla"
		golpe = -1
		main.gestos.soltar([["soplar", 0, 0, 0.12, 1], _bucle()])
	var paso: float = main.gestos.avance()
	if fase == "frota":
		# cada vez mas rapido
		main.gestos.ritmo(lerpf(VUELTA_FROTA, 0.42, frota / SOPLA))
		var g := int(paso * 4.0)
		if g != golpe:
			golpe = g
			_sonar("frotar", 0.92 + frota * 0.5 + randf() * 0.08, -9.0 + frota * 6.0)
			if frota > 0.2 and randf() < 0.35:
				main.fisica.salpicar(donde_brasa(), Vector3(0, -0.6, 0), 1, Color("6d5a4c"))
	else:
		var g := 1 if paso > 0.50 else 0
		if g != golpe:
			golpe = g
			if g == 1:
				soplo_t = 0.0
				_sonar("soplo", randf_range(0.95, 1.08), -7.0)
	humo_t -= delta
	if frota > 0.14 and humo_t <= 0.0:
		humo_t = lerpf(0.55, 0.20, frota) * randf_range(0.8, 1.2) * (0.6 if aviva > 0.5 else 1.0)
		nube(lerpf(0.34, 0.80, frota), lerpf(0.45, 0.85, frota))
	if frota >= 1.0:
		_prender()

func _sonar(n: String, tono: float, db: float) -> void:
	if main.sfx.has(n):
		main.sfx[n].pitch_scale = tono
		main.sfx[n].volume_db = db
		main.sfx[n].play()

# la brasa late sola y se aviva con cada soplo; las lineas del soplo van de la boca a la brasa
func _brillo(delta: float) -> void:
	soplo_t += delta
	var sopla := smoothstep(0.08, 0.3, soplo_t) * (1.0 - smoothstep(0.45, 1.1, soplo_t))
	if sopla > 0.6 and aviva <= 0.6:
		main.fisica.salpicar(donde_brasa(), Vector3(0, 0.4, 0), 3, Color("f0a24a"))
	aviva = maxf(sopla, move_toward(aviva, 0.0, delta * 1.6))
	var a := 0.0
	if fase != "prende" and not playa.fuego_vivo:
		a = smoothstep(0.34, 0.62, frota) * (0.52 + 0.10 * sin(t * 7.0) + 0.06 * sin(t * 17.3) + 0.42 * aviva)
	brasa.material_override.set_shader_parameter("opacity", minf(a, 1.0))
	brasa.visible = a > 0.01
	var u := soplo_t / 0.62
	soplo.visible = u < 1.0 and fase == "sopla"
	if soplo.visible:
		var lado := -1.0 if main.gestos.izquierda else 1.0
		var de: Vector3 = main.player.position + Vector3(0.66 * lado, 0, 0) + arriba * 0.52
		var a_donde := donde_brasa()
		soplo.position = de.lerp(a_donde, 0.18 + 0.5 * u) + hacia * 0.3
		soplo.rotation.z = -lado * 1.15
		soplo.scale = Vector3(lado * 0.62 * (0.6 + 0.5 * u), 0.36, 1.0)
		soplo.material_override.set_shader_parameter("opacity", sin(PI * clampf(u, 0.0, 1.0)) * 0.9)

func _prender() -> void:
	fase = "prende"
	t = 0.0
	frota = 0.0
	soplo_t = 9.0
	playa.construir("fogata")
	playa.prender(true)
	playa.crece = 0.0
	_capas(true)
	_sonar("prende", 1.0, -2.0)
	for i in 5:
		nube(randf_range(0.7, 1.1), 0.8, 0.25)
	main.fisica.salpicar(donde_brasa(), Vector3(0, 0.9, 0), 11, Color("e98a3a"))
	main.fisica.salpicar(donde_brasa(), Vector3(0, 1.3, 0), 6, Color("f7cf73"))
	main.gestos.soltar([["prende", 0, 3, 0.42, 1], ["prende", 4, 7, 1.7, 1]])

# se para, da un paso atras y se queda mirando el fuego
func _salir() -> void:
	fase = "sale"
	var lado := signf(main.player.position.x - playa.FOGATA.x)
	main.gestos.soltar([["levantarse", 0, 7, 0.7, 1]])
	while main.gestos.activo():
		await main.get_tree().process_frame
	await main.pasear(playa.FOGATA + Vector3(1.55 * lado, 0, 0.3))
	_capas(false)
	fase = ""
	if not sola:
		encendida.emit()

# de golpe, al saltar la escena o al cargar una partida
func cortar() -> void:
	if fase != "":
		fase = ""
		main.paseo = Vector3.INF
	if capas:
		_capas(false)
