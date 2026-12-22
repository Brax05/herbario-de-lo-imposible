extends RefCounted
# Pliego "Árbol" de la agenda: un arbol pintado con cinco ramas. Lo aprendido toma color; lo demas queda a lapiz.

const INK := Color("2b2622")
const ROJO := Color("b8382c")
const PURPLE := Color("7b4fa0")
const PAGE := Vector2(500, 640)
const RAIZ := Vector2(250, 604)
const HORCA := Vector2(250, 452)
const LADO := 60.0

var ag: CanvasLayer
var main: Node
var hab: RefCounted
var t: RefCounted                 # agenda_taller: dibujo, boton, marco y texto
var sel := "trazo_largo"
var nodos := {}                   # id -> {boton, dib, p}
var tronco: Control
var detalle: Control
var cuenta: Label
var dib_grande: TextureRect

func _init(agenda: CanvasLayer) -> void:
	ag = agenda
	main = ag.main
	hab = main.habilidades
	t = ag.taller
	hab.cambio.connect(func() -> void:
		if ag.is_open:
			refrescar())

func _sitio(rama: int, nivel: int) -> Vector2:
	var a := deg_to_rad([-168.0, -128.0, -90.0, -52.0, -12.0][rama])
	return HORCA + Vector2(cos(a) * [104.0, 164.0, 200.0][nivel], sin(a) * [100.0, 194.0, 290.0][nivel]) + Vector2(0, [[14, -34, -88], [0, 0, 0], [0, 0, 0], [0, 0, 0], [14, -34, -88]][rama][nivel])

func pliego() -> Array:
	var h: Array = t._hojas()
	var l: Control = h[0]
	ag._lbl(l, "Árbol del pincel", Vector2(70, 22), 52, ag.f_title)
	cuenta = t._texto(l, "", Vector2(300, 38), 150, 26, PURPLE, false)
	cuenta.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	tronco = Control.new()
	tronco.size = PAGE
	tronco.draw.connect(_dibujar_ramas)
	l.add_child(tronco)
	for i in hab.ramas.size():
		var rama: Dictionary = hab.ramas[i]
		for q: Dictionary in hab.lista:
			if q.rama != rama.id:
				continue
			var id: String = q.id
			var p := _sitio(i, int(q.nivel) - 1)
			var b: Button = t._boton(l, p - Vector2(LADO, LADO) * 0.5, Vector2(LADO, LADO), func() -> void:
				main._sfx("ui_click")
				sel = id
				main.gestos.actuar("alegre" if hab.tiene(id) else "piensa")
				refrescar())
			b.draw.connect(_dibujar_nodo.bind(b, id, Color(rama.color)))
			var d: TextureRect = t.dibujo(b, "rama", Vector2(8, 8), LADO - 16.0)
			d.texture = _imagen(id)
			nodos[id] = {"boton": b, "dib": d, "p": p}
		var punta := _sitio(i, 2)
		var n: Label = t._texto(l, rama.nombre, Vector2(clampf(punta.x - 80.0, 8.0, 332.0), punta.y - 60.0), 160, 21, Color(rama.color).darkened(0.25), true, ag.f_title)
		n.z_index = 1
	detalle = h[1]
	return h

func _imagen(id: String) -> Texture2D:
	var propio: Texture2D = main._art(id)
	return propio if propio != null else Lugares.con_mipmaps(load("res://textures/habilidades/%s.png" % id))

# una rama: del ancho del pulso, con dos aguadas y la tinta encima
func _rama(a: Vector2, b: Vector2, c: Vector2, g0: float, g1: float, col: Color, fuerza: float) -> void:
	var pts := PackedVector2Array()
	for i in 13:
		var u := i / 12.0
		var q := a.lerp(c, u).lerp(c.lerp(b, u), u)
		pts.append(q + Vector2(sin(u * 9.0 + b.x), cos(u * 7.0 + b.y)) * 1.6)
	for capa: Array in [[1.5, 0.34, 0.0], [1.0, 0.62, 0.15]]:
		var borde := PackedVector2Array()
		var otro := PackedVector2Array()
		for i in 13:
			var n := (pts[mini(i + 1, 12)] - pts[maxi(i - 1, 0)]).normalized().orthogonal() * lerpf(g0, g1, i / 12.0) * 0.5 * float(capa[0])
			borde.append(pts[i] + n)
			otro.append(pts[i] - n)
		otro.reverse()
		borde.append_array(otro)
		tronco.draw_colored_polygon(borde, Color(col.darkened(capa[2]), float(capa[1]) * fuerza))
	tronco.draw_polyline(pts, Color(INK, 0.30 + 0.45 * fuerza), 1.8, true)

