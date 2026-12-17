extends Control
# Minimapa en vivo: un papel redondo que sigue a Malva. El plano se arma con las mismas rocas y plantas
# que pone el juego en cada tramo, y aparece pintado a medida que se explora.

const LADO := 214.0            # el dibujo, con su sombra
const ADENTRO := LADO * 0.5 / 1.13 * 0.885
const CERCA_M := 45.0          # metros a la vista al caminar
const LEJOS_M := 60.0          # y al correr
const ESCALA_PLANO := 2.0      # pixeles por metro
const INK := Color("2b2520")
const MORADO := Color("7b4fa0")
# cuanto se agranda cada cosa para que se lea desde lejos; lo que no esta aqui no se dibuja
const TAMANO := {"arbol": 1.5, "palma": 1.9, "hoja": 1.7, "arbusto": 1.9, "roca": 2.5, "helecho": 1.9, "rojiza": 2.2, "cocotero": 1.35, "deriva": 1.7, "otono": 1.4, "sal": 1.5, "heno": 1.9, "espiga": 1.7, "junco": 1.5, "sauce": 1.4, "tintero": 1.35, "hojaza": 1.8, "espino": 1.9, "hongo": 2.2, "laja": 1.7, "pino": 1.5, "mojon": 2.2, "cristal": 1.9, "basalto": 1.6, "quemado": 1.5, "casa": 1.35, "torre": 1.2, "pozo": 1.5, "puesto": 1.4, "puente": 1.0, "barco": 1.2, "carpa": 1.4, "mesa": 1.6, "losa": 1.0, "templo": 1.3, "mina": 1.3, "maquina": 1.4, "torre_reloj": 1.2, "torre_cupula": 1.3, "arco": 1.3, "casa_hundida": 1.3, "archivo": 1.3, "monton": 1.7, "nido": 1.3, "cristal_rio": 1.5, "estela": 1.6, "puerta": 1.2}

var main: Node
var lugares: Lugares
var mat: ShaderMaterial
var plano_vp: SubViewport
var sello: Node2D
var por_sellar: Array = []
var suaves := {}                 # textura del juego -> la misma con mipmaps
var sellado := false
var radio := CERCA_M
var rumbo := Vector2.DOWN
var antes := Vector3.INF
var encima: Control
var region: Label
var aviso: Label
var f_mano: Font
var f_titulo: Font
var cara: Texture2D
var cara_zorro: Texture2D
var t := 0.0
var con_lupa: Array = []
var lupa_t := 0.0

func preparar(m: Node, l: Lugares) -> void:
	main = m
	lugares = l
	f_mano = load("res://fonts/Caveat.ttf")
	f_titulo = load("res://fonts/AmaticSC-Bold.ttf")
	size = Vector2(LADO, LADO)
	set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	offset_left = -LADO - 18.0
	offset_right = -18.0
	offset_top = 6.0
	offset_bottom = 6.0 + LADO
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	_hacer_plano()
	var papel := ColorRect.new()
	papel.size = size
	papel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/minimap.gdshader")
	vestir(mat)
	papel.material = mat
	add_child(papel)
	encima = Control.new()
	encima.size = size
	encima.mouse_filter = Control.MOUSE_FILTER_IGNORE
	encima.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	encima.draw.connect(_dibujar)
	add_child(encima)
	region = _texto(24, LADO - 12.0)
	region.text = "Bosque del Sendero"
	aviso = _texto(27, LADO + 14.0)
	aviso.add_theme_color_override("font_color", MORADO)
	# puede ser largo: crece hacia la izquierda y nunca se sale de la pantalla
	aviso.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	aviso.size.x = 420.0
	aviso.position.x = LADO - 420.0
	aviso.modulate.a = 0.0
	cara = main.hoja_quieta()
	cara_zorro = Lugares.dibujo("claro_zorro")
	lugares.descubierto.connect(_al_descubrir)

# las texturas que necesita el plano; la agenda usa el mismo shader para la zona entera
func vestir(m: ShaderMaterial) -> void:
	m.set_shader_parameter("explorado", main.explored_vp.get_texture())
	m.set_shader_parameter("plano", plano_vp.get_texture())
	m.set_shader_parameter("noise_tex", main.noise_tex)
	m.set_shader_parameter("terreno", Terreno.tex)
	m.set_shader_parameter("regiones", Terreno.reg_tex)
	m.set_shader_parameter("tinte", Terreno.tinte_tex)

func _texto(tam: int, y: float) -> Label:
	var l := Label.new()
	l.add_theme_font_override("font", f_mano)
	l.add_theme_font_size_override("font_size", tam)
	l.add_theme_color_override("font_color", INK)
	l.add_theme_color_override("font_outline_color", Color("f5f1e8"))
	l.add_theme_constant_override("outline_size", 9)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.position = Vector2(-18.0, y)
	l.size = Vector2(LADO + 36.0, 30.0)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(l)
	return l

