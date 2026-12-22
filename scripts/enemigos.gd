extends RefCounted
# Los Borrones: manchas de tinta viva que se comen el color de la isla. Malva no los mata: los pinta, y donde estaban queda una flor.
#   borron   salta y se tira encima            tintero  mantiene distancia y escupe tinta
#   rasgon   papel arrugado que embiste recto   pelusa   viruta de goma que vuela y cae en picada
# Avisan siempre antes de atacar y atacan de a dos como mucho. Aparecen lejos de las casas, solo cuando Malva camina y ya tiene el pincel.
# Dibujos: arte/<tipo>.png o textures/enemigos/<tipo>.png (tools/gen_enemigos.py), 9 cuadros: 0-1 quieto, 2-5 anda, 6 avisa, 7 ataca, 8 golpeado.

const ALTAR := Vector3(89.0, 0, 109.5)
const CUANTOS := 7
const TIPOS := {
	"borron": {"alto": 1.10, "vida": 3.0, "v": 2.0, "ve": 7.5, "avisa": 0.52, "ataca": 0.46, "cansa": 1.0, "desde": 2.5, "toca": 0.62, "da": 1},
	"tintero": {"alto": 1.22, "vida": 4.0, "v": 1.5, "ve": 9.5, "avisa": 0.62, "ataca": 0.34, "cansa": 1.7, "desde": 7.2, "toca": 0.0, "da": 2},
	"rasgon": {"alto": 1.16, "vida": 5.0, "v": 1.7, "ve": 8.5, "avisa": 0.70, "ataca": 1.15, "cansa": 1.3, "desde": 5.8, "toca": 0.70, "da": 2},
	"pelusa": {"alto": 0.90, "vida": 2.0, "v": 2.6, "ve": 8.0, "avisa": 0.50, "ataca": 0.80, "cansa": 0.9, "desde": 3.6, "toca": 0.58, "da": 1, "vuela": 1.05},
}
# quien vive en cada region
const DONDE := {
	Terreno.PLAYA: ["borron", "borron", "pelusa"], Terreno.MONTE: ["borron", "borron", "pelusa"], Terreno.SELVA: ["borron", "tintero", "pelusa"],
	Terreno.PANTANO: ["tintero", "borron", "tintero"], Terreno.LAGO: ["tintero", "borron"], Terreno.ALDEA: ["pelusa", "borron"],
	Terreno.MONTES: ["rasgon", "pelusa", "rasgon"], Terreno.SAL: ["rasgon", "rasgon", "pelusa"], Terreno.CRATER: ["rasgon", "tintero", "borron"],
}
const FLORES := [Color("9662be"), Color("de845c"), Color("6896c8")]
const CUADROS := 9

var main: Node
var l: Array[Dictionary] = []
var bolas: Array[Dictionary] = []      # tinta escupida
var flores: Array[Dictionary] = []
var flor_n := 0
var pintados := 0
var falta := 12.0                      # segundos caminando hasta el proximo grupo
var t := 0.0
var prueba := {}                       # los tres primeros: {quedan, vivos}
var altar: MeshInstance3D
var altar_luz: Node3D

