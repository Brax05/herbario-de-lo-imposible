extends RefCounted
# Animales chicos: cangrejos en la arena, ranas en la orilla, conejos en la pradera y el bosque, libelulas en el pantano,
# polillas de tinta en la selva, cabras en los montes y lagartijas en el crater.
# Son pocos y nacen cerca de Malva, fuera de la vista. Cada uno vive a su manera: come, pasea, se detiene,
# levanta la cabeza cuando la oye, huye en curvas y, si ya esta lejos, se calma.
# Los cuadros de cada dibujo estan en tools/gen_animales.py.

const CUANTOS := 6
# alto en metros; susto: a cuantos metros huye; v: rapidez al huir; gira: radianes por segundo; n: cuadros del dibujo
const TIPOS := {
	"cangrejo": {"alto": 0.42, "susto": 3.0, "v": 2.7, "gira": 12.0, "acel": 16.0, "n": 8},
	"rana": {"alto": 0.46, "susto": 3.2, "v": 3.0, "gira": 9.0, "acel": 20.0, "n": 7},
	"conejo": {"alto": 0.85, "susto": 5.2, "v": 5.6, "gira": 8.0, "acel": 20.0, "n": 8},
	"cabra": {"alto": 1.55, "susto": 6.0, "v": 5.0, "gira": 3.2, "acel": 6.5, "n": 12},
	"lagartija": {"alto": 0.34, "susto": 3.4, "v": 4.2, "gira": 9.0, "acel": 22.0, "n": 9},
	"libelula": {"alto": 0.42, "susto": 2.4, "v": 6.0, "gira": 10.0, "acel": 14.0, "n": 4, "vuela": 1.0},
	"polilla": {"alto": 0.5, "susto": 2.4, "v": 2.2, "gira": 3.5, "acel": 5.0, "n": 4, "vuela": 1.25},
}
const CALMA_M := 10.5              # desde aqui se sienten a salvo

var main: Node
var l: Array[Dictionary] = []
var t := 0.0
var busca := 0.0

func _init(m: Node) -> void:
	main = m
	for i in CUANTOS:
		var n := Node3D.new()
		main.add_child(n)
		n.visible = false
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/character_sprite.gdshader")
		for k: Array in [["noise_tex", main.noise_tex], ["hair_top", 0.0], ["cloth_from", 2.0], ["frames", 2.0], ["rows", 1.0]]:
			mat.set_shader_parameter(k[0], k[1])
		main._sombra_redonda(n, Vector3(0, 0, -0.03), 0.62, 0.28)
		var mi: MeshInstance3D = main._upright(n, Vector3.ZERO, Vector2.ONE, mat)
		l.append({"n": n, "mi": mi, "mat": mat, "ani": Animado.new(mat), "tipo": "", "f": randf() * 9.0})

func _nace(b: Dictionary) -> void:
	var a := randf() * TAU
	var p: Vector3 = main.player.position + Vector3(cos(a) * randf_range(13.0, 17.0), 0, sin(a) * randf_range(10.0, 14.0))
	if p.x < main.DESDE.x + 3.0 or p.z < main.DESDE.y + 3.0 or p.x > main.DESDE.x + main.MUNDO.x - 3.0 or p.z > main.DESDE.y + main.MUNDO.y - 3.0:
		return
	var c := 16.0 if Terreno.viejo(p) else Terreno.costa(p)
	var ar := 0.0 if Terreno.viejo(p) else Terreno.arena(p)
	var tipo := ""
	var reg := Terreno.cual(p)
	if reg == Terreno.PANTANO and randf() < 0.6:
		tipo = "libelula"
	elif reg == Terreno.SELVA and c > 2.0 and randf() < 0.7:
		tipo = "polilla"
	elif reg == Terreno.MONTES and c > 5.0:
		tipo = "cabra" if randf() < 0.22 else ""
	elif reg == Terreno.CRATER and c > 2.0:
		tipo = "lagartija" if randf() < 0.5 else ""
	elif reg == Terreno.SAL and p.x > 570.0 and c > 1.5:
		tipo = "cangrejo" if randf() < 0.4 else ""
	elif p.z > Terreno.BOSQUE and ar > 0.6 and c > 1.5 and c < 14.0:
		tipo = "cangrejo"
	elif p.z < Terreno.BOSQUE and c > 0.3 and c < 3.5:
		tipo = "rana"
	elif c > 5.0 and ar < 0.3 and randf() < (0.8 if reg == Terreno.ALDEA else 0.12):
		tipo = "conejo"
	if tipo == "" or Terreno.cerrado(p) < 1.0 or not TIPOS[tipo].has("vuela") and main._chocar(p, 0.4, false).distance_to(p) > 0.02:
		return
	poner(b, tipo, p)

