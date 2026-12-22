extends CanvasLayer
# Escenas pintadas en las paginas de la libreta: el viaje y el naufragio, y "Unos meses despues".
# Todo pasa por shaders/cine_acuarela.gdshader: se dibuja a tinta, se pinta, tiembla y termina en una orilla de papel.
# Las laminas estan en textures/cine/ (tools/gen_cine.py). Cada escena es una lista de [segundo, accion]; se puede saltar con el boton, Esc o B.

const PAPEL := Color("f5f1e8")
const INK := Color("2b2520")
const BASE := Vector2(1280, 720)

var main: Node
var lienzo: Control               # 1280 x 720, centrado y agrandado hasta cubrir la pantalla
var hoja_vp: SubViewport          # la escena se pinta aparte y pasa por el filtro de acuarela
var cuadro: TextureRect
var agua: ShaderMaterial
var tw_agua: Tween
var tapa: ShaderMaterial          # la mancha de papel que descubre cada pagina
var tapa_r: ColorRect
var escena: Control
var guion: Array = []
var t := 0.0
var activa := false
var al_fin := Callable()
var mueve: Array[Callable] = []   # lo que se anima cuadro a cuadro en la escena actual
var frase: Control
var b_saltar: Button
var lluvia_s: AudioStreamPlayer
var mano: Font
var titulo: Font

func preparar(m: Node) -> void:
	main = m
	layer = 17
	visible = false
	mano = load("res://fonts/Caveat.ttf")
	titulo = load("res://fonts/AmaticSC-Bold.ttf")
	var fondo := ColorRect.new()
	fondo.color = PAPEL
	fondo.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(fondo)
	hoja_vp = SubViewport.new()
	hoja_vp.size = Vector2i(1600, 900)
	hoja_vp.size_2d_override = Vector2i(BASE)
	hoja_vp.size_2d_override_stretch = true
	hoja_vp.disable_3d = true
	hoja_vp.gui_disable_input = true
	hoja_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(hoja_vp)
	var blanco := ColorRect.new()
	blanco.color = PAPEL
	blanco.size = BASE
	hoja_vp.add_child(blanco)
	lienzo = Control.new()
	lienzo.size = BASE
	lienzo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	hoja_vp.add_child(lienzo)
	cuadro = TextureRect.new()
	cuadro.texture = hoja_vp.get_texture()
	cuadro.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	cuadro.size = BASE
	cuadro.mouse_filter = Control.MOUSE_FILTER_IGNORE
	agua = ShaderMaterial.new()
	agua.shader = load("res://shaders/cine_acuarela.gdshader")
	agua.set_shader_parameter("noise_tex", main.noise_tex)
	cuadro.material = agua
	add_child(cuadro)
	tapa_r = ColorRect.new()
	tapa_r.set_anchors_preset(Control.PRESET_FULL_RECT)
	tapa_r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tapa = ShaderMaterial.new()
	tapa.shader = load("res://shaders/pagina.gdshader")
	tapa.set_shader_parameter("noise_tex", main.noise_tex)
	tapa_r.material = tapa
	add_child(tapa_r)
	b_saltar = Button.new()
	b_saltar.text = "Saltar"
	b_saltar.flat = true
	b_saltar.focus_mode = Control.FOCUS_NONE
	b_saltar.add_theme_font_override("font", titulo)
	b_saltar.add_theme_font_size_override("font_size", 34)
	for c: String in ["font_color", "font_hover_color", "font_pressed_color"]:
		b_saltar.add_theme_color_override(c, INK if c == "font_color" else Color("7b4fa0"))
	b_saltar.add_theme_color_override("font_outline_color", PAPEL)
	b_saltar.add_theme_constant_override("outline_size", 10)
	b_saltar.size = Vector2(120, 50)
	b_saltar.pressed.connect(saltar)
	add_child(b_saltar)
	lluvia_s = main.cielo_bucle("lluvia")
	get_viewport().size_changed.connect(_ubicar)
	_ubicar()

func _ubicar() -> void:
	var v := get_viewport().get_visible_rect().size
	var k := maxf(v.x / BASE.x, v.y / BASE.y)
	cuadro.size = BASE * k
	cuadro.position = (v - BASE * k) * 0.5
	tapa.set_shader_parameter("aspecto", v.x / v.y)
	b_saltar.position = Vector2(v.x - 140, 14)