func _init(m: Node) -> void:
	main = m
	for i in CUANTOS:
		var n := Node3D.new()
		main.add_child(n)
		n.visible = false
		var mat := ShaderMaterial.new()
		mat.shader = load("res://shaders/character_sprite.gdshader")
		for k: Array in [["noise_tex", main.noise_tex], ["hair_top", 0.0], ["cloth_from", 2.0], ["frames", 9.0], ["rows", 1.0]]:
			mat.set_shader_parameter(k[0], k[1])
		main._sombra_redonda(n, Vector3(0, 0, -0.03), 0.85, 0.38)
		var mi: MeshInstance3D = main._upright(n, Vector3.ZERO, Vector2.ONE, mat)
		l.append({"n": n, "mi": mi, "mat": mat, "ani": Animado.new(mat), "tipo": "", "f": randf() * 9.0})
	for i in 5:
		var bm := ShaderMaterial.new()
		bm.shader = load("res://shaders/soft_sprite.gdshader")
		bm.set_shader_parameter("tex", main.round_tex)
		bm.set_shader_parameter("color", Color("352c50"))
		bm.set_shader_parameter("opacity", 0.95)
		var mi: MeshInstance3D = main._upright(main, Vector3.ZERO, Vector2(0.34, 0.34), bm)
		mi.visible = false
		bolas.append({"mi": mi, "mat": bm, "va": false, "p": Vector3.ZERO, "v": Vector3.ZERO, "mia": false})
	for i in 12:
		var fm := ShaderMaterial.new()
		fm.shader = load("res://shaders/character_sprite.gdshader")
		for k: Array in [["tex", _hoja("flor")], ["noise_tex", main.noise_tex], ["hair_top", 0.0], ["cloth_from", 2.0], ["frames", 3.0], ["rows", 1.0]]:
			fm.set_shader_parameter(k[0], k[1])
		var mi: MeshInstance3D = main._upright(main, Vector3.ZERO, Vector2(0.56, 0.70), fm)
		mi.visible = false
		flores.append({"mi": mi, "mat": fm, "t": 99.0})
	main.reserved.append({"p": ALTAR, "r": 3.0})
	altar = main.playa._cosa("altar_1", ALTAR, 2.3, [[-0.42, -0.12, 0.42, 0.42, -0.12]])
	main.recoleccion.accion({"id": "pincel", "p": ALTAR + Vector3(0, 0, 0.7), "r": 1.9, "alto": 2.6, "verbo": "Tomar", "nombre": "el pincel",
		"si": func() -> bool: return not main.combate.tiene and main.historia.numero() >= main.historia.numero("pincel"), "hacer": _tomar_pincel})

func _hoja(n: String) -> Texture2D:
	var propia: Texture2D = main._sheet("res://arte/%s.png" % n)
	return propia if propia != null else main._sheet("res://textures/enemigos/%s.png" % n)

func mostrar_altar() -> void:
	altar.material_override = main._mat_pintado(main.playa.dibujo("altar_0" if main.combate.tiene else "altar_1"))

func _tomar_pincel() -> void:
	main.gestos.hacer(main.gestos.ALCANZAR, ALTAR, true, func() -> void:
		main.combate.tiene = true
		mostrar_altar()
		main._sfx("mejora")
		main.fisica.salpicar(ALTAR + Vector3(0, 1.0, 0.2), Vector3.ZERO, 12, Color("7b4fa0"))
		for i in 6:
			main._ground_mark(ALTAR + Vector3(randf_range(-1.6, 1.6), 0, randf_range(-0.4, 1.8)), Vector2(1.3, 1.1), randf() * TAU, main.gota_texs[i % 4], FLORES[i % 3], 8.0, 0.4)
		main.historia.con_pincel())

# ---------- los tres primeros ----------
func empezar_prueba(cuantos := 3) -> void:
	limpiar()
	prueba = {"quedan": cuantos}

func _prueba(yo: Vector3) -> void:
	if prueba.is_empty() or yo.distance_to(ALTAR) > 13.0:
		return
	if l.any(func(b: Dictionary) -> bool: return b.tipo != ""):
		return
	if prueba.quedan <= 0:
		prueba = {}
		main.historia.prueba_lista()
		return
	# primero uno solo, para aprender; despues los que falten, juntos
	var n: int = 1 if prueba.quedan == 3 else prueba.quedan
	for i in n:
		var p := ALTAR + Vector3(-5.2 + i * 3.4, 0, 4.6 - i * 1.0)
		p = main._chocar(p, 0.4, false)
		_poner_en(p, "borron", true)

# ---------- aparecer ----------
func _lejos_de_todo(p: Vector3) -> bool:
	if p.distance_to(main.playa.BASE) < 27.0 or p.distance_to(main.playa.POZA) < 12.0 or p.distance_to(main.aldea.PLAZA) < 42.0 or p.distance_to(ALTAR) < 9.0:
		return false
	for q: Dictionary in main.lugares.lista:
		var e: Vector2 = main.lugares.en_juego(q)
		if e.distance_to(Vector2(p.x, p.z)) < 13.0:
			return false
	return true

func _sirve(p: Vector3) -> bool:
	if not (Terreno.viejo(p) or Terreno.costa(p) > 2.2) or Terreno.cerrado(p) < 1.0 or Terreno.en_puente(p):
		return false
	return main._chocar(p, 0.45, false).distance_to(p) < 0.02

