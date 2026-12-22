extends CanvasLayer
# Agenda de Malva: sube desde abajo, abre la tapa, y en la primera pagina muestra la isla completa.
# Lo explorado queda pintado; lo bloqueado se ve solo a lapiz, asi se entiende el tamaño total.
# Tab o M: abrir y cerrar.  Q / E o flechas: pasar pagina.

var main: Node
var is_open := false
var busy := false
var spread := 0
var book: Control
var backdrop: TextureRect
var cover: TextureRect
var inner_cover: TextureRect
var hoja_izq: TextureRect
var pages: Array = []        # [left Control, right Control] por pliego
var flip: TextureRect
var map_mat: ShaderMaterial
var mapa: Control               # la isla, se acerca y se arrastra
var zona: ColorRect             # plano de la zona actual
var hoja_zona: Control
var hoja_lugar: Control
var reg_label: Label
var lug_label: Label
var notas: Label
var info: Dictionary = {}
var f_title: Font
var f_hand: Font
var pct_label: Label
var pct_isla: Label
var zone_pct := 0.0
var underline_nodes: Array = []
const INK := Color("2b2622")
const PURPLE := Color("7b4fa0")
const PAGE := Vector2(500, 640)
const MATERIALES := 2            # numero de pliego
const TALLER := 3
var zorros: RefCounted           # scripts/agenda_zorros.gd
var arbol: RefCounted            # scripts/agenda_habilidades.gd
var taller: RefCounted           # scripts/agenda_taller.gd
var pestanas: Array = []
var zona_de := ""                # region que muestra la hoja de la zona
var tit_zona: Label
var num_zona: Label
var hay_aqui: Control
var visto_m2 := 0.0              # tierra ya pintada, en todo lo que se puede caminar
const CUADRO := 6.0              # metros: la isla entera son 256 x 160 cuadros
var suelo_6m := PackedByteArray()   # 1 = tierra, en cuadros de 6 m
const LIBRE := 400.0             # ancho que queda a la izquierda para ver a Malva leyendo

