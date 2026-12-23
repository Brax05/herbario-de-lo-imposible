extends Node
# Recolectar: que hay cerca, el circulo de tinta con la tecla, el gesto de Malva y el material que vuela al bolso.
# Las plantas y rocas del escenario avisan aqui cuando aparecen (anotar). Lo que va en el suelo lo pone suelo(),
# con su propio azar, para no cambiar el resto del escenario.

const DE := {"helecho": "fibra", "mata": "fibra", "palma": "hoja_ancha", "cocotero": "hoja_ancha", "arbol": "resina", "brillo": "gota_luz", "roca": "cuarzo", "sal": "cuarzo", "otono": "resina", "espiga": "fibra",
	"sauce": "resina", "tintero": "resina", "pino": "resina", "hojaza": "hoja_ancha", "rizo": "fibra", "cojin": "fibra", "hongo": "gota_luz", "laja": "cuarzo", "cristal": "cuarzo", "basalto": "cuarzo",
	"rama": "rama", "piedra": "piedra", "concha": "concha", "tela": "tela", "bayas": "baya"}
const DEL_SUELO := ["rama", "piedra", "concha", "tela"]
const ROCA_GRANDE := 1.3            # desde esta altura tiene cuarzo
const VERBO := {"": "Tomar", "cuchillo": "Cortar", "pico": "Picar"}
const INK := Color("2b2520")
const ROJO := Color("b8382c")
const FIJO := Vector2i(-9999, -9999)      # lo que no pertenece a ningun tramo

var main: Node
var bolso: Bolso
var fuentes := {}                  # tramo -> [{clave, mat, p, r, mi, base}]
var tramo := FIJO                  # el que se esta armando
var agotado := {}                  # clave -> segundo del juego en que vuelve a dar (-1 = nunca)
var reloj := 0.0
var cerca := {}                    # lo que tomaria ahora
var gesto := 0.0
var busca_t := 0.0
var rng := RandomNumberGenerator.new()
var capa: Control                  # circulo y letras
var f_mano: Font
var f_titulo: Font
var t := 0.0

func preparar(m: Node, b: Bolso) -> void:
	main = m
	bolso = b

func preparar_interfaz(ui: CanvasLayer) -> void:
	f_mano = load("res://fonts/Caveat.ttf")
	f_titulo = load("res://fonts/AmaticSC-Bold.ttf")
	capa = Control.new()
	capa.set_anchors_preset(Control.PRESET_FULL_RECT)
	capa.mouse_filter = Control.MOUSE_FILTER_IGNORE
	capa.draw.connect(_dibujar)
	ui.add_child(capa)

# ---------- que hay en cada tramo ----------
# pie: donde toca el suelo, si no es el centro del dibujo
func anotar(tipo: String, p: Vector3, alto: float, mi: MeshInstance3D, pie := Vector3.INF) -> void:
	if not DE.has(tipo) or tipo in ["roca", "sal", "laja", "cristal", "basalto"] and alto < ROCA_GRANDE:
		return
	var r: float = {"roca": alto * 0.42, "sal": alto * 0.40, "otono": 0.36, "arbol": 0.4, "cocotero": 0.35, "palma": 0.5, "bayas": 0.45, "laja": alto * 0.36, "cristal": alto * 0.34, "basalto": alto * 0.36, "sauce": 0.46, "tintero": 0.46, "pino": 0.34, "hojaza": 0.45, "hongo": alto * 0.3}.get(tipo, 0.15)
	var f := {"clave": "%d,%d" % [roundi(p.x * 10.0), roundi(p.z * 10.0)], "tipo": tipo, "mat": DE[tipo], "p": p if pie == Vector3.INF else pie, "alto": alto, "r": r, "mi": mi}
	if mi != null:
		f.base = mi.transform
	if not fuentes.has(tramo):
		fuentes[tramo] = []
	fuentes[tramo].append(f)
	_mostrar(f, not agotada(f), false)

# al continuar una partida: lo que ya se habia tomado
func restaurar(a: Dictionary, segundos: float) -> void:
	agotado = a
	reloj = segundos
	for k: Vector2i in fuentes:
		for f: Dictionary in fuentes[k]:
			_mostrar(f, not agotada(f), false)

func olvidar(k: Vector2i) -> void:
	fuentes.erase(k)

func agotada(f: Dictionary) -> bool:
	if not agotado.has(f.clave):
		return false
	var v: float = agotado[f.clave]
	return v < 0.0 or v > reloj

