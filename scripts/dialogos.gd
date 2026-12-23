extends CanvasLayer
# Pensamientos (tira de papel abajo, el juego sigue) y conversaciones (retrato, texto letra a letra y opciones).
# Los textos estan en datos/dialogos.json. Avanza con E, clic, toque, Espacio o A.

signal hecho(nombre: String)        # {"haz": ...} dentro de una charla

const INK := Color("2b2520")
const MORADO := Color("7b4fa0")
const LETRAS_S := 46.0              # letras por segundo
const ANCHO_PENSAR := 760.0

var main: Node
var datos: Dictionary
var f_mano: Font
var f_titulo: Font
var palabras := {}                  # las que Malva ya aprendio
var voces := {}
var voz_n := 0

# pensamientos
var cola: Array = []
var tira: Control
var t_cara: TextureRect
var t_texto: RichTextLabel
var t_quien := "malva"
var t_queda := 0.0
var t_letras := 0.0

# conversacion
var activa := false
var aunque_escena := false          # los pensamientos salen tambien durante una escena
var ficha: Control
var retrato: TextureRect
var nombre: Label
var texto: RichTextLabel
var sigue_l: Label
var lineas: Array = []
var i_linea := 0
var letras := 0.0
var habla: Dictionary = {}
var botones: Array[Button] = []
var elegido := 0
var al_fin := Callable()
var escribiendo := false

func preparar(m: Node) -> void:
	main = m
	layer = 12
	datos = JSON.parse_string(FileAccess.get_file_as_string("res://datos/dialogos.json"))
	f_mano = load("res://fonts/Caveat.ttf")
	f_titulo = load("res://fonts/AmaticSC-Bold.ttf")
	for v: String in ["malva", "lentejo", "zorro"]:
		voces[v] = []
		for i in 3:
			var ap := AudioStreamPlayer.new()
			ap.stream = load("res://audio/voz_%s.wav" % v)
			ap.volume_db = -15.0
			add_child(ap)
			voces[v].append(ap)
	# tira de pensamiento
	tira = _papel(Vector2(ANCHO_PENSAR, 92), 0.31)
	t_cara = _cara(tira, Vector2(104, 112), Vector2(10, -26))
	t_texto = _rico(tira, Vector2(124, 16), Vector2(ANCHO_PENSAR - 160, 66), 30)
	# ficha de conversacion
	ficha = _papel(Vector2(1040, 214), 0.77)
	retrato = _cara(ficha, Vector2(286, 300), Vector2(6, -92))
	nombre = Label.new()
	nombre.position = Vector2(300, 12)
	nombre.add_theme_font_override("font", f_titulo)
	nombre.add_theme_font_size_override("font_size", 42)
	nombre.add_theme_color_override("font_color", MORADO)
	ficha.add_child(nombre)
	texto = _rico(ficha, Vector2(300, 64), Vector2(690, 130), 33)
	sigue_l = Label.new()
	sigue_l.text = "…"
	sigue_l.position = Vector2(966, 150)
	sigue_l.add_theme_font_override("font", f_titulo)
	sigue_l.add_theme_font_size_override("font_size", 44)
	sigue_l.add_theme_color_override("font_color", MORADO)
	ficha.add_child(sigue_l)
	get_viewport().size_changed.connect(_ubicar)
	_ubicar()

func _papel(tam: Vector2, semilla: float) -> Control:
	var c := Control.new()
	c.size = tam
	c.visible = false
	c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(c)
	c.add_child(hoja(tam, semilla))
	return c

# un papel con bordes rasgados; lo usan tambien la cinematica y los botones
func hoja(tam: Vector2, semilla: float) -> ColorRect:
	var r := ColorRect.new()
	r.size = tam + Vector2(16, 16)
	r.position = Vector2(-8, -8)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/papel.gdshader")
	m.set_shader_parameter("noise_tex", main.noise_tex)
	m.set_shader_parameter("tam", r.size)
	m.set_shader_parameter("semilla", semilla)
	r.material = m
	return r

