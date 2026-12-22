# Controles: teclado, mando y pantalla tactil con las mismas acciones.
# En el celular: palanca donde apoyes el pulgar (mitad izquierda). Empujarla hasta el borde = correr.
# Para probar lo tactil en el computador: godot --path . -- --tactil
extends CanvasLayer

const INK := Color("4a3426")
const ACCIONES := {
	"mover_izq": [[KEY_A, KEY_LEFT], JOY_AXIS_LEFT_X, -1.0],
	"mover_der": [[KEY_D, KEY_RIGHT], JOY_AXIS_LEFT_X, 1.0],
	"mover_arriba": [[KEY_W, KEY_UP], JOY_AXIS_LEFT_Y, -1.0],
	"mover_abajo": [[KEY_S, KEY_DOWN], JOY_AXIS_LEFT_Y, 1.0],
}
const BOTONES := {
	"correr": [[KEY_SHIFT], JOY_BUTTON_B],
	"agenda": [[KEY_TAB, KEY_M], JOY_BUTTON_Y],
	"cerrar": [[KEY_ESCAPE], JOY_BUTTON_BACK],
	"pagina_sig": [[KEY_E, KEY_RIGHT, KEY_D], JOY_BUTTON_RIGHT_SHOULDER],
	"pagina_ant": [[KEY_Q, KEY_LEFT, KEY_A], JOY_BUTTON_LEFT_SHOULDER],
	"tomar": [[KEY_E, KEY_SPACE], JOY_BUTTON_A],
	"comer": [[KEY_F], JOY_BUTTON_X],
	"camara": [[KEY_C], JOY_BUTTON_RIGHT_STICK],
	"atacar": [[KEY_J], JOY_BUTTON_RIGHT_SHOULDER],      # tambien el clic izquierdo (main._unhandled_input)
	"rodar": [[KEY_K], JOY_BUTTON_LEFT_SHOULDER],        # y el derecho
	"remolino": [[KEY_R], JOY_BUTTON_LEFT_STICK],
}

var tactil := false
var con_mando := false       # lo ultimo que toco fue un mando: los carteles muestran sus botones
var b_tomar: TouchScreenButton
var con_pincel := false      # ya puede pelear
var con_giro := false        # aprendio el salpicon
var sin_agenda := false      # todavia no encuentra su libreta
var verbo := ""              # lo que haria el boton de tomar; "" si no hay nada cerca
var palanca: VirtualJoystick
var botones: Array = []      # [TouchScreenButton, margen desde la esquina superior derecha]

static func registrar() -> void:
	for a: String in ACCIONES:
		var d: Array = ACCIONES[a]
		_accion(a, d[0], 0.2)
		var j := InputEventJoypadMotion.new()
		j.axis = d[1]
		j.axis_value = d[2]
		InputMap.action_add_event(a, j)
	for a: String in BOTONES:
		var d: Array = BOTONES[a]
		_accion(a, d[0], 0.5)
		var b := InputEventJoypadButton.new()
		b.button_index = d[1]
		InputMap.action_add_event(a, b)

static func _accion(a: String, teclas: Array, zona: float) -> void:
	if InputMap.has_action(a):
		InputMap.erase_action(a)
	InputMap.add_action(a, zona)
	for k: Key in teclas:
		var e := InputEventKey.new()
		e.physical_keycode = k
		InputMap.action_add_event(a, e)

