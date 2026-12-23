extends Control
# La ficha de Malva, arriba a la izquierda: su cara, la vida y el aliento. Debajo van el hambre y la sed (scripts/necesidades.gd).
# Vida: una pincelada del pigmento de su pelo, con una marca por cada golpe que aguanta. Al recibir uno queda la mancha palida un momento.
# Aliento: un tallo que termina en una hoja. Se gasta al correr, rodar y golpear, y vuelve solo. Sus numeros estan en scripts/combate.gd.
# La cara cambia: tranquila, peleando, herida o sin aliento.

const CARA := Vector2(112, 112)
const VIDA_X := 98.0
const VIDA_Y := 14.0
const PUNTO := 40.0               # largo de la barra por cada golpe que aguanta
const ALTO_VIDA := 38.0
const ALIENTO_Y := 48.0
const ALTO_ALIENTO := 28.0
const LARGO_ALIENTO := 186.0
const MORADO := Color("7b4fa0")
const VERDE := Color("8a9a5b")
const OCRE := Color("c08a45")

var main: Node
var medallon: ColorRect
var b_vida: ColorRect
var b_aliento: ColorRect
var gota: TextureRect
var hoja: TextureRect
var vida_v := 1.0                 # lo que se ve, que llega un poco despues
var vida_antes := 1.0
var espera := 0.0                 # cuanto falta para que se seque la mancha palida
var aliento_v := 1.0
var ultima := -1.0
var brinca := 0.0                 # 1 al recibir un golpe
var brilla := 0.0                 # 1 al curarse
var gesto := ""
var gesto_t := 0.0
var cambia := 0.0
var entra := 0.0
var t := 0.0

func preparar(m: Node, ui: CanvasLayer) -> void:
	main = m
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	position = Vector2(14, 6)
	ui.add_child(self)
	b_aliento = _barra(VERDE, 1.5, 0.37)
	b_vida = _barra(MORADO, 2.0, 0.0)
	hoja = _pieza("hoja", 38.0, Vector2(0.10, 0.70))
	gota = _pieza("gota", 30.0, Vector2(0.5, 0.5))
	medallon = _tinta("res://shaders/medallon.gdshader")
	medallon.size = CARA
	medallon.pivot_offset = CARA * Vector2(0.5, 0.56)
	visible = false

func _tinta(sombra: String) -> ColorRect:
	var r := ColorRect.new()
	var sm := ShaderMaterial.new()
	sm.shader = load(sombra)
	sm.set_shader_parameter("noise_tex", main.noise_tex)
	r.material = sm
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(r)
	return r

func _barra(color: Color, linea: float, azar: float) -> ColorRect:
	var r := _tinta("res://shaders/barra.gdshader")
	for k: Array in [["color", color], ["linea", linea], ["azar", azar]]:
		r.material.set_shader_parameter(k[0], k[1])
	return r

func _pieza(n: String, lado: float, eje: Vector2) -> TextureRect:
	var r := TextureRect.new()
	var propia: Texture2D = main._art("hud_" + n)
	r.texture = Lugares.con_mipmaps(propia if propia != null else load("res://textures/ui/hud_%s.png" % n))
	r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.size = Vector2(lado, lado)
	r.pivot_offset = r.size * eje
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(r)
	return r

func _medir(r: ColorRect, p: Vector2, tam: Vector2) -> void:
	r.position = p
	if r.size != tam:
		r.size = tam
		r.material.set_shader_parameter("medida", tam)

# la cara que corresponde a como esta
func _que_cara() -> String:
	var c: RefCounted = main.combate
	if gesto_t > 0.0:
		return gesto
	if c.vida <= c.vida_max() * 0.4:
		return "susto"
	if c.sin_aliento or minf(main.necesidades.hambre, main.necesidades.sed) <= 0.02 and main.necesidades.visibles:
		return "duda"
	if c.pelea > 0.5:
		return "enojo"
	return "sonrisa"

# cambio de ropa: que se vuelva a pintar la cara
func otra_ropa() -> void:
	medallon.set_meta("cara", "")

