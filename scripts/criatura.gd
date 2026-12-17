extends RefCounted
# Un jefe o minijefe que se ve pero todavia no pelea: respira, mira a Malva y, si ella se acerca mucho, se aparta o se esconde.
# Dibujo: arte/<nombre>.png o textures/lugares/<nombre>.png (4 cuadros: quieto, respira, mira, escondido; mira a la izquierda)

const CAMBIO_S := 0.26

var main: Node
var n: Node3D
var mi: MeshInstance3D
var mat: ShaderMaterial
var solido: Array
var topes: Array                  # [x1, x2, z, radio] respecto al pie
var modo := "quieta"              # quieta: se esconde en su sitio; va: se cambia de lugar; roca: parece una roca hasta que Malva se acerca
var mira_m := 11.0
var huye_m := 4.6
var gira := true
var puntos: Array = []            # por donde se mueve la que "va"
var vuela := 0.0                  # cuanto sube al cambiar de lugar
var ritmo := 3.6                  # segundos de una respiracion
var cuadro := 0
var tex: Texture2D
var mov: Texture2D                # aleteo de 4 cuadros, si vuela
var ani: Animado
var flip := false
var fase := 0.0
var viaje := 0.0                  # 0..1 mientras se cambia de lugar
var v_ya := 0.0
var base: Transform3D             # del dibujo, sin moverse
var t := randf() * 5.0
var escondida := false
var punto := 0
var yendo := false
var al_latir := Callable()
var brillo: Node3D                # luz de noche que sube y baja con ella

func _init(m: Node, nombre: String, p: Vector3, alto: float, o := {}) -> void:
	main = m
	for k: String in o:
		set(k, o[k])
	n = Node3D.new()
	n.position = p
	main.add_child(n)
	var tx: Texture2D = main.playa.dibujo(nombre)
	tex = tx
	if vuela > 0.0:
		mov = main._art(nombre + "_mov")
		if mov == null and main._art(nombre) == null and ResourceLoader.exists("res://textures/lugares/%s_mov.png" % nombre):
			mov = load("res://textures/lugares/%s_mov.png" % nombre)
	var w := alto * tx.get_width() / 4.0 / tx.get_height()
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/character_sprite.gdshader")
	for k: Array in [["tex", tx], ["noise_tex", main.noise_tex], ["hair_top", 0.0], ["cloth_from", 2.0], ["frames", 4.0], ["rows", 1.0]]:
		mat.set_shader_parameter(k[0], k[1])
	main._sombra_redonda(n, Vector3(0, 0, -0.1), w * 0.82, clampf(w * 0.28, 0.5, 2.0))
	ani = Animado.new(mat)
	mi = main._upright(n, Vector3.ZERO, Vector2(w, alto), mat, -alto * 0.02)
	base = mi.transform
	if topes.is_empty():
		topes = [-w * 0.22, w * 0.22, -0.25, 0.7]
	solido = [Vector2.ZERO, topes[3], Vector2.ZERO, null]
	main.solidos_vivos.append(solido)
	_ubicar()
	_poner(3 if modo == "roca" else 0)

func _ubicar() -> void:
	solido[0] = Vector2(n.position.x + topes[0], n.position.z + topes[2])
	solido[2] = Vector2(n.position.x + topes[1], n.position.z + topes[2])

func _poner(c: int) -> void:
	cuadro = c

func distancia() -> float:
	return n.position.distance_to(main.player.position)

func mover(delta: float) -> void:
	var d := distancia()
	n.visible = d < 46.0
	if not n.visible:
		return
	t += delta
	if not yendo:
		if d < huye_m:
			escondida = true
		elif d > huye_m + 2.2:
			escondida = false
		if modo == "va" and escondida and puntos.size() > 1:
			_irse()
		elif gira and d < mira_m and not escondida:
			var dx: float = main.player.position.x - n.position.x
			if absf(dx) > 0.8:
				flip = dx > 0.0
		var lejos := d > mira_m
		if escondida or lejos and modo == "roca":
			_poner(3)
		elif lejos or modo == "quieta" and fmod(t, 9.0) > 6.5:
			_poner(1 if fmod(t, ritmo) > ritmo * 0.6 else 0)
		else:
			_poner(2)
	if yendo and mov != null:
		# aletea fuerte al subir y planea antes de posarse
		fase += delta * lerpf(2.6, 0.9, smoothstep(0.35, 0.8, viaje))
		ani.ciclo(mov, 4, 1, 0, 4, fase, flip, "vuela", 0.22, 0.7)
	else:
		ani.poner(tex, 4, 1, cuadro, -1, 0.0, flip, "q%d" % cuadro, CAMBIO_S)
	ani.mover(delta)
	# respira sin parar, apenas; lo hondo lo pone el dibujo
	var hondo := sin(t * TAU / ritmo)
	n.scale = Vector3(1.0 - hondo * 0.003, 1.0 + hondo * 0.008, 1.0) if cuadro != 3 else Vector3.ONE

# al punto mas lejano de Malva
func _irse() -> void:
	var yo: Vector3 = main.player.position
	var a := punto
	for i in puntos.size():
		if i != punto and (a == punto or (puntos[i] as Vector3).distance_to(yo) > (puntos[a] as Vector3).distance_to(yo)):
			a = i
	punto = a
	yendo = true
	escondida = false
	_poner(3)
	var de := n.position
	var meta: Vector3 = puntos[a]
	flip = meta.x > de.x
	solido[1] = 0.0
	solido[0] = Vector2(-9999, -9999)
	solido[2] = solido[0]
	viaje = 0.0
	# va en curva, por el lado que la aleja de Malva
	var largo := de.distance_to(meta)
	var lado := (meta - de).normalized().rotated(Vector3.UP, PI * 0.5)
	if lado.dot((de + meta) * 0.5 - yo) < 0.0:
		lado = -lado
	var medio := (de + meta) * 0.5 + lado * largo * 0.22
	var seg := clampf(largo / (5.0 if vuela > 0.0 else 4.4), 1.0, 4.0)
	var pr := deg_to_rad(main.UPRIGHT_PITCH)
	var tw: Tween = main.create_tween()
	tw.tween_interval(0.25)
	tw.tween_method(func(v: float) -> void:
		viaje = v
		var p := de.lerp(medio, v).lerp(medio.lerp(meta, v), v)
		var dv := (p - n.position).length()
		n.position = p
		if vuela > 0.0:
			# despega con el morro arriba y baja despacio; la sombra se queda en el suelo
			var h := vuela * pow(sin(PI * v), 0.7)
			var g := cos(PI * v) * 0.20 * (1.0 if flip else -1.0)
			mi.transform = Transform3D(Basis(Vector3.RIGHT, -pr) * Basis(Vector3.BACK, g) * Basis.from_scale(base.basis.get_scale()), base.origin + Vector3(0, h, 0))
		else:
			# una mancha que se estira cuando corre y se junta al frenar
			v_ya = lerpf(v_ya, clampf(dv * 9.0, 0.0, 1.0), 0.2)
			mi.transform = base * Transform3D(Basis.from_scale(Vector3(1.0 + v_ya * 0.22, 1.0 - v_ya * 0.10, 1.0)), Vector3(0, -v_ya * 0.04, 0)), 0.0, 1.0, seg).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	tw.tween_callback(func() -> void:
		yendo = false
		v_ya = 0.0
		mi.transform = base
		n.position = meta
		solido[1] = topes[3]
		_ubicar())
