extends CanvasLayer
# Menu de inicio: un claro pintado y vivo (menu_escena.gd) junto al titulo escrito a tinta,
# con botones que son etiquetas de herbario y las opciones en una hoja rasgada del cuaderno.
# "Nueva partida" cubre la pantalla con papel mojado antes de mostrar el juego.
# Las piezas de papel las hace tools/gen_menu.py

signal start_game

var main: Node
var t := 0.0
var done := false
var root: Control
var escena: Node2D
var pintura: Node2D         # goteo de acuarela morada
var izq: Control            # titulo y botones
var buttons: Array = []     # {btn, caja, papel, pincel, planta, base, giro}
var hint: Label
var gotas: Node2D
var gotas_k := 0.0
var wipe: ColorRect
var wipe_mat: ShaderMaterial
var music: AudioStreamPlayer
var sfx := {}
var options: Control
var options_open := false
var op_foco: Control
var tw_op: Tween
var hovered := -1
var f_title: Font
var f_hand: Font
const INK := Color("2b2622")
const MORADO := Color("7b4fa0")
var nombres := ["Nueva partida", "Opciones", "Salir"]      # con una partida guardada, "Continuar" va primero
var esc := 1.0              # con cuatro etiquetas van un poco mas chicas
var aviso: Control          # confirmar antes de borrar la partida guardada
const PLANTAS := ["brillo_1", "helecho_1", "rojiza_1", "mata_1"]   # la planta prensada de cada etiqueta
const WASHES := [Color(0.62, 0.47, 0.76), Color(0.64, 0.72, 0.42), Color(0.84, 0.56, 0.42), Color(0.55, 0.68, 0.78)]
const HOJA := Vector2(480, 560)

func _ready() -> void:
	layer = 20
	f_title = load("res://fonts/AmaticSC-Bold.ttf")
	f_hand = load("res://fonts/Caveat.ttf")
	root = Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE     # los toques al fondo llegan a _unhandled_input
	add_child(root)
	var papel := TextureRect.new()
	papel.texture = load("res://textures/menu/papel.png")
	papel.stretch_mode = TextureRect.STRETCH_TILE
	papel.set_anchors_preset(Control.PRESET_FULL_RECT)
	papel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(papel)
	escena = Node2D.new()
	escena.set_script(load("res://scripts/menu_escena.gd"))
	root.add_child(escena)
	escena.preparar(main.noise_tex, main.partida.pasaron_meses())
	pintura = Node2D.new()      # delante de la escena, detras del titulo y los botones
	pintura.set_script(load("res://scripts/salpicaduras.gd"))
	pintura.noise = main.noise_tex
	root.add_child(pintura)
	izq = Control.new()
	izq.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(izq)
	var tw := create_tween().set_parallel(true)
	escena.entrada(tw)
	_make_title(tw)
	if main.partida.hay():
		nombres.push_front("Continuar")
		esc = 0.85
	for i in nombres.size():
		_make_button(i, tw)
	hint = _label(izq, "Toca para elegir" if main.controles.tactil else "Flechas o mouse para elegir  ·  Enter para aceptar", f_hand, 23, Vector2(82, 664 if nombres.size() == 3 else 682))
	hint.modulate.a = 0.0
	tw.tween_property(hint, "modulate:a", 0.7, 0.6).set_delay(2.6)
	_make_options()
	_make_wipe()
	# sonido
	music = _player("res://audio/musica_menu.wav", -8.0, "Musica", true)
	music.play()
	for n in ["ui_hover", "ui_click", "transicion"]:
		sfx[n] = _player("res://audio/%s.wav" % n, -6.0, "Efectos", false)
	pintura.sonido = _player("res://audio/gota.wav", -15.0, "Efectos", false)
	get_viewport().size_changed.connect(_acomodar)
	_acomodar()
	tw.chain().tween_callback(_first_focus)

