extends RefCounted
# La playa: lo que hay en cada tramo de arena y sus lugares fijos (naufragio, base, poza y flores que brillan).
# El terreno (costa, arena, sendero) lo da scripts/terreno.gd. Los dibujos son provisionales (tools/gen_playa.py):
# si llega arte/cocotero_1.png, arte/barco.png, etc., se usa ese.

const CHUNK := 16.0
const NAUFRAGIO := Vector3(69, 0, 326)
const BASE := Vector3(34, 0, 224)
const MESA := Vector3(39.6, 0, 221.4)
const FOGATA := Vector3(35.6, 0, 227.6)
const POZA := Vector3(13, 0, 197)
const FLORES := Vector3(159, 0, 224)
const MALETA := NAUFRAGIO + Vector3(4.5, 0, 3.4)
const REFUGIO := BASE + Vector3(-5.4, 0, 0.4)
const FLORCITAS := POZA + Vector3(8.6, 0, 3.4)      # las primeras que responden a la voz
const SITIO := {"fogata": FOGATA, "refugio": REFUGIO}
const VERDES := [["helecho", 1.2, 2.4], ["mata", 0.9, 1.5], ["rojiza", 0.9, 1.4], ["hoja", 2.4, 3.6], ["palma", 1.9, 2.8], ["arbusto", 1.7, 2.6]]

var main: Node
var llamas: Array[MeshInstance3D] = []
var lena: MeshInstance3D
var frente: MeshInstance3D        # ramas y piedras que tapan la base del fuego
var mesa: Node3D
var fuego_vivo := false
var puesto := {}                  # lo que ya se construyo: fogata, refugio
var siluetas := {}
var florcitas: Array[Node3D] = []
var halos: Array = []             # [material, opacidad de siempre]
var habla_v := 0.0
var habla_si := false
var pregunta: Label3D
var charco: MeshInstance3D
var luz_fuego: Node3D
var s_fuego: AudioStreamPlayer
var mojada := 0.0
var fijos: Node3D
var t := 0.0

func _init(m: Node) -> void:
	main = m
	enc = load("res://scripts/encender.gd").new(m, self)
	for q: Array in [[NAUFRAGIO, 8.5], [BASE, 8.5], [POZA, 4.6], [FLORES, 5.5]]:
		main.reserved.append({"p": q[0], "r": q[1]})

func dibujo(n: String) -> Texture2D:
	var propio: Texture2D = main._art(n)
	if propio != null:
		return propio
	var mio := "res://textures/playa/%s.png" % n
	for otra: String in ["aldea", "regiones", "lugares"]:
		if not ResourceLoader.exists(mio):
			mio = "res://textures/%s/%s.png" % [otra, n]
	return load(mio)

# de pie, con sombra, en el plano del minimapa y con su tope para no atravesarlo
func _cosa(n: String, p: Vector3, alto: float, topes: Array = [], espejo := false, tipo := "") -> MeshInstance3D:
	var tx := dibujo(n)
	var mi: MeshInstance3D = main._poner(tx, fijos, p, alto, 0.0, 0.0, espejo)
	mi.position += mi.basis.y.normalized() * alto * 0.035      # que el suelo no le corte la base
	main.plano_cosas.append([tx, tipo if tipo != "" else n, p, alto, espejo])
	for o: Array in topes:
		# [x, z, radio] es un circulo; [x, z, radio, x2, z2], una pastilla entre los dos puntos
		main.solidos_fijos.append([Vector2(p.x + o[0], p.z + o[1]), o[2], Vector2(p.x + o[3], p.z + o[4]) if o.size() > 3 else null, null])
	return mi

