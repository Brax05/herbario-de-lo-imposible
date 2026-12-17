extends RefCounted
# Fisica liviana, sin motor: cosas sueltas que Malva empuja (cocos, barril, cajon), hojas que caen y salpicaduras.
# Cada cosa es un circulo en el suelo. Choca con lo mismo que Malva (main.chocar) y con las demas.

const CERCA_M := 26.0
# radio, alto del dibujo, cuanto frena (m/s2), si rueda, cuanto se deja empujar
const TIPOS := {
	"coco": {"r": 0.17, "alto": 0.36, "frena": 2.2, "rueda": true, "peso": 1.25},
	"barril": {"r": 0.42, "alto": 1.05, "frena": 5.5, "rueda": false, "peso": 0.62},
	"cajon": {"r": 0.46, "alto": 0.95, "frena": 9.0, "rueda": false, "peso": 0.42},
}

var main: Node
var cosas: Array[Dictionary] = []
var hojas: Array[Dictionary] = []
var hoja_n := 0
var suena := 0.0
var orilla_t := 0.0

func _init(m: Node) -> void:
	main = m
	var tx: Texture2D = main.playa.dibujo("hoja_suelta")
	for i in 24:
		var mi: MeshInstance3D = main._upright(main, Vector3.ZERO, Vector2(0.26, 0.15), main._mat_pintado(tx).duplicate())
		mi.visible = false
		hojas.append({"mi": mi, "t": 9.0, "p": Vector3.ZERO, "v": Vector3.ZERO, "f": randf() * TAU})

# dueno: el tramo que la trajo (se va con el), o null si es de un lugar fijo
func poner(tipo: String, p: Vector3, padre: Node3D = null) -> Dictionary:
	var d: Dictionary = TIPOS[tipo]
	var n := Node3D.new()
	(padre if padre != null else main).add_child(n)
	n.position = p
	var tx: Texture2D = main.playa.dibujo(tipo)
	var ancho: float = d.alto * tx.get_width() / tx.get_height()
	main._sombra_redonda(n, Vector3(0, 0, -0.04), ancho * 0.95, ancho * 0.55)
	var mi: MeshInstance3D = main._upright(n, Vector3.ZERO, Vector2(ancho, d.alto), main._mat_pintado(tx), -d.alto * 0.04)
	var c := {"tipo": tipo, "n": n, "mi": mi, "base": mi.transform, "p": p, "v": Vector3.ZERO, "y": 0.0, "vy": 0.0, "giro": 0.0, "r": d.r}
	cosas.append(c)
	return c

func soltar_coco(p: Vector3) -> void:
	var c := poner("coco", p + Vector3(randf_range(-0.5, 0.5), 0, randf_range(0.5, 0.9)))
	c.y = 4.2
	c.v = Vector3(randf_range(-1, 1), 0, randf_range(0.4, 1.4))

func quitar(c: Dictionary) -> void:
	cosas.erase(c)
	if is_instance_valid(c.n):
		c.n.queue_free()

