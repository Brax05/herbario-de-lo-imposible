extends Node
# La hora, la noche y el clima. Un dia completo dura DIA_S + NOCHE_S; "hora" va de 0 (amanece) a 1 (vuelve a amanecer).
# De dia y despejado no dibuja nada. La noche es una aguada que multiplica (shaders/noche.gdshader) con claros de luz;
# la lluvia y la niebla van en shaders/clima.gdshader.

const DIA_S := 720.0
const NOCHE_S := 240.0
const VUELTA := DIA_S + NOCHE_S
const ATARDECE := 0.66             # empieza a bajar el sol
const ANOCHECE := 0.765            # ya es de noche
const ACLARA := 0.955
const CLIMAS := {                  # lluvia, niebla, viento, peso, segundos
	"despejado": [0.0, 0.0, 1.0, 5.0, 170.0],
	"viento": [0.0, 0.0, 2.3, 2.0, 80.0],
	"lluvia": [1.0, 0.0, 1.6, 1.6, 95.0],
	"niebla": [0.0, 0.85, 0.5, 1.2, 85.0],
}
const MAX_LUCES := 14

var main: Node
var hora := 0.06
var dias := 0
var clima := "despejado"
var clima_t := 150.0              # cuanto le queda
var pesos := {}                   # cuanto pesa cada clima en esta region (scripts/regiones.gd)
var fijo := false                 # la historia manda: no cambia solo
var lluvia := 0.0
var niebla := 0.0
var viento := 1.0
var noche := 0.0                  # 0 dia, 1 noche
var durmiendo := false

var capa: CanvasLayer
var r_noche: TextureRect
var r_clima: ColorRect
var bichos: Control
var m_noche: ShaderMaterial
var m_clima: ShaderMaterial
var ondas: CPUParticles3D
var luces: Array = []             # {n: Node3D, r, f}
var luces_t := 0.0
var rafaga_t := 0.0
var mojado_t := 0.0
var sonidos := {}
var luciernagas: Array = []
var brillo: Texture2D

func preparar(m: Node) -> void:
	main = m
	capa = CanvasLayer.new()
	capa.layer = 2
	main.add_child(capa)
	r_clima = _hoja("res://shaders/clima.gdshader")
	_hacer_noche()
	m_clima = r_clima.material
	m_clima.set_shader_parameter("lluvia_tex", load("res://textures/clima/lluvia.png"))
	for q: ShaderMaterial in [m_clima, m_noche]:
		q.set_shader_parameter("noise_tex", main.noise_tex)
	bichos = Control.new()
	bichos.set_anchors_preset(Control.PRESET_FULL_RECT)
	bichos.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var suma := CanvasItemMaterial.new()
	suma.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	bichos.material = suma
	bichos.draw.connect(_dibujar_bichos)
	capa.add_child(bichos)
	brillo = main._tex("suave")
	for i in 16:
		luciernagas.append({"h": Vector3(randf_range(-11, 11), 0, randf_range(-8, 7)), "f": randf() * TAU, "v": randf_range(0.6, 1.2)})
	_hacer_ondas()
	for q: Array in [["lluvia", -60.0], ["grillos", -60.0]]:
		sonidos[q[0]] = main.cielo_bucle(q[0])

# la aguada de noche es toda blanda: se calcula en chico (ACHICA) y se estira sobre la pantalla
const ACHICA := 5
var vp_noche: SubViewport
func _hacer_noche() -> void:
	vp_noche = SubViewport.new()
	vp_noche.disable_3d = true
	vp_noche.render_target_update_mode = SubViewport.UPDATE_DISABLED
	main.add_child(vp_noche)
	var c := ColorRect.new()
	c.set_anchors_preset(Control.PRESET_FULL_RECT)
	m_noche = ShaderMaterial.new()
	m_noche.shader = load("res://shaders/noche.gdshader")
	c.material = m_noche
	vp_noche.add_child(c)
	r_noche = TextureRect.new()
	r_noche.texture = vp_noche.get_texture()
	r_noche.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r_noche.set_anchors_preset(Control.PRESET_FULL_RECT)
	r_noche.mouse_filter = Control.MOUSE_FILTER_IGNORE
	r_noche.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var mul := CanvasItemMaterial.new()
	mul.blend_mode = CanvasItemMaterial.BLEND_MODE_MUL
	r_noche.material = mul
	r_noche.visible = false
	capa.add_child(r_noche)