# lo del suelo desaparece al tomarlo; a las plantas se les nota el corte
func _mostrar(f: Dictionary, entera: bool, suave := true) -> void:
	if f.mi == null:
		return
	if f.tipo in DEL_SUELO:
		f.mi.visible = entera
		for s: Node in f.mi.get_meta("sombras", []):
			s.visible = entera
		return
	if f.tipo == "bayas":
		f.mi.material_override = main._mat_pintado(main.playa.dibujo("bayas_1" if entera else "bayas_0"))
		return
	if f.tipo not in ["helecho", "mata", "espiga", "rizo", "cojin"]:
		return
	var fin: Transform3D = f.base
	if not entera:
		var abajo: Vector3 = f.base.basis.y * 0.5
		fin.basis = f.base.basis * Basis.from_scale(Vector3(0.82, 0.68, 1.0))
		fin.origin = f.base.origin - abajo + fin.basis.y * 0.5
	if suave:
		f.mi.create_tween().tween_property(f.mi, "transform", fin, 0.35).set_trans(Tween.TRANS_SINE)
	else:
		f.mi.transform = fin

# ramas, piedras y conchas sueltas de un tramo
func suelo(k: Vector2i, root: Node3D) -> void:
	rng.seed = hash(k) + 991
	var o := Vector3(k.x, 0, k.y) * 16.0
	var en_playa := o.z >= Terreno.BOSQUE
	var nuevo := not Terreno.viejo(o + Vector3(8, 0, 8)) and not (en_playa and o.x >= 0.0 and o.x < 192.0)
	if nuevo and Terreno.costa(o + Vector3(8, 0, 8)) < -11.0:
		return
	var quiero: Array = []
	for i in rng.randi_range(1, 2): quiero.append("rama")
	for i in rng.randi_range(1, 2): quiero.append("piedra")
	if en_playa:
		for i in rng.randi_range(1, 3): quiero.append("concha")
	for tipo: String in quiero:
		for i in 8:
			var p := o + Vector3(rng.randf_range(0.6, 15.4), 0, rng.randf_range(0.6, 15.4))
			if tipo == "piedra":       # junto a una roca, si hay
				var rocas: Array = fuentes.get(k, []).filter(func(f: Dictionary) -> bool: return f.tipo == "roca")
				if not rocas.is_empty():
					var ro: Dictionary = rocas[rng.randi_range(0, rocas.size() - 1)]
					p = ro.p + Vector3(rng.randf_range(-1.0, 1.0), 0, 0).normalized() * (ro.r + rng.randf_range(0.6, 1.0)) + Vector3(0, 0, rng.randf_range(0.2, 0.7))
			if en_playa and (Terreno.costa(p) < 1.6 or tipo == "concha" and Terreno.arena(p) < 0.6):
				continue
			if nuevo and not Terreno.apto(p, 1.6):
				continue
			if not _libre(p, k):
				continue
			poner(tipo, root, p)
			break
	# un arbusto con bayas cada tanto, donde haya tierra
	if rng.randf() < 0.42:
		for i in 10:
			var p := o + Vector3(rng.randf_range(1.5, 14.5), 0, rng.randf_range(1.5, 14.5))
			var sendero: float = main.path_dist(p)
			if sendero > 2.2 and _libre(p, k) and (not nuevo or Terreno.apto(p, 3.0)) and (en_playa or Terreno.sendero(p) > 2.2) and (not en_playa or Terreno.arena(p) < 0.45 and Terreno.costa(p) > 5.0):
				poner("bayas", root, p)
				break

func _libre(p: Vector3, k: Vector2i) -> bool:
	for q: Dictionary in main.reserved:
		if p.distance_to(q.p) < q.r:
			return false
	for s: Array in main.solidos.get(k, []):
		if Vector2(p.x, p.z).distance_to(main.punto_de(s, Vector2(p.x, p.z))) < s[1] + 0.35:
			return false
	for f: Dictionary in fuentes.get(k, []):
		if p.distance_to(f.p) < (0.9 if f.tipo in DEL_SUELO else 0.6):
			return false
	return true