func _ready() -> void:
	layer = 4
	tactil = DisplayServer.is_touchscreen_available() or "--tactil" in OS.get_cmdline_user_args()
	if not tactil:
		return
	palanca = VirtualJoystick.new()
	palanca.joystick_mode = VirtualJoystick.JOYSTICK_DYNAMIC
	palanca.visibility_mode = VirtualJoystick.VISIBILITY_WHEN_TOUCHED
	palanca.joystick_size = 190.0
	palanca.tip_size = 78.0
	palanca.deadzone_ratio = 0.12
	palanca.action_left = "mover_izq"
	palanca.action_right = "mover_der"
	palanca.action_up = "mover_arriba"
	palanca.action_down = "mover_abajo"
	for n: String in ["normal_joystick", "pressed_joystick"]:
		palanca.add_theme_stylebox_override(n, _circulo(190, Color(1, 1, 1, 0.25), 0.55))
	for n: String in ["normal_tip", "pressed_tip"]:
		palanca.add_theme_stylebox_override(n, _circulo(78, Color("6f8f45", 0.6), 0.8))
	palanca.anchor_right = 0.55
	palanca.anchor_top = 0.15
	palanca.anchor_bottom = 1.0
	add_child(palanca)
	_boton("agenda", "Agenda", Vector2(125, 305))
	_boton("camara", "Vista", Vector2(125, 412))
	b_tomar = _boton("tomar", "Tomar", Vector2(125, 520), 1.15)
	_boton("atacar", "Pintar", Vector2(135, 636), 1.35)
	_boton("rodar", "Rodar", Vector2(272, 652), 1.1)
	_boton("remolino", "Giro", Vector2(252, 540))
	get_viewport().size_changed.connect(_ubicar)
	_ubicar()

func _circulo(tam: int, relleno: Color, linea: float) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = relleno
	s.set_corner_radius_all(tam)
	s.corner_detail = 16
	s.set_border_width_all(3)
	s.border_color = Color(INK, linea)
	return s

func _boton(accion: String, texto: String, margen: Vector2, escala := 1.0) -> TouchScreenButton:
	var b := TouchScreenButton.new()
	var c := CircleShape2D.new()
	c.radius = 52.0
	b.shape = c
	b.shape_visible = false
	b.action = accion
	add_child(b)
	var p := Panel.new()
	p.size = Vector2(88, 88)
	p.position = -p.size * 0.5
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_theme_stylebox_override("panel", _circulo(88, Color("f5f1e8", 0.8), 0.7))
	b.add_child(p)
	var l := Label.new()
	l.text = texto
	l.set_anchors_preset(Control.PRESET_FULL_RECT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	l.add_theme_color_override("font_color", INK)
	l.add_theme_font_override("font", load("res://fonts/Caveat.ttf"))
	l.add_theme_font_size_override("font_size", 27)
	p.add_child(l)
	b.scale = Vector2.ONE * escala
	botones.append([b, margen])
	return b

func _input(e: InputEvent) -> void:
	if e is InputEventJoypadButton or e is InputEventJoypadMotion and absf(e.axis_value) > 0.5:
		con_mando = true
	elif e is InputEventKey or e is InputEventMouseButton:
		con_mando = false

# hay algo que tomar o usar al lado de Malva
func hay_algo(v: String) -> void:
	verbo = v
	if b_tomar != null and v != "":
		(b_tomar.get_child(0).get_child(0) as Label).text = v

func _ubicar() -> void:
	var w := get_viewport().get_visible_rect().size.x
	for b: Array in botones:
		b[0].position = Vector2(w - b[1].x, b[1].y)

# Solo se ve durante el juego (no en el menu); con la agenda abierta queda el boton para cerrarla
func mostrar(jugando: bool, agenda_abierta: bool) -> void:
	visible = jugando
	if palanca != null:
		palanca.visible = jugando and not agenda_abierta
		botones[0][0].visible = not sin_agenda
		botones[1][0].visible = not agenda_abierta
		b_tomar.visible = verbo != "" and not agenda_abierta
		botones[3][0].visible = con_pincel and not agenda_abierta
		botones[4][0].visible = con_pincel and not agenda_abierta
		botones[5][0].visible = con_giro and not agenda_abierta

# Direccion con fuerza de 0 a 1 (la palanca y el mando son graduales)
func direccion() -> Vector2:
	return Input.get_vector("mover_izq", "mover_der", "mover_arriba", "mover_abajo")

func corriendo() -> bool:
	return Input.is_action_pressed("correr") or (tactil and palanca.visible and direccion().length() > 0.92)
