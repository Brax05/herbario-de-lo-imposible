class_name Terreno
extends RefCounted
# El suelo de toda la isla en metros: agua (mar, lago, rio y charcas), arena, senderos y regiones. Sale de textures/terreno.png,
# textures/tinte.png y textures/regiones.png (tools/gen_terreno.py), las mismas imagenes que usan el suelo y el minimapa.
# El primer bosque (x y z de 0 a 192) sigue la curva de path_center() y no cambia.

const MUNDO := Vector2(1536.0, 960.0)     # si cambia, cambiar tambien shaders/mundo.gdshaderinc
const DESDE := Vector2(-576.0, -576.0)    # esquina noroeste
const BOSQUE := 192.0                     # desde aqui hacia el sur es playa
const PUENTE := Vector3(272, 0, 76)
static var img: Image
static var tex: Texture2D
static var reg_img: Image
static var reg_tex: Texture2D
static var tinte_tex: Texture2D
# mismo orden que REGIONES en tools/gen_terreno.py
const REGIONES := ["Playa del Naufragio", "Bosque del Sendero", "Selva Tinta", "Pantano de las Lentes", "Lago Espejo", "Aldea de los Zorros", "Montes de Pizarra", "Acantilados de Sal", "Cráter Dormido"]
enum {PLAYA, MONTE, SELVA, PANTANO, LAGO, ALDEA, MONTES, SAL, CRATER}
# caminos sobre el agua que ya se pueden pisar: listas de puntos (scripts/regiones.gd)
static var calzadas: Array = []
const CALZADA_M := 2.0                    # medio ancho

static func cargar() -> void:
	tex = load("res://textures/terreno.png")
	img = _leer(tex)
	reg_tex = load("res://textures/regiones.png")
	reg_img = _leer(reg_tex)
	tinte_tex = load("res://textures/tinte.png")
	calzadas.clear()

static func _leer(t: Texture2D) -> Image:
	var i := t.get_image()
	if i.is_compressed():
		i.decompress()
	i.convert(Image.FORMAT_RGB8)
	return i

# mezcla de los 4 pixeles vecinos: sin escalones
static func _de(im: Image, esc: float, x: float, z: float) -> Color:
	var fx := clampf((x - DESDE.x) * esc - 0.5, 0.0, im.get_width() - 1.001)
	var fz := clampf((z - DESDE.y) * esc - 0.5, 0.0, im.get_height() - 1.001)
	var i := int(fx)
	var j := int(fz)
	var a := im.get_pixel(i, j).lerp(im.get_pixel(i + 1, j), fx - i)
	var b := im.get_pixel(i, j + 1).lerp(im.get_pixel(i + 1, j + 1), fx - i)
	return a.lerp(b, fz - j)

# el bosque de siempre
static func viejo(p: Vector3) -> bool:
	return p.x >= 0.0 and p.x < 192.0 and p.z >= 0.0 and p.z < BOSQUE

# metros hasta el agua: positivo en tierra, negativo en el agua (se corta en 16)
static func costa(p: Vector3) -> float:
	return (_de(img, 2.0, p.x, p.z).r - 0.5) * 32.0

static func sendero(p: Vector3) -> float:
	return _de(img, 2.0, p.x, p.z).g * 8.0

static func arena(p: Vector3) -> float:
	return _de(img, 2.0, p.x, p.z).b

# numero de la region (PLAYA, MONTE, ...)
static func cual(p: Vector3) -> int:
	if viejo(p):
		return MONTE
	return roundi(reg_img.get_pixel(clampi(int(p.x - DESDE.x), 0, reg_img.get_width() - 1), clampi(int(p.z - DESDE.y), 0, reg_img.get_height() - 1)).r * 255.0 / 20.0)

# metros hasta el borde de rocas y espinos que separa las regiones; negativo, adentro
static func cerrado(p: Vector3) -> float:
	return (_de(reg_img, 1.0, p.x, p.z).g - 0.5) * 32.0

static func region(p: Vector3) -> String:
	return REGIONES[cual(p)]

# donde se puede poner algo: el bosque y la playa de siempre no cambian; lo nuevo, fuera del agua, del puente y de lo cerrado
static func apto(p: Vector3, m: float) -> bool:
	if p.x >= 0.0 and p.x < 192.0 and p.z >= 0.0:
		return true
	return costa(p) > m and cerrado(p) > 1.0 and not (absf(p.x - PUENTE.x) < 9.0 and absf(p.z - PUENTE.z) < 2.6)

# los caminos nuevos que salen del primer bosque: al puente y al pantano
static func desvio(p: Vector3) -> bool:
	return viejo(p) and p.z < 150.0 and sendero(p) < 1.8

static func en_puente(p: Vector3) -> bool:
	return absf(p.x - PUENTE.x) < 6.4 and absf(p.z - PUENTE.z) < 1.3

# Malva llega hasta la orilla, pero no entra al agua ni a lo cerrado: se desliza por el borde
static func fuera_del_agua(p: Vector3, margen := 0.9) -> Vector3:
	if viejo(p):
		return p
	# sobre el puente: un pasillo que se abre como embudo en las dos puntas
	var dx := absf(p.x - PUENTE.x)
	if dx < 7.2:
		var ancho := 1.08 + maxf(0.0, dx - 4.8) * 1.5
		var dz := p.z - PUENTE.z
		if absf(dz) < ancho + 0.7:
			p.z = PUENTE.z + clampf(dz, -ancho, ancho)
			return p
	if not calzadas.is_empty() and costa(p) < margen:
		var q := en_calzada(p)
		if q != Vector3.INF:
			return q
	p = _sale(p, margen, costa)
	if cerrado(p) < 1.2:
		p = _sale(p, 1.2, cerrado)
	return p

# si p esta sobre una calzada (o a un paso de su borde), el mismo punto sin salirse de ella; si no, INF
static func en_calzada(p: Vector3) -> Vector3:
	var a := Vector2(p.x, p.z)
	var mejor := Vector2.INF
	var menor := CALZADA_M + 0.8
	for l: PackedVector2Array in calzadas:
		for i in l.size() - 1:
			var c := Geometry2D.get_closest_point_to_segment(a, l[i], l[i + 1])
			var d := a.distance_to(c)
			if d < menor:                # el tramo mas cercano manda: en las esquinas se pasa de uno a otro
				menor = d
				mejor = c
	if mejor == Vector2.INF:
		return Vector3.INF
	if menor > CALZADA_M:
		a = mejor + (a - mejor) * CALZADA_M / menor
	return Vector3(a.x, p.y, a.y)

static func _sale(p: Vector3, margen: float, campo: Callable) -> Vector3:
	for i in 3:
		var d: float = campo.call(p)
		if d >= margen:
			break
		var n := Vector2(campo.call(p + Vector3(1, 0, 0)) - campo.call(p - Vector3(1, 0, 0)), campo.call(p + Vector3(0, 0, 1)) - campo.call(p - Vector3(0, 0, 1)))
		n = n.normalized() if n.length() > 0.01 else Vector2(0, -1)
		p += Vector3(n.x, 0, n.y) * (margen - d)
	return p

# si la orilla esta a menos de m metros
static func cerca_del_agua(p: Vector3, m: float) -> bool:
	return not viejo(p) and costa(p) < m and not en_puente(p) and (calzadas.is_empty() or en_calzada(p) == Vector3.INF)