func _hoja(shader: String) -> ColorRect:
	var r := ColorRect.new()
	r.set_anchors_preset(Control.PRESET_FULL_RECT)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load(shader)
	r.material = m
	r.visible = false
	capa.add_child(r)
	return r

# ondas de las gotas en el suelo
func _hacer_ondas() -> void:
	ondas = CPUParticles3D.new()
	ondas.amount = 46
	ondas.lifetime = 0.55
	ondas.local_coords = false
	ondas.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	ondas.emission_box_extents = Vector3(12, 0.0, 8)
	ondas.gravity = Vector3.ZERO
	ondas.initial_velocity_max = 0.0
	ondas.scale_amount_min = 0.5
	ondas.scale_amount_max = 1.0
	var c := Curve.new()
	c.add_point(Vector2(0, 0.15))
	c.add_point(Vector2(1, 1.0))
	ondas.scale_amount_curve = c
	var g := Gradient.new()
	g.set_color(0, Color(0.32, 0.40, 0.52, 0.75))
	g.set_color(1, Color(0.32, 0.40, 0.52, 0.0))
	ondas.color_ramp = g
	var p := PlaneMesh.new()
	p.size = Vector2(0.62, 0.62)
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.vertex_color_use_as_albedo = true
	m.albedo_texture = load("res://textures/clima/onda.png")
	p.material = m
	ondas.mesh = p
	ondas.emitting = false
	main.add_child(ondas)

# ---------- la hora ----------
func es_noche() -> bool:
	return noche > 0.55

func se_puede_dormir() -> bool:
	return hora > ATARDECE + 0.04 or hora < 0.01

func _noche_en(h: float) -> float:
	return smoothstep(ATARDECE + 0.03, ANOCHECE, h) * (1.0 - smoothstep(ACLARA, 0.998, h))

func _tinte() -> Vector3:
	var ocaso := smoothstep(ATARDECE - 0.06, ATARDECE + 0.04, hora) * (1.0 - smoothstep(ATARDECE + 0.05, ANOCHECE, hora))
	var alba := smoothstep(ACLARA, 0.99, hora) if hora > 0.5 else 1.0 - smoothstep(0.0, 0.05, hora)
	var t := Vector3.ONE.lerp(Vector3(1.0, 0.83, 0.66), ocaso)
	t = t.lerp(Vector3(1.0, 0.90, 0.87), alba * (1.0 - noche))
	t = t.lerp(Vector3(0.29, 0.35, 0.62), noche)
	return t * Vector3.ONE.lerp(Vector3(0.80, 0.86, 0.91), lluvia)

func poner_hora(h: float) -> void:
	hora = fposmod(h, 1.0)

# ---------- el clima ----------
# de: cuantos segundos dura; 0 = hasta que la historia diga otra cosa
func cambiar(c: String, de := -1.0) -> void:
	clima = c
	fijo = de == 0.0
	clima_t = de if de > 0.0 else CLIMAS[c][4] * randf_range(0.7, 1.35)

func _sortear() -> void:
	if clima != "despejado":
		cambiar("despejado")
		return
	var total := 0.0
	for c: String in CLIMAS:
		total += CLIMAS[c][3] * pesos.get(c, 1.0)
	var r := randf() * total
	for c: String in CLIMAS:
		r -= CLIMAS[c][3] * pesos.get(c, 1.0)
		if r <= 0.0:
			cambiar(c)
			return

func avanzar(delta: float, pausado: bool) -> void:
	if not pausado and not durmiendo:
		hora += delta / VUELTA
		if hora >= 1.0:
			hora -= 1.0
			dias += 1
		if not fijo:
			clima_t -= delta
			if clima_t <= 0.0:
				_sortear()
	var c: Array = CLIMAS[clima]
	lluvia = move_toward(lluvia, c[0], delta * 0.14)
	niebla = move_toward(niebla, c[1], delta * 0.09)
	viento = move_toward(viento, c[2], delta * 0.25)
	aplicar(delta)

# de golpe, sin transicion (al cargar y al despertar)
func ya() -> void:
	var c: Array = CLIMAS[clima]
	lluvia = c[0]
	niebla = c[1]
	viento = c[2]
	aplicar(0.0)