# la escena se corre a la derecha en pantallas anchas (celular) y baja en las altas
func _acomodar() -> void:
	var v := get_viewport().get_visible_rect().size
	var extra := Vector2(maxf(v.x - 1280.0, 0.0), maxf(v.y - 720.0, 0.0))
	escena.position = Vector2(extra.x * 0.72, extra.y * 0.6)
	pintura.corre = escena.position
	izq.position = Vector2(extra.x * 0.22, extra.y * 0.45)
	options.position = _op_pos(options_open)

# ---------- titulo ----------
func _make_title(tw: Tween) -> void:
	var mancha: Texture2D = load("res://textures/agenda/mancha.png")
	var wash := TextureRect.new()
	wash.texture = mancha
	wash.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	wash.size = Vector2(470, 190)
	wash.position = Vector2(34, 132)
	wash.pivot_offset = wash.size * 0.5
	wash.rotation = -0.04
	wash.scale = Vector2(0.2, 0.2)
	wash.modulate = Color(MORADO, 0.0)
	wash.mouse_filter = Control.MOUSE_FILTER_IGNORE
	izq.add_child(wash)
	tw.tween_property(wash, "modulate:a", 0.26, 0.9).set_delay(0.5)
	tw.tween_property(wash, "scale", Vector2.ONE, 1.3).set_delay(0.5).set_trans(Tween.TRANS_EXPO).set_ease(Tween.EASE_OUT)
	gotas = Node2D.new()
	gotas.draw.connect(_dibujar_gotas)
	izq.add_child(gotas)
	var tinta: Shader = load("res://shaders/tinta_letra.gdshader")
	# [texto, letra, tamano, lugar, giro, claro, oscuro, espera, dura]
	for d in [["Herbario", f_title, 122, Vector2(62, 12), -0.02, Color(0.36, 0.30, 0.28), Color(0.12, 0.09, 0.08), 0.5, 0.7],
			["de lo", f_hand, 54, Vector2(352, 92), -0.08, Color(0.45, 0.36, 0.34), Color(0.20, 0.15, 0.14), 1.0, 0.4],
			["Imposible", f_title, 172, Vector2(58, 112), -0.02, Color(0.60, 0.38, 0.76), Color(0.22, 0.10, 0.36), 1.1, 1.0]]:
		var l := _label(izq, d[0], d[1], d[2], d[3])
		l.rotation = d[4]
		var m := ShaderMaterial.new()
		m.shader = tinta
		m.set_shader_parameter("noise_tex", main.noise_tex)
		m.set_shader_parameter("claro", d[5])
		m.set_shader_parameter("oscuro", d[6])
		m.set_shader_parameter("caja", l.get_minimum_size())
		m.set_shader_parameter("progress", 0.0)
		l.material = m
		tw.tween_method(func(v: float) -> void: m.set_shader_parameter("progress", v), 0.0, 1.0, d[8]).set_delay(d[7])
	var sub := _label(izq, "Bitter Seed", f_hand, 32, Vector2(398, 292))
	sub.rotation = -0.03
	sub.modulate.a = 0.0
	tw.tween_property(sub, "modulate:a", 0.85, 0.7).set_delay(2.0)
	tw.tween_property(self, "gotas_k", 1.0, 2.6).set_delay(1.9).set_trans(Tween.TRANS_SINE)

