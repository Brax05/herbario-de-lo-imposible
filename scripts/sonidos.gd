extends RefCounted
# Que suena en cada parte de la isla: el fondo de cada region, los lugares (agua, ruinas, mina, buhos...), los tambores de la pelea
# y con que suena cada paso. Los sonidos los hace tools/gen_sonidos.py. Solo toca lo que se oye: lo demas esta detenido.

const REGION := {Terreno.PANTANO: "zona_pantano", Terreno.SELVA: "zona_selva", Terreno.MONTES: "zona_montes", Terreno.SAL: "zona_sal", Terreno.CRATER: "zona_crater"}
const CALLADO := -48.0

var main: Node
var pistas := {}                 # nombre -> {ap, meta (0..1), va (0..1), db}
var pasos := {}
var sitios: Array = []           # [sonido, donde, radio, volumen en dB, condicion o null]
var t := 0.0

func _init(m: Node) -> void:
	main = m
	for n: String in ["arena", "madera", "piedra", "agua", "sal"]:
		pasos[n] = load("res://audio/paso_%s.wav" % n)
	pasos["pasto"] = load("res://audio/paso.wav")
	var p: GDScript = load("res://scripts/parajes.gd")
	var despierta := func() -> bool: return main.regiones.maquina
	var noche := func() -> bool: return main.cielo.es_noche()
	sitios = [
		["lugar_ruina", main.RUIN_POS, 15.0, -15.0, null], ["lugar_ruina", main.enemigos.ALTAR, 13.0, -13.0, null], ["lugar_ruina", p.TEMPLO, 22.0, -11.0, null], ["lugar_ruina", p.CIUDAD, 40.0, -11.0, null],
		["lugar_lluvia", p.LLUVIA, 17.0, -9.0, null], ["lugar_mina", p.MINA, 26.0, -10.0, null], ["lugar_buho", p.ARCHIVO, 32.0, -10.0, noche],
		["lugar_maquina", p.MAQUINA, 28.0, -9.0, despierta], ["lugar_corazon", p.CORAZON, 45.0, -5.0, null], ["lugar_aldea", main.aldea.PLAZA, 34.0, -15.0, null],
		["lugar_agua", main.playa.POZA, 11.0, -13.0, null], ["lugar_agua", Terreno.PUENTE, 20.0, -9.0, null],
	]

func _pista(n: String, db: float, bus := "Efectos") -> Dictionary:
	if not pistas.has(n):
		var w: AudioStreamWAV = load("res://audio/%s.wav" % n)
		w.loop_mode = AudioStreamWAV.LOOP_FORWARD
		w.loop_begin = 0
		w.loop_end = int(w.get_length() * w.mix_rate)
		var ap := AudioStreamPlayer.new()
		ap.stream = w
		ap.bus = bus
		ap.volume_db = CALLADO
		main.add_child(ap)
		pistas[n] = {"ap": ap, "meta": 0.0, "va": 0.0, "db": db}
	return pistas[n]

func mover(delta: float) -> void:
	t -= delta
	if t <= 0.0:
		t = 0.25
		_escuchar()
	for n: String in pistas:
		var q: Dictionary = pistas[n]
		if q.va == q.meta and q.va == 0.0:
			continue
		q.va = move_toward(q.va, q.meta, delta * (1.6 if n == "pelea" and q.meta > q.va else 0.45))
		var ap: AudioStreamPlayer = q.ap
		ap.volume_db = lerpf(CALLADO, q.db, sqrt(q.va))
		if q.va > 0.0 and not ap.playing:
			ap.play(0.0 if n == "pelea" else randf() * ap.stream.get_length() * 0.9)
		elif q.va <= 0.0 and ap.playing:
			ap.stop()

func _escuchar() -> void:
	for n: String in pistas:
		pistas[n].meta = 0.0
	if main.in_menu or main.cine.activa:
		return
	var yo: Vector3 = main.player.position
	var reg := Terreno.cual(yo)
	if REGION.has(reg):
		_pista(REGION[reg], -13.0).meta = 1.0
	# el agua: mar en la playa y los acantilados; rio y lago en lo demas
	if not Terreno.viejo(yo):
		var orilla := 1.0 - smoothstep(2.0, 30.0 if reg == Terreno.PLAYA else 12.0, Terreno.costa(yo))
		if orilla > 0.02:
			var mar := reg in [Terreno.PLAYA, Terreno.SAL]
			var q := _pista("zona_mar" if mar else "lugar_agua", -9.0)
			q.meta = maxf(q.meta, orilla)
	for s: Array in sitios:
		var d: float = yo.distance_to(s[1])
		if d < s[2] and (s[4] == null or s[4].call()):
			var q := _pista(s[0], s[3])
			q.meta = maxf(q.meta, 1.0 - smoothstep(s[2] * 0.25, s[2], d))
	if main.combate.pelea > 0.05 and not main.en_escena:
		_pista("pelea", -11.0, "Musica").meta = 1.0

func de_paso(p: Vector3) -> AudioStream:
	if Terreno.en_puente(p):
		return pasos.madera
	if Terreno.cerca_del_agua(p, 1.1):
		return pasos.agua
	match Terreno.cual(p):
		Terreno.SAL: return pasos.sal
		Terreno.MONTES, Terreno.LAGO: return pasos.piedra
		Terreno.CRATER: return pasos.piedra
	if Terreno.arena(p) > 0.5:
		return pasos.arena
	return pasos.pasto