func poner(b: Dictionary, tipo: String, p: Vector3) -> void:
	b.tipo = tipo
	b.n.position = p
	b.n.visible = true
	b.tex = main.playa.dibujo(tipo)
	b.merge({"est": "quieto", "te": 0.0, "dur": randf_range(0.5, 2.0), "v": 0.0, "rumbo": randf() * TAU, "quiere": 0.0, "fase": randf(),
		"lado": 1.0 if randf() < 0.5 else -1.0, "brinco": -1.0, "quedan": 0, "largo": 0.5, "b_s": 0.4, "b_alto": 0.1, "gesto": 0, "y": 0.0, "casa": p, "meta": p,
		"cansa": 0.0, "a": 0.0, "va": false, "traba": 0.0, "ladea": 0.0, "dir": Vector3.ZERO}, true)
	b.cara = b.lado
	b.ani.prev = {}
	b.mat.set_shader_parameter("b_mix", 0.0)
	b.mat.set_shader_parameter("alpha_mul", 0.0)

func _quitar(b: Dictionary) -> void:
	b.tipo = ""
	b.n.visible = false

func _a(b: Dictionary, est: String, dur := 1.0) -> void:
	b.est = est
	b.te = 0.0
	b.dur = dur

static func _hacia(r: float) -> Vector3:
	return Vector3(cos(r), 0, sin(r))

func mover(delta: float) -> void:
	t += delta
	busca -= delta
	var yo: Vector3 = main.player.position
	for b: Dictionary in l:
		if b.tipo == "":
			if busca <= 0.0 and main.cielo.noche < 0.7:
				busca = 0.7
				_nace(b)
			continue
		var d: Vector3 = b.n.position - yo
		d.y = 0.0
		if d.length() > 23.0:
			_quitar(b)
			continue
		b.te += delta
		b.a = minf(b.a + delta * 3.0, 1.0)
		var c: Dictionary = TIPOS[b.tipo]
		var oye: bool = main.vel.length() > 0.2
		var susto: float = c.susto * (0.5 if main.habilidades.tiene("paso_zorro") else 1.0)
		var cerca: bool = oye and d.length() < susto * (1.0 if main.vel.length() > 2.6 else 0.62)
		if c.has("vuela"):
			_volar(b, c, d, cerca, delta)
		else:
			if b.est != "huye" and cerca:
				_asustar(b, d)
			elif b.est in ["quieto", "anda"] and oye and b.brinco < 0.0 and d.length() < susto * 1.7 and b.tipo != "rana" and b.get("calma", 0.0) < t:
				_a(b, "alerta", randf_range(1.4, 2.6))
			_pensar(b, c, d)
			_andar(b, c, d, delta)
			if b.tipo == "":
				continue
		b.mat.set_shader_parameter("alpha_mul", b.a)
		_dibujar(b, c, delta)