# pigmento que chorrea de "Imposible", como el pelo de Malva
const CHORROS := [[84.0, 46.0, 4.0, 0.0], [196.0, 24.0, 3.0, 1.7], [306.0, 60.0, 4.2, 3.1], [372.0, 30.0, 3.0, 4.4]]
func _dibujar_gotas() -> void:
	if gotas_k <= 0.0:
		return
	var c := Color(0.34, 0.18, 0.50, 0.85)
	for h: Array in CHORROS:
		var y0: float = 284.0 - (h[0] - 60.0) * 0.02
		var l: float = h[1] * clampf(gotas_k * 1.3 - h[3] * 0.07, 0.0, 1.0)
		if l <= 1.0:
			continue
		var pts := PackedVector2Array()
		for k in 7:
			pts.append(Vector2(h[0] + sin(k * 1.3 + h[3]) * 0.9, y0 + l * k / 6.0))
		gotas.draw_polyline(pts, c, h[2] * 0.62, true)
		var hincha := 0.5 + 0.5 * sin(t * 0.9 + h[3])
		gotas.draw_circle(Vector2(pts[6].x, y0 + l), h[2] * (0.75 + 0.35 * hincha), c, true, -1.0, true)
		# cada tanto una se suelta
		var f := fposmod(t * 0.16 + h[3] * 0.23, 1.0)
		if gotas_k >= 1.0 and f > 0.86:
			var q := (f - 0.86) / 0.14
			gotas.draw_circle(Vector2(pts[6].x, y0 + l + 6.0 + q * q * 64.0), h[2] * 0.7, Color(c, 0.85 * (1.0 - q)), true, -1.0, true)

# ---------- botones: etiquetas de herbario ----------
func _make_button(i: int, tw: Tween) -> void:
	var caja := Control.new()
	caja.size = Vector2(400, 94)
	caja.position = Vector2(58 + [0, 14, 4, 12][i], 362 + i * 99 if nombres.size() == 3 else 348 + i * 82)
	caja.pivot_offset = Vector2(44, 47)
	caja.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var giro: float = [-0.018, 0.012, -0.010, 0.014][i]
	izq.add_child(caja)
	var papel := _tex(caja, "res://textures/menu/etiqueta_%d.png" % (i % 3), Vector2.ZERO, caja.size)
	# la pincelada avanza de izquierda a derecha recortada por esta caja
	var recorte := Control.new()
	recorte.clip_contents = true
	recorte.position = Vector2(22, 17)
	recorte.size = Vector2(0, 60)
	recorte.mouse_filter = Control.MOUSE_FILTER_IGNORE
	caja.add_child(recorte)
	var pincel := _tex(recorte, "res://textures/menu/brochazo.png", Vector2(-4, -6), Vector2(368, 72))
	pincel.modulate = Color(WASHES[i], 0.9)
	# planta prensada, pegada con cinta
	var planta := _tex(caja, "res://arte/%s.png" % PLANTAS[i], Vector2(24, -16), Vector2(78, 100))
	planta.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	planta.pivot_offset = Vector2(39, 92)
	planta.rotation = [0.10, -0.06, 0.05, -0.04][i]
	var cinta := _tex(caja, "res://textures/menu/cinta.png", Vector2(36, 56), Vector2(54, 17))
	cinta.rotation = [-0.16, 0.10, -0.08, 0.06][i]
	var b := Button.new()
	b.text = nombres[i]
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	b.size = caja.size
	b.add_theme_font_override("font", f_title)
	b.add_theme_font_size_override("font_size", 54)
	_vestir(b, 118.0)
	b.mouse_entered.connect(_hover.bind(i))
	b.focus_entered.connect(_hover.bind(i))
	b.pressed.connect(_press.bind(i))
	caja.add_child(b)
	buttons.append({"btn": b, "caja": caja, "papel": papel, "pincel": recorte, "planta": planta, "base": caja.position, "giro": giro, "pg": planta.rotation})
	# caen sobre el papel como si alguien las pegara
	caja.modulate.a = 0.0
	caja.scale = Vector2.ONE * 1.22 * esc
	caja.rotation = giro - 0.10
	var e := 1.7 + i * 0.16
	tw.tween_property(caja, "modulate:a", 1.0, 0.22).set_delay(e)
	tw.tween_property(caja, "scale", Vector2.ONE * esc, 0.45).set_delay(e).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(caja, "rotation", giro, 0.45).set_delay(e).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)

func _vestir(b: Button, margen: float) -> void:
	for k in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(k, INK)
	var vacio := StyleBoxEmpty.new()
	vacio.content_margin_left = margen
	for k in ["normal", "hover", "pressed", "focus", "hover_pressed"]:
		b.add_theme_stylebox_override(k, vacio)