func _aparecer(yo: Vector3) -> void:
	var v: Vector3 = main.vel
	var a0 := atan2(v.z, v.x)
	var noche: bool = main.cielo.es_noche()
	var n := 1 + (randi() % 2) + (1 if noche and pintados > 6 else 0)
	if pintados < 4:
		n = 1
	for intento in 6:
		var a := a0 + randf_range(-1.0, 1.0)
		var c := yo + Vector3(cos(a) * 15.0, 0, sin(a) * 12.5)
		if not _lejos_de_todo(c) or not _sirve(c):
			continue
		var quienes: Array = DONDE[Terreno.cual(c)]
		if pintados < 5:
			quienes = ["borron"]
		for i in n:
			var p := c + Vector3(randf_range(-2.2, 2.2), 0, randf_range(-1.6, 1.6)) * (0.0 if i == 0 else 1.0)
			if _sirve(p):
				_poner_en(p, quienes[randi() % quienes.size()])
		falta = randf_range(20.0, 34.0) * (0.75 if noche else 1.0)
		return
	falta = 2.5

func _poner_en(p: Vector3, tipo: String, de_prueba := false) -> Dictionary:
	for b: Dictionary in l:
		if b.tipo == "":
			b.merge({"tipo": tipo, "tex": _hoja(tipo), "est": "nace", "te": 0.0, "dur": 0.55, "vida": TIPOS[tipo].vida, "v": Vector3.ZERO, "golpe": Vector3.ZERO,
				"lado": 1.0 if p.x > main.player.position.x else -1.0, "fase": randf(), "y": 0.0, "casa": p, "meta": p, "dir": Vector3.RIGHT, "marca": 0.0, "flash": 0.0,
				"a": 1.0, "prueba": de_prueba, "ladea": 0.0, "espera": randf_range(0.3, 1.2), "orbita": randf() * TAU, "toco": false, "color": FLORES[randi() % 3], "gotea": 0.0, "pint": 0.0}, true)
			b.cara = b.lado
			b.n.position = p
			b.n.visible = true
			b.ani.prev = {}
			for k: Array in [["b_mix", 0.0], ["alpha_mul", 1.0], ["pintado", 0.0], ["pinta_col", b.color], ["destello", 0.0]]:
				b.mat.set_shader_parameter(k[0], k[1])
			return b
	return {}

func _quitar(b: Dictionary) -> void:
	b.tipo = ""
	b.n.visible = false

func limpiar() -> void:
	for b: Dictionary in l:
		_quitar(b)
	for q: Dictionary in bolas:
		q.va = false
		q.mi.visible = false

func vivos() -> int:
	return l.filter(func(b: Dictionary) -> bool: return b.tipo != "").size()

func peleando() -> bool:
	return l.any(func(b: Dictionary) -> bool: return b.tipo != "" and b.est in ["ve", "sigue", "avisa", "ataca", "cansa", "duele"])

# ---------- lo que le hace Malva ----------
func apuntar(p: Vector3, dir: Vector3, hasta: float, abre := 1.25) -> Dictionary:
	var mejor := {}
	var menor := 1e9
	for b: Dictionary in l:
		if b.tipo == "" or b.est in ["pinta", "nace"]:
			continue
		var d: Vector3 = b.n.position - p
		d.y = 0.0
		var a := absf(wrapf(atan2(d.z, d.x) - atan2(dir.z, dir.x), -PI, PI))
		if d.length() > hasta or a > abre and d.length() > 0.9:
			continue
		var v := d.length() + a * (1.4 if abre < 3.0 else 0.3)
		if v < menor:
			menor = v
			mejor = b
	return mejor

# cuantos toco de nuevo este golpe
func golpear(p: Vector3, dir: Vector3, alcance: float, abre: float, dano: float, empuja: float, marca: bool, ya: Dictionary) -> int:
	var n := 0
	for i in l.size():
		var b: Dictionary = l[i]
		if b.tipo == "" or b.est == "pinta" or ya.has(i):
			continue
		var d: Vector3 = b.n.position - p
		d.y = 0.0
		if d.length() > alcance + 0.35 or d.length() > 0.7 and absf(wrapf(atan2(d.z, d.x) - atan2(dir.z, dir.x), -PI, PI)) > abre:
			continue
		ya[i] = true
		n += 1
		var cuanto := dano
		if b.marca > 0.0:
			cuanto *= 1.5
		if b.est == "avisa" and main.habilidades.tiene("lectura_larga"):
			cuanto *= 2.0
			main.recoleccion.flotar("¡Justo ahí!", Color("2f7f78"))
		if marca:
			b.marca = 6.0 if main.habilidades.tiene("tinta_marca") else 4.0
			main._sfx("marca")
		_herir(b, cuanto, d.normalized() if d.length() > 0.05 else dir, empuja)
	for i in bolas.size():
		var q: Dictionary = bolas[i]
		if q.va and not q.mia and q.p.distance_to(p + Vector3(0, 0.7, 0)) < alcance + 0.4:
			if main.habilidades.tiene("espejo"):
				q.mia = true
				var b := apuntar(p, -q.v.normalized(), 14.0)
				var hacia: Vector3 = b.n.position - q.p if not b.is_empty() else -q.v
				hacia.y = 0.0
				q.v = hacia.normalized() * 11.0 + Vector3(0, 1.4, 0)
				q.mat.set_shader_parameter("color", Color("7b4fa0"))
				main._sfx("marca")
			else:
				_reventar(q, true)
			n += 1
	return n

