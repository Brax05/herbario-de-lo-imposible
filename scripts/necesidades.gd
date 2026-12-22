extends Control
# Hambre y sed: dos manchas de acuarela que se vacian de a poco, debajo de la ficha de Malva (scripts/ficha_malva.gd).
# Si una se acaba, Malva camina mas lento y recupera menos aliento; nunca muere. La hora del dia va junto al minimapa.
# Comer: tecla F, boton X del mando o tocar la mancha del hambre. Beber: junto al agua dulce, con el boton de usar.

const HAMBRE_S := 1150.0          # cuanto dura llena
const SED_S := 820.0
const AVISA := 0.22
const LENTA := 0.70               # velocidad con una en cero
const LADO := 40.0

var main: Node
var hambre := 0.75
var sed := 0.6
var visibles := true              # la historia las muestra cuando toca
var con_ficha := true             # la cara, la vida y el aliento: desde que aprende a correr
var manchas := {}
var aviso_t := 0.0
var latia := false
var hora: TextureRect
var muestra := {"hambre": 0.0, "sed": 0.0}

func preparar(m: Node, ui: CanvasLayer) -> void:
	main = m
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	position = Vector2(114, 82)
	ui.add_child(self)
	var x := 0.0
	for q: Array in [["hora", Color("e9b44c")], ["hambre", Color("b0568c")], ["sed", Color("5f9fc4")]]:
		var r := TextureRect.new()
		r.texture = load("res://textures/ui/%s.png" % ("sol" if q[0] == "hora" else q[0]))
		r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		r.size = Vector2(LADO, LADO)
		r.position = Vector2(x, 0)
		var sm := ShaderMaterial.new()
		sm.shader = load("res://shaders/nivel.gdshader")
		sm.set_shader_parameter("noise_tex", main.noise_tex)
		sm.set_shader_parameter("color", Color(q[1]))
		r.material = sm
		r.mouse_filter = Control.MOUSE_FILTER_IGNORE
		manchas[q[0]] = r
		if q[0] == "hora":
			hora = r
			r.position = Vector2(-16, 166)
			main.minimapa.add_child(r)
			continue
		add_child(r)
		x += LADO + 6.0
	# la manzana se toca para comer: el area es mas grande que el dibujo, para el dedo
	var toque := Control.new()
	toque.position = Vector2(-14, -8)
	toque.size = Vector2(LADO + 24.0, LADO + 26.0)
	toque.tooltip_text = "Comer (F)"
	toque.gui_input.connect(func(e: InputEvent) -> void:
		if (e is InputEventMouseButton or e is InputEventScreenTouch) and e.pressed:
			comer())
	add_child(toque)

func factor() -> float:
	return LENTA if visibles and (hambre <= 0.0 or sed <= 0.0) else 1.0

func avanzar(delta: float, pausado: bool) -> void:
	visible = visibles and not main.in_menu and not main.agenda.is_open and not main.en_escena
	hora.visible = visibles
	if not visibles:
		return
	if not pausado:
		var gasta := 1.35 if main.running and main.vel.length() > 3.0 else 1.0
		if main.habilidades.tiene("fuego_lento"):
			gasta *= 0.65
		hambre = maxf(0.0, hambre - delta / HAMBRE_S * gasta)
		sed = maxf(0.0, sed - delta / SED_S * gasta)
		aviso_t -= delta
		if aviso_t <= 0.0 and minf(hambre, sed) < AVISA:
			aviso_t = 75.0
			var cual := "sed" if sed < hambre else "hambre"
			main.pensar("%s_%s" % [cual, "cero" if get(cual) <= 0.0 else "poca"])
	for k: String in muestra:
		muestra[k] = lerpf(muestra[k], get(k), 1.0 - exp(-4.0 * delta))
		var sm: ShaderMaterial = manchas[k].material
		sm.set_shader_parameter("nivel", muestra[k])
		sm.set_shader_parameter("alerta", clampf((AVISA - get(k)) / AVISA, 0.0, 1.0))
	# la manzana late mientras toca comer
	var late := 1.0 + 0.10 * sin(main.recoleccion.t * 4.0) if toca_comer() else 1.0
	manchas.hambre.pivot_offset = manchas.hambre.size * 0.5
	if toca_comer() or latia:
		manchas.hambre.scale = Vector2.ONE * late
	latia = toca_comer()
	var noche: bool = main.cielo.es_noche()
	var m: ShaderMaterial = hora.material
	hora.texture = load("res://textures/ui/%s.png" % ("luna" if noche else "sol"))
	m.set_shader_parameter("color", Color("8f9fd6") if noche else Color("e9b44c"))
	# se vacia a medida que pasa el dia (o la noche)
	var va: float = main.cielo.hora
	var n: float = main.cielo.ANOCHECE
	m.set_shader_parameter("nivel", 1.0 - (va / n if va < n else (va - n) / (1.0 - n)))