func lugares_fijos() -> void:
	fijos = Node3D.new()
	main.add_child(fijos)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1912
	# ---- restos del naufragio
	var n := NAUFRAGIO
	_aguada(n + Vector3(-3, 0, -2), Vector2(13, 7), Color("d9c08e"), rng)
	_cosa("barco", n + Vector3(-3.4, 0, 0.9), 6.2, [[-2.7, -0.8, 1.0, 2.3, -0.8], [3.6, -0.45, 0.7, 4.4, -0.35], [-4.6, -0.25, 0.4]])
	_cosa("cajas", n + Vector3(3.6, 0, -1.4), 1.9, [[-0.6, -0.2, 0.65, 0.7, -0.2]])
	_cosa("deriva_1", n + Vector3(-6.0, 0, 4.6), 1.15, [[-0.8, 0, 0.35, 0.8, 0]], false, "deriva")
	_cosa("maleta", MALETA, 1.0, [[0, -0.1, 0.45]])
	for q: Array in [["rama", -0.6, 5.2], ["rama", 5.9, 1.0], ["rama", 2.0, -3.4], ["rama", -7.0, 2.6], ["piedra", -4.2, 6.6], ["piedra", 7.4, 2.8],
			["tela", 1.9, 1.5], ["tela", -5.4, 6.4], ["tela", 5.4, -2.2], ["tela", -2.6, 3.0], ["concha", 3.0, 8.0]]:
		main.recoleccion.poner(q[0], fijos, n + Vector3(q[1], 0, q[2]))
	main.fisica.poner("barril", n + Vector3(7.0, 0, -0.6))
	main.fisica.poner("cajon", n + Vector3(-1.2, 0, 6.2))
	main.fisica.poner("coco", n + Vector3(3.4, 0, 5.6))
	# ---- base
	var b := BASE
	main.recoleccion.poner("bayas", fijos, b + Vector3(-9.4, 0, -2.4))
	_aguada(b + Vector3(0.5, 0, 0.5), Vector2(13, 9), Color("e0c896"), rng)
	# ---- poza de agua dulce, al borde del bosque
	var agua: MeshInstance3D = main._flat(fijos, POZA, Vector2(7.4, 5.4), 0.0, main._mat_pintado(dibujo("poza")))
	agua.position.y = 0.02
	main.solidos_fijos.append([Vector2(POZA.x - 1.7, POZA.z + 0.1), 1.45, Vector2(POZA.x + 1.7, POZA.z + 0.1), null])
	main.recoleccion.poner("bayas", fijos, POZA + Vector3(-4.9, 0, -1.2))
	main.recoleccion.poner("bayas", fijos, POZA + Vector3(5.3, 0, 1.0))
	main.recoleccion.accion({"id": "beber_poza", "p": POZA - Vector3(1.7, 0, -0.1), "hasta": POZA + Vector3(1.7, 0, 0.1), "r": 2.7, "alto": 0.3, "verbo": "Beber",
		"hacer": func() -> void: main.necesidades.beber(POZA)})
	for q: Array in [["hoja", -2.4, -3.0, 3.4], ["helecho", 0.6, -3.1, 2.4], ["palma", 3.2, -2.5, 2.5], ["roca", 4.1, -0.9, 1.2], ["mata", -3.9, 1.2, 1.2], ["rojiza", 3.5, 2.2, 1.2], ["mata", 0.6, 3.1, 0.9]]:
		main._pieza(q[0], fijos, POZA + Vector3(q[1], 0, q[2]), q[3], rng)
	# las primeras flores que se encienden cuando Malva habla
	for q: Array in [[0.0, 0.0], [-0.9, 0.5], [0.8, 0.45]]:
		var de := fijos.get_child_count()
		main._glow_plant(fijos, FLORCITAS + Vector3(q[0], 0, q[1]), rng, q[0] == 0.0)
		for c: Node in fijos.get_children().slice(de):
			if c is MeshInstance3D and c.material_override is ShaderMaterial:
				var m: ShaderMaterial = c.material_override
				for par: String in ["opacity", "strength"]:
					if m.get_shader_parameter(par) != null and m.shader.resource_path.get_file() in ["soft_sprite.gdshader", "light_pool.gdshader"]:
						halos.append([m, par, m.get_shader_parameter(par)])
	# ---- flores que brillan
	var f := FLORES
	_aguada(f, Vector2(9.5, 6.0), Color("8fb3ae"), rng)
	for q: Array in [["arbol", 2.6, -4.6, 5.8], ["hoja", -2.8, -3.8, 3.4], ["helecho", 0.2, -3.6, 2.4], ["palma", -4.8, -1.9, 2.4]]:
		main._pieza(q[0], fijos, f + Vector3(q[1], 0, q[2]), q[3], rng)
	for q: Array in [[-3.2, -1.6], [-1.6, -2.2], [0.4, -1.9], [2.3, -2.4], [3.4, -0.4], [-2.2, 0.2], [2.0, 0.9], [-3.6, 1.7], [0.2, 2.6]]:
		main._glow_plant(fijos, f + Vector3(q[0], 0, q[1]), rng, q[0] in [-1.6, 3.4, 0.2])

