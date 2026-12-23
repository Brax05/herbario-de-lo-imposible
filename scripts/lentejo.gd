extends RefCounted
# Lentejo: sobre la estela de la primera ruina hasta que Malva lo saca de la lluvia; despues va en su hombro derecho.
# Lectura cercana: si ella se queda quieta un segundo, marca con circulos lo que se puede recolectar cerca.

const ALTO := 0.50
const RADIO := 9.0                # metros que alcanza a leer
const RADIO_LLUVIA := 4.5
# hombro derecho en la celda de 224 x 384, por direccion: x, y, si mira a la derecha, si queda detras de ella
const HOMBRO := [[80, 148, 0, 0], [92, 149, 1, 0], [96, 150, 1, 0], [142, 150, 1, 0], [146, 150, 1, 0], [126, 149, 0, 0], [118, 147, 0, 1], [92, 145, 0, 1]]
# cuanto baja y se corre el hombro al final de cada gesto (mirando a la derecha)
const GESTO := {"agachar": [28, 62], "beber": [22, 66], "sentar": [-22, 74], "calentar": [-20, 76], "apoyar": [6, 4], "despertar": [-22, 74],
	"arrodillarse": [15, 75], "frotar": [15, 75], "soplar": [26, 86], "prende": [-28, 79], "levantarse": [-28, 78]}

var main: Node
var donde := "no"                 # no, estela, hombro
var mi: MeshInstance3D
var mat: ShaderMaterial
var t := 0.0
var quieta_t := 0.0
var marcas: Array = []
var marca_a := 0.0
var pos := Vector2.ZERO           # donde va ahora, en pixeles de la celda (con retraso)
var vel := Vector2.ZERO
var gesto_t := 3.0
var cuadro := 0
var ani: Animado
var mira_der := false
var metido := false               # en las salinas no sale de su concha ni lee

func _init(m: Node) -> void:
	main = m
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/character_sprite.gdshader")
	mat.set_shader_parameter("tex", main._tex("lentejo"))
	mat.set_shader_parameter("noise_tex", main.noise_tex)
	mat.set_shader_parameter("hair_top", 0.0)
	mat.set_shader_parameter("cloth_from", 2.0)
	mat.set_shader_parameter("frames", 4.0)
	mat.set_shader_parameter("rows", 1.0)
	ani = Animado.new(mat)

func poner(d: String) -> void:
	if d == donde:
		return
	donde = d
	if mi != null:
		mi.queue_free()
		mi = null
	match d:
		"estela":
			mi = main._upright(main, main.RUIN_POS + Vector3(0.42, 0, 0.08), Vector2(0.95, 0.95), mat, 3.56)
			mi.sorting_offset = 3.0
			mira_der = false
		"hombro":
			mi = main._upright(main.player, Vector3.ZERO, Vector2(ALTO, ALTO), mat)
			pos = Vector2.ZERO

func mover(delta: float) -> void:
	if mi == null:
		return
	t += delta
	gesto_t -= delta
	var llueve: bool = main.cielo.lluvia > 0.4
	if gesto_t <= 0.0:
		cuadro = 1 if cuadro == 0 and not llueve else 0
		gesto_t = 0.5 if cuadro == 1 else randf_range(3.0, 7.0)
	var c := 2 if metido else 3 if marca_a > 0.5 and not llueve else 2 if llueve and fmod(t, 5.0) < 3.6 else cuadro
	ani.poner(main._tex("lentejo"), 4, 1, c, -1, 0.0, mira_der, "q%d" % c, 0.16)
	ani.mover(delta)
	if donde != "hombro":
		return
	_al_hombro(delta)
	_leer(delta)

