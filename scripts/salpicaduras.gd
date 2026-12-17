extends Node2D
# Goteo de acuarela sobre la pantalla del menu: cada tanto cae UNA gota morada transparente,
# revienta suave, chorrea despacio y se destine. Tambien cae una donde se toque el fondo.

const MORADOS := [Color("7a35c0"), Color("a968e8"), Color("b23fc0"), Color("5a3bb0"), Color("9450dd"), Color("8b2f94")]
const CADA := Vector2(4.5, 8.0)      # segundos entre gota y gota
const REPITE := 0.35                 # a veces cae otra encima, un poco despues, de otro morado
const FUERZA := 1.0                  # 1 = normal; menos = mas transparente
const MAX_VIVAS := 7
# lugares en el dibujo de 1280x720 (x, y, tamano): alrededor del titulo, los botones y Malva, no encima
const LUGARES := [[612, 118, 92], [760, 66, 80], [900, 84, 96], [1226, 60, 96], [690, 226, 84], [560, 60, 74],
	[930, 660, 84], [600, 560, 88], [0, 330, 84], [640, 330, 72]]

var sonido: AudioStreamPlayer
var noise: Texture2D
var corre := Vector2.ZERO       # donde esta la escena en pantallas mas anchas o altas
var espera := 3.2               # la primera cae cuando termina la entrada
var vuelan: Array = []          # gotas que vienen hacia la pantalla
var gotitas: Array = []
var vivas: Array = []
var ultimos: Array = []
var formas: Array = []
var shader: Shader
var color_i := 0

func _ready() -> void:
	shader = load("res://shaders/salpicadura.gdshader")
	color_i = randi() % MORADOS.size()
	for i in 4:
		formas.append(load("res://textures/menu/salpica_%d.png" % i))

func gotear(donde: Vector2, r: float, demora := 0.0) -> void:
	color_i = (color_i + randi_range(1, MORADOS.size() - 1)) % MORADOS.size()
	vuelan.append({"a": donde, "de": donde + Vector2(randf_range(-50, 50), -230), "r": r, "c": MORADOS[color_i], "t": -demora / 0.6})

func _process(delta: float) -> void:
	espera -= delta
	if espera <= 0.0:
		espera = randf_range(CADA.x, CADA.y)
		var i := randi() % LUGARES.size()
		while i in ultimos:
			i = (i + 1) % LUGARES.size()
		ultimos.append(i)
		if ultimos.size() > 5:
			ultimos.pop_front()
		var l: Array = LUGARES[i]
		# la de la orilla izquierda va pegada al borde de la pantalla
		var p := Vector2(l[0], l[1]) + (Vector2(0, corre.y) if l[0] < 100 else corre) + Vector2(randf_range(-14, 14), randf_range(-10, 10))
		var r: float = l[2] * randf_range(0.85, 1.15)
		gotear(p, r)
		if randf() < REPITE:
			gotear(p + Vector2.from_angle(randf() * TAU) * r * 0.75, r * randf_range(0.5, 0.7), randf_range(1.2, 2.2))
	for k in range(vuelan.size() - 1, -1, -1):
		var g: Dictionary = vuelan[k]
		g.t += delta / 0.6
		if g.t >= 1.0:
			_reventar(g.a, g.r, g.c)
			vuelan.remove_at(k)
	for k in range(gotitas.size() - 1, -1, -1):
		var d: Dictionary = gotitas[k]
		d.v.y += 900.0 * delta
		d.p += d.v * delta
		d.vida -= delta
		if d.vida <= 0.0:
			gotitas.remove_at(k)
	queue_redraw()