func _ready() -> void:
	layer = 15
	f_title = load("res://fonts/AmaticSC-Bold.ttf")
	f_hand = load("res://fonts/Caveat.ttf")
	var fa := FileAccess.open("res://textures/agenda/isla.json", FileAccess.READ)
	info = JSON.parse_string(fa.get_as_text())
	# velo de papel detras del libro; a la izquierda no hay, para ver a Malva
	backdrop = TextureRect.new()
	backdrop.set_anchors_preset(Control.PRESET_FULL_RECT)
	backdrop.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	backdrop.stretch_mode = TextureRect.STRETCH_SCALE
	var velo := Gradient.new()
	velo.set_color(0, Color(0.96, 0.945, 0.91, 0.0))
	velo.add_point(0.24, Color(0.96, 0.945, 0.91, 0.0))
	velo.add_point(0.42, Color(0.96, 0.945, 0.91, 0.6))
	velo.set_color(velo.get_point_count() - 1, Color(0.96, 0.945, 0.91, 0.6))
	var vt := GradientTexture2D.new()
	vt.gradient = velo
	vt.height = 4
	backdrop.texture = vt
	backdrop.modulate.a = 0.0
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(backdrop)
	book = Control.new()
	book.visible = false
	add_child(book)
	get_viewport().size_changed.connect(func() -> void:
		if is_open and not busy:
			book.position = libro_pos()
			book.scale = Vector2.ONE * libro_escala())
	var tapa: Texture2D = load("res://textures/agenda/tapa.png")
	var hoja: Texture2D = load("res://textures/agenda/hoja.png")
	# tapas abiertas detras de las hojas
	for i in 2:
		var back := TextureRect.new()
		back.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		back.texture = tapa
		back.stretch_mode = TextureRect.STRETCH_SCALE
		back.size = PAGE + Vector2(28, 28)
		back.position = Vector2(i * PAGE.x - 14 + (i * 14), -14)
		back.flip_h = i == 0
		book.add_child(back)
		if i == 0:
			inner_cover = back
	# hojas
	for i in 2:
		var h := TextureRect.new()
		h.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		h.texture = hoja
		h.stretch_mode = TextureRect.STRETCH_SCALE
		h.size = PAGE
		h.position = Vector2(i * PAGE.x, 0)
		h.flip_h = i == 0
		book.add_child(h)
		if i == 0:
			hoja_izq = h
	# sombra del lomo
	var spine := TextureRect.new()
	spine.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	var g := Gradient.new()
	g.set_color(0, Color(0.2, 0.15, 0.1, 0.0))
	g.add_point(0.5, Color(0.2, 0.15, 0.1, 0.35))
	g.set_color(g.get_point_count() - 1, Color(0.2, 0.15, 0.1, 0.0))
	var gt := GradientTexture2D.new()
	gt.gradient = g
	gt.width = 64
	gt.height = 4
	spine.texture = gt
	spine.stretch_mode = TextureRect.STRETCH_SCALE
	spine.size = Vector2(60, PAGE.y)
	spine.position = Vector2(PAGE.x - 30, 0)
	book.add_child(spine)
	# contenido de los pliegos
	pages.append(_spread_map())
	pages.append(_spread_species())
	taller = load("res://scripts/agenda_taller.gd").new(self)
	pages.append(taller.pliego_materiales())
	pages.append(taller.pliego_taller())
	zorros = load("res://scripts/agenda_zorros.gd").new(self)
	pages.append(zorros.pliego())
	arbol = load("res://scripts/agenda_habilidades.gd").new(self)
	pages.append(arbol.pliego())
	arbol.refrescar()
	taller.refrescar()
	main.bolso.cambio.connect(func() -> void:
		if is_open:
			taller.refrescar())
	_show_spread(0)
	# cinta marcador
	var cinta := TextureRect.new()
	cinta.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	cinta.texture = load("res://textures/agenda/cinta.png")
	cinta.size = Vector2(30, 150)
	cinta.stretch_mode = TextureRect.STRETCH_SCALE
	cinta.position = Vector2(PAGE.x * 2 - 90, PAGE.y - 40)
	book.add_child(cinta)
	# hoja que se da vuelta (encima de todo)
	flip = TextureRect.new()
	flip.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	flip.texture = hoja
	flip.stretch_mode = TextureRect.STRETCH_SCALE
	flip.size = PAGE
	flip.position = Vector2(PAGE.x, 0)
	flip.pivot_offset = Vector2(0, PAGE.y * 0.5)
	flip.visible = false
	book.add_child(flip)
	# tapa delantera (cerrada encima de la hoja derecha)
	cover = TextureRect.new()
	cover.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	cover.texture = tapa
	cover.stretch_mode = TextureRect.STRETCH_SCALE
	cover.size = PAGE + Vector2(28, 28)
	cover.position = Vector2(PAGE.x, -14)
	cover.pivot_offset = Vector2(0, cover.size.y * 0.5)
	book.add_child(cover)
	var ct := Label.new()
	ct.text = "Agenda de campo\nMalva"
	ct.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	ct.add_theme_font_override("font", f_title)
	ct.add_theme_font_size_override("font_size", 64)
	ct.add_theme_color_override("font_color", Color("e8dcc0"))
	ct.position = Vector2(60, 220)
	ct.size = Vector2(PAGE.x - 120, 200)
	cover.add_child(ct)
	_dejar_pasar(book)
	var x := Button.new()
	x.size = Vector2(44, 44)
	x.position = Vector2(PAGE.x * 2.0 - 56.0, 10.0)
	x.flat = true
	x.focus_mode = Control.FOCUS_NONE
	x.draw.connect(func() -> void:
		x.draw_line(Vector2(13, 13), Vector2(31, 31), INK, 3.0, true)
		x.draw_line(Vector2(31, 13), Vector2(13, 31), INK, 3.0, true))
	x.pressed.connect(close)
	book.add_child(x)
	book.move_child(x, flip.get_index())
	# pestanas sobre el borde de arriba: saltar a cualquier pliego
	for i in 6:
		var p := Button.new()
		p.text = ["La isla", "Especies", "Materiales", "Taller", "Zorros", "Árbol"][i]
		p.position = Vector2([376, 468, 566, 680, 768, 862][i], -56)
		p.size = Vector2([90, 96, 112, 86, 92, 84][i], 54)
		p.alignment = HORIZONTAL_ALIGNMENT_CENTER
		p.focus_mode = Control.FOCUS_NONE
		p.add_theme_font_override("font", f_title)
		p.add_theme_font_size_override("font_size", 27)
		for e: String in ["font_color", "font_hover_color", "font_pressed_color"]:
			p.add_theme_color_override(e, INK)
		p.pressed.connect(func() -> void: ir_a(i))
		book.add_child(p)
		book.move_child(p, 0)
		pestanas.append(p)