func _aguada(p: Vector3, tam: Vector2, col: Color, rng: RandomNumberGenerator) -> void:
	main._mancha(fijos, p, tam, col, rng)

# ---------- construir ----------
const OBRA := {"fogata": ["fogata", 1.35], "refugio": ["refugio", 3.3]}

var obra := {}                    # partes ya hechas de lo que esta a medias: {"fogata": 2}
var obra_mi := {}

func _de_pie(tx: Texture2D, id: String, shader: String, corre := 0.0) -> MeshInstance3D:
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/%s.gdshader" % shader)
	m.set_shader_parameter("tex", tx)
	var alto: float = OBRA[id][1]
	return main._upright(fijos, SITIO[id], Vector2(alto * tx.get_width() / tx.get_height(), alto), m, alto * corre)

# a lapiz, solo la parte que sigue
func silueta(id: String, si: bool) -> void:
	if siluetas.has(id):
		siluetas[id].queue_free()
		siluetas.erase(id)
	var n: int = obra.get(id, 0) + 1
	if not si or puesto.has(id) or id == "fogata" and n == 4:
		return
	var mi := _de_pie(dibujo("silueta_%s_%d" % [id, n]), id, "soft_sprite", 0.006)
	var m: ShaderMaterial = mi.material_override
	m.set_shader_parameter("color", Color("2b2520"))
	m.set_shader_parameter("opacity", 0.9)
	siluetas[id] = mi

func hechas() -> Array:
	return puesto.keys()

# deja a la vista las primeras n partes
func poner_obra(id: String, n: int) -> void:
	if obra_mi.has(id):
		obra_mi[id].queue_free()
		obra_mi.erase(id)
	if n <= 0 or puesto.has(id):
		obra.erase(id)
		return
	obra[id] = n
	var tx := dibujo("obra_%s_%d" % [id, n])
	obra_mi[id] = main._upright(fijos, SITIO[id], Vector2(OBRA[id][1] * tx.get_width() / tx.get_height(), OBRA[id][1]), main._mat_pintado(tx))

# Malva hace una parte con sus manos; se puede esperar con await
func hacer_parte(id: String) -> void:
	var n: int = obra.get(id, 0) + 1
	var p: Vector3 = SITIO[id]
	main.en_escena = true
	silueta(id, false)
	var mi := _de_pie(dibujo("obra_%s_%d" % [id, n]), id, "arma", 0.005)
	var m: ShaderMaterial = mi.material_override
	m.set_shader_parameter("noise_tex", main.noise_tex)
	var ancho := absf(mi.scale.x)
	for i in 2:
		main.gestos.hacer(main.gestos.TOMAR if id == "fogata" or n in [1, 4] else main.gestos.ALCANZAR, p)
		await main.get_tree().create_timer(0.34).timeout
		main.golpe_sfx(0.7, 0.9 + i * 0.12 + n * 0.05)
		for j in 3:
			main.fisica.salpicar(p + Vector3((j - 1) * ancho * 0.26, 0.1, 0.25), Vector3.ZERO, 2, Color("b59a6c"))
		mi.create_tween().tween_method(func(v: float) -> void: m.set_shader_parameter("p", v), i / 2.0, (i + 1) / 2.0, 0.42).set_trans(Tween.TRANS_SINE)
		await main.get_tree().create_timer(0.46).timeout
	poner_obra(id, n)
	mi.queue_free()
	main._sfx("fabricar")
	main.en_escena = false
	main.player.position = main._chocar(main.player.position)

# ---------- encender: scripts/encender.gd ----------
var enc: RefCounted
var frotando: bool:
	get: return enc.pide()
var frota: float:
	get: return enc.frota
var crece := 1.0                  # 0 recien prendida, 1 fuego entero
var llamas_f := 1.0
var humea_t := 1.0

func frotar() -> void:
	enc.empezar()

# el dibujo de atras: la obra a medias o la fogata lista
func fondo_fogata() -> MeshInstance3D:
	return lena if lena != null else obra_mi.get("fogata")