# cual: "viaje" o "meses"
func jugar(cual: String, fin: Callable) -> void:
	activa = true
	visible = true
	main.en_escena = true
	al_fin = fin
	t = 0.0
	tapa.set_shader_parameter("p", 1.0)
	hoja_vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	var viaje := cual == "viaje"
	agua.set_shader_parameter("vineta", 1.0 if viaje else 0.0)
	agua.set_shader_parameter("tiembla", 1.0 if viaje else 0.4)
	_seco()
	guion = _viaje() if cual == "viaje" else _meses()

func saltar() -> void:
	if activa:
		main._sfx("ui_click")
		_terminar()

func _terminar() -> void:
	activa = false
	hoja_vp.render_target_update_mode = SubViewport.UPDATE_DISABLED
	guion.clear()
	mueve.clear()
	lluvia_s.stop()
	if escena != null:
		escena.queue_free()
		escena = null
	if frase != null:
		frase.queue_free()
		frase = null
	tapa.set_shader_parameter("p", 1.0)
	tapa.set_shader_parameter("color", PAPEL)
	tapa.set_shader_parameter("desde_centro", 0.0)
	b_saltar.visible = false
	var f := al_fin
	al_fin = Callable()
	f.call()

# la pagina en blanco se abre y deja ver el juego
func abrir(seg := 1.8) -> void:
	for c: Node in get_children():
		if c is CanvasItem and c != tapa_r:
			c.visible = false
	var tw := create_tween()
	tw.tween_method(func(v: float) -> void: tapa.set_shader_parameter("p", v), 1.0, 0.0, seg).set_trans(Tween.TRANS_SINE)
	await tw.finished
	visible = false
	for c: Node in get_children():
		if c is CanvasItem:
			c.visible = true

func _process(delta: float) -> void:
	if not activa:
		return
	t += delta
	for f: Callable in mueve:
		f.call(t, delta)
	while not guion.is_empty() and t >= guion[0][0]:
		var q: Array = guion.pop_front()
		q[1].call()

func _input(e: InputEvent) -> void:
	if activa and (e.is_action_pressed("cerrar") or e is InputEventJoypadButton and e.pressed and e.button_index == JOY_BUTTON_B):
		get_viewport().set_input_as_handled()
		saltar()

# ---------- piezas ----------
func _nueva() -> void:
	if escena != null:
		escena.queue_free()
	mueve.clear()
	escena = Control.new()
	escena.size = BASE
	escena.mouse_filter = Control.MOUSE_FILTER_IGNORE
	lienzo.add_child(escena)

# si existe arte/cine_<nombre>.png, se usa esa en vez de la de textures/cine/
func _pintura(ruta: String) -> Texture2D:
	var propia := "res://arte/cine_%s" % ruta.get_file()
	return load(propia if ruta.begins_with("res://textures/cine/") and ResourceLoader.exists(propia) else ruta) as Texture2D

func _img(ruta: String, pos: Vector2, alto: float, padre: Node = null) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = Lugares.con_mipmaps(_pintura(ruta))
	s.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	s.position = pos
	s.scale = Vector2.ONE * alto / s.texture.get_height()
	(padre if padre != null else escena).add_child(s)
	return s

# franja de mar que corre sin fin
func _ola(nombre: String, y: float, escala: float, vel: float, sube: float, fase: float) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = _pintura("res://textures/cine/%s.png" % nombre)
	s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
	s.region_enabled = true
	s.centered = false
	s.region_rect = Rect2(0, 0, 1600.0 / escala, s.texture.get_height())
	s.scale = Vector2.ONE * escala
	s.position = Vector2(-100, y)
	escena.add_child(s)
	mueve.append(func(tt: float, _d: float) -> void:
		s.region_rect.position.x = tt * vel
		s.position.y = y + sin(tt * 0.9 + fase) * sube)
	return s

func _destapa(seg := 1.4, centro := Vector2(0.5, 0.5)) -> void:
	tapa.set_shader_parameter("color", PAPEL)
	tapa.set_shader_parameter("desde_centro", 0.0)
	tapa.set_shader_parameter("centro", centro)
	create_tween().tween_method(func(v: float) -> void: tapa.set_shader_parameter("p", v), 1.0, 0.0, seg).set_trans(Tween.TRANS_SINE)

# la lamina ya terminada, sin animar el pincel
func _seco() -> void:
	if tw_agua != null:
		tw_agua.kill()
	agua.set_shader_parameter("tinta_p", 1.0)
	agua.set_shader_parameter("color_p", 1.0)