# las hojas no se quedan con los toques: tocar a los lados pasa la pagina (solo responden el mapa y los botones)
func _dejar_pasar(n: Control) -> void:
	if n == mapa or n is Button:
		return
	n.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for h in n.get_children():
		if h is Control:
			_dejar_pasar(h)

# el libro va a la derecha, tan grande como deje el espacio para Malva
func libro_escala() -> float:
	var pant := get_viewport().get_visible_rect().size
	return clampf(minf((pant.x - LIBRE) / (PAGE.x * 2.0 + 44.0), (pant.y - 92.0) / PAGE.y), 0.6, 1.0)

func libro_pos() -> Vector2:
	var pant := get_viewport().get_visible_rect().size
	return Vector2(pant.x - (PAGE.x * 2.0 + 26.0) * libro_escala(), (pant.y - PAGE.y * libro_escala()) * 0.5 + 20.0 * libro_escala())

func _lbl(parent: Control, text: String, pos: Vector2, size: int, f: Font = null, col := INK) -> Label:
	var l := Label.new()
	l.text = text
	l.position = pos
	l.add_theme_font_override("font", f if f != null else f_hand)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", col)
	parent.add_child(l)
	return l

func _underline(parent: Control, a: Vector2, w: float, col := PURPLE) -> Line2D:
	var ln := Line2D.new()
	var pts := PackedVector2Array()
	for i in 12:
		var x := float(i) / 11.0
		pts.append(a + Vector2(x * w, sin(x * 7.0 + a.x) * 2.0 + x * 3.0))
	ln.points = pts
	ln.width = 4.0
	ln.default_color = Color(col, 0.6)
	ln.begin_cap_mode = Line2D.LINE_CAP_ROUND
	ln.end_cap_mode = Line2D.LINE_CAP_ROUND
	parent.add_child(ln)
	underline_nodes.append({"ln": ln, "pts": pts})
	return ln