# ---------- que hace ----------
func _asustar(b: Dictionary, d: Vector3) -> void:
	_a(b, "huye")
	b.cansa = 0.0
	b.quedan = randi_range(2, 3)
	match b.tipo:
		"cangrejo":
			b.quiere = atan2(0.25 * signf(d.z), signf(d.x) if absf(d.x) > 0.1 else 1.0)
		"rana":            # al agua
			var p: Vector3 = b.n.position
			var g := -Vector2(Terreno.costa(p + Vector3(1, 0, 0)) - Terreno.costa(p - Vector3(1, 0, 0)), Terreno.costa(p + Vector3(0, 0, 1)) - Terreno.costa(p - Vector3(0, 0, 1)))
			b.quiere = g.angle() if g.length() > 0.01 else atan2(d.z, d.x)
		_:
			b.quiere = atan2(d.z, d.x) + randf_range(-0.5, 0.5)
	if b.v < 0.3:
		_arranca(b)

# sale hacia donde ya estaba mirando; si va al otro lado, primero pasa de frente: se da vuelta una sola vez
func _arranca(b: Dictionary) -> void:
	if cos(b.quiere) * b.lado > 0.0:
		b.rumbo = b.quiere
	else:
		b.rumbo = PI * 0.5 * (1.0 if sin(b.quiere) >= 0.0 else -1.0)

func _pensar(b: Dictionary, c: Dictionary, d: Vector3) -> void:
	var lejos := atan2(d.z, d.x)
	match b.est:
		"quieto":
			b.va = false
			if b.te > b.dur and b.brinco < 0.0:
				if randf() < (0.62 if b.tipo != "cabra" else 0.4):
					# pasea cerca de donde nacio
					var casa: Vector3 = b.casa - b.n.position
					b.quiere = atan2(casa.z, casa.x) + randf_range(-0.7, 0.7) if casa.length() > 3.5 else randf() * TAU
					if b.tipo == "cangrejo":
						b.quiere = (0.0 if randf() < 0.5 else PI) + randf_range(-0.2, 0.2)
					_arranca(b)
					b.quedan = 1 if b.tipo == "rana" else randi_range(1, 3)
					_a(b, "anda", {"cangrejo": randf_range(0.4, 1.1), "cabra": randf_range(1.6, 3.6), "lagartija": randf_range(0.25, 0.6)}.get(b.tipo, 9.0))
				else:
					b.gesto = randi() % 3
					_a(b, "quieto", randf_range(1.2, 3.2) * (1.7 if b.tipo == "cabra" else 0.7 if b.tipo == "cangrejo" else 1.0))
		"anda":
			b.va = true
			if b.te > b.dur:
				b.gesto = randi() % 3
				_a(b, "quieto", randf_range(0.8, 3.0) * (1.8 if b.tipo == "cabra" else 1.0))
		"alerta":          # se queda duro y la mira
			b.va = false
			if absf(d.x) > 0.4:
				b.lado = -signf(d.x)
			if b.te > b.dur:
				b.calma = t + randf_range(3.0, 6.0)
				_a(b, "quieto", 1.0)
		"huye":
			b.va = true
			if b.tipo != "rana":
				# se desvia de a ratos, siempre alejandose
				if b.tipo in ["cabra", "lagartija"]:
					b.quiere = lejos + sin(b.te * (1.5 if b.tipo == "cabra" else 5.0) + b.f) * 0.55
				if b.tipo == "lagartija":
					b.va = fmod(b.te + b.f, 0.9) < 0.74
				elif b.tipo == "cangrejo":
					b.va = fmod(b.te + b.f, 1.1) < 0.86      # corre, frena un instante, sigue
				if d.length() > CALMA_M + (2.0 if b.tipo == "cabra" else 0.0) and b.brinco < 0.0:
					b.casa = b.n.position
					_a(b, "alerta", randf_range(1.0, 2.0))
			b.cansa = b.te
			if b.te > 6.0:           # no encontro salida: se pierde entre el pasto
				b.a = clampf(1.0 - (b.te - 6.0) / 0.8, 0.0, 1.0)
				if b.a <= 0.0:
					_quitar(b)