# primero la linea, despues el color, que se extiende desde un punto
func _pinta(centro := Vector2(0.5, 0.5), seg_tinta := 1.3, seg_color := 2.6) -> void:
	_seco()
	agua.set_shader_parameter("tinta_p", 0.0)
	agua.set_shader_parameter("color_p", 0.0)
	agua.set_shader_parameter("centro", centro)
	tapa.set_shader_parameter("p", 0.0)
	tw_agua = create_tween()
	tw_agua.tween_method(func(v: float) -> void: agua.set_shader_parameter("tinta_p", v), 0.0, 1.0, seg_tinta).set_trans(Tween.TRANS_SINE)
	tw_agua.parallel().tween_method(func(v: float) -> void: agua.set_shader_parameter("color_p", v), 0.0, 1.0, seg_color).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT).set_delay(seg_tinta * 0.55)

func _tapa(seg := 0.9, color := PAPEL, centro := Vector2(0.5, 0.5), crece := false) -> void:
	tapa.set_shader_parameter("color", color)
	tapa.set_shader_parameter("desde_centro", 1.0 if crece else 0.0)
	tapa.set_shader_parameter("centro", centro)
	create_tween().tween_method(func(v: float) -> void: tapa.set_shader_parameter("p", v), 0.0, 1.0, seg).set_trans(Tween.TRANS_SINE)

func _frase(s: String, seg: float) -> void:
	if frase != null:
		frase.queue_free()
	frase = Control.new()
	var ancho := mano.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 36).x + 84.0
	var v := get_viewport().get_visible_rect().size
	frase.add_child(main.dialogos.hoja(Vector2(ancho, 72), 0.13 + s.length() * 0.017))
	var l := Label.new()
	l.text = s
	l.size = Vector2(ancho, 68)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_font_override("font", mano)
	l.add_theme_font_size_override("font_size", 36)
	l.add_theme_color_override("font_color", INK)
	frase.add_child(l)
	frase.scale = Vector2.ONE * minf(1.0, (v.x - 30.0) / ancho)
	frase.position = Vector2((v.x - ancho * frase.scale.x) * 0.5, v.y - 108.0)
	frase.modulate.a = 0.0
	add_child(frase)
	l.visible_characters = 0
	var f := frase
	var tw := f.create_tween()
	tw.tween_property(f, "modulate:a", 1.0, 0.35)
	tw.parallel().tween_property(l, "visible_characters", s.length(), s.length() / 34.0)
	tw.tween_interval(maxf(0.1, seg - 0.7 - s.length() / 34.0))
	tw.tween_property(f, "modulate:a", 0.0, 0.35)

func _luz(pos: Vector2, r: float, color: Color) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = main._tex("suave")
	s.scale = Vector2.ONE * r * 2.0 / s.texture.get_width()
	s.position = pos
	s.modulate = color
	var m := CanvasItemMaterial.new()
	m.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	s.material = m
	escena.add_child(s)
	return s

# ---------- el viaje ----------
func _viaje() -> Array:
	b_saltar.visible = true
	return [
		[0.2, _v_charla],
		[0.5, _di("Me llamo Malva. Soy botánica. Creo en lo que se puede demostrar.", 5.0)],
		[5.7, _di("Me invitaron a dar una charla al otro lado del mar.", 4.0)],
		[9.8, func() -> void: _tapa()],
		[10.8, _v_laminas],
		[11.2, _di("«Toda planta tiene una explicación». Trata de tres plantas de cuento.", 5.2)],
		[16.6, _di("La raíz que grita al arrancarla: es aire que se escapa.", 4.4)],
		[21.2, _di("El árbol que sangra: es savia roja. Y no sale de la ropa.", 4.4)],
		[25.8, _di("Y la flor que se enciende si le hablas. Esa no existe.", 4.4)],
		[30.4, _di("Once años buscándola. Por eso estoy tan segura.", 4.2)],
		[34.8, func() -> void: _tapa()],
		[35.8, _v_calma],
		[36.2, _di("Tres días a bordo de La Certeza. Le ensayé la charla al cocinero. Se durmió.", 5.4)],
		[41.8, _di("Mar en calma. Nada que anotar.", 3.2)],
		[45.2, func() -> void: _tapa()],
		[46.2, _v_tormenta],
		[46.4, _di("Al cuarto día, el mar cambió de opinión.", 3.9)],
		[50.5, _di("El capitán dijo que esa nube no estaba en la carta.", 4.2)],
		[54.9, _v_luz],
		[55.6, _di("Entonces vi una luz bajo el agua. Morada.", 3.8)],
		[59.6, _di("Grité. Y la luz creció.", 2.8)],
		[62.6, _di("Eso no tiene explicación.", 3.0)],
		[65.4, func() -> void: _tapa(2.2, Color("2c1742"), Vector2(0.5, 0.62), true)],
		[67.9, _v_blanco],
		[71.7, _v_isla],
		[72.4, _di("El mar me dejó en otra parte.", 3.4)],
		[76.0, _di("No sale en ningún mapa. Y yo perdí los míos.", 4.0)],
		[80.2, func() -> void: _tapa(1.1)],
		[81.4, _terminar],
	]