# ----- pliego 1: la isla -----
func _spread_map() -> Array:
	var L := Control.new()
	var R := Control.new()
	R.position = Vector2(PAGE.x, 0)
	book.add_child(L)
	book.add_child(R)
	_lbl(L, "La isla", Vector2(70, 26), 64, f_title)
	_underline(L, Vector2(72, 104), 150)
	var w_m := int(info.cols * info.zona_m)
	var h_m := int(info.rows * info.zona_m)
	_lbl(L, "%s × %s m  ·  toca un lugar para ver su nota" % [_miles(w_m), _miles(h_m)], Vector2(72, 112), 24)
	mapa = Control.new()
	mapa.set_script(load("res://scripts/mapa_isla.gd"))
	mapa.position = Vector2(34, 150)
	mapa.size = Vector2(440, 275)
	L.add_child(mapa)
	mapa.preparar(main, main.lugares, info)
	map_mat = mapa.mat
	mapa.elegido.connect(_mostrar_lugar)
	main.lugares.descubierto.connect(func(_l: Dictionary) -> void: refrescar_mapa())
	# rosa de los vientos a tinta
	var rose := Line2D.new()
	rose.points = PackedVector2Array([Vector2(0, -22), Vector2(5, 0), Vector2(0, 22), Vector2(-5, 0), Vector2(0, -22)])
	rose.width = 2.0
	rose.default_color = INK
	rose.position = Vector2(440, 70)
	L.add_child(rose)
	_lbl(L, "N", Vector2(434, 28), 22)
	# leyenda: los marcadores, el rumor y como se lee lo pintado
	var i := 0
	var tipos := Lugares.TIPOS.keys()
	tipos.erase("fenomeno")      # el nombre mas largo va al final, donde hay lugar
	tipos.insert(9, "rumor")
	tipos.append("fenomeno")
	for tipo: String in tipos:
		var p := Vector2(58 + (i % 4) * 106, 438 + (i / 4) * 36)
		i += 1
		if tipo == "rumor":
			_lbl(L, "?", p + Vector2(8, -8), 34, f_title, Color("b8382c"))
			_lbl(L, "Rumor", p + Vector2(33, 1), 20)
			continue
		_dibujo(L, Lugares.dibujo("pin_" + tipo), p, 28)
		_lbl(L, Lugares.TIPOS[tipo], p + Vector2(33, 1), 20)
	_lbl(L, "Pintado: lo que ya vi.  A lápiz: falta explorar.\nRueda o dos dedos: acercar.  Arrastra: mover.", Vector2(60, 552), 22, null, Color(INK, 0.8))
	# pagina derecha: la zona actual
	hoja_zona = Control.new()
	R.add_child(hoja_zona)
	tit_zona = _lbl(hoja_zona, "", Vector2(60, 26), 56, f_title)
	_underline(hoja_zona, Vector2(62, 98), 260, Color(0.45, 0.58, 0.33))
	num_zona = _lbl(hoja_zona, "", Vector2(62, 106), 26)
	zona = ColorRect.new()
	zona.size = Vector2(260, 260)
	zona.position = Vector2(54, 150)
	zona.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var zm := ShaderMaterial.new()
	zm.shader = load("res://shaders/minimap.gdshader")
	zm.set_shader_parameter("disco", 0.0)
	zm.set_shader_parameter("centro", Vector2(96, 96))
	zm.set_shader_parameter("radio", 96.0)
	main.minimapa.vestir(zm)
	zona.material = zm
	hoja_zona.add_child(zona)
	var sobre := Control.new()
	sobre.mouse_filter = Control.MOUSE_FILTER_IGNORE
	sobre.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	sobre.draw.connect(_dibujar_zona.bind(sobre))
	zona.add_child(sobre)
	pct_label = _lbl(hoja_zona, "Explorado: 0 %", Vector2(330, 180), 28)
	pct_isla = _lbl(hoja_zona, "De la isla: 0 %", Vector2(330, 222), 24, null, Color(INK, 0.8))
	reg_label = _lbl(hoja_zona, "", Vector2(330, 258), 24, null, Color(INK, 0.8))
	lug_label = _lbl(hoja_zona, "", Vector2(330, 294), 24, null, Color(INK, 0.8))
	_lbl(hoja_zona, "Aquí hay", Vector2(330, 328), 24, null, Color(INK, 0.8))
	hay_aqui = Control.new()
	hay_aqui.position = Vector2(330, 358)
	hoja_zona.add_child(hay_aqui)
	_lbl(hoja_zona, "Notas", Vector2(62, 416), 34, f_title)
	notas = _parrafo(hoja_zona, Vector2(62, 458), 384, 22)
	# pagina derecha: el lugar elegido en el mapa
	hoja_lugar = Control.new()
	hoja_lugar.visible = false
	R.add_child(hoja_lugar)
	return [L, R]

func _dibujo(parent: Control, tex: Texture2D, pos: Vector2, lado: float) -> void:
	var d := TextureRect.new()
	d.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	d.texture = tex
	d.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	d.size = Vector2(lado, lado)
	d.position = pos
	parent.add_child(d)

func _parrafo(parent: Control, pos: Vector2, ancho: float, tam: int) -> Label:
	var l := _lbl(parent, "", pos, tam)
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.size = Vector2(ancho, 10)
	l.add_theme_constant_override("line_spacing", -3)
	return l

# la zona entera con lo que Malva sabe de ella
func _dibujar_zona(c: Control) -> void:
	var esc: float = zona.size.x / info.zona_m
	var esquina := _esquina()
	for l: Dictionary in main.lugares.lista:
		var q: Vector2 = (main.lugares.en_juego(l) - esquina) * esc
		var est: String = main.lugares.estado(l)
		if est == "oculto" or not Rect2(Vector2.ZERO, zona.size).has_point(q):
			continue
		if est == "descubierto":
			c.draw_texture_rect(Lugares.dibujo(l.id), Rect2(q - Vector2(17, 24), Vector2(34, 34)), false)
		else:
			c.draw_string_outline(f_title, q + Vector2(-6, 10), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 30, 8, Color("f5f1e8"))
			c.draw_string(f_title, q + Vector2(-6, 10), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 30, Color("b8382c"))
	if Rect2(esquina, Vector2(192, 192)).has_point(Vector2(main.playa.MESA.x, main.playa.MESA.z)) and main.bolso.hecho.has("mesa"):
		var m: Vector3 = main.playa.MESA
		c.draw_texture_rect(Bolso.dibujo("mesa"), Rect2((Vector2(m.x, m.z) - esquina) * esc + Vector2(2, -26), Vector2(26, 26)), false)
	var p := (Vector2(main.player.position.x, main.player.position.z) - esquina) * esc
	c.draw_circle(p, 8.0, Color("f5f1e8"), true, -1.0, true)
	c.draw_circle(p, 6.0, PURPLE, true, -1.0, true)