func _herir(b: Dictionary, dano: float, hacia: Vector3, empuja: float) -> void:
	b.vida -= dano
	b.flash = 1.0
	b.golpe = hacia * empuja * (0.55 if b.tipo == "rasgon" else 1.0)
	b.lado = -signf(hacia.x) if absf(hacia.x) > 0.2 else b.lado
	main.fisica.salpicar(b.n.position + Vector3(0, 0.5 + b.y, 0.1), hacia * 2.0, 6, b.color)
	if b.vida <= 0.0:
		_a(b, "pinta", 0.5)
		return
	# el papel en plena embestida no se detiene
	if not (b.tipo == "rasgon" and b.est == "ataca"):
		_a(b, "duele", 0.34)

func _florecer(b: Dictionary) -> void:
	var p: Vector3 = b.n.position
	var c: Dictionary = TIPOS[b.tipo]
	pintados += 1
	main._sfx("pintar")
	main.fisica.salpicar(p + Vector3(0, 0.6, 0), Vector3.ZERO, 12, b.color)
	for i in 3:
		main._ground_mark(p + Vector3(randf_range(-0.7, 0.7), 0, randf_range(-0.5, 0.6)), Vector2(1.5, 1.2) * randf_range(0.8, 1.4), randf() * TAU, main.gota_texs[randi() % 4], b.color.lightened(0.15 * i), 14.0, 0.4)
	main.frame_stamps.append({"pos": Vector2(p.x, p.z) * main.PX_PER_M, "angle": 0.0, "size": Vector2(6, 5) * main.PX_PER_M, "alpha": 1.0, "tex": main.round_tex})
	var q: Dictionary = flores[flor_n]
	flor_n = (flor_n + 1) % flores.size()
	q.t = 0.0
	q.p = p
	q.mat.set_shader_parameter("frame", float(FLORES.find(b.color)))
	q.mat.set_shader_parameter("alpha_mul", 1.0)
	q.mi.visible = true
	main.habilidades.sumar(int(c.da))
	if b.prueba and not prueba.is_empty():
		prueba.quedan -= 1
	main.historia.una_vez("primer_borron")
	_quitar(b)

# ---------- en vivo ----------
func _a(b: Dictionary, est: String, dur := 1.0) -> void:
	b.est = est
	b.te = 0.0
	b.dur = dur

func mover(delta: float, pausado: bool) -> void:
	t += delta
	_mover_flores(delta)
	if pausado:
		return
	var yo: Vector3 = main.player.position
	_prueba(yo)
	if main.combate.tiene and prueba.is_empty() and not main.historia.en_tutorial() and vivos() == 0 and main.vel.length() > 1.0:
		falta -= delta
		if falta <= 0.0:
			_aparecer(yo)
	var dt := delta if main.combate.pausa <= 0.0 else delta * 0.06
	var atacan := l.filter(func(b: Dictionary) -> bool: return b.tipo != "" and b.est in ["avisa", "ataca"]).size()
	for b: Dictionary in l:
		if b.tipo == "":
			continue
		var c: Dictionary = TIPOS[b.tipo]
		var d: Vector3 = yo - b.n.position
		d.y = 0.0
		if d.length() > 27.0:
			_quitar(b)
			continue
		b.te += dt
		b.marca = maxf(0.0, b.marca - dt)
		b.flash = maxf(0.0, b.flash - dt * 6.0)
		if b.est == "avisa" and b.te <= dt:
			atacan += 1
		_pensar(b, c, d, dt, atacan)
		if b.tipo == "":
			continue
		_andar(b, c, d, dt)
		_dibujar(b, c, dt)
	_mover_bolas(dt, yo)

