extends Node2D
# El claro del menu: capas de plantas pintadas que brotan, se mecen y se apartan con el mouse o el dedo,
# con Malva, el zorro, plantas que brillan, mariposas, esporas y hojas que caen.
# Todo se piensa en 1280x720. Usa los mismos dibujos de arte/ que el juego, asi que mejora solo
# cuando llegan los definitivos.

const ANCHO := 1280.0
const CELESTE := Color(0.50, 0.93, 0.90)
const FRIO := Color(0.60, 0.72, 0.72)      # lejos: azulado y claro
const SOMBRIO := Color(0.50, 0.56, 0.56)   # primer plano: oscuro

# [dibujo, x, pie y, alto, espejo, tinte, vaiven, sombra]
const PIEZAS := [
	# fondo
	["arbol_1", 822, 318, 236, false, Color(0.70, 0.83, 0.82, 0.62), 0.010, 0.0],
	["palma_1", 1010, 250, 150, false, Color(0.66, 0.80, 0.80, 0.70), 0.012, 0.0],
	["palma_1", 890, 322, 128, true, Color(0.66, 0.78, 0.76, 0.92), 0.014, 0.0],
	["arbol_1", 1196, 404, 372, false, Color(0.86, 0.91, 0.88), 0.008, 0.5],
	["hoja_1", 958, 372, 238, false, Color(0.80, 0.88, 0.84), 0.020, 0.0],
	["palma_1", 1132, 350, 176, false, FRIO, 0.014, 0.0],
	["helecho_1", 800, 346, 108, false, Color(0.86, 0.92, 0.86), 0.022, 0.5],
	["hoja_1", 1178, 420, 230, true, Color(0.74, 0.82, 0.80), 0.020, 0.0],
	# la ruina y su rincon
	["ruina", 1056, 426, 292, false, Color.WHITE, 0.0, 0.8],
	["rojiza_1", 938, 402, 78, false, Color.WHITE, 0.022, 0.5],
	["brillo_1", 906, 396, 104, false, Color.WHITE, 0.040, 0.0],
	["helecho_1", 984, 436, 92, true, Color.WHITE, 0.026, 0.5],
	["helecho_2", 1168, 470, 146, true, Color(0.94, 0.97, 0.94), 0.020, 0.0],
	# izquierda del claro
	["brillo_2", 596, 428, 118, true, Color.WHITE, 0.038, 0.0],
	["helecho_2", 556, 470, 142, false, Color.WHITE, 0.022, 0.6],
	["roca_1", 628, 492, 112, false, Color.WHITE, 0.0, 0.9],
	["mata_1", 692, 494, 76, false, Color.WHITE, 0.034, 0.3],
	# el zorro va aqui, detras del arbusto
	["arbusto_1", 1158, 582, 184, false, Color.WHITE, 0.012, 0.9],
	["mata_1", 1040, 600, 58, true, Color.WHITE, 0.034, 0.3],
	# primer plano
	["brillo_1", 728, 690, 150, true, Color.WHITE, 0.040, 0.0],
	["rojiza_2", 690, 708, 92, false, Color.WHITE, 0.022, 0.5],
	["brillo_2", 1010, 704, 138, false, Color.WHITE, 0.040, 0.0],
	["rojiza_1", 1062, 712, 92, true, Color.WHITE, 0.022, 0.5],
	["helecho_2", 606, 730, 206, true, Color(0.66, 0.73, 0.70), 0.022, 0.0],
	["helecho_1", 1150, 736, 178, false, Color(0.72, 0.78, 0.72), 0.024, 0.0],
	["hoja_1", 1246, 748, 330, true, SOMBRIO, 0.018, 0.0],
]
# donde estan los bulbos en cada dibujo (0..1 desde arriba a la izquierda)
const BULBOS := {"brillo_1": [Vector2(0.21, 0.13), Vector2(0.80, 0.32)], "brillo_2": [Vector2(0.22, 0.11)]}