# ---------- el plano ----------
func _hacer_plano() -> void:
	plano_vp = SubViewport.new()
	plano_vp.size = Vector2i(main.MUNDO * ESCALA_PLANO)
	plano_vp.disable_3d = true
	plano_vp.transparent_bg = true
	plano_vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	plano_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(plano_vp)
	sello = Node2D.new()
	sello.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	sello.draw.connect(_sellar)
	sello.position = -main.DESDE * ESCALA_PLANO
	plano_vp.add_child(sello)

# cosas: [textura, tipo, posicion, alto, espejo]. Solo se dibuja cuando entra un tramo nuevo.
func estampar(cosas: Array) -> void:
	if sellado:
		por_sellar.clear()
		sellado = false
	por_sellar.append_array(cosas)
	sello.queue_redraw()
	plano_vp.render_target_update_mode = SubViewport.UPDATE_ONCE

func _sellar() -> void:
	por_sellar.sort_custom(func(a: Array, b: Array) -> bool: return a[2].z < b[2].z)
	for c: Array in por_sellar:
		var p := Vector2(c[2].x, c[2].z) * ESCALA_PLANO
		if c[1] == "brillo":
			sello.draw_circle(p, 4.0, Color(0.55, 0.93, 0.88, 0.45))
			sello.draw_circle(p, 1.8, Color(0.10, 0.30, 0.32, 1.0))
			sello.draw_circle(p, 1.2, Color(0.80, 1.0, 0.97, 1.0))
			continue
		if not TAMANO.has(c[1]) or c[0] == null:
			continue
		var h: float = c[3] * ESCALA_PLANO * TAMANO[c[1]] * 0.62
		var w: float = h * c[0].get_width() / c[0].get_height()
		if not suaves.has(c[0]):
			suaves[c[0]] = Lugares.con_mipmaps(c[0])
		sello.draw_texture_rect(suaves[c[0]], Rect2(p.x - w * 0.5, p.y - h * 0.85, -w if c[4] else w, h), false)
	sellado = true

# ---------- en vivo ----------
func _process(delta: float) -> void:
	t += delta
	visible = not main.in_menu and not main.en_escena and not (main.agenda != null and main.agenda.is_open) and main.historia != null and main.historia.con_libreta
	var p: Vector3 = main.player.position
	if antes != Vector3.INF and delta > 0.0:
		var v := Vector2(p.x - antes.x, p.z - antes.z) / delta
		if v.length() > 0.3:
			rumbo = Vector2.from_angle(lerp_angle(rumbo.angle(), v.angle(), 1.0 - exp(-12.0 * delta)))
		radio = lerpf(radio, LEJOS_M if v.length() > main.walk_speed * 1.3 else CERCA_M, 1.0 - exp(-1.6 * delta))
	antes = p
	mat.set_shader_parameter("centro", Vector2(p.x, p.z))
	mat.set_shader_parameter("radio", radio)
	region.text = Terreno.region(p)
	encima.queue_redraw()

# metros del juego -> pixeles del minimapa
func _px(m: Vector2) -> Vector2:
	var p: Vector3 = main.player.position
	return Vector2(LADO, LADO) * 0.5 + (m - Vector2(p.x, p.z)) / radio * (LADO * 0.5 / 1.13)

func _dentro(q: Vector2, margen: float) -> bool:
	return q.distance_to(Vector2(LADO, LADO) * 0.5) < ADENTRO - margen

func _dibujar() -> void:
	var c := Vector2(LADO, LADO) * 0.5
	var de_historia: String = main.historia.meta()
	var meta: Dictionary = lugares.por_id[de_historia] if de_historia != "" else lugares.objetivo()
	for l: Dictionary in lugares.lista:
		var est := lugares.estado(l)
		if est == "oculto" or l.id == "claro_zorro" and est == "descubierto":
			continue
		var q := _px(lugares.en_juego(l))
		if not _dentro(q, 10.0):
			continue
		if est == "descubierto":
			var lado := 34.0
			encima.draw_texture_rect(Lugares.dibujo(l.id), Rect2(q - Vector2(lado * 0.5, lado * 0.72), Vector2(lado, lado)), false)
		else:
			_rumor(q)
	if main.bolso.hecho.has("mesa"):
		var q := _px(Vector2(main.playa.MESA.x, main.playa.MESA.z)) + Vector2(10, -8)
		if _dentro(q, 10.0):
			encima.draw_texture_rect(Bolso.dibujo("mesa"), Rect2(q - Vector2(13, 13), Vector2(26, 26)), false)
	# con la lupa se ven los materiales de alrededor
	if main.bolso.hecho.has("lupa"):
		if t > lupa_t:
			lupa_t = t + 0.4
			con_lupa = main.recoleccion.para_la_lupa()
		for f: Dictionary in con_lupa:
			var q := _px(Vector2(f.p.x, f.p.z))
			if _dentro(q, 4.0):
				encima.draw_circle(q, 3.2, INK, true, -1.0, true)
				encima.draw_circle(q, 2.3, Color(main.recoleccion.TINTE[f.mat]).lightened(0.15), true, -1.0, true)
	_malva(c)
	# el zorro se mueve: solo se ve donde Malva ya exploro
	for z: Node3D in [main.fox, main.aldea.z.explorador.n]:
		if not z.visible or not main.painted.has(main._cell_of(z.position)):
			continue
		var q := _px(Vector2(z.position.x, z.position.z))
		if _dentro(q, 8.0):
			_medalla(q, 10.0, Color("f5f1e8"), Color("c8703c"))
			encima.draw_texture_rect(cara_zorro, Rect2(q - Vector2(8.5, 8.0), Vector2(17, 17)), false)
	if not meta.is_empty():
		_flecha(c, meta)
	encima.draw_string_outline(f_titulo, Vector2(c.x - 7, 26), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, 8, Color("f5f1e8"))
	encima.draw_string(f_titulo, Vector2(c.x - 7, 26), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, 24, INK)