func aplicar(delta: float) -> void:
	noche = _noche_en(hora)
	var tinte := _tinte()
	var pant := main.get_viewport().get_visible_rect().size as Vector2
	var asp := pant.x / pant.y
	# cuanto se movio el papel, para que las manchas no vayan pegadas a la pantalla
	var alto: float = 2.0 * main.cam_lejos.y * tan(deg_to_rad(main.camera.fov * 0.5))
	var corre := Vector2(main.camera.position.x, main.camera.position.z * 0.82) / alto
	r_noche.visible = tinte.distance_to(Vector3.ONE) > 0.01
	vp_noche.render_target_update_mode = SubViewport.UPDATE_ALWAYS if r_noche.visible else SubViewport.UPDATE_DISABLED
	if r_noche.visible:
		var chico := Vector2i(main.get_tree().root.size) / ACHICA
		if vp_noche.size != chico and chico.x > 8 and chico.y > 8:
			vp_noche.size = chico
		m_noche.set_shader_parameter("tinte", tinte)
		m_noche.set_shader_parameter("aspecto", asp)
		m_noche.set_shader_parameter("corre", corre)
		_poner_luces(delta, pant, alto)
	r_clima.visible = lluvia > 0.01 or niebla > 0.01
	if r_clima.visible:
		m_clima.set_shader_parameter("lluvia", lluvia)
		m_clima.set_shader_parameter("niebla", niebla)
		m_clima.set_shader_parameter("noche", noche)
		m_clima.set_shader_parameter("aspecto", asp)
		m_clima.set_shader_parameter("corre", corre)
		m_clima.set_shader_parameter("sesgo", 0.10 + viento * 0.10)
	ondas.emitting = lluvia > 0.25
	ondas.position = main.player.position + Vector3(0, 0.05, -1.0)
	RenderingServer.global_shader_parameter_set("viento", viento)
	# sombras: largas con el sol bajo, casi nada de noche o nublado
	var bajo := maxf(smoothstep(0.50, ATARDECE + 0.06, hora) if hora < 0.9 else 0.0, 1.0 - smoothstep(0.0, 0.10, hora))
	RenderingServer.global_shader_parameter_set("sol", Vector2(1.0 + bajo * 0.8, (1.0 - noche * 0.75) * (1.0 - lluvia * 0.5) * (1.0 - niebla * 0.4)))
	_sonar(delta)
	if viento > 1.7 and not main.in_menu:
		rafaga_t -= delta
		if rafaga_t <= 0.0:
			rafaga_t = randf_range(0.5, 1.3)
			main.fisica.hoja_al_viento(main.player.position + Vector3(-10.0, randf_range(0.8, 2.6), randf_range(-5.0, 5.0)), viento)
	if noche > 0.3 or bichos.visible:
		bichos.visible = noche > 0.3 and lluvia < 0.5
		bichos.queue_redraw()

func _sonar(delta: float) -> void:
	for q: Array in [["lluvia", lluvia * 0.55], ["grillos", noche * (1.0 - lluvia) * 0.30]]:
		var ap: AudioStreamPlayer = sonidos[q[0]]
		var v: float = q[1] if not main.in_menu else 0.0
		if v > 0.01 and not ap.playing:
			ap.play()
		elif v <= 0.01 and ap.playing:
			ap.stop()
		if ap.playing:
			ap.volume_db = linear_to_db(maxf(v, 0.001))

# ---------- luces ----------
# las cosas que alumbran estan en el grupo "luz_noche" (radio, fuerza) y las plantas en "luz_planta"
func _poner_luces(delta: float, pant: Vector2, alto: float) -> void:
	var datos: Array[Vector4] = []
	if noche > 0.02 or lluvia > 0.2:
		luces_t -= delta
		if luces_t <= 0.0:
			luces_t = 0.3
			_buscar_luces()
		var t := Time.get_ticks_msec() * 0.001
		var yo: Vector3 = main.player.position
		var con_farol: bool = main.bolso.hecho.has("farol")
		datos.append(_luz(yo + Vector3(0, 0.9, 0), (5.2 + 0.08 * sin(t * 3.1)) if con_farol else 2.7, (0.95 if con_farol else 0.34) * noche, pant, alto))
		for l: Dictionary in luces:
			if not is_instance_valid(l.n) or not (l.n as Node3D).is_visible_in_tree():
				continue
			var tiembla := 1.0 + (0.035 * sin(t * 7.3) + 0.025 * sin(t * 11.9) if l.f > 0.0 else 0.03 * sin(t * 1.8 + l.n.global_position.x))
			datos.append(_luz(l.n.global_position, l.r * tiembla, l.f * maxf(noche, lluvia * 0.4), pant, alto))
	m_noche.set_shader_parameter("cuantas", datos.size())
	while datos.size() < MAX_LUCES:
		datos.append(Vector4(0, 0, 1, 0))
	m_noche.set_shader_parameter("luces", datos)