const RUMBOS := ["al este", "al sureste", "al sur", "al suroeste", "al oeste", "al noroeste", "al norte", "al noreste"]

# la pagina derecha cuenta lo que se sabe del lugar elegido; {} vuelve a la zona
func _mostrar_lugar(l: Dictionary) -> void:
	for n in hoja_lugar.get_children():
		n.queue_free()
	hoja_zona.visible = l.is_empty()
	hoja_lugar.visible = not l.is_empty()
	if l.is_empty():
		return
	main._sfx("ui_click")
	var sabe: bool = main.lugares.estado(l) == "descubierto"
	var titulo := _lbl(hoja_lugar, l.nombre if sabe else "Un rumor", Vector2(60, 26), 56, f_title)
	while titulo.get_minimum_size().x > 390.0:
		titulo.add_theme_font_size_override("font_size", titulo.get_theme_font_size("font_size") - 2)
	_lbl(hoja_lugar, "%s  ·  %s" % [Lugares.TIPOS[l.tipo], l.region] if sabe else "Alguien lo mencionó. Falta ir a ver.", Vector2(62, 104), 25, null, Color(INK, 0.8))
	if sabe:
		_dibujo(hoja_lugar, Lugares.dibujo(l.id), Vector2(130, 146), 230)
	else:
		_lbl(hoja_lugar, "?", Vector2(206, 130), 200, f_title, Color("b8382c"))
	var nota := _parrafo(hoja_lugar, Vector2(62, 392), 380, 27)
	nota.text = l.nota if sabe else "No lo dibujo hasta verlo con mis propios ojos."
	var d: Vector2 = l.pos - mapa.malva()
	var lejos := "Estoy aquí." if d.length() < Lugares.CERCA else "A %s m, %s." % [_miles(roundi(d.length())), RUMBOS[posmod(roundi(d.angle() / (PI / 4.0)), 8)]]
	_lbl(hoja_lugar, lejos, Vector2(62, 498), 26, null, PURPLE)
	if main.lugares.todo:      # datos para el equipo
		_lbl(hoja_lugar, "Etapa %d  ·  viene de: %s" % [int(l.etapa), l.origen], Vector2(62, 534), 20, null, Color(INK, 0.65))
	_lbl(hoja_lugar, "En esta región hay", Vector2(282, 542), 21, null, Color(INK, 0.8))
	var fila := Control.new()
	fila.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hoja_lugar.add_child(fila)
	taller.fila_region(fila, l.region, Vector2(262, 572), 28, 6)
	var b := Button.new()
	b.text = "Volver a la zona"
	b.flat = true
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_override("font", f_title)
	b.add_theme_font_size_override("font_size", 32)
	for e: String in ["font_color", "font_pressed_color"]:
		b.add_theme_color_override(e, INK)
	b.add_theme_color_override("font_hover_color", PURPLE)
	b.position = Vector2(54, 566)
	b.pressed.connect(func() -> void:
		mapa.sel = {}
		_mostrar_lugar({}))
	hoja_lugar.add_child(b)

# lo que se sabe cambio: marcadores, notas y cuentas
func refrescar_mapa() -> void:
	mapa.refrescar()
	# la hoja de la zona es la de donde esta Malva
	zona_de = Terreno.region(main.player.position)
	var esq := _esquina()
	tit_zona.text = zona_de
	num_zona.text = "Zona %d-%d  ·  192 × 192 m" % [4 + roundi(esq.x / 192.0), 4 + roundi(esq.y / 192.0)]
	(zona.material as ShaderMaterial).set_shader_parameter("centro", esq + Vector2(96, 96))
	for n in hay_aqui.get_children():
		n.queue_free()
	taller.fila_region(hay_aqui, zona_de, Vector2.ZERO, 30, 4)
	var reg := 0
	for r: Dictionary in info.regiones:
		reg += int(mapa.region_conocida(r.nombre))
	reg_label.text = "Regiones: %d de %d" % [reg, info.regiones.size()]
	var vistos: Array = main.lugares.lista.filter(func(l: Dictionary) -> bool: return main.lugares.estado(l) == "descubierto")
	lug_label.text = "Lugares: %d de %d" % [vistos.size(), main.lugares.lista.size()]
	# primero lo de esta region y lo mas nuevo
	var aqui := vistos.filter(func(l: Dictionary) -> bool: return l.region == zona_de)
	var resto := vistos.filter(func(l: Dictionary) -> bool: return l.region != zona_de)
	aqui.reverse()
	resto.reverse()
	var txt := PackedStringArray()
	for l: Dictionary in (aqui + resto).slice(0, 3):
		txt.append("- " + l.nota)
	notas.text = "\n".join(txt)
	if hoja_lugar.visible:
		mapa.sel = {}
		_mostrar_lugar({})