func _di(s: String, seg: float) -> Callable:
	return func() -> void: _frase(s, seg)

func _v_charla() -> void:
	_nueva()
	var fondo := _img("res://textures/cine/puerto.png", Vector2(640, 345), 780)
	fondo.modulate = Color(1, 1, 1, 0.80)
	var a := _img("res://textures/cine/papel_1.png", Vector2(250, 345), 430)
	var b := _img("res://textures/cine/papel_2.png", Vector2(450, 380), 400)
	var l := Label.new()
	l.text = "Toda planta\ntiene una\nexplicación"
	l.position = Vector2(130, 163)
	l.rotation = deg_to_rad(5)
	l.add_theme_font_override("font", titulo)
	l.add_theme_font_size_override("font_size", 46)
	l.add_theme_constant_override("line_spacing", -12)
	l.add_theme_color_override("font_color", INK)
	escena.add_child(l)
	escena.move_child(b, 1)
	var m := _img("res://textures/cine/malva_viaje.png", Vector2(890, 372), 600)
	var t0 := t
	mueve.append(func(tt: float, _d: float) -> void:
		var k := tt - t0
		# tres planos: la ciudad casi no se mueve, ella camina con peso
		fondo.position.x = 652.0 - k * 2.6
		m.position = Vector2(860.0 + k * 11.0 + sin(k * 2.7) * 2.5, 372.0 - absf(sin(k * 2.7)) * 3.0)
		m.rotation = sin(k * 2.7) * 0.007
		a.position.x = 250.0 - k * 1.6
		l.position.x = 130.0 - k * 1.6
		b.position.x = 450.0 - k * 3.0
		b.rotation = sin(k * 0.8) * 0.012)
	_pinta(Vector2(0.68, 0.5))
	main._sfx("pagina")

# los papeles de la charla: tres plantas de cuento y su explicacion. La tercera es la que despues se enciende en la isla
func _v_laminas() -> void:
	_nueva()
	agua.set_shader_parameter("tiembla", 0.4)
	_hoja_de_libreta()
	_escrito("Toda planta tiene una explicación", Vector2(100, 52), 60, 0.3, 0.0, INK, titulo)
	var rojo := Color("b8382c")
	var gris := Color(INK, 0.8)
	_boceto("res://textures/cine/lamina_raiz.png", Vector2(236, 350), 300, 4.4)
	_escrito("1. La raíz que grita", Vector2(108, 146), 38, 4.6, -0.02)
	_escrito("aire que se escapa", Vector2(120, 514), 34, 7.4, -0.01, gris)
	_boceto("res://textures/cine/lamina_sangra.png", Vector2(632, 350), 310, 9.0)
	_escrito("2. El árbol que sangra", Vector2(500, 140), 38, 9.2, 0.01)
	_escrito("savia roja. Mancha", Vector2(510, 510), 34, 12.0, 0.01, gris)
	_boceto("res://arte/brillo_1.png", Vector2(1016, 344), 270, 13.6, false)
	_escrito("3. La flor que te oye", Vector2(886, 146), 38, 13.8, -0.01)
	_escrito("NO EXISTE", Vector2(916, 494), 66, 17.0, -0.05, rojo, titulo)
	# dos visto buenos y una tachadura, a mano
	var marcas := Control.new()
	marcas.size = BASE
	marcas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	escena.add_child(marcas)
	var trazos: Array = [
		[8.6, PackedVector2Array([Vector2(372, 528), Vector2(386, 548), Vector2(420, 498)]), INK],
		[13.0, PackedVector2Array([Vector2(762, 528), Vector2(776, 548), Vector2(810, 498)]), INK],
		[18.0, PackedVector2Array([Vector2(916, 240), Vector2(990, 322), Vector2(1122, 462)]), rojo],
		[18.5, PackedVector2Array([Vector2(1116, 234), Vector2(1036, 330), Vector2(922, 458)]), rojo],
	]
	var t0 := t
	marcas.draw.connect(func() -> void:
		for q: Array in trazos:
			var u := clampf((t - t0 - float(q[0])) / 0.45, 0.0, 1.0)
			var p: PackedVector2Array = q[1]
			if u <= 0.0:
				continue
			var hecho := PackedVector2Array([p[0]])
			for i in range(1, p.size()):
				var k := clampf(u * (p.size() - 1) - (i - 1), 0.0, 1.0)
				if k > 0.0:
					hecho.append(p[i - 1].lerp(p[i], k))
			if hecho.size() > 1:
				marcas.draw_polyline(hecho, Color(q[2], 0.9), 4.6, true))
	mueve.append(func(_tt: float, _d: float) -> void: marcas.queue_redraw())
	_seco()
	_destapa(1.3, Vector2(0.3, 0.3))
	main._sfx("pagina")