# la llama agarra de golpe, se achica un poco y despues crece
func _fuerza() -> float:
	return minf(1.08, lerpf(0.16, 1.0, smoothstep(0.0, 1.0, crece)) + 0.24 * exp(-pow((crece - 0.13) / 0.075, 2.0)))

func _llamas(f: float) -> void:
	for mi in llamas:
		var tam: Vector2 = mi.get_meta("tam")
		mi.scale = Vector3(tam.x * lerpf(0.55, 1.0, f), tam.y * f, 1.0)
		mi.position = mi.get_meta("pie") + mi.basis.y.normalized() * tam.y * f * 0.5
	(charco.material_override as ShaderMaterial).set_shader_parameter("strength", 0.16 * f)
	luz_fuego.set_meta("fuerza", f)

# la obra terminada
func construir(id: String, _ya := true) -> void:
	if puesto.has(id):
		return
	poner_obra(id, 0)
	puesto[id] = true
	silueta(id, false)
	main.recoleccion.tramo = main.recoleccion.FIJO
	if id == "fogata":
		_cosa("deriva_2", FOGATA + Vector3(2.3, 0, 0.9), 0.95, [[-0.6, 0, 0.3, 0.5, 0]], true, "deriva")
		_fogata()
	else:
		carpa = _cosa("refugio", REFUGIO, 3.3, [[-1.7, -0.45, 0.6, 1.7, -0.45]], false, "carpa")
		# si llega arte/refugio.png hace falta tambien arte/refugio_frente.png; sin ese, duerme delante
		if main._art("refugio") == null or main._art("refugio_frente") != null:
			var tl := dibujo("refugio_frente")
			lona = main._upright(fijos, REFUGIO, Vector2(3.3 * tl.get_width() / tl.get_height(), 3.3), main._mat_pintado(tl, 0.0, 0.0, true))
			lona.position = carpa.position + carpa.basis.z.normalized() * 0.04
			lona.visible = false
		main.recoleccion.accion({"id": "dormir", "p": REFUGIO + Vector3(0, 0, 0.9), "r": 2.0, "alto": 1.6, "verbo": "Dormir", "si": func() -> bool: return main.cielo.se_puede_dormir(),
			"hacer": func() -> void:
				if not main.historia.duerme():
					main.cielo.dormir()})
	if main.minimapa != null:
		main.minimapa.estampar(main.plano_cosas)
		main.plano_cosas = []
	# si Malva quedo encima, sale a un lado
	main.player.position = main._chocar(main.player.position)

# ---------- dormir adentro de la carpa ----------
const CAMA := REFUGIO + Vector3(-0.42, 0, -0.42)
const PUERTA := REFUGIO + Vector3(-0.25, 0, 0.62)
var carpa: MeshInstance3D
var lona: MeshInstance3D          # la carpa con la puerta calada, que va delante de ella
var adentro := false

# camina hasta la puerta, entra agachandose y se acuesta; se puede esperar con await
func acostarse() -> void:
	if lona == null:
		main.gestos.hacer(main.gestos.DORMIRSE)
		await main.get_tree().create_timer(2.2).timeout
		return
	adentro = true
	await main.pasear(PUERTA)
	_poner_lona(true)
	main.gestos.hacer(main.gestos.DORMIRSE, main.player.position + Vector3.LEFT)
	main.create_tween().tween_property(main.player, "position", CAMA, 0.62).set_trans(Tween.TRANS_SINE).set_delay(0.12)
	await main.get_tree().create_timer(2.2).timeout

# despierta, se sienta y sale por la puerta
func levantarse() -> void:
	main.gestos.hacer(main.gestos.DESPERTAR, main.player.position + Vector3.LEFT if adentro else Vector3.INF)
	if adentro:
		await main.get_tree().create_timer(2.25).timeout
		main.create_tween().tween_property(main.player, "position", PUERTA + Vector3(0, 0, 0.12), 0.55).set_trans(Tween.TRANS_SINE)
	while main.gestos.activo():
		await main.get_tree().process_frame
	if adentro:
		await main.pasear(REFUGIO + Vector3(-0.25, 0, 1.25))
	afuera()

func _poner_lona(si: bool) -> void:
	lona.visible = si
	carpa.sorting_offset = -1.6 if si else 0.0
	(carpa.material_override as ShaderMaterial).set_shader_parameter("tapa", 0.0 if si else 1.0)      # que no se abra sobre ella

