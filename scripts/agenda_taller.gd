extends RefCounted
# Pliegos "Materiales" y "Taller" de la agenda. Todo sale de Bolso (datos/materiales.json).

const INK := Color("2b2622")
const ROJO := Color("b8382c")
const VERDE := Color("5d7a3c")
const PURPLE := Color("7b4fa0")
const PAGE := Vector2(500, 640)

var ag: CanvasLayer           # la agenda
var main: Node
var bolso: Bolso
var celdas := {}              # material -> {boton, dib, nombre, cuenta}
var filas := {}               # receta -> {boton, dib, nombre, partes, hecho}
var hoja_mat: Control
var hoja_rec: Control
var mat_sel := "rama"
var rec_sel := "mesa"
var por_colorear := {}        # recien descubiertos: toman color la proxima vez que se ve la pagina
var fila_dib: TextureRect

func _init(agenda: CanvasLayer) -> void:
	ag = agenda
	main = ag.main
	bolso = main.bolso
	bolso.nuevo.connect(func(m: Dictionary) -> void:
		por_colorear[m.id] = true
		mat_sel = m.id)

func _hojas() -> Array:
	var l := Control.new()
	var r := Control.new()
	r.position = Vector2(PAGE.x, 0)
	ag.book.add_child(l)
	ag.book.add_child(r)
	return [l, r]

# dibujo en lapiz o a color
func dibujo(parent: Control, id: String, pos: Vector2, lado: float, visto := true) -> TextureRect:
	var d := TextureRect.new()
	d.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	d.texture = Bolso.dibujo(id)
	d.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	d.size = Vector2(lado, lado)
	d.position = pos
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/lapiz.gdshader")
	m.set_shader_parameter("noise_tex", main.noise_tex)
	m.set_shader_parameter("visto", 1.0 if visto else 0.0)
	m.set_shader_parameter("umbral", 0.42 if lado > 80.0 else 0.62 if lado > 50.0 else 0.85)
	d.material = m
	parent.add_child(d)
	return d

func _boton(parent: Control, pos: Vector2, tam: Vector2, al_tocar: Callable) -> Button:
	var b := Button.new()
	b.position = pos
	b.size = tam
	b.focus_mode = Control.FOCUS_NONE
	var nada := StyleBoxEmpty.new()
	for e: String in ["normal", "hover", "pressed", "disabled", "focus"]:
		b.add_theme_stylebox_override(e, nada)
	b.pressed.connect(al_tocar)
	parent.add_child(b)
	return b

# marco a mano alzada alrededor de lo elegido
func _marco(b: Button, elegido: Callable) -> void:
	b.draw.connect(func() -> void:
		var s := b.size
		if elegido.call():
			b.draw_rect(Rect2(Vector2(3, 3), s - Vector2(6, 6)), Color(PURPLE, 0.09))
			var pts := PackedVector2Array([Vector2(4, 6), Vector2(s.x * 0.5, 3), Vector2(s.x - 5, 5), Vector2(s.x - 3, s.y * 0.5), Vector2(s.x - 5, s.y - 4), Vector2(s.x * 0.5, s.y - 2), Vector2(5, s.y - 5), Vector2(2, s.y * 0.5), Vector2(5, 3)])
			b.draw_polyline(pts, Color(PURPLE, 0.75), 2.5, true)
		elif b.is_hovered():
			b.draw_rect(Rect2(Vector2(3, 3), s - Vector2(6, 6)), Color(INK, 0.05)))

func _texto(parent: Control, s: String, pos: Vector2, ancho: float, tam: int, col := INK, centro := true, f: Font = null) -> Label:
	var l: Label = ag._lbl(parent, s, pos, tam, f, col)
	l.size = Vector2(ancho, tam * 1.3)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if centro:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	return l

func _limpiar(c: Control) -> void:
	for n in c.get_children():
		c.remove_child(n)
		n.queue_free()

# ---------- materiales ----------
func pliego_materiales() -> Array:
	var h := _hojas()
	var l: Control = h[0]
	ag._lbl(l, "Materiales", Vector2(70, 26), 60, ag.f_title)
	ag._underline(l, Vector2(72, 100), 190, Color(0.45, 0.58, 0.33))
	var i := 0
	for m: Dictionary in bolso.materiales:
		var id: String = m.id
		var b := _boton(l, Vector2(42 + (i % 4) * 104, 124 + (i / 4) * 160), Vector2(102, 156), func() -> void:
			main._sfx("ui_click")
			mat_sel = id
			main.gestos.actuar("mira" if bolso.vistos.has(id) else "piensa")
			refrescar())
		_marco(b, func() -> bool: return mat_sel == id)
		celdas[id] = {"boton": b, "dib": dibujo(b, id, Vector2(11, 8), 80), "nombre": _texto(b, "", Vector2(0, 90), 102, 23), "cuenta": _texto(b, "", Vector2(0, 116), 102, 23, PURPLE)}
		i += 1
	hoja_mat = h[1]
	return h