func _pensar(b: Dictionary, c: Dictionary, d: Vector3, delta: float, atacan: int) -> void:
	var lejos := d.length()
	var ve: float = c.ve * (0.65 if main.habilidades.tiene("paso_zorro") else 1.0) * (0.8 if main.vel.length() < 2.5 else 1.0)
	var p: Vector3 = b.n.position
	match b.est:
		"nace":
			if b.te > b.dur:
				_a(b, "ronda", randf_range(1.0, 2.5))
		"ronda":
			if lejos < ve or b.prueba and lejos < 12.0:
				_a(b, "ve", 0.42)
				main._sfx("borron")
			elif b.te > b.dur:
				b.meta = b.casa + Vector3(randf_range(-3, 3), 0, randf_range(-2.4, 2.4)) if randf() < 0.6 else p
				_a(b, "ronda", randf_range(1.4, 3.4))
		"ve":
			b.lado = signf(d.x) if absf(d.x) > 0.2 else b.lado
			if b.te > b.dur:
				_a(b, "sigue")
				b.espera = randf_range(0.2, 0.9)
		"sigue":
			b.espera -= delta
			if lejos > ve + 6.0 or p.distance_to(main.aldea.PLAZA) < 36.0 or p.distance_to(main.playa.BASE) < 16.0:
				b.casa = p
				_a(b, "ronda", 1.0)
			elif b.espera <= 0.0 and lejos < c.desde and (b.tipo != "tintero" or lejos > 2.2) and atacan < (1 if b.prueba else 2) and b.y < 0.05 + c.get("vuela", 0.0):
				b.dir = d.normalized() if lejos > 0.05 else Vector3.RIGHT
				_a(b, "avisa", c.avisa)
				b.v = Vector3.ZERO
		"avisa":
			# apunta hasta la mitad del aviso; despues ya no corrige: ahi se esquiva
			if b.te < c.avisa * 0.55 and lejos > 0.05:
				b.dir = d.normalized()
			b.lado = signf(b.dir.x) if absf(b.dir.x) > 0.1 else b.lado
			if b.te > b.dur:
				_a(b, "ataca", c.ataca)
				b.toco = false
				b.meta = p
				if b.tipo == "tintero":
					_escupir(b, d)
		"ataca":
			var y: float = b.y + (float(c.vuela) if c.has("vuela") else 0.0)
			if c.toca > 0.0 and not b.toco and lejos < c.toca + 0.12 and y < 1.0:
				b.toco = main.combate.recibir(1.0, p)
				if b.toco and b.tipo == "rasgon":
					_a(b, "cansa", c.cansa)
			if b.te > b.dur:
				_a(b, "cansa", c.cansa)
		"cansa":
			if b.te > b.dur:
				_a(b, "sigue")
				b.espera = randf_range(0.5, 1.6)
		"duele":
			if b.te > b.dur:
				_a(b, "sigue")
				b.espera = randf_range(0.35, 1.0)
		"pinta":
			if b.te > b.dur:
				_florecer(b)