func poner(tipo: String, root: Node3D, p: Vector3) -> void:
	var n := rng.randi_range(1, 2)
	var dib: Texture2D = main.playa.dibujo("%s_%d" % [tipo, n if tipo == "rama" else 1])
	var antes := root.get_child_count()
	var alto: float = {"rama": 0.46, "piedra": 0.44, "concha": 0.42, "tela": 0.62, "bayas": 1.5}[tipo] * rng.randf_range(0.9, 1.1)
	var mi: MeshInstance3D = main._poner(dib, root, p, alto, 0.0, 0.0, rng.randf() < 0.5)
	mi.set_meta("sombras", root.get_children().slice(antes).filter(func(c: Node) -> bool: return c != mi))
	anotar(tipo, p, alto, mi)
	if tipo == "bayas":
		(main.solidos_fijos if tramo == FIJO else main.solidos.get_or_add(tramo, [])).append([Vector2(p.x - 0.3, p.z - 0.1), 0.24, Vector2(p.x + 0.3, p.z - 0.1), mi])

# ---------- en vivo ----------
func _process(delta: float) -> void:
	t += delta
	var frota: bool = main.playa.frotando
	var libre: bool = not main.in_menu and not main.agenda.is_open and not main.en_escena and not main.gestos.traba and not frota and main.paseo == Vector3.INF
	capa.visible = libre or frota
	if not main.in_menu and not main.en_escena:
		reloj += delta
	busca_t -= delta
	if busca_t <= 0.0:
		busca_t = 0.12
		_recuperar()
		cerca = _buscar() if libre and gesto <= 0.0 else {}
		main.controles.hay_algo("Frotar" if frota else cerca.get("verbo", "") if not cerca.is_empty() else "")
	if gesto > 0.0:
		gesto = maxf(0.0, gesto - delta)
	capa.queue_redraw()

const GESTO_S := 0.66

func _recuperar() -> void:
	for c: String in agotado.keys():
		if agotado[c] >= 0.0 and agotado[c] <= reloj:
			agotado.erase(c)
			for k: Vector2i in fuentes:
				for f: Dictionary in fuentes[k]:
					if f.clave == c:
						_mostrar(f, true)

# tramos alrededor de Malva y los lugares fijos
func a_la_vista() -> Array:
	var c: Vector2i = main._chunk_of(main.player.position)
	var l: Array = fuentes.get(FIJO, []).duplicate()
	for dz in range(-1, 2):
		for dx in range(-1, 2):
			l.append_array(fuentes.get(c + Vector2i(dx, dz), []))
	return l

# ---------- acciones: beber, dormir, sentarse, encender, hablar... ----------
# {id, p o nodo o donde (Callable; INF = no hay), hasta (otro extremo, opcional), r, alto, verbo, nombre, si: Callable, aviso: Callable, hacer: Callable}
var acciones: Array = []

func accion(d: Dictionary) -> void:
	quitar_accion(d.id)
	acciones.append(d)

func quitar_accion(id: String) -> void:
	acciones = acciones.filter(func(a: Dictionary) -> bool: return a.id != id)

func _accion_cerca(yo: Vector3) -> Dictionary:
	var mejor := {}
	var menor := 1e9
	for a: Dictionary in acciones:
		var p: Vector3 = a.nodo.global_position if a.has("nodo") else a.donde.call() if a.has("donde") else a.p
		if p == Vector3.INF:
			continue
		if a.has("hasta"):
			var q := Geometry2D.get_closest_point_to_segment(Vector2(yo.x, yo.z), Vector2(p.x, p.z), Vector2(a.hasta.x, a.hasta.z))
			p = Vector3(q.x, 0, q.y)
		var d := Vector2(p.x - yo.x, p.z - yo.z).length()
		if d > a.r or d >= menor or a.has("si") and not a.si.call():
			continue
		menor = d
		mejor = {"id": a.id, "p": p, "alto": a.alto, "verbo": a.verbo, "nombre": a.nombre.call() if a.get("nombre") is Callable else a.get("nombre", ""), "propio": a.get("propio", false), "aviso": a.aviso.call() if a.has("aviso") else "", "hacer": a.hacer, "mat": ""}
	return mejor

# para la lupa: lo mas cercano que se puede tomar (la fibra no, porque esta en todas partes)
func para_la_lupa() -> Array:
	var yo: Vector3 = main.player.position
	var l := a_la_vista().filter(func(f: Dictionary) -> bool: return f.mat != "fibra" and not agotada(f))
	l.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return a.p.distance_squared_to(yo) < b.p.distance_squared_to(yo))
	return l.slice(0, 18)