# ----- pliego 2: especies -----
func _spread_species() -> Array:
	var L := Control.new()
	var R := Control.new()
	R.position = Vector2(PAGE.x, 0)
	book.add_child(L)
	book.add_child(R)
	_lbl(L, "Especies vistas", Vector2(70, 26), 60, f_title)
	_underline(L, Vector2(72, 100), 230, Color(0.72, 0.42, 0.33))
	var items := [["res://textures/retratos/explorador.png", "Zorro bípedo", "Camina en dos patas. Huye\nsi corro hacia él."],
		["res://textures/brillo_ink.png", "Flor-farol", "Da luz tibia. Las hojas\nbrillan cuando oscurece."],
		["res://textures/fern_wash_0.png", "Helecho tinta", "Mancha los dedos de azul."]]
	var y := 128.0
	for it in items:
		var pic := TextureRect.new()
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.texture = load(it[0])
		pic.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		pic.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		pic.size = Vector2(120, 140)
		pic.position = Vector2(56, y)
		if it[1] == "Flor-farol":
			pic.modulate = Color(0.95, 0.75, 0.45)
		elif it[1] == "Helecho tinta":
			pic.modulate = Color(0.45, 0.6, 0.4)
		L.add_child(pic)
		_lbl(L, it[1], Vector2(190, y + 18), 40, f_title)
		_lbl(L, it[2], Vector2(190, y + 62), 23)
		y += 158
	_lbl(R, "Sin descubrir", Vector2(60, 26), 60, f_title)
	_underline(R, Vector2(62, 100), 200, Color(0.5, 0.5, 0.5))
	var r := RandomNumberGenerator.new()
	r.seed = 3
	for i in 4:
		var box := ColorRect.new()
		box.color = Color(INK, 0.06)
		box.size = Vector2(170, 190)
		box.position = Vector2(60 + (i % 2) * 200, 140 + (i / 2) * 220)
		box.rotation = r.randf_range(-0.04, 0.04)
		R.add_child(box)
		var q := _lbl(box, "?", Vector2(62, 30), 110, f_title, Color(INK, 0.35))
		q.rotation = r.randf_range(-0.2, 0.2)
	_lbl(R, "Lo que no he visto no lo puedo dibujar.", Vector2(62, 590), 24, null, Color(INK, 0.75))
	return [L, R]

func _miles(v: int) -> String:
	if v >= 1000:
		return "%d.%03d" % [v / 1000, v % 1000]
	return str(v)

func _show_spread(i: int) -> void:
	for k in pages.size():
		pages[k][0].visible = k == i
		pages[k][1].visible = k == i
	spread = i
	for k in pestanas.size():
		var caja := StyleBoxFlat.new()
		caja.bg_color = Color("f1e8d2") if k == i else Color("d9c9a6")
		caja.border_color = INK
		caja.set_border_width_all(2)
		caja.content_margin_bottom = 14.0
		caja.corner_radius_top_left = 12
		caja.corner_radius_top_right = 12
		for e: String in ["normal", "hover", "pressed"]:
			pestanas[k].add_theme_stylebox_override(e, caja)

# la zona de 192 x 192 m donde esta Malva (metros del juego)
func _esquina() -> Vector2:
	var p: Vector3 = main.player.position
	return (Vector2(p.x, p.z) / 192.0).floor() * 192.0