# hacia donde quiere ir y a que paso
func _andar(b: Dictionary, c: Dictionary, d: Vector3, delta: float) -> void:
	var lejos := d.length()
	var hacia := d / maxf(lejos, 0.01)
	var quiere := Vector3.ZERO
	var p: Vector3 = b.n.position
	match b.est:
		"ronda":
			var m: Vector3 = b.meta - p
			m.y = 0.0
			quiere = m.normalized() * c.v * 0.45 if m.length() > 0.4 else Vector3.ZERO
		"sigue":
			var ronda: Vector3 = hacia.rotated(Vector3.UP, PI * 0.5) * (1.0 if b.f > 4.5 else -1.0)
			var gusta: float = {"borron": 1.7, "tintero": 5.4, "rasgon": 4.2, "pelusa": 2.8}[b.tipo]
			var tira := clampf((lejos - gusta) * 0.9, -1.0, 1.0)
			quiere = (hacia * tira + ronda * (1.0 - absf(tira)) * 0.6 * sin(t * 0.7 + b.f)).limit_length(1.0) * c.v
		"cansa":
			if b.tipo == "pelusa":
				quiere = -hacia * 1.6
	# no se amontonan
	for o: Dictionary in l:
		if o.tipo != "" and o != b:
			var s: Vector3 = p - o.n.position
			s.y = 0.0
			if s.length() < 1.1 and s.length() > 0.01:
				quiere += s.normalized() * (1.1 - s.length()) * 2.0
	if absf(quiere.x) > 0.25 and b.est in ["ronda", "sigue"]:
		b.lado = signf(d.x) if b.est == "sigue" and b.tipo == "tintero" else signf(quiere.x)
	var paso := Vector3.ZERO
	match b.tipo:
		"borron":
			# avanza a saltos: se agacha, sale, cae y recien ahi vuelve a apoyarse
			if b.est == "ataca":
				var u := clampf(b.te / b.dur, 0.0, 1.0)
				b.y = 4.0 * u * (1.0 - u) * 0.62
				paso = b.dir * 2.75 / b.dur * delta
			elif b.est in ["ronda", "sigue", "ve"]:
				if quiere.length() > 0.2 or fposmod(b.fase, 1.0) > 0.22:
					b.fase += delta / (0.62 if b.est == "sigue" else 0.80)
				var u := fposmod(b.fase, 1.0)
				var aire := clampf((u - 0.24) / 0.50, 0.0, 1.0)
				b.y = 4.0 * aire * (1.0 - aire) * (0.34 if b.est == "sigue" else 0.2)
				b.v = b.v.lerp(quiere, 1.0 - exp(-7.0 * delta))
				paso = b.v * (2.0 if aire > 0.0 and aire < 1.0 else 0.0) * delta
			else:
				b.y = move_toward(b.y, 0.0, delta * 4.0)
		"rasgon":
			if b.est == "ataca":
				var arranque := smoothstep(0.0, 0.25, b.te) * (1.0 - smoothstep(b.dur - 0.25, b.dur, b.te))
				b.v = b.dir * 7.2 * arranque
				if fmod(b.te, 0.16) < delta:
					main.combate.polvo(p, -b.dir, 1)
			else:
				b.v = b.v.lerp(quiere, 1.0 - exp(-5.0 * delta))
			paso = b.v * delta
			b.fase += b.v.length() * delta / 0.95
		"tintero":
			b.v = b.v.lerp(quiere, 1.0 - exp(-6.0 * delta))
			paso = b.v * delta
			b.fase += b.v.length() * delta / 0.55
		"pelusa":
			b.fase += delta * (6.5 if b.est == "avisa" else 3.6)
			var sube := 0.16 * sin(t * 2.1 + b.f)
			if b.est == "ataca":
				# cae en picada, pasa por donde estaba Malva y vuelve a subir
				var u := clampf(b.te / b.dur, 0.0, 1.0)
				b.y = lerpf(b.y, -0.78 * sin(PI * u), 1.0 - exp(-16.0 * delta))
				b.v = b.dir * 6.4 * sin(PI * clampf(u * 0.92 + 0.08, 0.0, 1.0))
			else:
				b.y = lerpf(b.y, 0.42 if b.est == "avisa" else sube, 1.0 - exp(-5.0 * delta))
				b.v = b.v.lerp(quiere, 1.0 - exp(-3.2 * delta))
			paso = b.v * delta
	paso += b.golpe * delta
	b.golpe *= exp(-7.5 * delta)
	var q: Vector3 = p + paso
	if not Terreno.viejo(q) and (Terreno.costa(q) < 0.9 or Terreno.cerrado(q) < 1.0):
		if b.tipo == "rasgon" and b.est == "ataca":
			_a(b, "cansa", 1.9)
		return
	if c.has("vuela"):
		b.n.position = q
		return
	var libre: Vector3 = main._chocar(q, 0.30, false)
	if b.tipo == "rasgon" and b.est == "ataca" and libre.distance_to(q) > 0.03:
		# se estrello: queda mareado
		_a(b, "cansa", 2.3)
		b.golpe = -b.dir * 2.5
		main.golpe_sfx(0.9, 0.8)
		main.combate.temblar(0.05)
		main.fisica.hojas_desde(b.n.position + Vector3(0, 1.0, 0.2), 4)
	b.n.position = libre