var t := 0.0
var foco := Vector2.ZERO          # -1..1, hacia donde mira la camara
var luz := 0.0                    # 0..1, las plantas brillan mas al elegir "Nueva partida"
var luz_meta := 0.0
var zorro_escondido := false
var mirar := 7                    # fila de la hoja de Malva (7 = hacia el menu)
var claro: Sprite2D
var claro_mat: ShaderMaterial
var plantas: Array = []           # {n, base, alto, vaiven, fase, emp, vel, prof, crece}
var halos: Array = []
var malva: Node2D
var malva_s: Sprite2D
var malva_luz: Sprite2D
var fila := 7.0
var t_giro := 0.0
var camina := -1.0
var zorro: Sprite2D
var zorro_x := 0.0
var t_salto := 5.0
var mariposas: Array = []
var esporas: Array = []
var hojas: Array = []
var rayos: Array = []
var tex_espora: Texture2D
var raton_antes := Vector2.ZERO
var aire: Node2D
var ropa := "res://arte/"       # de donde salen las hojas de Malva: ver Partida.pasaron_meses()

const MALVA_PIE := Vector2(846, 606)
const ZORRO_PIE := Vector2(1052, 566)

func preparar(noise: Texture2D, meses := false) -> void:
	if meses:
		ropa = "res://arte/meses/"
	var suave: Texture2D = load("res://textures/suave.png")
	tex_espora = load("res://textures/menu/espora.png")
	claro = Sprite2D.new()
	claro.texture = load("res://textures/menu/claro.png")
	claro.centered = false
	claro.scale = Vector2.ONE * (ANCHO / claro.texture.get_width())
	claro_mat = ShaderMaterial.new()
	claro_mat.shader = load("res://shaders/aguada_mul.gdshader")
	claro_mat.set_shader_parameter("noise_tex", noise)
	claro_mat.set_shader_parameter("progress", 0.0)
	claro.material = claro_mat
	add_child(claro)
	for i in PIEZAS.size():
		if i == 17:
			_zorro()
		if i == 19:
			_malva(suave)
		_planta(PIEZAS[i], i, suave)
	# luz que entra entre las hojas
	for i in 3:
		var r := Polygon2D.new()
		var x := 1010.0 + i * 92.0
		var arriba := Vector2(x, 90)
		var abajo := Vector2(x - 330 + i * 16, 610)
		var w0 := 34.0 + i * 12.0
		r.polygon = PackedVector2Array([arriba, arriba + Vector2(w0, 0), arriba.lerp(abajo, 0.4) + Vector2(w0 * 2.2, 0), abajo + Vector2(w0 * 3.6, 0), abajo, arriba.lerp(abajo, 0.4)])
		r.polygons = [PackedInt32Array([0, 1, 2, 5]), PackedInt32Array([5, 2, 3, 4])]
		add_child(r)
		rayos.append(r)
	for i in 2:
		var m := Sprite2D.new()
		m.texture = load("res://textures/fauna/mariposa_%d.png" % (i * 2))
		m.scale = Vector2.ONE * 0.24
		m.modulate.a = 0.0
		add_child(m)
		mariposas.append(m)
	var rn := RandomNumberGenerator.new()
	rn.seed = 7
	for i in 34:
		esporas.append([rn.randf_range(500, 1250), rn.randf_range(250, 700), rn.randf_range(0.5, 1.3), rn.randf_range(0, TAU), rn.randf() < 0.45])
	for i in 7:
		hojas.append([rn.randf_range(560, 1260), rn.randf_range(0, 700), rn.randf_range(6, 11), rn.randf_range(0, TAU), rn.randi() % 3])
	aire = Node2D.new()
	aire.modulate.a = 0.0
	aire.draw.connect(_dibujar_aire)
	add_child(aire)