func _reventar(p: Vector2, r: float, c: Color) -> void:
	if vivas.size() >= MAX_VIVAS:
		_secar(vivas.pop_front(), 0.8)
	var m := ColorRect.new()
	m.size = Vector2(2.0, 3.2) * r
	m.pivot_offset = Vector2(r, r)
	m.position = p - m.pivot_offset
	m.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var mat := ShaderMaterial.new()
	mat.shader = shader
	mat.set_shader_parameter("forma", formas[randi() % formas.size()])
	mat.set_shader_parameter("noise_tex", noise)
	mat.set_shader_parameter("pintura", c)
	mat.set_shader_parameter("oscuro", c.darkened(0.42))
	mat.set_shader_parameter("giro", randf() * TAU)
	mat.set_shader_parameter("fuerza", FUERZA)
	mat.set_shader_parameter("azar", Vector2(randf(), randf()))
	# de uno a tres chorros, y bajan uno despues del otro
	var ch: Array[Vector4] = [Vector4.ZERO, Vector4.ZERO, Vector4.ZERO, Vector4.ZERO]
	var orden := [-0.28, 0.0, 0.27]
	orden.shuffle()
	for i in randi_range(1, 3):
		ch[i] = Vector4(orden[i] + randf_range(-0.06, 0.06), randf_range(0.75, 1.9) * (1.0 - 0.18 * i), randf_range(0.045, 0.075), 0.26 * i)
	mat.set_shader_parameter("chorros", ch)
	m.material = mat
	add_child(m)
	vivas.append(m)
	m.scale = Vector2(0.3, 0.3)
	var tw := m.create_tween()
	tw.tween_property(m, "scale", Vector2.ONE, 0.5).set_trans(Tween.TRANS_QUART).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_method(func(v: float) -> void: mat.set_shader_parameter("baja", v), 0.0, 1.0, 7.0).set_delay(0.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_callback(_secar.bind(m, 3.5))
	for i in randi_range(3, 5):
		var a := randf_range(-PI, 0.1 * PI)
		gotitas.append({"p": p + Vector2.from_angle(a) * r * 0.3, "v": Vector2.from_angle(a) * randf_range(110, 300), "r": randf_range(2.5, 5.5), "c": c, "vida": 1.1})
	if sonido:
		sonido.pitch_scale = randf_range(0.65, 0.95)
		sonido.play()

func _secar(m: ColorRect, dura: float) -> void:
	if not is_instance_valid(m) or m.has_meta("seca"):
		return
	m.set_meta("seca", true)
	vivas.erase(m)
	var tw := m.create_tween()
	tw.tween_method(func(v: float) -> void: (m.material as ShaderMaterial).set_shader_parameter("seca", v), 0.0, 1.0, dura)
	tw.tween_callback(m.queue_free)

func _draw() -> void:
	for g: Dictionary in vuelan:
		if g.t > 0.0:
			# crece mientras se acerca a la pantalla
			var k: float = g.t * g.t
			_gota(g.de.lerp(g.a, k), 3.0 + g.r * 0.17 * g.t, Vector2.DOWN, 0.9 - 0.4 * g.t, g.c, clampf(g.t * 5.0, 0.0, 1.0))
	for d: Dictionary in gotitas:
		var v: Vector2 = d.v
		_gota(d.p, d.r, v.normalized(), clampf(v.length() / 700.0, 0.0, 1.0), d.c, clampf(d.vida * 2.0, 0.0, 1.0))

# gota transparente con la orilla mas cargada, estirada hacia atras segun la velocidad
func _gota(p: Vector2, r: float, dir: Vector2, estira: float, c: Color, a: float) -> void:
	var lado := dir.orthogonal()
	var pts := PackedVector2Array()
	for i in 15:      # media vuelta por delante y la punta atras
		var q := -PI * 0.5 + PI * i / 14.0
		pts.append(p + dir * cos(q) * r + lado * sin(q) * r)
	pts.append(p - dir * r * (1.05 + estira * 1.9))
	draw_colored_polygon(pts, Color(c, 0.40 * a * FUERZA))
	pts.append(pts[0])
	draw_polyline(pts, Color(c.darkened(0.4), 0.55 * a * FUERZA), 1.0 + r * 0.07, true)
	draw_circle(p + Vector2(-0.3, -0.3) * r, r * 0.2, Color(1, 1, 1, 0.55 * a), true, -1.0, true)