func _buscar() -> Dictionary:
	var yo: Vector3 = main.player.position
	# la mesa manda: si esta al lado, es lo que quiere usar
	if main.playa.junto_a_la_mesa(yo):
		return {"mesa": true, "p": main.playa.MESA, "alto": 1.7, "nombre": "Mesa de trabajo" if bolso.hecho.has("mesa") else "Aquí va mi mesa", "verbo": "Usar" if bolso.hecho.has("mesa") else "Armar", "aviso": ""}
	var ac := _accion_cerca(yo)
	if not ac.is_empty():
		return ac
	var mejor := {}
	var menor := 1e9
	var todo := a_la_vista()
	for c: Dictionary in main.fisica.cosas:
		if c.tipo == "coco" and is_instance_valid(c.n) and c.v.length() < 0.4 and c.y <= 0.0:
			todo.append({"clave": "coco", "tipo": "coco", "mat": "coco", "p": c.p, "alto": 0.4, "r": 0.1, "mi": null, "cosa": c})
	for f: Dictionary in todo:
		var d: float = Vector2(f.p.x - yo.x, f.p.z - yo.z).length() - f.r
		if d > 1.15 or agotada(f):
			continue
		# primero lo que si puede tomar, y lo del suelo antes que las plantas
		var traba := bolso.le_falta(f.mat)
		if traba != "" and d > 0.5:
			continue          # lo que aun no puede sacar solo lo comenta si esta al lado
		d += (1.2 if traba != "" else 0.0) - (0.35 if f.tipo in DEL_SUELO else 0.0)
		if d < menor:
			menor = d
			mejor = f
	if mejor.is_empty():
		return {}
	var r := mejor.duplicate()
	var m: Dictionary = bolso.por_id[mejor.mat]
	var h := bolso.le_falta(mejor.mat)
	r.nombre = m.nombre
	r.verbo = VERBO[m.herramienta]
	r.aviso = "Necesito: " + String(bolso.por_id[h].nombre).to_lower() if h != "" else ("No me cabe más" if bolso.lleno(mejor.mat) else "")
	return r

func tomar() -> void:
	if gesto > 0.0:
		return
	var f := _buscar()
	if f.is_empty():
		return
	if f.has("mesa"):
		main.agenda.open(main.agenda.TALLER)
		return
	if f.aviso != "":
		main._sfx("ui_click")
		flotar(f.aviso, ROJO)
		return
	if f.has("hacer"):
		cerca = {}
		busca_t = 0.3
		f.hacer.call()
		return
	var n := rng.randi_range(1, 2) if f.mat in ["fibra", "hoja_ancha"] else rng.randi_range(2, 3) if f.mat == "baya" else 1
	if main.habilidades.tiene("manos_verdes") and f.mat in ["fibra", "hoja_ancha", "baya", "resina"]:
		n += 1
	var entra := bolso.guardar(f.mat, n)
	if not f.has("cosa"):
		agotado[f.clave] = -1.0 if f.mat == "tela" else reloj + float(bolso.datos.recupera_s) * (0.5 if main.habilidades.tiene("brote_rapido") else 1.0)
	gesto = GESTO_S
	main.gestos.hacer(main.gestos.TOMAR if f.alto < 1.3 or f.tipo == "bayas" or f.tipo in DEL_SUELO or f.tipo == "brillo" else main.gestos.ALCANZAR, f.p)
	cerca = {}
	busca_t = GESTO_S
	_sacudir(f)
	_salpicar(f)
	main._sfx("tomar")
	var desde: Vector2 = main.camera.unproject_position(f.p + Vector3(0, minf(f.alto, 2.0) * 0.4, 0))
	get_tree().create_timer(0.32).timeout.connect(func() -> void:
		if f.has("cosa"):
			main.fisica.quitar(f.cosa)
		elif is_instance_valid(f.mi):
			_mostrar(f, false)
		_volar(f.mat, desde, "+%d %s  (%d)" % [entra, bolso.por_id[f.mat].nombre, bolso.cuantos(f.mat)]))

func _sacudir(f: Dictionary) -> void:
	if f.mi == null or f.tipo in DEL_SUELO or f.tipo in ["roca", "sal"]:
		return
	main.sacudir(f.mi)