# cuanto de la tierra ya esta pintado (el agua no cuenta)
func _medir_zonas() -> void:
	var t := Vector2i(main.MUNDO / CUADRO)
	if suelo_6m.is_empty():
		var te := Terreno.img.duplicate() as Image
		te.resize(t.x, t.y, Image.INTERPOLATE_BILINEAR)
		for y in t.y:
			for x in t.x:
				suelo_6m.append(int(te.get_pixel(x, y).r > 0.5))
	var img: Image = main.explored_vp.get_texture().get_image()
	if img == null:      # sin pantalla (pruebas) no hay imagen que medir
		return
	img.resize(t.x, t.y, Image.INTERPOLATE_BILINEAR)
	img.convert(Image.FORMAT_L8)
	var visto := img.get_data()
	var e := Vector2i((_esquina() - main.DESDE) / CUADRO)
	var todo := 0
	var n := 0
	var suelo := 0
	for y in t.y:
		for x in t.x:
			var i := y * t.x + x
			if suelo_6m[i] == 0:
				continue
			var v := int(visto[i] > 102)
			todo += v
			if x >= e.x and x < e.x + 32 and y >= e.y and y < e.y + 32:
				suelo += 1
				n += v
	zone_pct = float(n) / maxi(suelo, 1)
	visto_m2 = todo * CUADRO * CUADRO

func _land_m2() -> float:
	var s := 0.0
	for z in info.zonas:
		s += float(z[2])
	return s * info.zona_m * info.zona_m

func _process(_delta: float) -> void:
	if not is_open:
		return
	if zona.is_visible_in_tree():
		zona.get_child(0).queue_redraw()

func toggle() -> void:
	if busy:
		return
	if is_open:
		close()
	else:
		open()

func open(en := 0) -> void:
	if is_open or busy:
		return
	taller.elegir()
	taller.refrescar()
	zorros.refrescar()
	arbol.refrescar()
	busy = true
	is_open = true
	_medir_zonas()
	mapa.reiniciar()
	mapa.encima.modulate.a = 0.0
	_mostrar_lugar({})
	refrescar_mapa()
	_show_spread(en)
	book.visible = false
	hoja_izq.visible = false
	cover.scale = Vector2.ONE
	cover.visible = true
	inner_cover.visible = false
	pages[en][0].visible = false
	map_mat.set_shader_parameter("reveal", 0.0)
	for u in underline_nodes:
		u.ln.points = PackedVector2Array([u.pts[0], u.pts[0]])
	pct_label.text = "Explorado: 0 %"
	pct_isla.text = "De la isla: 0 %"
	main.abrir_libreta(true)
	var tw := create_tween()
	tw.tween_interval(0.68 if main.anims.has("libreta") else 0.05)      # Malva la saca y la abre
	tw.tween_callback(_nacer)

# el libro grande nace de sus manos y se abre mientras llega
func _nacer() -> void:
	main._sfx("agenda_abrir")
	var chico := 0.08
	var e := libro_escala()
	book.visible = true
	book.scale = Vector2.ONE * chico
	book.position = main.mano_libreta() - Vector2(PAGE.x * 1.5, PAGE.y * 0.5) * chico
	book.rotation = -0.10
	create_tween().tween_property(backdrop, "modulate:a", 1.0, 0.5)
	var tw := create_tween()
	tw.tween_property(book, "position", libro_pos(), 0.6).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(book, "scale", Vector2.ONE * e, 0.6).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(book, "rotation", 0.0, 0.6)
	# la tapa gira sobre el lomo
	var tt := create_tween()
	tt.tween_interval(0.26)
	tt.tween_property(cover, "scale:x", 0.0, 0.24).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tt.parallel().tween_property(cover, "modulate", Color(0.6, 0.55, 0.5), 0.24)
	tt.tween_callback(_open_mid)
	for n: Control in [inner_cover, hoja_izq, pages[spread][0]]:
		tt.parallel().tween_property(n, "scale:x", 1.0, 0.28).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tt.tween_callback(_paint_in.bind(spread))
	tt.tween_callback(_set_free)

# el mapa y los subrayados se pintan solos, los numeros cuentan hacia arriba
func _paint_in(i: int) -> void:
	taller.al_ver(i)
	main._sfx("mapa_pinta")
	var tw := create_tween().set_parallel(true)
	for u in underline_nodes:
		if not pages[i][0].is_ancestor_of(u.ln) and not pages[i][1].is_ancestor_of(u.ln):
			continue
		tw.tween_method(_draw_line.bind(u.ln, u.pts), 0.0, 1.0, 0.6)
	if i == 0:
		tw.tween_method(func(v): map_mat.set_shader_parameter("reveal", v), 0.0, 1.0, 1.8).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tw.tween_method(_count_up, 0.0, 1.0, 1.6).set_delay(0.3)
		tw.tween_property(mapa.encima, "modulate:a", 1.0, 0.7).set_delay(0.5)