func llenar(que: Dictionary) -> void:
	var mas := 1.5 if main.habilidades.tiene("buen_comer") else 1.0
	hambre = minf(1.0, hambre + float(que.get("hambre", 0.0)) * mas)
	sed = minf(1.0, sed + float(que.get("sed", 0.0)))
	main.combate.respirar(0.5)
	for k: String in que:
		var r: TextureRect = manchas[k]
		r.pivot_offset = r.size * 0.5
		var tw := r.create_tween()
		tw.tween_property(r, "scale", Vector2.ONE * 1.22, 0.12).set_trans(Tween.TRANS_SINE)
		tw.tween_property(r, "scale", Vector2.ONE, 0.3).set_trans(Tween.TRANS_SINE)

signal comio(id: String)
signal bebio

func lleva_comida() -> bool:
	return main.bolso.materiales.any(func(m: Dictionary) -> bool: return m.has("alimenta") and main.bolso.cuantos(m.id) > 0)

func tecla() -> String:
	return "X" if main.controles.con_mando else "F"

# cuando conviene mostrarle al jugador como se come: la primera vez, y cada vez que el hambre avisa
func toca_comer() -> bool:
	if not visibles or not lleva_comida():
		return false
	var h: Node = main.historia
	return hambre < AVISA or (h.paso == "agua" and h.bebio and not h.comio)

func comer() -> void:
	if main.parada() or not visibles:
		return
	var b: Bolso = main.bolso
	var mejor := ""
	for m: Dictionary in b.materiales:
		if m.has("alimenta") and b.cuantos(m.id) > 0 and (mejor == "" or b.cuantos(m.id) > b.cuantos(mejor)):
			mejor = m.id
	if mejor == "":
		main.recoleccion.flotar("No llevo nada para comer", main.recoleccion.ROJO)
		return
	if hambre > 0.97 and main.combate.vida >= main.combate.vida_max():
		main.recoleccion.flotar("No tengo hambre", main.recoleccion.INK)
		return
	b.tiene[mejor] = b.cuantos(mejor) - 1
	b.cambio.emit()
	main._sfx("comer")
	llenar(b.por_id[mejor].alimenta)
	main.combate.curar(2.0 if main.habilidades.tiene("buen_comer") else 1.0)
	main.recoleccion.flotar("%s: me quedan %d" % [b.por_id[mejor].nombre, b.cuantos(mejor)], main.recoleccion.INK)
	comio.emit(mejor)

func beber(donde: Vector3) -> void:
	main._sfx("beber")
	main.gestos.hacer(main.gestos.BEBER, donde, true, func() -> void:
		llenar({"sed": 1.0})
		bebio.emit())

func dormir() -> void:
	hambre = maxf(0.12, hambre - 0.18)
	sed = maxf(0.12, sed - 0.22)

func estado() -> Dictionary:
	return {"hambre": snappedf(hambre, 0.001), "sed": snappedf(sed, 0.001), "visibles": visibles, "con_ficha": con_ficha}

func poner_estado(d: Dictionary) -> void:
	hambre = clampf(float(d.get("hambre", 0.8)), 0.0, 1.0)
	sed = clampf(float(d.get("sed", 0.8)), 0.0, 1.0)
	visibles = bool(d.get("visibles", true))
	con_ficha = bool(d.get("con_ficha", visibles))
	muestra = {"hambre": hambre, "sed": sed}