func _cara(padre: Control, tam: Vector2, pos: Vector2) -> TextureRect:
	var r := TextureRect.new()
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	r.size = tam
	r.position = pos
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	padre.add_child(r)
	return r

func _rico(padre: Control, pos: Vector2, tam: Vector2, cuerpo: int) -> RichTextLabel:
	var r := RichTextLabel.new()
	r.bbcode_enabled = true
	r.scroll_active = false
	r.position = pos
	r.size = tam
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r.add_theme_font_override("normal_font", f_mano)
	r.add_theme_font_size_override("normal_font_size", cuerpo)
	r.add_theme_color_override("default_color", INK)
	r.add_theme_constant_override("line_separation", -2)
	padre.add_child(r)
	return r

# el papel del pensamiento crece con el texto: el mismo aire arriba y abajo, con una linea o con tres
func _ajustar_tira() -> void:
	var lleva := float(t_texto.get_content_height())
	var alto := maxf(92.0, lleva + 38.0)
	tira.size.y = alto
	var papel: ColorRect = tira.get_child(0)
	papel.size.y = alto + 16.0
	(papel.material as ShaderMaterial).set_shader_parameter("tam", papel.size)
	t_texto.size.y = lleva
	t_texto.position.y = (alto - lleva) * 0.5 - 1.0
	t_cara.position.y = alto - 118.0
	_ubicar()

func _ubicar() -> void:
	var v := get_viewport().get_visible_rect().size
	tira.position = Vector2((v.x - tira.size.x) * 0.5, v.y - tira.size.y - 18.0)
	var k := minf(1.0, (v.x - 40.0) / ficha.size.x)
	ficha.scale = Vector2.ONE * k
	ficha.position = Vector2((v.x - ficha.size.x * k) * 0.5, v.y - ficha.size.y * k - 20.0)

# las caras se achican mucho: se preparan con mipmaps
var _caras := {}
func cara_de(quien: String, gesto: String) -> Texture2D:
	var p: Dictionary = datos.personajes.get(quien, {})
	var base: String = p.get("retrato", quien)
	var nombres: Array[String] = ["%s_%s" % [base, gesto], base, "%s_duda" % base]
	if quien == "malva" and main.ropa != "":
		nombres.push_front("malva_meses_" + gesto)
	for n: String in nombres:
		if _caras.has(n):
			return _caras[n]
		for ruta: String in ["res://arte/retrato_%s.png" % n, "res://textures/retratos/%s.png" % n]:
			if ResourceLoader.exists(ruta):
				_caras[n] = Lugares.con_mipmaps(load(ruta))
				return _caras[n]
	return null

# <saludo> se ve como garabato mientras Malva no la aprende; despues, la palabra en morado
func traducir(t: String) -> String:
	for id: String in datos.palabras:
		if not t.contains("<%s>" % id):
			continue
		var p: Dictionary = datos.palabras[id]
		var dib := "res://textures/idioma/%s.png" % id
		var por: String = "[color=#7b4fa0]%s[/color]" % p.suena
		if palabras.has(id):
			por = "[color=#7b4fa0]%s[/color]" % p.significa
		elif ResourceLoader.exists(dib):
			por = "[img=58x40]%s[/img]" % dib
		t = t.replace("<%s>" % id, por)
	return t

func sabe(id: String) -> bool:
	return palabras.has(id)

func _murmura(quien: String) -> void:
	var p: Dictionary = datos.personajes.get(quien, {"voz": "malva", "tono": 1.0})
	var l: Array = voces[p.get("voz", "malva")]
	voz_n = (voz_n + 1) % l.size()
	l[voz_n].pitch_scale = float(p.get("tono", 1.0)) * randf_range(0.9, 1.14)
	l[voz_n].play()

# ---------- pensamientos ----------
func pensar(id: String) -> void:
	if datos.pensamientos.has(id):
		cola.append(datos.pensamientos[id])