func _tex(padre: Node, ruta: String, pos: Vector2, tam: Vector2) -> TextureRect:
	var r := TextureRect.new()
	r.texture = load(ruta)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	r.position = pos
	r.size = tam
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	padre.add_child(r)
	return r

func _label(padre: Node, text: String, f: Font, size: int, pos: Vector2) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override("font", f)
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", INK)
	l.position = pos
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	padre.add_child(l)
	return l

func _player(path: String, db: float, bus: String, loop: bool) -> AudioStreamPlayer:
	var ap := AudioStreamPlayer.new()
	var s: AudioStreamWAV = load(path)
	if loop:
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_begin = 0
		s.loop_end = int(s.get_length() * s.mix_rate)
	ap.stream = s
	ap.volume_db = db
	ap.bus = bus
	add_child(ap)
	return ap

func _process(delta: float) -> void:
	if not root.visible:
		return
	t += delta
	# el mundo 3D queda tapado por el menu: no se dibuja hasta que haga falta
	if t > 0.8 and not done:
		get_viewport().disable_3d = true
	gotas.queue_redraw()
	for i in buttons.size():
		var b: Dictionary = buttons[i]
		var v := 0.10 * sin(t * 3.2) if i == hovered else 0.015 * sin(t * 1.2 + i * 2.0)
		b.planta.rotation = lerpf(b.planta.rotation, b.pg + v, 1.0 - exp(-delta * 8.0))

func _unhandled_input(ev: InputEvent) -> void:
	if aviso != null and ev.is_action_pressed("ui_cancel"):
		_cerrar_aviso()
		(buttons[0].btn as Button).grab_focus()
		get_viewport().set_input_as_handled()
	elif options_open and ev.is_action_pressed("ui_cancel"):
		_toggle_options()
		get_viewport().set_input_as_handled()
	elif not done and ev is InputEventMouseButton and ev.pressed and ev.button_index == MOUSE_BUTTON_LEFT:
		pintura.gotear(ev.position, randf_range(70, 105))

func _hover(i: int) -> void:
	if done or i == hovered:
		return
	if hovered >= 0:
		_resaltar(hovered, false)
	hovered = i
	_resaltar(i, true)
	escena.luz_meta = 1.0 if i == 0 else 0.0
	escena.zorro_escondido = nombres[i] == "Salir"      # se esconde si piensas irte
	escena.mirar = 1 if options_open else 7
	sfx.ui_hover.pitch_scale = 0.9 + i * 0.12
	sfx.ui_hover.play()