func _dibujar(b: Dictionary, c: Dictionary, delta: float) -> void:
	b.cara = move_toward(b.cara, b.lado, delta * 10.0)
	var flip: bool = b.cara > 0.0
	var ani: Animado = b.ani
	var ancho := lerpf(0.4, 1.0, absf(b.cara))
	var alto_k := 1.0
	var g := 0.0
	var f0 := int(fmod(t * 1.3 + b.f, 1.0) < 0.5)
	match b.est:
		"avisa":
			ani.poner(b.tex, CUADROS, 1, 6, -1, 0.0, flip, "avisa", 0.10)
			var u: float = clampf(b.te / b.dur, 0.0, 1.0)
			alto_k = 1.0 - 0.14 * smoothstep(0.0, 0.6, u) + sin(b.te * 46.0) * 0.012 * u
			ancho *= 1.0 + 0.08 * u
		"ataca":
			if b.tipo == "rasgon":
				ani.ciclo(b.tex, CUADROS, 1, 2, 4, b.fase, flip, "anda", 0.05)
				g = 0.10
			else:
				ani.poner(b.tex, CUADROS, 1, 7, -1, 0.0, flip, "ataca", 0.05)
			if b.tipo == "pelusa":
				g = 0.35 * cos(PI * clampf(b.te / b.dur, 0.0, 1.0))
		"duele", "pinta":
			ani.poner(b.tex, CUADROS, 1, 8, -1, 0.0, flip, "duele", 0.04)
			g = -0.16 * (1.0 - clampf(b.te / b.dur, 0.0, 1.0))
		_:
			if b.tipo == "borron":
				var u := fposmod(b.fase, 1.0)
				var k := 0 if u < 0.10 else 2 if u < 0.24 else 3 if u < 0.40 else 4 if u < 0.72 else 5
				if b.est == "cansa" or b.v.length() < 0.15 and u < 0.24:
					ani.poner(b.tex, CUADROS, 1, f0, -1, 0.0, flip, "q%d" % f0, 0.25)
				else:
					ani.poner(b.tex, CUADROS, 1, k, -1, 0.0, flip, "s%d" % k, 0.07)
			elif b.tipo == "pelusa" or b.v.length() > 0.25:
				ani.ciclo(b.tex, CUADROS, 1, 2, 4, b.fase, flip, "anda", 0.10)
			else:
				ani.poner(b.tex, CUADROS, 1, f0, -1, 0.0, flip, "q%d" % f0, 0.25)
			if b.est == "cansa" and b.tipo == "rasgon":
				g = sin(b.te * 9.0) * 0.07 * (1.0 - b.te / b.dur)
	ani.mover(delta)
	if b.est == "nace":
		var u: float = clampf(b.te / b.dur, 0.0, 1.0)
		alto_k = lerpf(0.08, 1.0, smoothstep(0.0, 1.0, u))
		ancho *= lerpf(1.7, 1.0, smoothstep(0.2, 1.0, u))
	elif b.est == "pinta":
		var u: float = clampf(b.te / b.dur, 0.0, 1.0)
		alto_k = 1.0 + 0.28 * u
		b.mat.set_shader_parameter("alpha_mul", 1.0 - smoothstep(0.6, 1.0, u))
	# el color que ya le puso el pincel es la cuenta de lo que le queda
	b.pint = lerpf(b.pint, 1.0 if b.est == "pinta" else (1.0 - maxf(b.vida, 0.0) / float(c.vida)) * 0.85, 1.0 - exp(-10.0 * delta))
	b.mat.set_shader_parameter("pintado", b.pint)
	var destello: float = b.flash * 0.75
	var col := Color("fffdf6")
	if destello < 0.05 and b.est == "avisa":
		destello = 0.34 * (0.5 + 0.5 * sin(b.te * 24.0))
		col = Color("f0b04a")
	elif destello < 0.05 and b.marca > 0.0:
		destello = 0.22 + 0.10 * sin(t * 6.0)
		col = Color("7b4fa0")
		b.gotea -= delta
		if b.gotea <= 0.0:
			b.gotea = 0.5
			main.fisica.salpicar(b.n.position + Vector3(0, 0.6 + b.y, 0.1), Vector3(0, -1.2, 0), 1, Color("7b4fa0"))
	b.mat.set_shader_parameter("destello", destello)
	b.mat.set_shader_parameter("destello_col", col)
	b.ladea = lerpf(b.ladea, g, 1.0 - exp(-18.0 * delta))
	var tx: Texture2D = b.tex
	var alto: float = c.alto
	var w: float = alto * tx.get_width() / float(CUADROS) / tx.get_height()
	var pr := deg_to_rad(main.UPRIGHT_PITCH)
	var gira := Basis(Vector3.RIGHT, -pr) * Basis(Vector3.BACK, b.ladea * (-1.0 if flip else 1.0))
	b.mi.transform = Transform3D(gira.scaled_local(Vector3(w * ancho, alto * alto_k, 1.0)), Vector3(0, cos(pr), -sin(pr)) * alto * 0.40 * alto_k + Vector3(0, c.get("vuela", 0.0) + b.y, 0))