func _planta(p: Array, i: int, suave: Texture2D) -> void:
	var ruta := "res://arte/%s.png" % p[0]
	if not ResourceLoader.exists(ruta):
		return
	var tex: Texture2D = load(ruta)
	var pie := Vector2(p[1], p[2])
	var esc := float(p[3]) / tex.get_height()
	var n := Node2D.new()
	n.position = pie
	add_child(n)
	if p[7] > 0.0:
		_sombra(n, suave, tex.get_width() * esc, p[7])
	var s := Sprite2D.new()
	s.texture = tex
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	s.offset = Vector2(0, -tex.get_height() * 0.5)
	s.flip_h = p[4]
	s.scale = Vector2.ONE * esc
	s.modulate = p[5]
	n.add_child(s)
	if BULBOS.has(p[0]):
		for b: Vector2 in BULBOS[p[0]]:
			var h := Sprite2D.new()
			h.texture = suave
			h.position = Vector2((b.x - 0.5) * tex.get_width() * (-1.0 if p[4] else 1.0), (b.y - 1.0) * tex.get_height())
			h.scale = Vector2.ONE * tex.get_height() * 0.62 / suave.get_width()
			h.show_behind_parent = true
			s.add_child(h)
			halos.append([h, h.scale.x, i * 1.7 + b.y * 4.0])
	plantas.append({"n": n, "s": s, "base": pie, "alto": float(p[3]), "vaiven": float(p[6]), "fase": i * 1.31, "emp": 0.0, "vel": 0.0,
		"prof": clampf((pie.y - 300.0) / 430.0, 0.0, 1.0), "crece": 0.0})
	s.scale = Vector2.ZERO
	s.set_meta("esc", esc)

func _sombra(n: Node2D, suave: Texture2D, ancho: float, fuerza: float) -> void:
	var o := Sprite2D.new()
	o.texture = suave
	o.position = Vector2(ancho * 0.10, -2)
	o.scale = Vector2(ancho * 1.25, ancho * 0.34) / suave.get_width()
	o.modulate = Color(0.17, 0.22, 0.20, 0.0)
	o.set_meta("fuerza", fuerza * 0.62)
	n.add_child(o)

func _zorro() -> void:
	zorro = Sprite2D.new()
	zorro.texture = load("res://arte/zorro.png")
	zorro.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	zorro.offset = Vector2(0, -zorro.texture.get_height() * 0.5)
	zorro_x = 118.0     # parte escondido en el arbusto y se asoma
	zorro.position = ZORRO_PIE + Vector2(zorro_x, 0)
	zorro.modulate.a = 0.0
	add_child(zorro)

func _malva(suave: Texture2D) -> void:
	malva = Node2D.new()
	malva.position = MALVA_PIE
	malva.modulate.a = 0.0
	add_child(malva)
	_sombra(malva, suave, 104.0, 1.1)
	malva.get_child(0).modulate.a = 0.6
	malva_s = Sprite2D.new()
	malva_s.texture = load(ropa + "malva_quieta.png")
	malva_s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	malva_s.hframes = 8
	malva_s.vframes = 8
	malva_s.offset = Vector2(0, 192 - 332)   # los pies estan en y = 332 de la celda
	malva_s.scale = Vector2.ONE * 0.92
	malva.add_child(malva_s)

# el claro se pinta, las plantas brotan de atras hacia adelante y llegan los personajes
func entrada(tw: Tween) -> void:
	tw.tween_method(func(v: float) -> void: claro_mat.set_shader_parameter("progress", v), 0.0, 1.0, 2.0).set_trans(Tween.TRANS_SINE)
	for i in plantas.size():
		var p: Dictionary = plantas[i]
		tw.tween_method(func(v: float) -> void: p.crece = v, 0.0, 1.0, 0.8).set_delay(0.55 + i * 0.055).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(malva, "modulate:a", 1.0, 0.7).set_delay(1.0)
	tw.tween_property(zorro, "modulate:a", 1.0, 0.3).set_delay(1.9)
	tw.tween_property(aire, "modulate:a", 1.0, 1.4).set_delay(1.6)
	for m: Sprite2D in mariposas:
		tw.tween_property(m, "modulate:a", 1.0, 0.8).set_delay(2.0)

func salir_caminando() -> void:
	camina = 0.0
	malva_s.texture = load(ropa + "malva_caminar.png")
	malva_s.frame = 0
	malva_s.hframes = int(malva_s.texture.get_width() / 224.0)