func callar() -> void:
	cola.clear()
	t_queda = minf(t_queda, 0.2)

func pensando() -> bool:
	return t_queda > 0.0 or not cola.is_empty()

func _process(delta: float) -> void:
	var puede: bool = not activa and not main.in_menu and not main.agenda.is_open and (aunque_escena or not main.en_escena)
	if t_queda <= 0.0 and not cola.is_empty() and puede:
		var p: Array = cola.pop_front()
		t_quien = p[2] if p.size() > 2 else "malva"
		t_cara.texture = cara_de(t_quien, p[0])
		t_texto.text = traducir(p[1])
		_ajustar_tira()
		t_texto.visible_characters = 0
		t_letras = 0.0
		t_queda = 1.5 + t_texto.get_total_character_count() * 0.062
		tira.visible = true
		tira.modulate.a = 0.0
	if t_queda > 0.0:
		if puede:
			t_queda -= delta
			var antes := int(t_letras)
			t_letras += LETRAS_S * delta
			t_texto.visible_characters = int(t_letras)
			if int(t_letras) / 4 != antes / 4 and t_letras < t_texto.get_total_character_count():
				_murmura(t_quien)
		var quiere := 1.0 if puede and t_queda > 0.25 else 0.0
		tira.modulate.a = move_toward(tira.modulate.a, quiere, delta * 5.0)
	elif tira.visible:
		tira.modulate.a = move_toward(tira.modulate.a, 0.0, delta * 5.0)
		tira.visible = tira.modulate.a > 0.0
	if activa:
		_escribir(delta)

# ---------- conversaciones ----------
func charla(id: String, fin := Callable()) -> void:
	if not datos.charlas.has(id):
		push_warning("no hay charla: " + id)
		if fin.is_valid():
			fin.call()
		return
	if not activa:
		callar()
		tira.visible = false
		t_queda = 0.0
		activa = true
		main.en_escena = true
		ficha.visible = true
		ficha.modulate.a = 0.0
		create_tween().tween_property(ficha, "modulate:a", 1.0, 0.22)
	if fin.is_valid():
		al_fin = fin
	lineas = datos.charlas[id]
	i_linea = -1
	_siguiente()

func _siguiente() -> void:
	i_linea += 1
	_borrar_botones()
	if i_linea >= lineas.size():
		_cerrar()
		return
	var l: Variant = lineas[i_linea]
	if l is Dictionary:
		if l.has("haz"):
			hecho.emit(l.haz)
			var va: String = main.aldea.hecho(l.haz)      # la aldea puede contestar con otra charla
			if va != "":
				charla(va)
			else:
				_siguiente()
		elif l.has("sigue"):
			charla(l.sigue)
		elif l.has("opciones"):
			_opciones(l.opciones)
		return
	habla = {"quien": l[0], "cara": l[1]}
	texto.size.x = 690.0
	retrato.texture = cara_de(l[0], l[1])
	nombre.text = datos.personajes.get(l[0], {}).get("nombre", "")
	texto.text = traducir(l[2])
	texto.visible_characters = 0
	letras = 0.0
	escribiendo = true
	sigue_l.visible = false
	if l[0] == "malva":
		main.gestos.hacer(main.gestos.HABLAR)
	elif main.gestos.actual() == "hablar":
		main.gestos.soltar()

func _escribir(delta: float) -> void:
	if escribiendo:
		var antes := int(letras)
		letras += LETRAS_S * delta
		texto.visible_characters = int(letras)
		if int(letras) / 3 != antes / 3:
			_murmura(habla.quien)
		if letras >= texto.get_total_character_count():
			_completar()
	elif sigue_l.visible:
		sigue_l.modulate.a = 0.55 + 0.45 * sin(Time.get_ticks_msec() * 0.006)