# bocanadas que salen de la chimenea, se abren y se van con el viento
func _humo(barco: Sprite2D, n: int) -> void:
	for i in n:
		var h := _img("res://textures/cine/humo_%d.png" % (i % 2), Vector2.ZERO, 60)
		escena.move_child(h, barco.get_index())
		var base := h.scale.x
		mueve.append(func(tt: float, _d: float) -> void:
			var u := fposmod(tt * 0.17 + float(i) / n, 1.0)
			h.position = barco.position + Vector2(-18.0 - u * 190.0, -128.0 - 78.0 * sqrt(u) + sin(u * 7.0 + i) * 6.0)
			h.scale = Vector2.ONE * base * lerpf(0.35, 2.1, sqrt(u))
			h.rotation = u * 0.7 + i
			h.modulate.a = 0.75 * smoothstep(0.0, 0.12, u) * (1.0 - smoothstep(0.45, 1.0, u)))

func _v_calma() -> void:
	_nueva()
	agua.set_shader_parameter("tiembla", 1.0)
	var cielo := _img("res://textures/cine/cielo_calma.png", Vector2(640, 345), 780)
	_ola("ola_1", 372, 0.8, 16, 5, 0.0)
	var b := _img("res://textures/cine/barco.png", Vector2(560, 320), 330)
	_humo(b, 5)
	_ola("ola_2", 446, 0.95, 34, 8, 1.2)
	_ola("ola_3", 548, 1.15, 62, 11, 2.3)
	var t0 := t
	mueve.append(func(tt: float, _d: float) -> void:
		var k := tt - t0
		cielo.position.x = 625.0 + k * 3.0
		b.position = Vector2(470.0 + k * 22.0, 318.0 + sin(k * 1.2) * 7.0)
		b.rotation = sin(k * 0.95 + 0.5) * 0.028)
	_pinta(Vector2(0.4, 0.45))
	main._sfx("pagina")

func _mar_bravo(oscuro: float) -> Sprite2D:
	_nueva()
	var fondo := ColorRect.new()          # que el papel no se asome entre las nubes
	fondo.size = BASE
	fondo.color = Color("39426b").lerp(Color("2a1f4a"), oscuro)
	fondo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	escena.add_child(fondo)
	var c := _img("res://textures/cine/cielo_tormenta.png", Vector2(640, 340), 740)
	c.modulate = Color(1, 1, 1).lerp(Color(0.55, 0.5, 0.72), oscuro)
	_ola("tormenta_1", 270, 0.95, 70, 26, 0.0).modulate = Color(1, 1, 1).lerp(Color(0.7, 0.62, 0.85), oscuro)
	return _img("res://textures/cine/barco.png", Vector2(600, 330), 330)

func _lluvia(fuerza: float) -> void:
	var r := ColorRect.new()
	r.size = BASE
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/clima.gdshader")
	m.set_shader_parameter("lluvia_tex", load("res://textures/clima/lluvia.png"))
	m.set_shader_parameter("noise_tex", main.noise_tex)
	m.set_shader_parameter("lluvia", fuerza)
	m.set_shader_parameter("noche", 1.0)
	m.set_shader_parameter("sesgo", 0.5)
	r.material = m
	escena.add_child(r)