func _process(delta: float) -> void:
	t += delta
	var vp := get_viewport_rect().size
	var m := get_viewport().get_mouse_position()
	var meta := Vector2(sin(t * 0.23) * 0.5, sin(t * 0.31 + 1.0) * 0.3)    # sin mouse, la vista respira sola
	meta += Vector2(m.x / vp.x - 0.5, m.y / vp.y - 0.5) * 1.6
	foco = foco.lerp(meta.clamp(-Vector2.ONE, Vector2.ONE), 1.0 - exp(-delta * 3.0))
	luz = lerpf(luz, luz_meta, 1.0 - exp(-delta * 4.0))
	var dm := (m - raton_antes).limit_length(60.0)
	raton_antes = m
	var ml := to_local(m)
	claro.position = -foco * Vector2(7.0, 3.0)
	for p: Dictionary in plantas:
		var n: Node2D = p.n
		var k: float = 2.0 + 18.0 * p.prof * p.prof
		n.position = p.base - foco * Vector2(k, k * 0.35)
		if p.vaiven > 0.0:
			# se apartan al pasar el mouse o el dedo
			var d := ml - (n.position - Vector2(0, p.alto * 0.5))
			if absf(dm.x) > 0.5 and d.length() < p.alto * 0.55 + 18.0:
				p.vel += dm.x * 0.018
			p.vel += (-p.emp * 60.0 - p.vel * 4.5) * minf(delta, 0.033)
			p.emp = clampf(p.emp + p.vel * minf(delta, 0.033), -0.5, 0.5)
			var viento := sin(t * 1.1 + p.base.x * 0.011 + p.fase * 0.2) + 0.45 * sin(t * 2.7 + p.fase)
			p.s.skew = -(viento * p.vaiven + p.emp)
		var esc: float = p.s.get_meta("esc") * 1.0
		p.s.scale = Vector2(esc * (0.55 + 0.45 * p.crece), esc * p.crece) if p.crece > 0.01 else Vector2.ZERO
		if n.get_child(0) != p.s:
			(n.get_child(0) as Sprite2D).modulate.a = n.get_child(0).get_meta("fuerza") * clampf(p.crece, 0.0, 1.0)
	for h: Array in halos:
		var l := 0.46 + 0.16 * sin(t * 1.6 + h[2]) + 0.30 * luz
		h[0].modulate = Color(CELESTE, clampf(l, 0.0, 1.0))
		h[0].scale = Vector2.ONE * h[1] * (0.9 + 0.12 * sin(t * 1.6 + h[2]) + 0.35 * luz)
	_mover_malva(delta)
	_mover_zorro(delta)
	for i in mariposas.size():
		var b: Sprite2D = mariposas[i]
		var q := t * (0.33 + i * 0.07) + i * 2.6
		var antes := b.position
		b.position = Vector2(820 + i * 150 + sin(q) * (190 - i * 50) + sin(q * 2.7) * 34, 420 + i * 60 + sin(q * 1.6 + 1.0) * 84 + sin(t * 5.0 + i) * 5.0)
		b.scale = Vector2(0.24 * (0.30 + 0.70 * absf(sin(t * 9.0 + i * 2.0))), 0.24)
		b.rotation = lerp_angle(b.rotation, clampf((b.position.x - antes.x) * 0.5, -0.6, 0.6), 0.1)
	for i in rayos.size():
		var a := (0.26 + 0.12 * sin(t * 0.5 + i * 2.1)) * aire.modulate.a
		var c0 := Color(1.0, 0.97, 0.78, 0.0)
		var c1 := Color(1.0, 0.97, 0.78, a * 1.3)
		rayos[i].vertex_colors = PackedColorArray([c0, c0, c1, c0, c0, c1])
	aire.queue_redraw()