func turn(dirn: int) -> void:
	if busy or not is_open:
		return
	ir_a(spread + dirn)

func ir_a(to: int) -> void:
	if busy or not is_open or to == spread or to < 0 or to >= pages.size():
		return
	var dirn := signi(to - spread)
	busy = true
	main._sfx("pagina")
	main.gestos.actuar("hoja")
	var from := spread
	flip.visible = true
	flip.modulate = Color.WHITE
	var tw := create_tween()
	if dirn > 0:
		# la hoja derecha gira hacia la izquierda
		flip.position = Vector2(PAGE.x, 0)
		flip.pivot_offset = Vector2(0, PAGE.y * 0.5)
		flip.flip_h = false
		flip.scale = Vector2.ONE
		pages[from][1].visible = false
		pages[to][1].visible = true
		tw.tween_property(flip, "scale:x", 0.0, 0.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(flip, "modulate", Color(0.75, 0.72, 0.68), 0.3)
		tw.tween_callback(_flip_side.bind(true))
		tw.tween_property(flip, "scale:x", 1.0, 0.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(flip, "modulate", Color.WHITE, 0.3)
	else:
		flip.position = Vector2(0, 0)
		flip.pivot_offset = Vector2(PAGE.x, PAGE.y * 0.5)
		flip.flip_h = true
		flip.scale = Vector2.ONE
		pages[from][0].visible = false
		pages[to][0].visible = true
		tw.tween_property(flip, "scale:x", 0.0, 0.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
		tw.parallel().tween_property(flip, "modulate", Color(0.75, 0.72, 0.68), 0.3)
		tw.tween_callback(_flip_side.bind(false))
		tw.tween_property(flip, "scale:x", 1.0, 0.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
		tw.parallel().tween_property(flip, "modulate", Color.WHITE, 0.3)
	tw.tween_callback(_turn_end.bind(to))

func close() -> void:
	if not is_open or busy:
		return
	busy = true
	main._sfx("agenda_cerrar")
	create_tween().tween_property(backdrop, "modulate:a", 0.0, 0.4)
	# vuelve a sus manos
	var chico := 0.08
	var tw := create_tween()
	tw.tween_property(book, "position", main.mano_libreta() - Vector2(PAGE.x, PAGE.y * 0.5) * chico, 0.38).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(book, "scale", Vector2.ONE * chico, 0.38).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	tw.parallel().tween_property(book, "rotation", -0.10, 0.38)
	tw.tween_callback(_close_end)

func _open_mid() -> void:
	cover.visible = false
	cover.modulate = Color.WHITE
	inner_cover.visible = true
	hoja_izq.visible = true
	pages[spread][0].visible = true
	inner_cover.pivot_offset = Vector2(inner_cover.size.x, inner_cover.size.y * 0.5)
	for n: Control in [inner_cover, hoja_izq, pages[spread][0]]:
		n.scale.x = 0.0
	for n: Control in [hoja_izq, pages[spread][0]]:
		n.pivot_offset = Vector2(PAGE.x, PAGE.y * 0.5)

func _draw_line(v: float, ln: Line2D, pts: PackedVector2Array) -> void:
	var n := int(clampf(v, 0.0, 1.0) * (pts.size() - 1)) + 1
	ln.points = pts.slice(0, maxi(n, 2))

func _count_up(v: float) -> void:
	var land := _land_m2()
	pct_label.text = "Explorado: %d %%" % roundi(zone_pct * 100.0 * v)
	pct_isla.text = "De la isla: %.1f %%" % (visto_m2 / land * 100.0 * v)

func _flip_side(left: bool) -> void:
	if left:
		flip.position = Vector2(0, 0)
		flip.pivot_offset = Vector2(PAGE.x, PAGE.y * 0.5)
	else:
		flip.position = Vector2(PAGE.x, 0)
		flip.pivot_offset = Vector2(0, PAGE.y * 0.5)
	flip.flip_h = left

func _turn_end(to: int) -> void:
	flip.visible = false
	_show_spread(to)
	_paint_in(to)
	busy = false

func _close_end() -> void:
	book.visible = false
	main.abrir_libreta(false)
	is_open = false
	busy = false

func _set_free() -> void:
	busy = false