func _dibujar_ramas() -> void:
	var cafe := Color("8b5a3c")
	_rama(RAIZ, HORCA, Vector2(236, 540), 30.0, 20.0, cafe, 1.0)
	for x: float in [-58.0, 46.0]:
		_rama(RAIZ + Vector2(0, -14), RAIZ + Vector2(x, 14), RAIZ + Vector2(x * 0.4, 0), 14.0, 3.0, cafe, 1.0)
	for i in hab.ramas.size():
		var antes := HORCA
		var viva := true
		for q: Dictionary in hab.lista:
			if q.rama != hab.ramas[i].id:
				continue
			var p := _sitio(i, int(q.nivel) - 1)
			viva = viva and (hab.tiene(q.id) or hab.tiene(q.pide) or q.pide == "")
			var c := (antes + p) * 0.5 + (p - antes).orthogonal() * (0.12 if i < 2 else -0.12 if i > 2 else 0.05)
			_rama(antes, p, c, 15.0 - 4.0 * int(q.nivel), 9.0 - 2.4 * int(q.nivel), Color(hab.ramas[i].color).lerp(cafe, 0.45), 1.0 if hab.tiene(q.id) else 0.30)
			antes = p

func _dibujar_nodo(b: Button, id: String, col: Color) -> void:
	var c := b.size * 0.5
	var r := LADO * 0.5
	var tiene: bool = hab.tiene(id)
	b.draw_circle(c, r - 1.0, Color("f8f4ea"), true, -1.0, true)
	if tiene:
		b.draw_circle(c, r - 2.0, Color(col, 0.26), true, -1.0, true)
	var pts := PackedVector2Array()
	for i in 29:
		var a := TAU * i / 27.0 - 1.1
		pts.append(c + Vector2.from_angle(a) * (r - 2.0 + sin(a * 3.0 + c.x) * 1.0))
	var elegido := sel == id
	b.draw_polyline(pts, PURPLE if elegido else col.darkened(0.2) if tiene or hab.puede(id) else Color(INK, 0.35), 4.0 if elegido else 2.4, true)
	if hab.puede(id):
		b.draw_circle(c + Vector2(r * 0.72, -r * 0.72), 7.0, PURPLE, true, -1.0, true)

func _pagina() -> void:
	t._limpiar(detalle)
	var h: Dictionary = hab.por_id[sel]
	var rama: Dictionary = hab.ramas.filter(func(q: Dictionary) -> bool: return q.id == h.rama)[0]
	var tiene: bool = hab.tiene(sel)
	t._texto(detalle, h.nombre, Vector2(60, 22), 380, 58, INK, false, ag.f_title)
	t._texto(detalle, "%s, nivel %d" % [rama.nombre, int(h.nivel)], Vector2(62, 98), 380, 27, Color(rama.color).darkened(0.25), false)
	dib_grande = t.dibujo(detalle, "rama", Vector2(155, 142), 190, tiene)
	dib_grande.texture = _imagen(sel)
	var q: Label = ag._parrafo(detalle, Vector2(62, 348), 380, 27)
	q.text = h.que + (_tecla() if sel == "salpicon" else "")
	q.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var n: Label = ag._parrafo(detalle, Vector2(62, 352 + q.get_line_count() * 31.0), 380, 24)
	n.text = "- " + h.nota
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	n.add_theme_color_override("font_color", Color(INK, 0.75))
	if tiene:
		t._texto(detalle, "Ya la sé.", Vector2(60, 536), 380, 32, Color("5d7a3c"))
		return
	var aviso: String = hab.falta(sel)
	var b: Button = t._boton(detalle, Vector2(110, 514), Vector2(280, 58), aprender)
	b.disabled = aviso != ""
	b.draw.connect(func() -> void:
		var s := b.size
		var c := Color(INK, 0.35) if b.disabled else INK
		if not b.disabled:
			b.draw_rect(Rect2(Vector2(4, 4), s - Vector2(8, 8)), Color(PURPLE, 0.30 if b.is_hovered() else 0.18))
		b.draw_polyline(PackedVector2Array([Vector2(3, 5), Vector2(s.x * 0.5, 2), Vector2(s.x - 4, 5), Vector2(s.x - 2, s.y * 0.5), Vector2(s.x - 5, s.y - 4), Vector2(s.x * 0.5, s.y - 2), Vector2(4, s.y - 5), Vector2(2, s.y * 0.5), Vector2(5, 2)]), c, 3.0, true)
		b.draw_string(ag.f_title, Vector2(0, 42), "Aprender  (%d)" % int(h.cuesta), HORIZONTAL_ALIGNMENT_CENTER, s.x, 38, c))
	t._texto(detalle, aviso if aviso != "" else "Gasta %d de pigmento." % int(h.cuesta), Vector2(50, 580), 400, 24, ROJO if aviso != "" else INK)

func _tecla() -> String:
	return "  (botón Giro)" if main.controles.tactil else "  (palanca izquierda)" if main.controles.con_mando else "  (R)"

func aprender() -> void:
	if ag.busy or not hab.aprender(sel):
		return
	main._sfx("mejora")
	main.gestos.actuar("alegre")
	refrescar()
	t._colorear(dib_grande, 1.1)
	t._colorear(nodos[sel].dib, 1.1)
	dib_grande.pivot_offset = dib_grande.size * 0.5
	dib_grande.scale = Vector2.ONE * 0.86
	dib_grande.create_tween().tween_property(dib_grande, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)

func refrescar() -> void:
	cuenta.text = "Pigmento: %d" % hab.pigmento
	for id: String in nodos:
		(nodos[id].dib.material as ShaderMaterial).set_shader_parameter("visto", 1.0 if hab.tiene(id) else 0.0)
		nodos[id].boton.queue_redraw()
	tronco.queue_redraw()
	_pagina()