func _mover_malva(delta: float) -> void:
	var off := -foco * Vector2(11.0, 4.0)
	if camina >= 0.0:
		# se va por la senda mientras el papel cubre la pantalla
		camina += delta
		var f: int = 5 if camina > 0.12 else 6
		malva_s.frame = f * malva_s.hframes + int(camina * 13.0) % malva_s.hframes
		malva.position = MALVA_PIE + off + Vector2(-46, -74) * camina
		malva.scale = Vector2.ONE * (1.0 - 0.13 * camina)
		return
	malva.position = MALVA_PIE + off
	t_giro -= delta
	var fila_i := int(fila)
	if fila_i != mirar and t_giro <= 0.0:
		# gira pasando por los angulos de en medio
		fila_i = posmod(fila_i + (1 if posmod(mirar - fila_i, 8) <= 4 else -1), 8)
		fila = fila_i
		t_giro = 0.09
	malva_s.frame = fila_i * 8 + int(t * 6.0) % 8

func _mover_zorro(delta: float) -> void:
	var listo := t > 2.1
	var meta := 92.0 if zorro_escondido or not listo else 0.0
	zorro_x = lerpf(zorro_x, meta, 1.0 - exp(-delta * (7.0 if zorro_escondido else 3.2)))
	t_salto -= delta
	if t_salto < -0.45:
		t_salto = randf_range(4.0, 8.0)
	var salto := sin(clampf(-t_salto / 0.45, 0.0, 1.0) * PI)
	var anda := absf(zorro_x - meta)
	var trote := absf(sin(t * 11.0)) * minf(anda * 0.12, 5.0)
	var alto := 108.0 / zorro.texture.get_height()
	var aire_z := sin(t * 2.1) * 0.012
	zorro.position = ZORRO_PIE + Vector2(zorro_x, -salto * 13.0 - trote) - foco * Vector2(9.0, 3.5)
	zorro.scale = Vector2(alto * (1.0 - aire_z - salto * 0.04), alto * (1.0 + aire_z + salto * 0.07))
	zorro.rotation = sin(t * 0.9) * 0.015 + minf(anda, 30.0) * 0.003

func _dibujar_aire() -> void:
	# esporas que suben de las plantas y polen a contraluz
	for e: Array in esporas:
		var y := fposmod(e[1] - t * 11.0 * e[2] - 230.0, 480.0) + 230.0
		var x: float = e[0] + sin(t * 0.6 + e[3]) * 22.0 - foco.x * 14.0 * e[2]
		var borde := minf(y - 230.0, 710.0 - y) / 70.0
		var a := clampf(borde, 0.0, 1.0) * (0.45 + 0.40 * sin(t * 2.0 + e[3] * 3.0))
		var c := Color(CELESTE, a * (0.75 + 0.25 * luz)) if e[4] else Color(1.0, 0.98, 0.84, a)
		var s: float = 13.0 * e[2] * (1.0 + 0.5 * luz if e[4] else 1.0)
		aire.draw_texture_rect(tex_espora, Rect2(x - s * 0.5, y - s * 0.5, s, s), false, c)
	# hojas que caen dando vueltas
	for h: Array in hojas:
		var v := fposmod(h[1] + t * 26.0, 760.0)
		var x2: float = h[0] - v * 0.22 + sin(t * 1.1 + h[3]) * 30.0
		var a2 := clampf((v - 90.0) / 90.0, 0.0, 1.0) * clampf((700.0 - v) / 90.0, 0.0, 1.0)
		var dir := Vector2.from_angle(sin(t * 1.4 + h[3]) * 1.1 + h[3])
		var lado: Vector2 = dir.orthogonal() * h[2] * 0.36 * (0.35 + 0.65 * absf(cos(t * 1.9 + h[3])))
		var o := Vector2(x2, v)
		var l: float = h[2]
		var col: Color = [Color(0.72, 0.45, 0.28), Color(0.60, 0.62, 0.32), Color(0.78, 0.64, 0.36)][h[4]]
		aire.draw_colored_polygon(PackedVector2Array([o - dir * l, o - dir * l * 0.2 + lado, o + dir * l, o - dir * l * 0.2 - lado]), Color(col, a2 * 0.95))
		aire.draw_polyline(PackedVector2Array([o - dir * l, o - dir * l * 0.2 + lado, o + dir * l, o - dir * l * 0.2 - lado, o - dir * l * 1.5]), Color(0.17, 0.13, 0.11, a2 * 0.85), 1.1, true)
