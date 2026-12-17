extends Control
# El mapa de la isla dentro de la agenda: se acerca (rueda, dos dedos o + y -), se arrastra, y al tocar
# un lugar avisa a la agenda. Los marcadores no crecen con el mapa, asi siempre se pueden leer y tocar.

signal elegido(lugar: Dictionary)      # {} = ninguno

const INK := Color("2b2622")
const PAPEL := Color("f5f1e8")
const ROJO := Color("b8382c")
const ZOOM_MAX := 4.0
const VISTO_M := 62.0                  # lo que se ve pintado alrededor de un lugar descubierto

var main: Node
var lugares: Lugares
var info: Dictionary
var mat: ShaderMaterial
var hoja: TextureRect
var encima: Control
var f_titulo: Font
var f_mano: Font
var zoom := 1.0
var corrido := Vector2.ZERO            # esquina del mapa, en pixeles ya acercados
var sel := {}
var dedos := {}                        # indice -> posicion
var apretado := false
var arrastrado := 0.0
var pellizco := false
var t := 0.0

func preparar(m: Node, l: Lugares, i: Dictionary) -> void:
	main = m
	lugares = l
	info = i
	clip_contents = true
	f_titulo = load("res://fonts/AmaticSC-Bold.ttf")
	f_mano = load("res://fonts/Caveat.ttf")
	hoja = TextureRect.new()
	hoja.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	hoja.texture = load("res://textures/agenda/isla_color.png")
	hoja.stretch_mode = TextureRect.STRETCH_SCALE
	hoja.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hoja.size = size
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/agenda_map.gdshader")
	for k: String in ["color", "ink", "land"]:
		var n: String = {"color": "isla_color", "ink": "isla_tinta", "land": "isla_tierra"}[k]
		mat.set_shader_parameter(k + "_tex", load("res://textures/agenda/%s.png" % n))
	mat.set_shader_parameter("explored_tex", main.explored_vp.get_texture())
	mat.set_shader_parameter("noise_tex", main.noise_tex)
	hoja.material = mat
	add_child(hoja)
	encima = Control.new()
	encima.size = size
	encima.mouse_filter = Control.MOUSE_FILTER_IGNORE
	encima.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	encima.draw.connect(_dibujar)
	add_child(encima)
	for b: Array in [["+", Vector2(size.x - 38, 4), 1.6], ["-", Vector2(size.x - 38, 42), 1.0 / 1.6]]:
		var btn := Button.new()
		btn.position = b[1]
		btn.size = Vector2(34, 34)
		btn.focus_mode = Control.FOCUS_NONE
		btn.draw.connect(func() -> void:
			btn.draw_line(Vector2(10, 17), Vector2(24, 17), INK, 3.0, true)
			if b[0] == "+":
				btn.draw_line(Vector2(17, 10), Vector2(17, 24), INK, 3.0, true))
		for e: String in ["normal", "hover", "pressed"]:
			var s := StyleBoxFlat.new()
			s.bg_color = Color(PAPEL, 0.9) if e == "normal" else Color("e4d8ee")
			s.set_corner_radius_all(17)
			s.set_border_width_all(2)
			s.border_color = INK
			btn.add_theme_stylebox_override(e, s)
		btn.pressed.connect(func() -> void: acercar(b[2], size * 0.5))
		add_child(btn)

func metros() -> Vector2:
	return Vector2(info.cols, info.rows) * float(info.zona_m)

# metros de la isla -> pixeles de este recuadro
func _px(m: Vector2) -> Vector2:
	return m / metros() * size * zoom + corrido

func malva() -> Vector2:
	return lugares.origen + Vector2(main.player.position.x, main.player.position.z)

func acercar(f: float, c: Vector2) -> void:
	var z := clampf(zoom * f, 1.0, ZOOM_MAX)
	corrido = c - (c - corrido) * z / zoom
	zoom = z
	_acomodar()

func mover(d: Vector2) -> void:
	corrido += d
	_acomodar()

func _acomodar() -> void:
	corrido = corrido.clamp(size - size * zoom, Vector2.ZERO)
	hoja.position = corrido
	hoja.size = size * zoom
	mat.set_shader_parameter("acercar", zoom)

func reiniciar() -> void:
	zoom = 1.0
	corrido = Vector2.ZERO
	sel = {}
	dedos.clear()
	apretado = false
	pellizco = false
	_acomodar()
	refrescar()

# lo descubierto queda pintado alrededor de cada lugar
func refrescar() -> void:
	var de := (malva() / float(info.zona_m)).floor() * float(info.zona_m) / metros()      # marco de la zona donde esta Malva
	mat.set_shader_parameter("demo_rect", Vector4(de.x, de.y, 1.0 / info.cols, 1.0 / info.rows))
	var v := PackedVector2Array()
	for l: Dictionary in lugares.lista:
		if l.estado == "descubierto":
			v.append(l.pos / metros())
	mat.set_shader_parameter("n_vistos", v.size())
	v.resize(32)
	mat.set_shader_parameter("vistos", v)
	mat.set_shader_parameter("visto_r", VISTO_M / metros().y)
	mat.set_shader_parameter("todo", 1.0 if lugares.todo else 0.0)