func _rumor(q: Vector2) -> void:
	var rojo := Color("b8382c")
	q.y += sin(t * 2.2) * 1.5
	encima.draw_string_outline(f_titulo, q + Vector2(-7, 11), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 32, 9, Color("f5f1e8"))
	encima.draw_string(f_titulo, q + Vector2(-7, 11), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, 32, rojo)

func _medalla(q: Vector2, r: float, fondo: Color, aro: Color) -> void:
	encima.draw_circle(q + Vector2(0.8, 1.4), r + 1.5, Color(0.1, 0.07, 0.08, 0.30), true, -1.0, true)
	encima.draw_circle(q, r + 1.2, INK, true, -1.0, true)
	encima.draw_circle(q, r, aro, true, -1.0, true)
	encima.draw_circle(q, r - 2.0, fondo, true, -1.0, true)

func _malva(c: Vector2) -> void:
	# punta hacia donde mira
	var l := rumbo.orthogonal()
	var punta := PackedVector2Array([c + rumbo * 23.0, c + rumbo * 11.0 + l * 8.0, c + rumbo * 11.0 - l * 8.0])
	encima.draw_colored_polygon(PackedVector2Array([c + rumbo * 26.0, c + rumbo * 10.0 + l * 10.5, c + rumbo * 10.0 - l * 10.5]), INK)
	encima.draw_colored_polygon(punta, MORADO)
	_medalla(c, 13.5, Color("f5f1e8"), MORADO)
	# su cara, recortada de la hoja de animacion
	if cara != null:
		var pts := PackedVector2Array()
		var uvs := PackedVector2Array()
		for i in 24:
			var a := Vector2.from_angle(TAU * i / 24.0)
			pts.append(c + a * 11.5)
			uvs.append((Vector2(112, 124) + a * 56.0) / cara.get_size())
		encima.draw_colored_polygon(pts, Color.WHITE, uvs, cara)

func _flecha(c: Vector2, l: Dictionary) -> void:
	var p: Vector3 = main.player.position
	var d: Vector2 = lugares.en_juego(l) - Vector2(p.x, p.z)
	if _dentro(_px(lugares.en_juego(l)), 10.0):
		return
	var u := d.normalized()
	var o := c + u * (ADENTRO + 2.0 + sin(t * 4.0) * 1.5)
	var s := u.orthogonal()
	encima.draw_colored_polygon(PackedVector2Array([o + u * 15.0, o - u * 6.0 + s * 12.0, o - u * 1.0, o - u * 6.0 - s * 12.0]), Color("f5f1e8"))
	encima.draw_colored_polygon(PackedVector2Array([o + u * 11.0, o - u * 4.0 + s * 8.5, o, o - u * 4.0 - s * 8.5]), MORADO)
	var q := c + u * (ADENTRO - 24.0) + Vector2(-26, 6)
	var txt := "%d m" % roundi(d.length())
	encima.draw_string_outline(f_mano, q, txt, HORIZONTAL_ALIGNMENT_CENTER, 52, 18, 7, Color("f5f1e8"))
	encima.draw_string(f_mano, q, txt, HORIZONTAL_ALIGNMENT_CENTER, 52, 18, INK)

func _al_descubrir(l: Dictionary) -> void:
	avisar("Descubierto: " + l.nombre)

func al_conocer(m: Dictionary) -> void:
	avisar("Material nuevo: " + m.nombre)

func avisar(texto: String) -> void:
	aviso.text = texto
	var tw := create_tween()
	tw.tween_property(aviso, "modulate:a", 1.0, 0.4)
	tw.tween_interval(3.5)
	tw.tween_property(aviso, "modulate:a", 0.0, 0.8)

func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT:
		accept_event()
		main.agenda.toggle()

func _has_point(p: Vector2) -> bool:
	return p.distance_to(Vector2(LADO, LADO) * 0.5) < ADENTRO + 8.0