# de golpe, cuando la escena la lleva a otro lado
func afuera() -> void:
	if not adentro:
		return
	adentro = false
	_poner_lona(false)

# ---------- las flores oyen ----------
func voz(si: bool) -> void:
	habla_si = si

func interrogar() -> void:
	if pregunta != null:
		return
	var l := Label3D.new()
	l.text = "?"
	l.font = load("res://fonts/AmaticSC-Bold.ttf")
	l.font_size = 190
	l.pixel_size = 0.006
	l.outline_size = 34
	l.modulate = Color("b8382c")
	l.outline_modulate = Color("f5f1e8")
	l.position = FLORCITAS + Vector3(0.1, 1.5, -0.9)
	l.rotation.x = deg_to_rad(-55)
	l.no_depth_test = true
	fijos.add_child(l)
	pregunta = l
	var tw := l.create_tween()
	l.modulate.a = 0.0
	l.outline_modulate.a = 0.0
	tw.tween_method(func(v: float) -> void:
		l.modulate.a = v
		l.outline_modulate.a = v, 0.0, 1.0, 0.5)
	tw.tween_interval(6.0)
	tw.tween_method(func(v: float) -> void:
		l.modulate.a = v
		l.outline_modulate.a = v, 1.0, 0.0, 1.5)
	tw.tween_callback(l.queue_free)

func _fogata() -> void:
	fuego_vivo = true
	lena = _cosa("fogata", FOGATA, 1.35, [[0, -0.25, 0.75]])
	# el fuego nace en el cruce de las ramas: va delante de la lena y detras de las puntas y las piedras de delante
	var px := 1.35 / 244.0           # metros por pixel del dibujo
	var arriba := lena.basis.y.normalized()
	var hacia := lena.basis.z.normalized()
	var propia: bool = main._art("llama_1") != null      # las de arte/ son 3 y terminan justo en la base
	for i in 3 if propia else 6:
		var tx := dibujo("llama_%d" % (i + 1))
		var alto := 0.95 if propia else tx.get_height() * px
		var mi: MeshInstance3D = main._upright(fijos, FOGATA, Vector2(alto * tx.get_width() / tx.get_height(), alto), main._mat_pintado(tx))
		var sube := alto * 0.5 - (68.0 if propia else 96.0) * px
		mi.position = lena.position + Vector3(8.0 * px, 0, 0) + arriba * sube + hacia * 0.03
		mi.set_meta("tam", Vector2(mi.scale.x, alto))
		mi.set_meta("pie", mi.position - arriba * alto * 0.5)
		mi.visible = false
		llamas.append(mi)
	if main._art("fogata") == null:
		var tf := dibujo("fogata_frente")
		frente = main._upright(fijos, FOGATA, Vector2(1.35 * tf.get_width() / tf.get_height(), 1.35), main._mat_pintado(tf))
		frente.position = lena.position + hacia * 0.06
	var lp := ShaderMaterial.new()
	lp.shader = load("res://shaders/light_pool.gdshader")
	lp.set_shader_parameter("noise_tex", main.noise_tex)
	lp.set_shader_parameter("color", Color("ffb45e"))
	lp.set_shader_parameter("pulse", 5.0)
	lp.set_shader_parameter("strength", 0.16)
	charco = main._flat(fijos, FOGATA + Vector3(0, 0.02, 0), Vector2(6.5, 5.5), 0.0, lp)
	luz_fuego = Node3D.new()
	luz_fuego.position = FOGATA + Vector3(0, 0.4, 0)
	luz_fuego.set_meta("radio", 6.4)
	luz_fuego.set_meta("fuerza", 1.0)
	luz_fuego.add_to_group("luz_noche")
	fijos.add_child(luz_fuego)
	s_fuego = main.cielo_bucle("fuego")
	var r: Node = main.recoleccion
	r.accion({"id": "sentarse", "p": FOGATA, "r": 1.75, "alto": 0.6, "marca": FOGATA + Vector3(0, 0, -2.3), "verbo": "Sentarse", "si": func() -> bool: return fuego_vivo, "hacer": sentarse})
	r.accion({"id": "encender", "p": FOGATA, "r": 1.75, "alto": 0.6, "marca": FOGATA + Vector3(0, 0, -2.5), "verbo": "Encender", "si": func() -> bool: return not fuego_vivo,
		"aviso": func() -> String: return "" if main.bolso.cuantos("rama") > 0 else "Necesito: una rama seca", "hacer": encender})

