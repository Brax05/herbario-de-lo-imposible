extends RefCounted
# Un zorro de la aldea: se queda en su sitio, camina a donde le digan, mira a Malva y mueve la boca al hablar.
# Arranca, dobla y frena de a poco; las patas avanzan segun los metros que recorre.
# Dibujo: textures/aldea/zorro_<quien>.png (4 cuadros: quieto, paso, paso, habla; mira a la izquierda) y zorro_<quien>_mov.png
# (4 x 3: caminata de 8 cuadros; quieto con la cola en 3 posiciones y parpadeo). Si hay arte/zorro_<quien>.png sin su _mov, usa los 4 cuadros.

const CELDA := 2.0                 # alto de la celda en metros; el zorro ocupa casi todo

var main: Node
var quien := ""
var n: Node3D
var mi: MeshInstance3D
var mat: ShaderMaterial
var destino := Vector3.INF
var rapidez := 1.7
var mira_derecha := false
var t := randf() * 5.0
var solido: Array
var a := 1.0                       # opacidad
var quiere := 1.0
var pasea: Array = []              # puntos por los que da vueltas
var espera := 0.0
var llego := Callable()
var tex: Texture2D
var mov: Texture2D                 # null: solo tiene los 4 cuadros
var ani: Animado
var vel := Vector3.ZERO
var fase := 0.0
var cara := -1.0                   # -1 mira a la izquierda, 1 a la derecha; entre medio se esta dando vuelta
var ancho := 1.0
var chico := 1.0
var parpadea := 2.0
var otea := 6.0

func _init(m: Node, q: String, p: Vector3) -> void:
	main = m
	quien = q
	n = Node3D.new()
	n.position = p
	main.add_child(n)
	mat = ShaderMaterial.new()
	mat.shader = load("res://shaders/character_sprite.gdshader")
	var propio: Texture2D = main._art("zorro_" + q)
	var tx: Texture2D = propio if propio != null else load("res://textures/aldea/zorro_%s.png" % q)
	tex = tx
	mov = main._art("zorro_%s_mov" % q)
	if mov == null and propio == null:
		mov = load("res://textures/aldea/zorro_%s_mov.png" % q)
	ani = Animado.new(mat)
	for k: Array in [["tex", tx], ["noise_tex", main.noise_tex], ["hair_top", 0.0], ["cloth_from", 2.0], ["frames", 4.0], ["rows", 1.0]]:
		mat.set_shader_parameter(k[0], k[1])
	chico = 0.62 if q == "cria" else 1.0
	main._sombra_redonda(n, Vector3(0, 0, -0.05), 1.05 * chico, 0.55 * chico)
	ancho = CELDA * tx.get_width() / 4.0 / tx.get_height()
	mi = main._upright(n, Vector3.ZERO, Vector2(ancho, CELDA), mat, -CELDA * 0.038)
	solido = [Vector2(p.x, p.z), 0.26 * chico, null, null]
	main.solidos_vivos.append(solido)

func ir(p: Vector3, v := 1.7, al_llegar := Callable()) -> void:
	destino = p
	rapidez = v
	llego = al_llegar

func quieto() -> bool:
	return destino == Vector3.INF

func poner(p: Vector3) -> void:
	n.position = p
	destino = Vector3.INF
	vel = Vector3.ZERO

func mirar(p: Vector3) -> void:
	if absf(p.x - n.position.x) > 0.25:
		mira_derecha = p.x > n.position.x

func mostrar(si: bool, ya := false) -> void:
	quiere = 1.0 if si else 0.0
	if ya:
		a = quiere