func _pagina_material() -> void:
	_limpiar(hoja_mat)
	var m: Dictionary = bolso.por_id[mat_sel]
	var visto := bolso.vistos.has(mat_sel)
	_texto(hoja_mat, m.nombre, Vector2(60, 22), 380, 58, INK, false, ag.f_title)
	_texto(hoja_mat, "Llevo %d de %d" % [bolso.cuantos(mat_sel), bolso.capacidad()] if visto else "Todavía no lo encuentro.", Vector2(62, 98), 380, 27, PURPLE if visto else Color(INK, 0.7), false)
	dibujo(hoja_mat, mat_sel, Vector2(150, 134), 190, visto)
	var y := 336.0
	var h: String = m.herramienta
	var como := "A mano." if h == "" else "Con %s.%s" % [String(bolso.por_id[h].nombre).to_lower(), "" if bolso.hecho.has(h) else " Me falta fabricarlo."]
	for q: Array in [["Dónde", m.donde], ["Cómo", como], ["Sirve para", "Comer (F)." if m.has("alimenta") else _sirve(mat_sel)]]:
		_texto(hoja_mat, q[0], Vector2(62, y), 100, 30, VERDE, false, ag.f_title)
		var p: Label = ag._parrafo(hoja_mat, Vector2(160, y + 5), 284, 24)
		p.text = q[1]
		p.mouse_filter = Control.MOUSE_FILTER_IGNORE
		y += maxf(42.0, p.get_line_count() * 27.0 + 14.0)
	if visto:
		var n: Label = ag._parrafo(hoja_mat, Vector2(62, 548), 380, 25)
		n.text = "- " + m.nota
		n.add_theme_color_override("font_color", Color(INK, 0.8))

func _sirve(id: String) -> String:
	var l := PackedStringArray()
	for r: Dictionary in bolso.recetas:
		if r.con.has(id):
			l.append(String(r.nombre).to_lower())
	var s := ", ".join(l) + "."
	return s.left(1).to_upper() + s.substr(1)

# ---------- taller ----------
func pliego_taller() -> Array:
	var h := _hojas()
	var l: Control = h[0]
	ag._lbl(l, "Taller", Vector2(70, 26), 60, ag.f_title)
	ag._underline(l, Vector2(72, 100), 120, Color(0.72, 0.42, 0.33))
	var i := 0
	for r: Dictionary in bolso.recetas:
		var id: String = r.id
		var b := _boton(l, Vector2(48, 116 + i * 71), Vector2(404, 69), func() -> void:
			main._sfx("ui_click")
			rec_sel = id
			main.gestos.actuar("alegre" if bolso.hecho.has(id) else "piensa" if bolso.puede(bolso.por_id[id]) else "duda")
			refrescar())
		_marco(b, func() -> bool: return rec_sel == id)
		var f := {"boton": b, "dib": dibujo(b, id, Vector2(10, 5), 58), "nombre": _texto(b, r.nombre, Vector2(82, 3), 200, 30, INK, false, ag.f_title), "estado": _texto(b, "", Vector2(250, 7), 144, 23, VERDE, false), "partes": []}
		f.estado.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		var x := 82.0
		for m: String in r.con:
			dibujo(b, m, Vector2(x, 37), 26)
			f.partes.append([m, int(r.con[m]), _texto(b, "", Vector2(x + 28, 37), 60, 22, INK, false)])
			x += 82.0
		filas[id] = f
		i += 1
	hoja_rec = h[1]
	return h

func junto() -> bool:
	return main.playa.junto_a_la_mesa(main.player.position)