func sentarse() -> void:
	var lado := signf(main.player.position.x - FOGATA.x)
	main.gestos.hacer(main.gestos.SENTARSE, main.player.position - Vector3(lado, 0, 0))

func encender() -> void:
	main.bolso.tiene["rama"] = main.bolso.cuantos("rama") - 1
	main.bolso.cambio.emit()
	enc.empezar(true)

func prender(si: bool) -> void:
	if si == fuego_vivo or not puesto.has("fogata"):
		return
	fuego_vivo = si
	charco.visible = si
	luz_fuego.visible = si
	crece = 1.0
	if not si:
		for i in 5:
			enc.nube(randf_range(0.7, 1.1), 0.8, 0.3)
		main.fisica.salpicar(FOGATA + Vector3(0, 0.4, 0.1), Vector3.ZERO, 5, Color("8d9097"))
		if main.player.position.distance_to(FOGATA) < 16.0:
			main.pensar("fuego_apagado")

func junto_a_la_mesa(p: Vector3) -> bool:
	return Vector2(p.x - MESA.x, p.z - MESA.z).length() < 2.4

# la mesa de trabajo aparece en la base cuando Malva la arma
func poner_mesa() -> void:
	if mesa != null:
		return
	mesa = Node3D.new()
	main.add_child(mesa)
	main._poner(dibujo("mesa"), mesa, MESA, 2.0)
	main.lugares.por_id.base.nota = "Mi refugio. Ya tiene mesa de trabajo. Faltan el invernadero y una baliza para pedir ayuda."
	main.solidos_fijos.append([Vector2(MESA.x - 0.8, MESA.z - 0.3), 0.55, Vector2(MESA.x + 0.8, MESA.z - 0.3), null])

func mover(delta: float) -> void:
	t += delta
	enc.mover(delta)
	# las flores se encienden con la voz
	var v := move_toward(habla_v, 1.0 if habla_si else 0.0, delta * 2.6)
	if v != habla_v:
		habla_v = v
		for h: Array in halos:
			h[0].set_shader_parameter(h[1], h[2] * (1.0 + v * (1.4 if h[1] == "opacity" else 3.2)))
	var cual := int(t / 0.12) % maxi(llamas.size(), 1)
	for i in llamas.size():
		llamas[i].visible = fuego_vivo and i == cual
	if frente != null:
		frente.visible = fuego_vivo
	if s_fuego == null:
		return
	if crece < 1.0 or llamas_f != 1.0:
		crece = minf(1.0, crece + delta / 1.9)
		llamas_f = _fuerza()
		_llamas(llamas_f)
	# la lluvia la apaga
	mojada = mojada + delta if main.cielo.lluvia > 0.6 and fuego_vivo else 0.0
	if mojada > 7.0:
		mojada = 0.0
		prender(false)
	var d: float = main.player.position.distance_to(FOGATA)
	var oye: bool = fuego_vivo and d < 11.0 and not main.in_menu
	if oye != s_fuego.playing:
		s_fuego.playing = oye
	if oye:
		s_fuego.volume_db = linear_to_db(clampf(1.0 - d / 11.0, 0.02, 1.0) * 0.5 * clampf(llamas_f, 0.1, 1.0))
		humea_t -= delta
		if humea_t <= 0.0:          # un hilo de humo
			humea_t = randf_range(0.9, 1.7)
			enc.nube(0.75, 0.32, 0.08)