func _al_hombro(delta: float) -> void:
	var g: String = main.gestos.actual()
	# en la voltereta se mete en la concha y no se ve
	mi.visible = main.combate.accion != "rueda" and g != "dormir" and not (g == "despertar" and main.anim_prev.f < 5.0)
	var h: Array = HOMBRO[0 if main.anim_state == "libreta" or g == "hablar" else main.anim_row]
	var meta := Vector2(h[0], h[1])
	var derecha: bool = h[2] == 1
	var detras: bool = h[3] == 1
	if main.anim_state == "combate" and not main.combate.poses.is_empty():
		var q: Array = main.combate.pose()
		meta = Vector2(q[4], q[5] - 8.0)
		derecha = main.anim_prev.e < 0.5
		detras = not derecha
		if not derecha:
			meta.x = 224.0 - meta.x
	elif main.anim_state in ["gestos", "dormir", "fuego"] and GESTO.has(g):
		var k: float = clampf(main.anim_prev.f / 7.0, 0.0, 1.0) if g not in ["beber", "calentar", "frotar", "soplar", "prende"] else 1.0
		if g == "levantarse":
			k = 1.0 - k
		var izq: bool = main.gestos.izquierda
		h = HOMBRO[2]
		meta = Vector2(h[0] + GESTO[g][0] * k, h[1] + GESTO[g][1] * k)
		derecha = true
		detras = false
		if izq:
			meta.x = 224.0 - meta.x
			derecha = false
			detras = true
	# va con el cuerpo, y llega un poco tarde
	meta += main.corrida(main.ANIM_FEET - meta.y)
	if pos == Vector2.ZERO:
		pos = meta
	vel += ((meta - pos) * 420.0 - vel * 34.0) * minf(delta, 0.03)
	pos += vel * minf(delta, 0.03)
	if pos.distance_to(meta) > 26.0:
		pos = pos.lerp(meta, 0.4)
	var m: float = main.MALVA_SCALE / main.ANIM_PX_PER_M
	var pr := deg_to_rad(main.UPRIGHT_PITCH)
	var arriba := Vector3(0, cos(pr), -sin(pr))
	var camara := Vector3(0, sin(pr), cos(pr))
	mi.position = Vector3((pos.x - 112.0) * m, 0, 0) + arriba * ((main.ANIM_FEET - pos.y) * m + ALTO * 0.42) + Vector3(0, 0, 0.05) + camara * (-0.03 if detras else 0.05)
	mi.sorting_offset = -1.0 if detras else 1.0
	mira_der = derecha

func _leer(delta: float) -> void:
	var lee: bool = not metido and not main.in_menu and not main.en_escena and not main.agenda.is_open and main.vel.length() < 0.05
	quieta_t = quieta_t + delta if lee else 0.0
	if quieta_t > 1.0:
		if marca_a <= 0.0 or fmod(quieta_t, 0.5) < delta:
			_buscar()
		marca_a = move_toward(marca_a, 1.0, delta * 2.2)
	else:
		marca_a = move_toward(marca_a, 0.0, delta * 4.0)
	if main.cielo.lluvia > 0.4 and quieta_t > 1.2:
		main.historia.una_vez("lentejo_empanado")

func _radio() -> float:
	return (RADIO_LLUVIA if main.cielo.lluvia > 0.4 else RADIO) * (1.45 if main.habilidades.tiene("lectura_larga") else 1.0)

func _buscar() -> void:
	marcas.clear()
	var yo: Vector3 = main.player.position
	var r := _radio()
	for f: Dictionary in main.recoleccion.a_la_vista():
		var d: float = f.p.distance_to(yo)
		if d < r and not main.recoleccion.agotada(f) and (f.mat != "fibra" or d < 3.0):
			marcas.append([d, f])
	marcas.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	marcas = marcas.slice(0, 12)

# circulos de tinta a mano alzada; de cerca con el dibujo del material, de lejos borrosos
func dibujar(capa: Control) -> void:
	if marca_a <= 0.01 or donde != "hombro":
		return
	var r := _radio()
	for m: Array in marcas:
		var f: Dictionary = m[1]
		var entra := clampf(marca_a * 2.2 - m[0] / r, 0.0, 1.0)
		if entra <= 0.0:
			continue
		var q: Vector2 = main.camera.unproject_position(f.p + Vector3(0, 0, -minf(f.alto, 2.4) * 0.40))
		var rad := clampf(15.0 + f.alto * 9.0, 18.0, 40.0)
		var nitido := clampf(1.35 - m[0] / r, 0.25, 1.0)
		var pts := PackedVector2Array()
		for i in int(30 * entra) + 2:
			var a: float = TAU * i / 27.0 - 1.3 + m[0]
			pts.append(q + Vector2(cos(a), sin(a) * 0.86) * (rad + sin(a * 3.0 + m[0]) * 1.6 + i * 0.12))
		capa.draw_polyline(pts, Color(Color("f5f1e8"), 0.7 * nitido * entra), lerpf(9.0, 6.5, nitido), true)
		capa.draw_polyline(pts, Color(Color("2f7f78"), 0.85 * nitido * entra), lerpf(6.0, 2.6, nitido), true)
		if nitido > 0.55:
			capa.draw_texture_rect(Bolso.dibujo(f.mat), Rect2(q + Vector2(rad * 0.62, -rad * 1.25), Vector2(28, 28)), false, Color(1, 1, 1, entra * nitido))