func _luz(p: Vector3, r: float, f: float, pant: Vector2, alto: float) -> Vector4:
	var q: Vector2 = main.camera.unproject_position(p)
	return Vector4(q.x / pant.x, q.y / pant.y, r / alto, f)

func _buscar_luces() -> void:
	luces.clear()
	var yo: Vector3 = main.player.position
	var l: Array = []
	for g: String in ["luz_noche", "luz_planta"]:
		for n: Node3D in main.get_tree().get_nodes_in_group(g):
			var d := n.global_position.distance_to(yo)
			if d < 19.0:
				var calida := g == "luz_noche"
				l.append({"n": n, "d": d - (8.0 if calida else 0.0), "r": n.get_meta("radio", 2.2), "f": n.get_meta("fuerza", 0.8) if calida else -0.8 * n.get_meta("fuerza", 0.8)})
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.d < b.d)
	luces = l.slice(0, MAX_LUCES - 1)

# ---------- luciernagas ----------
func _dibujar_bichos() -> void:
	var t := Time.get_ticks_msec() * 0.001
	var yo: Vector3 = main.player.position
	for b: Dictionary in luciernagas:
		var h: Vector3 = b.h
		h.x = yo.x + fposmod(h.x - yo.x + 12.0, 24.0) - 12.0
		h.z = yo.z + fposmod(h.z - yo.z + 9.0, 18.0) - 10.0
		var p := h + Vector3(sin(t * b.v + b.f) * 1.4, 0.8 + 0.5 * sin(t * b.v * 1.3 + b.f), cos(t * b.v * 0.8 + b.f) * 1.1)
		var a := smoothstep(0.1, 0.9, sin(t * b.v * 1.9 + b.f * 3.0) * 0.5 + 0.5) * noche * (1.0 - lluvia)
		var q: Vector2 = main.camera.unproject_position(p)
		bichos.draw_texture_rect(brillo, Rect2(q - Vector2(17, 17), Vector2(34, 34)), false, Color(0.78, 0.80, 0.30, a * 0.55))
		bichos.draw_texture_rect(brillo, Rect2(q - Vector2(5, 5), Vector2(10, 10)), false, Color(1.0, 0.98, 0.70, a))

# ---------- dormir ----------
# fin: lo que sigue al despertar
func dormir(fin := Callable()) -> void:
	if durmiendo:
		return
	durmiendo = true
	main.gestos.hacer(main.gestos.DORMIRSE)
	await get_tree().create_timer(2.2).timeout
	await main.fundir(1.0, 1.1, Color("20223a"))
	if hora > 0.5:
		dias += 1
	hora = 0.02
	cambiar("despejado", 160.0)
	ya()
	main.necesidades.dormir()
	await get_tree().create_timer(0.9).timeout
	main.gestos.hacer(main.gestos.DORMIDA)
	await main.fundir(0.0, 1.5)
	main.gestos.hacer(main.gestos.DESPERTAR, Vector3.INF, true, func() -> void:
		durmiendo = false
		main.partida.pronto()
		if fin.is_valid():
			fin.call())

# ---------- guardado ----------
func estado() -> Dictionary:
	return {"hora": snappedf(hora, 0.0001), "dias": dias, "clima": clima, "fijo": fijo, "queda": snappedf(clima_t, 0.1)}

func poner_estado(d: Dictionary) -> void:
	hora = clampf(float(d.get("hora", 0.06)), 0.0, 0.9999)
	dias = int(d.get("dias", 0))
	clima = d.get("clima", "despejado") if CLIMAS.has(d.get("clima", "")) else "despejado"
	fijo = bool(d.get("fijo", false))
	clima_t = float(d.get("queda", 120.0))
	ya()