func _v_tormenta() -> void:
	var b := _mar_bravo(0.0)
	var rayo := _img("res://textures/cine/rayo.png", Vector2(930, 170), 400)
	escena.move_child(rayo, 2)
	rayo.modulate.a = 0.0
	_ola("tormenta_2", 372, 1.05, 120, 34, 1.4)
	_ola("tormenta_3", 490, 1.25, 190, 42, 2.9)
	_lluvia(1.0)
	var blanco := ColorRect.new()
	blanco.size = BASE
	blanco.color = Color(1, 1, 0.94, 0.0)
	blanco.mouse_filter = Control.MOUSE_FILTER_IGNORE
	escena.add_child(blanco)
	var t0 := t
	mueve.append(func(tt: float, _d: float) -> void:
		var k := tt - t0
		b.position = Vector2(600.0 + sin(k * 0.5) * 60.0, 330.0 + sin(k * 1.9) * 42.0)
		b.rotation = sin(k * 1.55 + 0.6) * 0.23)
	for q: Array in [[1.8, 900.0, 1.0], [4.6, 280.0, -1.0], [7.6, 1040.0, 1.0]]:
		var tw := escena.create_tween()
		tw.tween_interval(q[0])
		tw.tween_callback(func() -> void:
			rayo.position.x = q[1]
			rayo.scale.x = absf(rayo.scale.x) * q[2]
			main._sfx("trueno"))
		for a: Array in [[0.95, 0.04], [0.15, 0.07], [0.8, 0.04], [0.0, 0.45]]:
			tw.tween_property(rayo, "modulate:a", a[0], a[1])
			tw.parallel().tween_property(blanco, "color:a", a[0] * 0.45, a[1])
	lluvia_s.volume_db = -11.0
	lluvia_s.play()
	_pinta(Vector2(0.5, 0.2), 0.7, 1.7)

func _v_luz() -> void:
	var b := _mar_bravo(1.0)
	b.position = Vector2(640, 340)
	var l0 := _luz(Vector2(640, 520), 620, Color(0.55, 0.20, 0.95, 0.0))
	_ola("tormenta_2", 382, 1.05, 60, 26, 1.4).modulate = Color(0.86, 0.72, 1.0, 0.86)
	# raices que suben desde el fondo
	var raiz := _img("res://textures/cine/raices.png", Vector2(640, 700), 520)
	raiz.modulate.a = 0.0
	var l1 := _luz(Vector2(640, 600), 420, Color(0.72, 0.35, 1.0, 0.0))
	_ola("tormenta_3", 500, 1.25, 90, 30, 2.9).modulate = Color(0.85, 0.66, 1.0, 0.80)
	var l2 := _luz(Vector2(640, 660), 250, Color(0.95, 0.75, 1.0, 0.0))
	_lluvia(0.7)
	var t0 := t
	mueve.append(func(tt: float, _d: float) -> void:
		var k := tt - t0
		var f := smoothstep(0.8, 6.5, k)
		var late := 0.82 + 0.18 * sin(k * (2.0 + k * 0.35))
		l0.modulate.a = f * late * 0.85
		l1.modulate.a = f * late * 0.9
		l2.modulate.a = smoothstep(2.5, 8.0, k) * late
		raiz.modulate.a = smoothstep(2.4, 5.5, k) * (0.75 + 0.25 * late)
		raiz.position = Vector2(640.0 + sin(k * 0.6) * 8.0, lerpf(760.0, 430.0, smoothstep(2.4, 9.5, k)))
		raiz.scale.y = raiz.scale.x * (1.0 + 0.03 * sin(k * 1.1))
		b.position = Vector2(640.0, 336.0 + sin(k * 1.4) * 26.0 * (1.0 - f * 0.7))
		b.rotation = sin(k * 1.2) * 0.14 * (1.0 - f * 0.8) + f * 0.10
		b.modulate = Color.WHITE.lerp(Color(0.80, 0.62, 1.0), f))
	_seco()
	tapa.set_shader_parameter("p", 0.0)
	create_tween().tween_property(lluvia_s, "volume_db", -26.0, 6.0)