const TINTE := {"fibra": "7f9a4e", "hoja_ancha": "4f7350", "resina": "d6863a", "gota_luz": "7fd3c8", "cuarzo": "b9c4dc", "rama": "8a6a48", "piedra": "9aa09c", "concha": "e0a994", "tela": "d9cba4", "baya": "96508e", "coco": "96704a"}
func _salpicar(f: Dictionary) -> void:
	var antes: Color = main.brush_pig
	main.brush_pig = Color(TINTE[f.mat])
	for i in 6:
		var a := rng.randf_range(0.0, TAU)
		main._spawn_drop(f.p + Vector3(0, minf(f.alto, 1.6) * 0.4, 0.1), Vector3(cos(a) * 1.3, rng.randf_range(1.2, 2.6), sin(a) * 1.0), rng.randf_range(0.06, 0.13))
	main.brush_pig = antes

# el dibujo del material vuela hasta el bolso
func _volar(mat: String, desde: Vector2, texto: String) -> void:
	var d := TextureRect.new()
	d.texture = Bolso.dibujo(mat)
	d.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	d.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	d.mouse_filter = Control.MOUSE_FILTER_IGNORE
	d.size = Vector2(62, 62)
	d.pivot_offset = d.size * 0.5
	d.scale = Vector2.ONE * 0.5
	d.position = desde - d.size * 0.5
	capa.add_child(d)
	var tw := d.create_tween()
	tw.tween_property(d, "scale", Vector2.ONE, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(d, "position:y", d.position.y - 34.0, 0.2).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_method(func(v: float) -> void:
		var meta: Vector2 = main.mano_libreta() - d.size * 0.5
		d.position = (desde - d.size * 0.5 + Vector2(0, -34)).lerp(meta, v) + Vector2(0, -26.0 * sin(PI * v))
		d.scale = Vector2.ONE * lerpf(1.0, 0.3, v), 0.0, 1.0, 0.34).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN)
	tw.tween_callback(d.queue_free)
	flotar(texto, INK, 0.45)

func flotar(texto: String, color: Color, espera := 0.0) -> void:
	var l := Label.new()
	l.text = texto
	l.add_theme_font_override("font", f_mano)
	l.add_theme_font_size_override("font_size", 30)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color("f5f1e8"))
	l.add_theme_constant_override("outline_size", 10)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.size = Vector2(320, 36)
	l.position = main.camera.unproject_position(main.player.position + Vector3(0, 0, 0.9)) - Vector2(160, 0)
	l.modulate.a = 0.0
	capa.add_child(l)
	var tw := l.create_tween()
	tw.tween_interval(espera)
	tw.tween_property(l, "modulate:a", 1.0, 0.15)
	tw.tween_property(l, "position:y", l.position.y - 20.0, 0.9).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.4).set_delay(0.7)
	tw.tween_callback(l.queue_free)

# circulo de tinta con la tecla, sobre lo que se puede tomar
func _dibujar() -> void:
	main.lentejo_n.dibujar(capa)
	main.enemigos.dibujar(capa)
	if main.playa.frotando:
		_dibujar_frota()
		return
	_dibujar_marca()
	_dibujar_comer()
	if cerca.is_empty():
		return
	var cam: Camera3D = main.camera
	var sobre: Vector3 = cerca.get("marca", cerca.p + Vector3(0, 0, -minf(cerca.alto, 2.2) * 0.82))
	var q := cam.unproject_position(sobre) + Vector2(0, -30.0 + sin(t * 2.4) * 1.5)
	var pant := capa.size
	q = Vector2(clampf(q.x, 90.0, pant.x - 90.0), clampf(q.y, 60.0, pant.y - 60.0))
	var puede: bool = cerca.aviso == ""
	var color := INK if puede else ROJO
	if not main.controles.tactil:
		_tecla(q, "A" if main.controles.con_mando else "E", color)
	var nombre: String = (cerca.nombre if cerca.nombre != "" else cerca.verbo) if main.controles.tactil else cerca.verbo if cerca.nombre == "" else "%s: %s" % [cerca.verbo, cerca.nombre if cerca.get("propio", false) else String(cerca.nombre).to_lower()] if puede and not cerca.has("mesa") else cerca.nombre
	_texto(q + Vector2(0, -26), nombre, 27, INK)
	if not puede:
		_texto(q + Vector2(0, 40), cerca.aviso, 23, ROJO)