func mover(delta: float) -> void:
	suena = maxf(0.0, suena - delta)
	var yo: Vector3 = main.player.position
	var vel: Vector3 = main.vel
	for i in range(cosas.size() - 1, -1, -1):
		var c: Dictionary = cosas[i]
		if not is_instance_valid(c.n) or c.n.is_queued_for_deletion():
			cosas.remove_at(i)
			continue
		if c.p.distance_squared_to(yo) > CERCA_M * CERCA_M:
			continue
		var t: Dictionary = TIPOS[c.tipo]
		# caida
		if c.y > 0.0 or c.vy > 0.0:
			c.vy -= 14.0 * delta
			c.y += c.vy * delta
			if c.y <= 0.0:
				c.y = 0.0
				c.vy = -c.vy * 0.32 if c.vy < -2.2 else 0.0
				_golpe(0.6)
		# Malva la empuja al pasar
		var d := Vector2(c.p.x - yo.x, c.p.z - yo.z)
		var junta: float = c.r + main.RADIO_MALVA
		if c.y < 0.8 and d.length() < junta:
			var n := d.normalized() if d.length() > 0.01 else Vector2.RIGHT
			var empuje := maxf(0.0, Vector2(vel.x, vel.z).dot(n))
			c.p += Vector3(n.x, 0, n.y) * (junta - d.length())
			var ya := Vector2(c.v.x, c.v.z).dot(n)
			if empuje * t.peso > ya:
				if empuje * t.peso - ya > 1.2:
					_golpe(0.35)
				c.v += Vector3(n.x, 0, n.y) * (empuje * t.peso - ya)
		var l: float = c.v.length()
		if l < 0.02 and c.y <= 0.0:
			c.v = Vector3.ZERO
			c.n.position = c.p
			continue
		c.v = c.v.move_toward(Vector3.ZERO, t.frena * delta)
		var antes: Vector3 = c.p
		c.p = Terreno.fuera_del_agua(main._chocar(c.p + c.v * delta, c.r, false), 0.7)
		# rebota en lo que no la deja pasar
		var hizo: Vector3 = (c.p - antes) / maxf(delta, 0.0001)
		if hizo.length() < c.v.length() * 0.8:
			var freno: Vector3 = hizo - c.v
			c.v += freno * 1.35
			if freno.length() > 1.5:
				_golpe(0.3)
		for o: Dictionary in cosas:
			if o == c or not is_instance_valid(o.n):
				continue
			var e := Vector2(o.p.x - c.p.x, o.p.z - c.p.z)
			var m: float = c.r + o.r
			if e.length_squared() < m * m and e.length() > 0.001:
				var n := e.normalized()
				c.p -= Vector3(n.x, 0, n.y) * (m - e.length())
				var k := Vector2(c.v.x - o.v.x, c.v.z - o.v.z).dot(n)
				if k > 0.0:
					c.v -= Vector3(n.x, 0, n.y) * k * 0.8
					o.v += Vector3(n.x, 0, n.y) * k * 0.8 * minf(1.0, TIPOS[o.tipo].peso / t.peso)
		c.n.position = c.p + Vector3(0, c.y, 0)
		if t.rueda:
			c.giro -= (c.p.x - antes.x + (c.p.z - antes.z) * 0.6) / t.r
			var eje: Vector3 = c.base.basis.z.normalized()
			c.mi.basis = Basis(eje, c.giro) * c.base.basis
		else:
			# se bambolea un poco mientras se corre
			var eje: Vector3 = c.base.basis.z.normalized()
			c.mi.basis = Basis(eje, sin(c.p.x * 9.0 + c.p.z * 7.0) * minf(l, 2.0) * 0.02) * c.base.basis
	_mover_hojas(delta)
	_orilla(delta, yo, vel)

func _golpe(v: float) -> void:
	if suena > 0.0:
		return
	suena = 0.14
	main.golpe_sfx(v)

# ---------- hojas que caen ----------
func hojas_desde(p: Vector3, n: int, color := Color.WHITE) -> void:
	for i in n:
		var h: Dictionary = hojas[hoja_n]
		hoja_n = (hoja_n + 1) % hojas.size()
		h.t = 0.0
		h.p = p + Vector3(randf_range(-0.5, 0.5), randf_range(-0.3, 0.5), randf_range(-0.1, 0.4))
		h.v = Vector3(randf_range(-0.5, 0.7), randf_range(0.2, 0.9), randf_range(-0.1, 0.5))
		h.mi.visible = true
		h.mi.transparency = 0.0

func hoja_al_viento(p: Vector3, viento: float) -> void:
	hojas_desde(p, 1)
	var h: Dictionary = hojas[posmod(hoja_n - 1, hojas.size())]
	h.v = Vector3(viento * randf_range(1.6, 2.6), randf_range(0.3, 1.0), randf_range(-0.3, 0.5))

func _mover_hojas(delta: float) -> void:
	for h: Dictionary in hojas:
		if h.t > 4.0:
			continue
		h.t += delta
		if h.p.y > 0.05:
			h.v.y = maxf(h.v.y - 2.6 * delta, -0.85)
			h.p += (h.v + Vector3(sin(h.t * 4.2 + h.f) * 0.8, 0, 0)) * delta
			h.mi.rotation.z = sin(h.t * 4.2 + h.f) * 0.9
		h.mi.position = h.p
		h.mi.scale = Vector3(0.26, 0.15, 1.0) * clampf((4.0 - h.t) * 2.0, 0.01, 1.0)
		if h.t > 4.0:
			h.mi.visible = false

# ---------- la orilla salpica ----------
func _orilla(delta: float, yo: Vector3, vel: Vector3) -> void:
	orilla_t -= delta
	if orilla_t > 0.0 or vel.length() < 1.2 or not Terreno.cerca_del_agua(yo, 1.7):
		return
	orilla_t = 0.26 if vel.length() < 3.5 else 0.17
	salpicar(yo + Vector3(0, 0.05, 0.1), vel * 0.35, 4)

func salpicar(p: Vector3, v: Vector3, n: int, color := Color("7fa3c9")) -> void:
	var antes: Color = main.brush_pig
	main.brush_pig = color
	for i in n:
		main._spawn_drop(p, v + Vector3(randf_range(-1.1, 1.1), randf_range(1.4, 2.8), randf_range(-0.8, 0.8)), randf_range(0.05, 0.10))
	main.brush_pig = antes