func _andar(b: Dictionary, c: Dictionary, d: Vector3, delta: float) -> void:
	if b.tipo == "":
		return
	var huye: bool = b.est == "huye"
	if b.va or b.brinco >= 0.0:
		b.rumbo += clampf(wrapf(b.quiere - b.rumbo, -PI, PI), -c.gira * delta, c.gira * delta)
		var dx := cos(b.rumbo)
		if absf(dx) > 0.2:
			b.lado = signf(dx)
	if b.tipo in ["conejo", "rana"]:
		_brincar(b, c, d, huye, delta)
		if b.tipo == "":
			return
	else:
		var quiere_v := 0.0
		if b.va:
			quiere_v = c.v if huye else {"cangrejo": 0.8, "cabra": 0.85, "lagartija": 1.7}[b.tipo]
			if b.tipo == "cabra" and huye:
				quiere_v *= 0.92 + 0.10 * sin(b.fase * TAU * 2.0)      # el empuje de cada tranco
		var rito: float = c.acel if huye or quiere_v < b.v else c.acel * 0.35
		b.v = move_toward(b.v, quiere_v, rito * delta)
		_avanzar(b, _hacia(b.rumbo) * b.v * delta, delta)
		# las patas giran con los metros recorridos
		var vuelta: float = {"cangrejo": 0.26, "cabra": 0.62 + b.v * 0.22, "lagartija": 0.30 + b.v * 0.05}[b.tipo]
		b.fase += b.v * delta / vuelta
		b.y = 0.0

# mueve sin meterse en el agua, en las rocas ni en lo cerrado; si no pasa, dobla
func _avanzar(b: Dictionary, paso: Vector3, delta: float) -> void:
	var q: Vector3 = b.n.position + paso
	if b.tipo != "rana" and not Terreno.viejo(q) and (Terreno.costa(q) < 1.0 or Terreno.cerrado(q) < 1.0):
		b.rumbo += (2.4 if fmod(b.f, 1.0) < 0.5 else -2.4) * minf(delta * 10.0, 1.0)
		b.quiere = b.rumbo
		return
	var libre: Vector3 = main._chocar(q, 0.22, false)
	if libre.distance_to(q) > 0.01:
		b.quiere += (1.0 if fmod(b.f, 1.0) < 0.5 else -1.0) * delta * 8.0
	b.n.position = libre

# conejo y rana: cada salto se agacha, empuja, vuela y cae; entre uno y otro toca el suelo
func _brincar(b: Dictionary, c: Dictionary, d: Vector3, huye: bool, delta: float) -> void:
	var conejo: bool = b.tipo == "conejo"
	if b.brinco < 0.0:
		b.v = 0.0
		b.y = 0.0
		if not b.va:
			return
		if b.quedan <= 0:
			if huye:         # quiebra hacia otro lado
				b.quedan = randi_range(2, 3)
				if conejo:
					b.quiere = atan2(d.z, d.x) + randf_range(0.45, 0.95) * (1.0 if randf() < 0.5 else -1.0)
			else:
				b.gesto = randi() % 3
				_a(b, "quieto", randf_range(0.7, 2.6))
				return
		b.quedan -= 1
		b.brinco = 0.0
		if conejo:
			b.largo = randf_range(1.75, 2.15) if huye else randf_range(0.42, 0.66)
			b.b_s = b.largo / c.v if huye else randf_range(0.42, 0.50)
			b.b_alto = randf_range(0.24, 0.34) if huye else 0.10
		else:
			b.largo = randf_range(1.2, 1.7) if huye else randf_range(0.35, 0.6)
			b.b_s = randf_range(0.46, 0.54) if huye else 0.50
			b.b_alto = randf_range(0.36, 0.50) if huye else 0.16
	b.brinco += delta / b.b_s
	var u: float = minf(b.brinco, 1.0)
	var aire := clampf((u - 0.20) / 0.62, 0.0, 1.0)
	b.y = 4.0 * aire * (1.0 - aire) * b.b_alto
	# casi todo el avance es en el aire
	var antes := clampf((u - delta / b.b_s - 0.20) / 0.62, 0.0, 1.0)
	# corriendo, el envion sigue tambien mientras toca el suelo
	var suelo := 0.45 if huye and conejo else 0.12
	var paso: float = lerpf(aire - antes, minf(delta / b.b_s, 1.0), suelo) * b.largo
	b.v = paso / maxf(delta, 0.001)
	_avanzar(b, _hacia(b.rumbo) * paso, delta)
	if b.tipo == "rana" and Terreno.costa(b.n.position) < -0.4 and u > 0.78:
		main.fisica.salpicar(b.n.position, Vector3.ZERO, 5, Color("a9cfe0"))
		main.golpe_sfx(0.15, 2.4)
		_quitar(b)
		return
	if b.brinco >= 1.0:
		b.brinco = -1.0