# ---------- tramos de arena ----------
func tramo(k: Vector2i, root: Node3D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(k)
	var o := Vector3(k.x * CHUNK, 0, k.y * CHUNK)
	if Terreno.costa(o + Vector3(8, 0, 0)) < -12.0:
		return        # puro mar
	var rng_cocos := RandomNumberGenerator.new()      # aparte, para no cambiar el resto de la playa
	rng_cocos.seed = hash(k) + 77
	# cocoteros, de a uno o dos, con su sombra de plantas
	for i in rng.randi_range(1, 2):
		var p := _sitio(rng, o, 2.6, 1.9, 0.35, 1.1, 5.0)
		# la copa no tapa los lugares importantes, que quedan justo detras en la pantalla
		if p == Vector3.INF or [NAUFRAGIO, BASE, POZA, FLORES].any(func(l: Vector3) -> bool: return absf(p.x - l.x) < 10.0 and p.z > l.z - 3.0 and p.z < l.z + 17.0):
			continue
		main._mancha(root, p + Vector3(0, 0, 0.1), Vector2(rng.randf_range(4.0, 5.5), rng.randf_range(2.6, 3.4)), [Color("c3b98a"), Color("b7bb94"), Color("d3bd8c")][rng.randi_range(0, 2)], rng)
		main._pieza("cocotero", root, p, rng.randf_range(5.6, 7.6), rng)
		if rng_cocos.randf() < 0.35:
			main.fisica.poner("coco", p + Vector3(rng_cocos.randf_range(-1.6, 1.6), 0, rng_cocos.randf_range(0.8, 1.7)), root)
		for j in rng.randi_range(1, 3):
			var q := p + Vector3(rng.randf_range(-1.9, 1.9), 0, rng.randf_range(0.1, 1.0))
			if main.path_dist(q) > 1.9:
				var v: Array = VERDES[rng.randi_range(0, 2)]
				main._pieza(v[0], root, q, rng.randf_range(v[1], v[2]) * 0.8, rng)
	# manchones verdes: tupidos junto al bosque, ralos en la arena
	for i in rng.randi_range(4, 5):
		var p := _sitio(rng, o, 3.1, 1.9, -1.0, 0.5, 5.0)
		if p == Vector3.INF: continue
		main._mancha(root, p, Vector2(rng.randf_range(4.6, 6.2), rng.randf_range(3.0, 4.0)), [Color("b5c19a"), Color("a7b48c"), Color("a9bfb4")][rng.randi_range(0, 2)], rng)
		main._armar_grupo(main.RINCONES[rng.randi_range(0, main.RINCONES.size() - 1)], k, root, p, rng)
	for i in rng.randi_range(2, 4):
		var p := _sitio(rng, o, 2.3, 0.9, 0.2, 1.1, 4.0)
		if p == Vector3.INF: continue
		var v: Array = VERDES[rng.randi_range(0, VERDES.size() - 1)]
		main._pieza(v[0], root, p, rng.randf_range(v[1], v[2]) * 0.85, rng)
	# rocas y maderos que trajo el mar
	for i in rng.randi_range(0, 2):
		var p := _sitio(rng, o, 2.4, 1.1, 0.4, 1.1, 1.8)
		if p == Vector3.INF: continue
		var alto := rng.randf_range(0.8, 1.7)
		main._pieza("roca", root, p, alto, rng)
	if rng.randf() < 0.55:
		var p := _sitio(rng, o, 2.4, 1.6, 0.5, 1.1, 2.0)
		if p != Vector3.INF:
			main._pieza("deriva", root, p, rng.randf_range(0.8, 1.15), rng)
	# pasto donde todavia hay tierra
	var pos: Array[Vector3] = []
	for i in 160:
		var p := o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
		if i % 3 == 1 and not pos.is_empty():
			p = pos[rng.randi_range(0, pos.size() - 1)] + Vector3(rng.randf_range(-0.9, 0.9), 0, rng.randf_range(-0.5, 0.5))
		var a := Terreno.arena(p)
		if main.path_dist(p) < 1.4 or Terreno.costa(p) < 3.0 or rng.randf() < a * 0.94:
			continue
		pos.append(p)
	main._plantar_pasto(root, pos, rng)

# lugar libre con la arena entre a0 y a1, y a mas de "mar" metros de la orilla
func _sitio(rng: RandomNumberGenerator, o: Vector3, margen: float, radio: float, a0: float, a1: float, mar: float) -> Vector3:
	for i in 5:
		var p: Vector3 = main._free_spot(rng, o, margen, 0.0)
		if p == Vector3.INF:
			return p
		var a := Terreno.arena(p)
		if a < a0 or a > a1 or Terreno.costa(p) < mar:
			continue
		if main._taken.any(func(q: Dictionary) -> bool: return p.distance_to(q.p) < q.r + radio):
			continue
		main._taken.append({"p": p, "r": radio})
		return p
	return Vector3.INF