func mover(delta: float) -> void:
	t += delta
	a = move_toward(a, quiere, delta * 1.2)
	n.visible = a > 0.01
	solido[0] = Vector2(n.position.x, n.position.z) if a > 0.5 else Vector2(-999, -999)
	var yo: Vector3 = main.player.position
	var d := n.position.distance_to(yo)
	if d > 70.0 and quieto() or not n.visible:
		return
	var habla: bool = main.dialogos.activa and main.dialogos.habla.get("quien", "") == quien
	var quiere_v := Vector3.ZERO
	if habla:
		mirar(yo)
	elif destino != Vector3.INF:
		var v := destino - n.position
		v.y = 0.0
		var falta := v.length()
		# no atraviesa a Malva: si la tiene delante, espera
		var tapa := d < 1.1 and v.dot(yo - n.position) > 0.0
		if falta < 0.08 or falta < 0.4 and vel.dot(v) < 0.0:
			destino = Vector3.INF
			if llego.is_valid():
				var f := llego
				llego = Callable()
				f.call()
		elif not tapa:
			var rumbo := v / falta
			if falta > 1.6:            # nadie camina sobre una regla
				rumbo = rumbo.rotated(Vector3.UP, sin(t * 0.9) * 0.16)
			quiere_v = rumbo * rapidez * clampf(falta / (0.35 + rapidez * 0.28), 0.22, 1.0) * (1.0 + 0.07 * sin(t * 1.7))
	else:
		if d < 5.0:
			mirar(yo)
		elif not pasea.is_empty():      # mira alrededor
			otea -= delta
			if otea <= 0.0:
				otea = randf_range(2.5, 7.0)
				mira_derecha = not mira_derecha
		if not pasea.is_empty() and d > 3.0 and not main.en_escena:
			espera -= delta
			if espera <= 0.0:
				espera = randf_range(2.0, 7.0) if quien != "cria" else randf_range(0.6, 3.5)
				ir(pasea[randi() % pasea.size()], randf_range(1.1, 1.5) if quien != "cria" else randf_range(1.5, 2.9))
	# la velocidad cambia de a poco: arranca, dobla en curva y frena
	vel = vel.lerp(quiere_v, 1.0 - exp(-(4.5 if quiere_v != Vector3.ZERO else 9.0) * delta))
	if vel.length() < 0.04 and quiere_v == Vector3.ZERO:
		vel = Vector3.ZERO
	n.position += vel * delta
	var v_ya := vel.length()
	if absf(vel.x) > 0.22:
		mira_derecha = vel.x > 0.0
	cara = move_toward(cara, 1.0 if mira_derecha else -1.0, delta * 9.0)
	var flip := cara > 0.0
	fase += v_ya * delta / ((0.52 + 0.17 * v_ya) * chico)
	var anda := v_ya > (0.14 if quiere_v != Vector3.ZERO else 0.30)
	if habla:
		var boca: bool = main.dialogos.escribiendo and fmod(t, 0.26) < 0.15
		ani.poner(tex, 4, 1, 3 if boca else 0, -1, 0.0, flip, "habla%d" % int(boca), 0.05)
	elif anda and mov != null:
		ani.ciclo(mov, 4, 3, 0, 8, fase, flip, "anda", 0.16)
	elif anda:
		ani.poner(tex, 4, 1, 1 + int(fase * 2.0) % 2, -1, 0.0, flip, "paso%d" % (int(fase * 2.0) % 2), 0.10)
	elif mov != null:
		# la cola va y viene; parpadea cada tanto
		parpadea -= delta
		if parpadea < -0.13:
			parpadea = randf_range(1.8, 5.5)
		var ff := fposmod(t * 0.42, 1.0) * 4.0
		var k: Array = [8, 9, 10, 9]
		var cierra := parpadea < 0.0
		ani.poner(mov, 4, 3, 11 if cierra else k[int(ff)], -1 if cierra else k[(int(ff) + 1) % 4], smoothstep(0.35, 1.0, fposmod(ff, 1.0)), flip, "cierra" if cierra else "quieto", 0.05 if cierra or ani.prev.get("gesto", "") == "cierra" else 0.18)
	else:
		ani.poner(tex, 4, 1, 0, -1, 0.0, flip, "quieto", 0.16)
	ani.mover(delta)
	mat.set_shader_parameter("alpha_mul", a)
	# se inclina hacia donde va, mas si corre, y se da vuelta como una hoja
	var pr := deg_to_rad(main.UPRIGHT_PITCH)
	var lean := clampf(-vel.x * 0.022, -0.10, 0.10)
	mi.rotation = Vector3(-pr, 0, lerpf(mi.rotation.z, lean, 1.0 - exp(-8.0 * delta)))
	mi.scale.x = ancho * lerpf(0.34, 1.0, absf(cara))
	n.scale.y = 1.0 if anda else 1.0 + sin(t * 2.0) * 0.008