func _v_blanco() -> void:
	lluvia_s.stop()
	_nueva()
	_seco()
	agua.set_shader_parameter("vineta", 0.0)      # solo papel
	# la tinta se seca y queda el papel
	var tw := create_tween()
	tw.tween_method(func(v: float) -> void: tapa.set_shader_parameter("color", Color("2c1742").lerp(PAPEL, v)), 0.0, 1.0, 1.4)
	tw.tween_callback(func() -> void:
		tapa.set_shader_parameter("p", 0.0)
		if escena == null:
			return
		var gotas := Node2D.new()
		gotas.set_script(load("res://scripts/salpicaduras.gd"))
		escena.add_child(gotas)
		gotas.espera = 99.0
		gotas.gotear(Vector2(560, 300), 92.0)
		gotas.gotear(Vector2(760, 410), 62.0, 0.8)
		gotas.gotear(Vector2(420, 460), 48.0, 1.5))

# la isla, vista desde arriba: se dibuja sola y se llena de color
func _v_isla() -> void:
	_nueva()
	agua.set_shader_parameter("vineta", 1.0)
	var suelo := _img("res://textures/cine/isla.png", Vector2(640, 350), 800)
	var plantas: Array = []
	# [dibujo, x, y de la base, alto]: de atras hacia adelante
	for q: Array in [["arbol_1", 165, 330, 330], ["arbol_1", 1120, 300, 340], ["palma_1", 930, 285, 250], ["helecho_1", 330, 372, 120], ["roca_1", 560, 330, 70],
			["mata_1", 1010, 420, 95], ["helecho_2", 480, 500, 130], ["brillo_1", 720, 330, 80], ["rojiza_1", 1130, 520, 150], ["brillo_2", 610, 585, 95],
			["hoja_1", 205, 600, 170], ["helecho_1", 1010, 660, 175], ["brillo_1", 395, 655, 90]]:
		var ruta := "res://arte/%s.png" % q[0]
		if not ResourceLoader.exists(ruta):
			continue
		var s := _img(ruta, Vector2(q[1], q[2]), q[3])
		s.offset.y = -s.texture.get_height() * 0.5
		if String(q[0]).begins_with("brillo"):
			plantas.append([s, _luz(Vector2(q[1], q[2] - q[3] * 0.55), q[3] * 1.0, Color(0.25, 0.75, 0.72, 0.0))])
		else:
			plantas.append([s, null])
	var t0 := t
	mueve.append(func(tt: float, _d: float) -> void:
		var k := tt - t0
		var acerca := 1.0 + 0.05 * smoothstep(0.0, 8.0, k)
		escena.scale = Vector2.ONE * acerca
		escena.position = BASE * 0.5 * (1.0 - acerca)
		suelo.position.x = 640.0
		for i in plantas.size():
			var s: Sprite2D = plantas[i][0]
			s.rotation = sin(k * 1.1 + i * 1.7) * 0.014
			if plantas[i][1] != null:
				plantas[i][1].modulate.a = smoothstep(2.6, 4.6, k) * (0.34 + 0.08 * sin(k * 1.6 + i)))
	_pinta(Vector2(0.45, 0.55), 1.8, 3.6)
	main._sfx("mapa_pinta")

# ---------- unos meses despues ----------
func _meses() -> Array:
	b_saltar.visible = true
	return [
		[0.2, _m_dias], [10.6, func() -> void: _tapa()],
		[11.6, _m_campamento], [22.4, func() -> void: _tapa()],
		[23.4, _m_titulo], [27.0, _terminar],
	]

func _hoja_de_libreta() -> void:
	var h := TextureRect.new()
	h.texture = load("res://textures/agenda/hoja.png")
	h.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	h.size = Vector2(1400, 820)
	h.position = Vector2(-60, -50)
	h.mouse_filter = Control.MOUSE_FILTER_IGNORE
	escena.add_child(h)

func _escrito(s: String, pos: Vector2, cuerpo: int, desde: float, giro := 0.0, color := INK, f: Font = null) -> Label:
	var l := Label.new()
	l.text = s
	l.position = pos
	l.rotation = giro
	l.add_theme_font_override("font", f if f != null else mano)
	l.add_theme_font_size_override("font_size", cuerpo)
	l.add_theme_color_override("font_color", color)
	l.visible_characters = 0
	escena.add_child(l)
	var tw := l.create_tween()
	tw.tween_interval(desde)
	tw.tween_property(l, "visible_characters", s.length(), s.length() / 26.0)
	return l