# aro desparejo, como hecho de un trazo, con la tecla adentro
func _tecla(q: Vector2, letra: String, color: Color) -> void:
	var pts := PackedVector2Array()
	for i in 27:
		var a := TAU * i / 25.0 - 1.1
		pts.append(q + Vector2.from_angle(a) * (19.0 + sin(a * 3.0 + 1.0) * 0.9 + i * 0.07))
	capa.draw_circle(q, 18.5, Color("f5f1e8", 0.94), true, -1.0, true)
	capa.draw_polyline(pts, color, 2.6, true)
	capa.draw_string(f_titulo, q + Vector2(-14, 11), letra, HORIZONTAL_ALIGNMENT_CENTER, 28, 30, color)

# un aro morado que se va cerrando mientras frota; va debajo de la fogata, para no tapar a Malva
func _dibujar_frota() -> void:
	var q: Vector2 = main.camera.unproject_position(main.playa.FOGATA + Vector3(0, 0, 0.75)) + Vector2(0, 34)
	var f: float = main.playa.frota
	capa.draw_circle(q, 26.0, Color("f5f1e8", 0.9), true, -1.0, true)
	capa.draw_arc(q, 25.0, 0.0, TAU, 40, Color(INK, 0.35), 3.0, true)
	if f > 0.0:
		capa.draw_arc(q, 25.0, -PI * 0.5, -PI * 0.5 + TAU * f, 40, Color("7b4fa0"), 6.0, true)
	if not main.controles.tactil:
		_tecla(q, "A" if main.controles.con_mando else "E", INK)
	_texto(q + Vector2(0, 52), "Frota sin parar" if f < 0.2 else "Sale humo…" if f < 0.5 else "¡Una brasa! Sopla" if f < 0.82 else "¡Ya casi!", 27, INK)

# a los pies de Malva: con que tecla se come, cuando toca comer
func _dibujar_comer() -> void:
	if not main.necesidades.toca_comer():
		return
	var q: Vector2 = main.camera.unproject_position(main.player.position + Vector3(0, 0, 0.5)) + Vector2(0, 34)
	if main.controles.tactil:
		_texto(q, "Toca la manzana para comer", 27, INK)
		return
	_tecla(q, main.necesidades.tecla(), INK)
	_texto(q + Vector2(0, 46), "Comer", 27, INK)

# flecha de tinta sobre lo que toca hacer; si no se ve en pantalla, al borde, apuntando hacia alla
var marca_a := 0.0
var marca_q := Vector3.INF
func _dibujar_marca() -> void:
	var m: Vector3 = main.historia.marca
	var lista := m != Vector3.INF and cerca.is_empty()
	marca_a = move_toward(marca_a, 1.0 if lista else 0.0, 0.05)
	if m != Vector3.INF:
		marca_q = m
	if marca_a <= 0.0 or marca_q == Vector3.INF:
		return
	var pant := capa.size
	var q: Vector2 = main.camera.unproject_position(marca_q + Vector3(0, 0, -1.5))
	var abajo := Vector2(0, 1)
	var caja := Rect2(Vector2(80, 150), pant - Vector2(160, 290))
	if main.camera.is_position_behind(marca_q) or not caja.has_point(q):
		var d: Vector3 = marca_q - main.player.position
		abajo = Vector2(d.x, d.z * 0.82).normalized()
		var c := caja.get_center()
		var k := minf(caja.size.x * 0.5 / maxf(absf(abajo.x), 0.001), caja.size.y * 0.5 / maxf(absf(abajo.y), 0.001))
		q = c + abajo * k
	var l := abajo.orthogonal()
	# trazo de pincel: astil corto y punta, con papel detras
	var punta := PackedVector2Array([q + l * 15.0 - abajo * 14.0, q + l * 2.0 + abajo * 2.0, q - l * 14.0 - abajo * 15.0])
	var astil := PackedVector2Array([q - abajo * 38.0 + l * 3.0, q - abajo * 20.0 - l * 1.5, q])
	for p: Array in [[Color("f5f1e8", 0.95 * marca_a), 14.0], [Color("7b4fa0", (0.80 + 0.20 * sin(t * 2.6)) * marca_a), 5.5]]:
		capa.draw_polyline(astil, p[0], p[1], true)
		capa.draw_polyline(punta, p[0], p[1], true)

func _texto(q: Vector2, s: String, tam: int, color: Color) -> void:
	capa.draw_string_outline(f_mano, q - Vector2(160, 0), s, HORIZONTAL_ALIGNMENT_CENTER, 320, tam, 9, Color("f5f1e8"))
	capa.draw_string(f_mano, q - Vector2(160, 0), s, HORIZONTAL_ALIGNMENT_CENTER, 320, tam, color)