func _pagina_receta() -> void:
	_limpiar(hoja_rec)
	var r: Dictionary = bolso.por_id[rec_sel]
	var hecho := bolso.hecho.has(rec_sel)
	_texto(hoja_rec, r.nombre, Vector2(60, 22), 380, 58, INK, false, ag.f_title)
	var para: Label = ag._parrafo(hoja_rec, Vector2(62, 98), 380, 26)
	para.text = r.para
	fila_dib = dibujo(hoja_rec, rec_sel, Vector2(150, 136), 190, hecho)
	var y := 340.0
	for m: String in r.con:
		var hay := bolso.cuantos(m)
		var pide := int(r.con[m])
		dibujo(hoja_rec, m, Vector2(70, y), 44, bolso.vistos.has(m))
		_texto(hoja_rec, bolso.por_id[m].nombre, Vector2(126, y + 6), 180, 27, INK, false)
		if not hecho:
			_texto(hoja_rec, "%d de %d" % [mini(hay, pide), pide], Vector2(320, y + 6), 110, 27, VERDE if hay >= pide else ROJO, false).horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		y += 50.0
	if hecho:
		_texto(hoja_rec, "Ya lo tengo.", Vector2(60, 548), 380, 32, VERDE)
		return
	var aviso := ""
	if rec_sel != "mesa" and not bolso.hecho.has("mesa"):
		aviso = "Primero necesito una mesa de trabajo."
	elif rec_sel == "mesa" and not main.playa.puesto.has("fogata"):
		aviso = "Primero va la fogata, en el claro de mi base."
	elif not bolso.falta(r).is_empty():
		aviso = "Me faltan materiales."
	elif not junto():
		aviso = "Solo puedo hacerlo en mi base, junto a la mesa." if rec_sel != "mesa" else "La armo en mi base, junto a la fogata."
	var b := _boton(hoja_rec, Vector2(130, 520), Vector2(240, 58), fabricar)
	b.disabled = aviso != ""
	b.draw.connect(func() -> void:
		var s := b.size
		var c := Color(INK, 0.35) if b.disabled else INK
		if not b.disabled:
			b.draw_rect(Rect2(Vector2(4, 4), s - Vector2(8, 8)), Color(PURPLE, 0.30 if b.is_hovered() else 0.18))
		b.draw_polyline(PackedVector2Array([Vector2(3, 5), Vector2(s.x * 0.5, 2), Vector2(s.x - 4, 5), Vector2(s.x - 2, s.y * 0.5), Vector2(s.x - 5, s.y - 4), Vector2(s.x * 0.5, s.y - 2), Vector2(4, s.y - 5), Vector2(2, s.y * 0.5), Vector2(5, 2)]), c, 3.0, true)
		b.draw_string(ag.f_title, Vector2(0, 42), "Fabricar" if rec_sel != "mesa" else "Armar", HORIZONTAL_ALIGNMENT_CENTER, s.x, 40, c))
	if aviso != "":
		_texto(hoja_rec, aviso, Vector2(50, 582), 400, 24, ROJO)

func fabricar() -> void:
	if ag.busy or not junto() or not bolso.fabricar(rec_sel):
		return
	main._sfx("fabricar")
	main.gestos.actuar("alegre")
	refrescar()
	_colorear(fila_dib, 0.9)
	fila_dib.pivot_offset = fila_dib.size * 0.5
	fila_dib.scale = Vector2.ONE * 0.86
	fila_dib.create_tween().tween_property(fila_dib, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _colorear(d: TextureRect, s: float) -> void:
	var m: ShaderMaterial = d.material
	m.set_shader_parameter("visto", 0.0)
	d.create_tween().tween_method(func(v: float) -> void: m.set_shader_parameter("visto", v), 0.0, 1.0, s)

# deja elegida la receta que mas sirve ahora
func elegir() -> void:
	if not bolso.hecho.has(rec_sel) and bolso.puede(bolso.por_id[rec_sel]):
		return
	var primera := ""
	for r: Dictionary in bolso.recetas:
		if bolso.puede(r):
			rec_sel = r.id
			return
		if primera == "" and not bolso.hecho.has(r.id):
			primera = r.id
	if primera != "":
		rec_sel = primera

func refrescar() -> void:
	for id: String in celdas:
		var c: Dictionary = celdas[id]
		var visto := bolso.vistos.has(id)
		(c.dib.material as ShaderMaterial).set_shader_parameter("visto", 1.0 if visto and not por_colorear.has(id) else 0.0)
		c.nombre.text = bolso.por_id[id].nombre
		c.nombre.modulate.a = 1.0 if visto else 0.6
		c.cuenta.text = "%d / %d" % [bolso.cuantos(id), bolso.capacidad()] if visto else ""
		c.boton.queue_redraw()
	for id: String in filas:
		var f: Dictionary = filas[id]
		var r: Dictionary = bolso.por_id[id]
		var hecho := bolso.hecho.has(id)
		(f.dib.material as ShaderMaterial).set_shader_parameter("visto", 1.0 if hecho else 0.0)
		f.estado.text = "lista" if hecho and id in ["mesa", "lupa", "suelas"] else "listo" if hecho else "se puede" if bolso.puede(r) else ""
		f.estado.add_theme_color_override("font_color", VERDE if hecho else PURPLE)
		for p: Array in f.partes:
			p[2].text = "× %d" % p[1]
			p[2].add_theme_color_override("font_color", INK if hecho or bolso.cuantos(p[0]) >= p[1] else ROJO)
		f.boton.queue_redraw()
	_pagina_material()
	_pagina_receta()

# al mostrar la pagina, lo recien descubierto toma color
func al_ver(pliego: int) -> void:
	if pliego != ag.MATERIALES:
		return
	if not por_colorear.is_empty():
		main.gestos.actuar("escribe")
	for id: String in por_colorear:
		_colorear(celdas[id].dib, 1.1)
	por_colorear.clear()

# fila de dibujitos con lo que hay en una region
func fila_region(parent: Control, region: String, pos: Vector2, lado: float, por_fila: int) -> void:
	var i := 0
	for m: String in bolso.datos.regiones.get(region, []):
		dibujo(parent, m, pos + Vector2(i % por_fila, i / por_fila) * (lado + 4.0), lado, bolso.vistos.has(m))
		i += 1