func _completar() -> void:
	escribiendo = false
	texto.visible_characters = -1
	sigue_l.visible = true
	if main.gestos.actual() == "hablar":
		main.gestos.soltar()
	# si lo que sigue son respuestas, se muestran enseguida, con la pregunta a la vista
	if i_linea + 1 < lineas.size() and lineas[i_linea + 1] is Dictionary and lineas[i_linea + 1].has("opciones"):
		_siguiente()

func _opciones(l: Array) -> void:
	sigue_l.visible = false
	elegido = 0
	if l.size() > 2:                    # muchas respuestas: la pregunta se angosta
		texto.size.x = 240.0
	var y := ficha.size.y - 14.0 - l.size() * 48.0
	for i in l.size():
		var b := Button.new()
		b.flat = true
		b.focus_mode = Control.FOCUS_NONE
		b.size = Vector2(440, 46)
		b.position = Vector2(560, y + i * 48.0)
		b.text = l[i][0]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_font_override("font", f_mano)
		b.add_theme_font_size_override("font_size", 31)
		for c: String in ["font_color", "font_hover_color", "font_pressed_color"]:
			b.add_theme_color_override(c, INK if c == "font_color" else MORADO)
		b.draw.connect(func() -> void:
			if elegido == i:
				b.draw_polyline(PackedVector2Array([Vector2(-20, 14), Vector2(-7, 24), Vector2(-20, 34)]), MORADO, 3.5, true)
				b.draw_line(Vector2(4, 41), Vector2(minf(b.get_theme_font("font").get_string_size(b.text, HORIZONTAL_ALIGNMENT_LEFT, -1, 31).x + 8.0, 430.0), 43), Color(MORADO, 0.6), 2.5, true))
		b.mouse_entered.connect(func() -> void: _marcar(i))
		b.pressed.connect(func() -> void: _elegir(i))
		ficha.add_child(b)
		botones.append(b)

func _marcar(i: int) -> void:
	elegido = i
	for b: Button in botones:
		b.queue_redraw()

func _elegir(i: int) -> void:
	main._sfx("ui_click")
	var a: String = lineas[i_linea].opciones[i][1]
	if a == "":
		_siguiente()
	else:
		charla(a)

func _borrar_botones() -> void:
	for b: Button in botones:
		b.queue_free()
	botones.clear()

func _cerrar() -> void:
	activa = false
	main.en_escena = false
	if main.gestos.actual() == "hablar":
		main.gestos.soltar()
	var tw := create_tween()
	tw.tween_property(ficha, "modulate:a", 0.0, 0.2)
	tw.tween_callback(func() -> void: ficha.visible = activa)
	main.recoleccion.busca_t = 0.35      # para que la misma tecla no use otra cosa
	main.recoleccion.cerca = {}
	var f := al_fin
	al_fin = Callable()
	if f.is_valid():
		f.call()

func avanzar() -> void:
	if not botones.is_empty():
		_elegir(elegido)
	elif escribiendo:
		_completar()
	else:
		main._sfx("ui_click")
		_siguiente()

func _input(e: InputEvent) -> void:
	if not activa:
		return
	var toca: bool = (e is InputEventMouseButton and e.button_index == MOUSE_BUTTON_LEFT or e is InputEventScreenTouch) and e.pressed
	if toca and botones.is_empty() and not (e is InputEventMouseButton and e.device == InputEvent.DEVICE_ID_EMULATION):
		avanzar()
		get_viewport().set_input_as_handled()
	elif e.is_action_pressed("tomar") or e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_ENTER:
		avanzar()
		get_viewport().set_input_as_handled()
	elif not botones.is_empty() and (e.is_action_pressed("mover_abajo") or e.is_action_pressed("mover_arriba")):
		_marcar(posmod(elegido + (1 if e.is_action_pressed("mover_abajo") else -1), botones.size()))
		get_viewport().set_input_as_handled()

func estado() -> Dictionary:
	return {"palabras": palabras}

func poner_estado(d: Dictionary) -> void:
	palabras = d.get("palabras", {})