# ---------- los que vuelan ----------
func _volar(b: Dictionary, c: Dictionary, d: Vector3, cerca: bool, delta: float) -> void:
	var p: Vector3 = b.n.position
	if cerca and b.est != "huye":
		_a(b, "huye", 1.1)
		var a := atan2(d.z, d.x) + randf_range(-0.7, 0.7)
		b.meta = p + _hacia(a) * randf_range(3.5, 5.5)
		b.casa = b.meta
	elif b.est == "huye" and b.te > b.dur:
		_a(b, "quieto", randf_range(0.6, 1.4))
	if b.tipo == "libelula":
		# se queda en el aire y de golpe se cambia de lugar
		if b.est != "huye" and b.te > b.dur:
			_a(b, "quieto", randf_range(0.7, 2.2))
			b.meta = b.casa + _hacia(randf() * TAU) * randf_range(0.6, 2.8)
			b.casa += _hacia(randf() * TAU) * 0.6
		var tiembla := Vector3(sin(t * 2.3 + b.f), 0, cos(t * 1.9 + b.f * 2.0)) * 0.10
		var falta: Vector3 = b.meta + tiembla - p
		var quiere: Vector3 = (falta * 4.5).limit_length(c.v if b.est == "huye" else 4.2)
		b.dir = b.dir.lerp(quiere, 1.0 - exp(-9.0 * delta))
		b.fase += delta * 7.5
		b.y = 0.10 * sin(t * 1.7 + b.f) + 0.05 * sin(t * 4.1 + b.f)
	else:
		# revolotea: cambia de rumbo todo el tiempo y sube con cada aletazo
		var casa: Vector3 = b.casa - p
		var rumbo: float = sin(t * 0.9 + b.f) * 1.9 + sin(t * 2.1 + b.f * 3.0) * 1.1 + t * 0.35 + b.f
		var quiere := _hacia(rumbo) * 0.85 + casa * 0.28
		if b.est == "huye":
			quiere = (b.meta - p).normalized() * c.v + _hacia(rumbo) * 0.7
		var fuerza := 0.5 + 0.5 * sin(t * 1.3 + b.f * 2.0)      # ratos de aletear y ratos de planear
		b.fase += delta * lerpf(1.6, 4.6, fuerza if b.est != "huye" else 1.0)
		b.dir = b.dir.lerp(quiere, 1.0 - exp(-3.0 * delta))
		b.y = lerpf(b.y, 0.22 * sin(t * 0.8 + b.f) + 0.28 * fuerza + 0.05 * cos(b.fase * TAU), 1.0 - exp(-6.0 * delta))
	b.n.position = p + b.dir * delta
	b.v = b.dir.length()
	if absf(b.dir.x) > 0.35:
		b.lado = signf(b.dir.x)