# ---------- tinta escupida ----------
func _escupir(b: Dictionary, d: Vector3) -> void:
	for q: Dictionary in bolas:
		if q.va:
			continue
		q.va = true
		q.mia = false
		q.p = b.n.position + Vector3(b.lado * 0.3, 0.95, 0.05)
		# apunta a donde va a estar, no del todo
		var meta: Vector3 = d + main.vel * 0.35
		var seg := clampf(meta.length() / 7.5, 0.45, 1.1)
		q.v = Vector3(meta.x / seg, (0.5 - 0.95 + 4.9 * seg * seg) / seg, meta.z / seg)
		q.mat.set_shader_parameter("color", Color("352c50"))
		q.mi.visible = true
		main._sfx("escupe")
		return

func _reventar(q: Dictionary, en_aire := false) -> void:
	q.va = false
	q.mi.visible = false
	var c := Color("7b4fa0") if q.mia else Color("453a66")
	main.fisica.salpicar(q.p, Vector3.ZERO, 5, c)
	if not en_aire:
		main._ground_mark(Vector3(q.p.x, 0, q.p.z), Vector2(1.1, 0.9), randf() * TAU, main.gota_texs[randi() % 4], c, 5.0, 0.15)

func _mover_bolas(delta: float, yo: Vector3) -> void:
	for q: Dictionary in bolas:
		if not q.va:
			continue
		q.v.y -= 9.8 * delta * (0.25 if q.mia else 1.0)
		q.p += q.v * delta
		q.mi.position = q.p
		q.mi.scale = Vector3(0.34, 0.34 * (1.0 + minf(absf(q.v.y) * 0.05, 0.5)), 1.0)
		if q.mia:
			for b: Dictionary in l:
				if b.tipo != "" and b.est != "pinta" and Vector2(b.n.position.x - q.p.x, b.n.position.z - q.p.z).length() < 0.7:
					_herir(b, 2.5, Vector3(q.v.x, 0, q.v.z).normalized(), 5.0)
					_reventar(q, true)
					break
		elif q.p.y < 1.5 and Vector2(yo.x - q.p.x, yo.z - q.p.z).length() < 0.48:
			if main.combate.recibir(1.0, q.p - q.v.normalized()):
				_reventar(q, true)
		if q.va and q.p.y <= 0.0:
			_reventar(q)

# ---------- lo que queda ----------
func _mover_flores(delta: float) -> void:
	for q: Dictionary in flores:
		if q.t > 60.0:
			continue
		q.t += delta
		var k: float = smoothstep(0.0, 1.0, clampf(q.t / 0.8, 0.0, 1.0))
		var pr := deg_to_rad(main.UPRIGHT_PITCH)
		q.mi.scale = Vector3(0.56 * lerpf(0.5, 1.0, k), 0.70 * maxf(k, 0.02), 1.0)
		q.mi.position = q.p + Vector3(0, cos(pr), -sin(pr)) * 0.34 * k
		q.mi.rotation = Vector3(-pr, 0, sin(t * 1.4 + q.p.x) * 0.05)
		if q.t > 52.0:
			q.mat.set_shader_parameter("alpha_mul", clampf((60.0 - q.t) / 8.0, 0.0, 1.0))
		if q.t > 60.0:
			q.mi.visible = false

# Lentejo sabe leer cuando van a atacar: los rodea con un trazo
func dibujar(capa: Control) -> void:
	if not main.habilidades.tiene("lectura_larga") or main.lentejo_n.donde != "hombro":
		return
	for b: Dictionary in l:
		if b.tipo == "" or b.est != "avisa":
			continue
		var c: Dictionary = TIPOS[b.tipo]
		var q: Vector2 = main.camera.unproject_position(b.n.position + Vector3(0, b.y + c.get("vuela", 0.0), -0.3))
		var u: float = clampf(b.te / b.dur, 0.0, 1.0)
		var pts := PackedVector2Array()
		for i in 28:
			pts.append(q + Vector2.from_angle(TAU * i / 26.0 - 1.2) * (lerpf(62.0, 36.0, u) + i * 0.12))
		capa.draw_polyline(pts, Color("f5f1e8", 0.8), 7.0, true)
		capa.draw_polyline(pts, Color("2f7f78", 0.9), 3.2, true)