# dibujo que primero es lapiz y despues toma color
func _boceto(ruta: String, pos: Vector2, alto: float, desde: float, color := true) -> Sprite2D:
	var s := _img(ruta, pos, alto)
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/lapiz.gdshader")
	m.set_shader_parameter("noise_tex", main.noise_tex)
	m.set_shader_parameter("umbral", 0.42)
	m.set_shader_parameter("visto", 0.0)
	s.material = m
	s.modulate.a = 0.0
	var tw := s.create_tween()
	tw.tween_interval(desde)
	tw.tween_property(s, "modulate:a", 1.0, 0.7)
	if color:
		tw.tween_method(func(v: float) -> void: m.set_shader_parameter("visto", v), 0.0, 1.0, 1.5)
	return s

func _m_dias() -> void:
	_nueva()
	_hoja_de_libreta()
	_escrito("Días en la isla", Vector2(120, 60), 66, 0.6, 0.0, INK, titulo)
	var marcas := Control.new()
	marcas.size = BASE
	marcas.mouse_filter = Control.MOUSE_FILTER_IGNORE
	escena.add_child(marcas)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	var r: Array = []
	for i in 118:
		r.append(Vector2(rng.randf_range(-3, 3), rng.randf_range(-4, 4)))
	var t0 := t
	marcas.draw.connect(func() -> void:
		var k := maxf(0.0, t - t0 - 1.2)
		var n := int(minf(118.0, k * 2.2 + k * k * 1.9))
		for i in n:
			var g := i / 5
			var o := Vector2(130 + (g % 8) * 78, 178 + (g / 8) * 108)
			if i % 5 < 4:
				marcas.draw_line(o + Vector2((i % 5) * 13, 0) + r[i], o + Vector2((i % 5) * 13 + 2, 62) + r[(i + 7) % 118], Color(INK, 0.85), 3.4, true)
			else:
				marcas.draw_line(o + Vector2(-8, 46) + r[i], o + Vector2(50, 12) + r[(i + 3) % 118], Color("7b4fa0"), 3.8, true))
	mueve.append(func(_tt: float, _d: float) -> void: marcas.queue_redraw())
	var x := 880.0
	_escrito("Día 4: las bayas moradas no son veneno.", Vector2(x - 90, 120), 34, 1.6, -0.02)
	_boceto("res://textures/materiales/baya.png", Vector2(x + 110, 240), 130, 2.4)
	_escrito("Día 19: huellas. Dos patas. ¿Botas?", Vector2(x - 90, 330), 34, 4.0, 0.015)
	_boceto("res://arte/zorro.png", Vector2(x + 110, 478), 190, 5.2, false)
	_escrito("?", Vector2(x + 220, 396), 110, 6.8, 0.1, Color("b8382c"), titulo)
	_escrito("Día 57: mi pelo sigue goteando. Sin causa.", Vector2(x - 110, 590), 34, 7.2, -0.01, Color("7b4fa0"))
	_destapa(1.3, Vector2(0.3, 0.3))
	main._sfx("pagina")

func _m_campamento() -> void:
	_nueva()
	_hoja_de_libreta()
	_boceto("res://textures/playa/refugio.png", Vector2(330, 290), 330, 0.4)
	_boceto("res://textures/playa/fogata.png", Vector2(610, 440), 130, 1.8)
	_boceto("res://textures/playa/mesa.png", Vector2(900, 350), 210, 3.2)
	_escrito("La mesa tardó once días. La tercera no se cae.", Vector2(720, 478), 34, 4.6)
	_escrito("Refugio: aguanta lluvia y viento. Al revés de mi pelo.", Vector2(120, 500), 34, 2.4)
	var z := _boceto("res://arte/zorro.png", Vector2(1168, 590), 170, 6.2, true)
	var h := _boceto("res://arte/helecho_1.png", Vector2(1130, 640), 210, 5.6)
	h.z_index = 1
	var t0 := t
	mueve.append(func(tt: float, _d: float) -> void: z.position.x = 1120.0 + 52.0 * smoothstep(6.4, 7.6, tt - t0))
	_escrito("Alguien me mira cuando trabajo.", Vector2(640, 596), 34, 7.2, 0.0, Color("7b4fa0"))
	_destapa(1.3, Vector2(0.3, 0.4))
	main._sfx("pagina")

func _m_titulo() -> void:
	_nueva()
	var l := _escrito("Unos meses después", Vector2(0, 270), 120, 0.3, 0.0, INK, titulo)
	l.size = Vector2(1280, 150)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	tapa.set_shader_parameter("p", 0.0)
	main._sfx("mapa_pinta")