func region_conocida(nombre: String) -> bool:
	if nombre == "Bosque del Sendero":      # aqui empieza a caminar
		return true
	return lugares.lista.any(func(l: Dictionary) -> bool: return l.region == nombre and lugares.estado(l) == "descubierto")

func _process(delta: float) -> void:
	if not is_visible_in_tree():
		return
	t += delta
	mat.set_shader_parameter("dot_uv", malva() / metros())
	encima.queue_redraw()

# centro del marcador: un poco mas arriba del lugar, para no tapar su dibujo
func _marca(l: Dictionary) -> Vector2:
	var sube := 0.0 if l.tipo in ["jefe", "minijefe", "personaje"] or lugares.estado(l) == "rumor" else 6.0 + 9.0 * zoom
	return _px(l.pos) - Vector2(0, sube)

func _radio() -> float:
	return 9.0 + 1.8 * zoom

func _texto(f: Font, p: Vector2, s: String, tam: int, col: Color) -> void:
	var w := f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam).x
	p.x -= w * 0.5
	encima.draw_string_outline(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, 7, PAPEL)
	encima.draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, col)

func _dibujar() -> void:
	var z: float = info.zona_m
	for r: Dictionary in info.regiones:
		var p := _px(Vector2(r.centro[0], r.centro[1]) * z)
		if region_conocida(r.nombre):
			p = _px(Vector2(r.rotulo[0], r.rotulo[1]) * z)      # donde no tapa ningun lugar
			_texto(f_titulo, p + Vector2(0, 8), r.nombre, 20 + int(5 * (zoom - 1.0)), Color("5a3b2a"))
		else:
			_texto(f_titulo, p + Vector2(0, 10), "?", 30, Color(INK, 0.5))
	var r := _radio()
	var escritos: Array[Rect2] = []
	for l: Dictionary in lugares.lista:
		var est := lugares.estado(l)
		if est == "oculto":
			continue
		var p := _marca(l)
		var esta: bool = not sel.is_empty() and sel.id == l.id
		if esta:
			var rr := r + 5.0 + sin(t * 5.0) * 1.2
			encima.draw_arc(p, rr, 0.0, TAU, 32, Color("7b4fa0"), 2.5, true)
		if est == "rumor":
			_texto(f_titulo, p + Vector2(0, 11 + sin(t * 2.0 + p.x) * 1.0), "?", 30 + int(3 * zoom), ROJO)
			continue
		encima.draw_texture_rect(Lugares.dibujo("pin_" + l.tipo), Rect2(p - Vector2(r, r), Vector2(r, r) * 2.0), false)
		if zoom > 2.0 or esta:
			# si dos nombres chocan, el segundo espera a que se acerque mas
			var w := f_mano.get_string_size(l.nombre, HORIZONTAL_ALIGNMENT_LEFT, -1, 19).x
			var caja := Rect2(p + Vector2(-w * 0.5, -r - 22.0), Vector2(w, 22.0))
			if esta or not escritos.any(func(q: Rect2) -> bool: return q.intersects(caja)):
				escritos.append(caja)
				_texto(f_mano, p + Vector2(0, -r - 4.0), l.nombre, 19, INK)
	if zoom > 1.02:
		encima.draw_rect(Rect2(Vector2.ONE, size - Vector2(2, 2)), Color(INK, 0.55), false, 2.0)

func _gui_input(e: InputEvent) -> void:
	if e is InputEventScreenTouch:
		if e.pressed:
			dedos[e.index] = e.position
		else:
			dedos.erase(e.index)
		if dedos.size() >= 2:
			pellizco = true
		accept_event()
	elif e is InputEventScreenDrag:
		if dedos.size() >= 2 and dedos.has(e.index):
			var otro := Vector2.ZERO
			for k: int in dedos:
				if k != e.index:
					otro = dedos[k]
			var a: Vector2 = dedos[e.index]
			acercar(e.position.distance_to(otro) / maxf(a.distance_to(otro), 1.0), (e.position + otro) * 0.5)
			mover((e.position - a) * 0.5)
		dedos[e.index] = e.position
		accept_event()
	elif e is InputEventMagnifyGesture:
		acercar(e.factor, e.position)
		accept_event()
	elif e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_WHEEL_UP and e.pressed:
			acercar(1.18, e.position)
		elif e.button_index == MOUSE_BUTTON_WHEEL_DOWN and e.pressed:
			acercar(1.0 / 1.18, e.position)
		elif e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				arrastrado = 0.0
				pellizco = dedos.size() >= 2
			elif apretado and not pellizco and arrastrado < 8.0:
				_elegir(e.position)
			apretado = e.pressed
		accept_event()
	elif e is InputEventMouseMotion and apretado and not pellizco:
		arrastrado += e.relative.length()
		if arrastrado >= 8.0:
			mover(e.relative)
		accept_event()

func _elegir(p: Vector2) -> void:
	var mejor := {}
	var cerca := _radio() + 12.0
	for l: Dictionary in lugares.lista:
		if lugares.estado(l) == "oculto":
			continue
		var d := _marca(l).distance_to(p)
		if d < cerca:
			cerca = d
			mejor = l
	sel = mejor
	elegido.emit(mejor)