# ---------- el dibujo ----------
func _dibujar(b: Dictionary, c: Dictionary, delta: float) -> void:
	# se da vuelta como una hoja de papel, rapido pero no de golpe
	b.cara = move_toward(b.cara, b.lado, delta * (11.0 if b.tipo != "cabra" else 7.0))
	var flip: bool = b.cara > 0.0
	var ancho := lerpf(0.34, 1.0, absf(b.cara))
	var ani: Animado = b.ani
	var n: int = c.n
	var g := 0.0                    # inclinacion: morro arriba al saltar, abajo al caer
	var alto_k := 1.0
	match b.tipo:
		"conejo", "rana":
			if b.brinco >= 0.0:
				var u: float = b.brinco
				var f := 0
				if b.tipo == "conejo":
					f = 3 if u < 0.13 else 4 if u < 0.30 else 5 if u < 0.56 else 6 if u < 0.78 else 7
				else:
					f = 2 if u < 0.18 else 3 if u < 0.34 else 4 if u < 0.60 else 5 if u < 0.80 else 6
				ani.poner(b.tex, n, 1, f, -1, 0.0, flip, "b%d" % f, 0.06)
				if u > 0.2 and u < 0.82:
					g = lerpf(0.16, -0.16, (u - 0.2) / 0.62) * clampf(b.b_alto * 4.0, 0.0, 1.0)
			elif b.tipo == "rana":
				var infla: bool = fmod(t * 0.9 + b.f, 1.0) < 0.42
				ani.poner(b.tex, n, 1, 1 if infla else 0, -1, 0.0, flip, "g%d" % int(infla), 0.16)
			else:
				var f: int = 1 if b.est == "alerta" else b.gesto
				ani.poner(b.tex, n, 1, f, -1, 0.0, flip, "q%d" % f, 0.16)
				if b.est == "quieto" and fmod(t + b.f, 1.7) < 0.7:      # mastica, o mueve la nariz
					alto_k = 1.0 + sin(t * 24.0) * 0.008
		"cangrejo":
			flip = false
			ancho = 1.0
			if b.v > 0.15:
				ani.ciclo(b.tex, n, 1, 2, 6, b.fase, b.lado > 0.0, "anda", 0.10)
			else:
				var f := 1 if b.est in ["alerta", "huye"] or b.gesto == 2 and fmod(t + b.f, 2.4) < 0.7 else 0
				ani.poner(b.tex, n, 1, f, -1, 0.0, b.lado > 0.0, "q%d" % f, 0.14)
		"cabra":
			if b.v > 0.12:
				ani.ciclo(b.tex, n, 1, 4, 8, b.fase, flip, "anda", 0.16)
				g = sin(b.fase * TAU * 2.0) * 0.022 * clampf(b.v / 4.0, 0.0, 1.0)
			else:
				var f := 3 if b.est in ["alerta", "huye"] else 0 if b.gesto == 0 else 1 + int(fmod(t * 0.8 + b.f, 1.0) < 0.45)
				ani.poner(b.tex, n, 1, f, -1, 0.0, flip, "q%d" % f, 0.14)
		"lagartija":
			if b.v > 0.1:
				ani.ciclo(b.tex, n, 1, 1, 8, b.fase, flip, "anda", 0.08)
			else:
				ani.poner(b.tex, n, 1, 0, -1, 0.0, flip, "q", 0.12)
		"libelula":
			ani.ciclo(b.tex, n, 1, 0, 4, b.fase, flip, "v")
			g = clampf(-b.v * 0.05, -0.28, 0.0)
		"polilla":
			var k: Array = [0, 1, 2, 3, 2, 1]
			var ff := fposmod(b.fase, 1.0) * 6.0
			ani.poner(b.tex, n, 1, k[int(ff) % 6], k[(int(ff) + 1) % 6], fposmod(ff, 1.0), false, "v")
			ancho = 1.0
			g = clampf(b.dir.x * 0.16, -0.3, 0.3)
			flip = false
	ani.mover(delta)
	b.ladea = lerpf(b.ladea, g, 1.0 - exp(-16.0 * delta))
	var tx: Texture2D = b.tex
	var alto: float = c.alto
	var w: float = alto * tx.get_width() / float(n) / tx.get_height()
	var pr := deg_to_rad(main.UPRIGHT_PITCH)
	var gira := Basis(Vector3.RIGHT, -pr) * Basis(Vector3.BACK, b.ladea * (1.0 if flip else -1.0))
	b.mi.transform = Transform3D(gira.scaled_local(Vector3(w * ancho, alto * alto_k, 1.0)),
		Vector3(0, cos(pr), -sin(pr)) * alto * 0.46 * alto_k + Vector3(0, c.get("vuela", 0.0) + b.y, 0))