func avanzar(delta: float, pausado: bool) -> void:
	var c: RefCounted = main.combate
	var se_ve: bool = main.necesidades.con_ficha and not main.in_menu and not main.agenda.is_open and not main.en_escena
	entra = move_toward(entra, 1.0 if se_ve else 0.0, delta * (2.2 if se_ve else 6.0))
	visible = entra > 0.0
	if not visible:
		ultima = c.vida
		return
	t += delta
	modulate.a = smoothstep(0.0, 1.0, entra)
	position.x = lerpf(-26.0, 14.0, 1.0 - pow(1.0 - entra, 3.0))
	# ---- vida ----
	var tope: float = c.vida_max()
	var k: float = c.vida / tope
	if ultima < 0.0:
		ultima = c.vida
		vida_v = k
		vida_antes = k
	if c.vida < ultima - 0.4:
		espera = 0.55
		brinca = 1.0
		gesto = "susto"
		gesto_t = 1.3
	elif c.vida > ultima + 0.4:
		brilla = 1.0
		gesto = "sonrisa"
		gesto_t = 1.4
	ultima = c.vida
	vida_v = lerpf(vida_v, k, 1.0 - exp(-14.0 * delta))
	espera -= delta
	if espera <= 0.0:
		vida_antes = maxf(vida_v, lerpf(vida_antes, vida_v, 1.0 - exp(-3.2 * delta)))
	brinca *= exp(-5.0 * delta)
	brilla *= exp(-3.2 * delta)
	gesto_t -= 0.0 if pausado else delta
	var tiembla := Vector2(sin(t * 61.0), sin(t * 47.0 + 1.0)) * 4.0 * brinca
	_medir(b_vida, Vector2(VIDA_X, VIDA_Y) + tiembla, Vector2(PUNTO * tope + 30.0, ALTO_VIDA))
	for q: Array in [["nivel", vida_v], ["antes", vida_antes], ["partes", tope], ["alerta", clampf((0.42 - k) / 0.42, 0.0, 1.0)], ["destello", maxf(brinca * 0.6, brilla)]]:
		b_vida.material.set_shader_parameter(q[0], q[1])
	_poner_punta(gota, b_vida, vida_v, 2.0)
	gota.rotation = 0.10 * sin(t * 1.7) + brinca * 0.5 * sin(t * 30.0)
	gota.scale = Vector2.ONE * (1.0 + 0.22 * brilla + (0.10 * sin(t * 6.0) if k < 0.42 else 0.0))
	# ---- aliento ----
	aliento_v = lerpf(aliento_v, c.aliento, 1.0 - exp(-16.0 * delta))
	_medir(b_aliento, Vector2(VIDA_X - 2.0, ALIENTO_Y), Vector2(LARGO_ALIENTO + 14.0, ALTO_ALIENTO))
	var seca: float = 1.0 if c.sin_aliento else 0.0
	b_aliento.material.set_shader_parameter("nivel", aliento_v)
	b_aliento.material.set_shader_parameter("antes", aliento_v)
	b_aliento.material.set_shader_parameter("alerta", maxf(seca * 0.7, c.niega))
	b_aliento.material.set_shader_parameter("color", VERDE.lerp(OCRE, maxf(seca, smoothstep(0.35, 0.10, aliento_v))))
	_poner_punta(hoja, b_aliento, aliento_v, -3.0)
	# la hoja se dobla con el gasto y cuelga marchita cuando se queda sin aliento
	var dobla: float = lerpf(0.10 * sin(t * 1.4), 1.15 + 0.05 * sin(t * 5.0), seca) + clampf((aliento_v - c.aliento) * 5.0, -0.3, 0.6)
	hoja.rotation = lerp_angle(hoja.rotation, dobla, 1.0 - exp(-9.0 * delta))
	hoja.modulate = Color.WHITE.lerp(Color(1.18, 0.86, 0.56), maxf(seca, smoothstep(0.35, 0.10, aliento_v)))
	# ---- cara ----
	var cara := _que_cara()
	var sm: ShaderMaterial = medallon.material
	if cara != medallon.get_meta("cara", ""):
		var nueva: Texture2D = main.dialogos.cara_de("malva", cara)
		sm.set_shader_parameter("cara_antes", medallon.get_meta("tex", nueva))
		sm.set_shader_parameter("cara", nueva)
		sm.set_shader_parameter("prop", float(nueva.get_height()) / nueva.get_width())
		medallon.set_meta("tex", nueva)
		medallon.set_meta("cara", cara)
		cambia = 1.0
	cambia = maxf(0.0, cambia - delta * 6.0)
	sm.set_shader_parameter("cambia", cambia)
	sm.set_shader_parameter("herida", clampf(maxf(brinca, (0.42 - k) / 0.42), 0.0, 1.0))
	sm.set_shader_parameter("cansada", lerpf(float(sm.get_shader_parameter("cansada") if sm.get_shader_parameter("cansada") != null else 0.0), seca, 1.0 - exp(-5.0 * delta)))
	# respira: calmada casi no se nota; sin aliento, jadea
	var ritmo := 9.0 if seca > 0.5 else 2.0
	medallon.scale = Vector2.ONE * (1.0 + (0.026 if seca > 0.5 else 0.008) * sin(t * ritmo) + brinca * 0.05)
	medallon.position = tiembla * 0.6

func _poner_punta(p: TextureRect, b: ColorRect, k: float, alto: float) -> void:
	var largo := b.size.x - 14.0
	var y := b.size.y * 0.5 + alto
	p.position = b.position + Vector2(7.0 + largo * clampf(k, 0.0, 1.0) - 2.0, y) - p.pivot_offset