func _resaltar(i: int, on: bool) -> void:
	var b: Dictionary = buttons[i]
	if b.has("tw") and b.tw.is_valid():
		b.tw.kill()
	var tw := create_tween().set_parallel(true)
	b.tw = tw
	tw.tween_property(b.pincel, "size:x", 360.0 if on else 0.0, 0.42 if on else 0.22).set_trans(Tween.TRANS_QUART if on else Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(b.caja, "position", b.base + (Vector2(16, -3) if on else Vector2.ZERO), 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	# al elegirla tambien termina de llegar, por si la entrada sigue en curso
	if t > 2.6:
		tw.tween_property(b.caja, "scale", Vector2.ONE * (1.05 if on else 1.0) * esc, 0.3).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(b.caja, "rotation", b.giro * (-0.6 if on else 1.0), 0.3)

func _press(i: int) -> void:
	if done or aviso != null:
		return
	sfx.ui_click.play()
	match nombres[i]:
		"Continuar":
			main.continuar = true
			_start(i)
		"Nueva partida":
			if nombres[0] == "Continuar":
				_confirmar(i)
			else:
				_start(i)
		"Opciones": _toggle_options()
		"Salir": main.get_tree().quit()

# empezar de nuevo borra la partida guardada: se pregunta antes
func _confirmar(i: int) -> void:
	if options_open:
		_toggle_options()
	aviso = Control.new()
	aviso.size = Vector2(470, 300)
	aviso.position = (get_viewport().get_visible_rect().size - aviso.size) * Vector2(0.68, 0.5)
	aviso.pivot_offset = aviso.size * 0.5
	aviso.rotation = -0.015
	root.add_child(aviso)
	_tex(aviso, "res://textures/menu/hoja.png", Vector2.ZERO, aviso.size).mouse_filter = Control.MOUSE_FILTER_STOP
	_tex(aviso, "res://textures/menu/cinta.png", Vector2(184, -14), Vector2(104, 34))
	_label(aviso, "¿Empezar de nuevo?", f_title, 54, Vector2(54, 30))
	_label(aviso, "La partida guardada se borra\ny no se puede recuperar.", f_hand, 30, Vector2(56, 104))
	var volver := _boton_hoja(aviso, "Volver", Vector2(44, 196), func() -> void:
		_cerrar_aviso()
		(buttons[i].btn as Button).grab_focus())
	_boton_hoja(aviso, "Sí, empezar", Vector2(240, 196), func() -> void:
		_cerrar_aviso()
		main.continuar = false
		_start(i))
	volver.grab_focus()
	aviso.scale = Vector2.ONE * 0.9
	aviso.create_tween().tween_property(aviso, "scale", Vector2.ONE, 0.25).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	main._sfx("pagina")

func _cerrar_aviso() -> void:
	aviso.queue_free()
	aviso = null

func _boton_hoja(padre: Control, texto: String, pos: Vector2, al_tocar: Callable) -> Button:
	var boton := _tex(padre, "res://textures/menu/boton.png", pos, Vector2(186, 70))
	var b := Button.new()
	b.text = texto
	b.position = pos
	b.size = boton.size
	b.add_theme_font_override("font", f_title)
	b.add_theme_font_size_override("font_size", 38)
	_vestir(b, 0.0)
	_con_foco(b)
	b.pressed.connect(al_tocar)
	padre.add_child(b)
	return b

# ---------- cortina de papel mojado ----------
func _make_wipe() -> void:
	wipe = ColorRect.new()
	wipe.set_anchors_preset(Control.PRESET_FULL_RECT)
	wipe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	wipe_mat = ShaderMaterial.new()
	wipe_mat.shader = load("res://shaders/paint_reveal.gdshader")
	wipe_mat.set_shader_parameter("noise_tex", main.noise_tex)
	wipe_mat.set_shader_parameter("mode", 1.0)
	wipe_mat.set_shader_parameter("progress", 0.0)
	wipe.material = wipe_mat
	wipe.visible = false
	var wl := CanvasLayer.new()
	wl.layer = 30
	add_child(wl)
	wl.add_child(wipe)

func _start(i := 0) -> void:
	done = true
	get_viewport().disable_3d = false
	if options_open:
		_toggle_options()
	escena.salir_caminando()
	var b: Button = buttons[i].btn
	wipe_mat.set_shader_parameter("origin", (b.get_global_rect().position + Vector2(120, 47)) / get_viewport().get_visible_rect().size)
	wipe.visible = true
	sfx.transicion.play()
	var tw := create_tween()
	tw.tween_method(func(v: float) -> void: wipe_mat.set_shader_parameter("progress", v), 0.0, 1.0, 1.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.parallel().tween_property(music, "volume_db", -40.0, 1.7)
	tw.tween_callback(_mid_wipe)
	tw.tween_interval(0.25)
	tw.tween_method(func(v: float) -> void: wipe_mat.set_shader_parameter("progress", v), 1.0, 0.0, 1.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(_end_wipe)

func _mid_wipe() -> void:
	root.visible = false
	escena.set_process(false)
	pintura.queue_free()
	start_game.emit()
	wipe_mat.set_shader_parameter("origin", Vector2(0.5, 0.5))

func _end_wipe() -> void:
	wipe.visible = false
	music.stop()

# ---------- opciones: una hoja rasgada del cuaderno ----------
func _make_options() -> void:
	options = Control.new()
	options.size = HOJA
	options.pivot_offset = HOJA * 0.5
	options.rotation = 0.12
	options.visible = false
	root.add_child(options)
	var hoja := _tex(options, "res://textures/menu/hoja.png", Vector2.ZERO, HOJA)
	hoja.mouse_filter = Control.MOUSE_FILTER_STOP
	for c in [[Vector2(-18, 22), -0.6], [Vector2(400, 4), 0.55]]:
		_tex(options, "res://textures/menu/cinta.png", c[0], Vector2(104, 34)).rotation = c[1]
	var adorno := _tex(options, "res://arte/helecho_2.png", Vector2(318, 400), Vector2(150, 148))
	adorno.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	adorno.rotation = -0.06
	var wash := _tex(options, "res://textures/menu/brochazo.png", Vector2(48, 44), Vector2(250, 58))
	wash.modulate = Color(WASHES[1], 0.75)
	_label(options, "Opciones", f_title, 64, Vector2(66, 26))
	var y := 130.0
	for pair in [["Música", "Musica"], ["Efectos", "Efectos"]]:
		_label(options, pair[0], f_hand, 34, Vector2(62, y))
		var s := HSlider.new()
		var bus := AudioServer.get_bus_index(pair[1])
		s.max_value = 1.0
		s.step = 0.05
		s.value = db_to_linear(AudioServer.get_bus_volume_db(bus))
		s.position = Vector2(180, y)
		s.size = Vector2(236, 46)
		_vestir_riel(s)
		s.value_changed.connect(func(v: float) -> void: AudioServer.set_bus_volume_db(bus, linear_to_db(maxf(v, 0.001))))
		options.add_child(s)
		if op_foco == null:
			op_foco = s
		y += 62
	var cb := CheckBox.new()
	cb.text = " Filtro de acuarela"
	cb.button_pressed = true
	cb.add_theme_font_override("font", f_hand)
	cb.add_theme_font_size_override("font_size", 34)
	_vestir(cb, 0.0)
	for k in ["checked", "unchecked"]:
		cb.add_theme_icon_override(k, _chico("res://textures/menu/casilla_%d.png" % int(k == "checked"), 34))
	_con_foco(cb)
	cb.position = Vector2(60, y + 2)
	cb.toggled.connect(func(on: bool) -> void: main.set_post(on))
	options.add_child(cb)
	y += 66
	_label(options, "Vista", f_hand, 34, Vector2(62, y))
	var ob := OptionButton.new()
	for n in main.view_names:
		ob.add_item(n)
	ob.position = Vector2(150, y - 2)
	ob.custom_minimum_size = Vector2(0, 48)
	ob.add_theme_font_override("font", f_hand)
	ob.add_theme_font_size_override("font_size", 30)
	_vestir(ob, 8.0)
	ob.add_theme_color_override("icon_normal_color", INK)
	ob.add_theme_constant_override("modulate_arrow", 1)
	_con_foco(ob)
	var lista := ob.get_popup()
	lista.add_theme_font_override("font", f_hand)
	lista.add_theme_font_size_override("font_size", 28)
	lista.add_theme_color_override("font_color", INK)
	lista.add_theme_color_override("font_hover_color", MORADO)
	var fondo := StyleBoxFlat.new()
	fondo.bg_color = Color("f5f1e8")
	fondo.border_color = INK
	fondo.set_border_width_all(2)
	fondo.set_content_margin_all(10)
	lista.add_theme_stylebox_override("panel", fondo)
	var sobre := StyleBoxFlat.new()
	sobre.bg_color = Color(WASHES[0], 0.28)
	lista.add_theme_stylebox_override("hover", sobre)
	ob.item_selected.connect(_pick_view)
	options.add_child(ob)
	y += 84
	var boton := _tex(options, "res://textures/menu/boton.png", Vector2(52, y), Vector2(206, 76))
	boton.pivot_offset = boton.size * 0.5
	boton.rotation = -0.02
	var back := Button.new()
	back.text = "Volver"
	back.alignment = HORIZONTAL_ALIGNMENT_CENTER
	back.position = boton.position
	back.size = boton.size
	back.add_theme_font_override("font", f_title)
	back.add_theme_font_size_override("font_size", 44)
	_vestir(back, 0.0)
	var crece := func(on: bool) -> void:
		boton.modulate = Color(0.93, 0.86, 1.0) if on else Color.WHITE
		create_tween().tween_property(boton, "scale", Vector2.ONE * (1.06 if on else 1.0), 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	back.mouse_entered.connect(crece.bind(true))
	back.focus_entered.connect(crece.bind(true))
	back.mouse_exited.connect(crece.bind(false))
	back.focus_exited.connect(crece.bind(false))
	back.pressed.connect(_toggle_options)
	options.add_child(back)

func _chico(ruta: String, lado: int) -> Texture2D:
	var im: Image = (load(ruta) as Texture2D).get_image()
	if im.is_compressed():
		im.decompress()
	im.resize(lado, lado, Image.INTERPOLATE_LANCZOS)
	return ImageTexture.create_from_image(im)

func _vestir_riel(s: HSlider) -> void:
	var riel := StyleBoxTexture.new()
	riel.texture = load("res://textures/menu/riel.png")
	riel.content_margin_top = 6.0
	riel.content_margin_bottom = 6.0
	s.add_theme_stylebox_override("slider", riel)
	for k in ["grabber_area", "grabber_area_highlight"]:
		var lleno := StyleBoxFlat.new()
		lleno.bg_color = Color(MORADO, 0.45 if k == "grabber_area" else 0.7)
		lleno.set_corner_radius_all(4)
		lleno.content_margin_top = 4.0
		lleno.content_margin_bottom = 4.0
		s.add_theme_stylebox_override(k, lleno)
	for k in ["grabber", "grabber_disabled"]:
		s.add_theme_icon_override(k, _chico("res://textures/menu/ficha.png", 30))
	s.add_theme_icon_override("grabber_highlight", _chico("res://textures/menu/ficha.png", 38))

# con teclado o mando se ve cual esta elegido: las letras pasan a morado
func _con_foco(b: Button) -> void:
	for k in ["font_hover_color", "font_focus_color", "font_hover_pressed_color"]:
		b.add_theme_color_override(k, MORADO)

func _op_pos(abierta: bool) -> Vector2:
	var v := get_viewport().get_visible_rect().size
	return Vector2(v.x - HOJA.x - 60.0 - maxf(v.x - 1280.0, 0.0) * 0.3 if abierta else v.x + 60.0, (v.y - HOJA.y) * 0.5)

func _toggle_options() -> void:
	options_open = not options_open
	if tw_op and tw_op.is_valid():
		tw_op.kill()
	options.visible = true
	tw_op = create_tween().set_parallel(true)
	var ease_op := Tween.EASE_OUT if options_open else Tween.EASE_IN
	tw_op.tween_property(options, "position", _op_pos(options_open), 0.5).set_trans(Tween.TRANS_BACK).set_ease(ease_op)
	tw_op.tween_property(options, "rotation", -0.02 if options_open else 0.12, 0.5).set_trans(Tween.TRANS_SINE)
	if not options_open:
		tw_op.chain().tween_callback(options.hide)
	main._sfx("pagina")
	if not done:
		escena.mirar = 1 if options_open else 7
		if options_open:
			op_foco.grab_focus()
		else:
			(buttons[nombres.find("Opciones")].btn as Button).grab_focus()

# para el video automatico
func auto_hover(i: int) -> void:
	_hover(i)

func auto_press(i: int) -> void:
	_press(i)

func _first_focus() -> void:
	if not done and hovered < 0:
		(buttons[0].btn as Button).grab_focus()

func _pick_view(i: int) -> void:
	main.view_index = i
	main._apply_view()
