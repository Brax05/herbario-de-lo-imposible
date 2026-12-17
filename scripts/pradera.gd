extends RefCounted
# El mundo mas alla del primer bosque y la playa: que crece en cada region (PAISAJE) y que cierra el paso entre ellas (BORDE).
# La region sale de textures/regiones.png (scripts/terreno.gd). Dibujos: tools/gen_aldea.py y tools/gen_regiones.py, o arte/<nombre>_1.png
# si hay uno propio. Un tipo nuevo tambien va en _pieza_en y _solidez (main.gd), DE (recoleccion.gd) y TAMANO (minimapa.gd).

const CHUNK := 16.0
# [tipo, x, z, alto]: metros desde el centro; z negativo queda atras
const DORADOS := [
	[["espiga", -1.2, -0.5, 2.0], ["espiga", 0.5, -0.8, 2.3], ["florcita", -0.2, 0.6, 0.9], ["espiga", 1.7, 0.1, 1.7]],
	[["otono", 0.0, -0.8, 5.6], ["espiga", -2.0, 0.0, 1.8], ["florcita", 1.6, 0.4, 0.9], ["roca", 1.0, 0.1, 1.0]],
	[["heno", 0.0, 0.0, 1.5], ["espiga", -1.9, -0.6, 1.8], ["florcita", 1.6, 0.5, 0.8]],
	[["arbusto", 0.2, -0.5, 2.1], ["espiga", -1.6, 0.0, 1.9], ["florcita", 0.8, 0.8, 1.0], ["mata", 1.8, 0.2, 1.1]],
	[["roca", 0.0, 0.0, 1.5], ["espiga", -1.4, -0.4, 2.0], ["espiga", 1.3, -0.2, 1.7], ["mata", 0.5, 0.9, 0.9]],
]
# las rocas de un grupo van en fila, con el frente parejo: en angulo harian un rincon donde Malva se traba
const SALADOS := [
	[["sal", 0.0, -0.4, 3.4], ["sal", 2.1, -0.6, 1.8], ["seca", -1.5, 0.5, 1.1]],
	[["sal", -0.4, -0.2, 2.2], ["seca", 1.5, 0.2, 1.2], ["brillo", 0.8, 0.9, 0.0]],
	[["sal", 0.0, -0.5, 4.4], ["sal", -2.2, -0.8, 2.0], ["roca", 2.1, -0.8, 1.4]],
	[["seca", -0.6, 0.0, 1.3], ["seca", 0.8, 0.3, 1.0], ["piedrita", 0.0, 0.0, 0.0]],
]
const PANTANOSOS := [
	[["sauce", 0.0, -0.9, 6.6], ["helecho", -1.9, 0.1, 1.9], ["hongo", 1.7, 0.3, 1.1], ["rizo", -0.8, 0.9, 1.3]],
	[["junco", -1.0, -0.4, 2.1], ["junco", 0.3, -0.7, 2.4], ["rizo", 1.3, 0.2, 1.6], ["hongo", -0.3, 0.7, 0.9]],
	[["rizo", -0.9, -0.2, 1.9], ["rizo", 0.8, -0.5, 1.6], ["mata", 0.1, 0.7, 1.0], ["brillo", 1.7, 0.4, 0.0]],
	[["roca", 0.0, 0.0, 1.4], ["junco", -1.5, -0.4, 2.0], ["hongo", 1.5, 0.1, 1.2], ["brillo", -0.8, 0.9, 0.0]],
]
const TINTOS := [
	[["tintero", 0.0, -1.2, 6.9], ["hojaza", -2.1, -0.2, 2.6], ["helecho", 1.9, 0.0, 2.4], ["flortinta", 0.9, 0.9, 1.1]],
	[["hojaza", 0.0, -0.7, 3.2], ["hojaza", 1.9, 0.1, 2.2], ["flortinta", -1.5, 0.4, 1.3], ["helecho", -2.3, -0.5, 2.6]],
	[["tintero", -0.4, -1.0, 6.3], ["palma", 1.9, -0.3, 2.6], ["flortinta", 0.6, 0.7, 1.2], ["brillo", -1.6, 0.6, 0.0]],
	[["arbusto", 0.0, -0.4, 2.8], ["hojaza", 1.9, 0.2, 2.0], ["helecho", -1.8, 0.3, 2.2], ["rojiza", 0.5, 0.9, 1.1]],
]
const PIZARRAS := [
	[["laja", 0.0, -0.3, 3.4], ["pino", -2.4, -0.7, 3.6], ["cojin", 1.6, 0.7, 0.7]],
	[["pino", 0.0, -0.5, 4.6], ["pino", 2.1, -0.8, 3.2], ["laja", -1.8, -0.4, 1.7], ["cojin", 0.5, 0.8, 0.8]],
	[["laja", -0.6, -0.2, 2.2], ["laja", 1.9, -0.5, 4.2], ["mata", -2.3, 0.4, 0.9]],
	[["mojon", 0.0, 0.0, 1.4], ["cojin", -1.2, 0.4, 0.8], ["cojin", 1.3, 0.3, 0.6]],
]
const SALADOS_ESTE := [
	[["cristal", 0.0, -0.3, 2.6], ["sal", 2.2, -0.6, 2.0], ["seca", -1.6, 0.4, 1.1]],
	[["sal", 0.0, -0.5, 4.6], ["cristal", -2.3, -0.3, 1.7], ["roca", 2.2, -0.8, 1.4]],
	[["cristal", 0.2, 0.0, 1.5], ["seca", -1.3, 0.2, 1.2], ["brillo", 1.5, 0.6, 0.0]],
	[["seca", -0.6, 0.0, 1.3], ["seca", 0.8, 0.3, 1.0]],
]
const QUEMADOS := [
	[["basalto", 0.0, -0.4, 3.2], ["ceniza", -2.1, 0.4, 1.0], ["ceniza", 1.9, 0.6, 0.8]],
	[["quemado", 0.0, -0.4, 4.4], ["basalto", 1.9, -0.5, 1.8], ["ceniza", -1.2, 0.6, 1.0]],
	[["basalto", -0.7, -0.5, 4.4], ["basalto", 2.2, -0.9, 2.4], ["quemado", -2.9, -0.2, 3.2]],
	[["ceniza", -0.7, 0.0, 1.1], ["ceniza", 0.9, 0.3, 0.9], ["brillo", 0.0, 0.9, 0.0]],
]
const ORO := [Color("e0bd78"), Color("d8ae68"), Color("e6cd96"), Color("c9b676")]
const GRIS := [Color("cfcabc"), Color("c2c6c0"), Color("d8d0be")]
# grupos; colores de las manchas del suelo; cuantos grupos; matas de pasto; lo que crece suelto; lo acostado en el suelo [dibujo, ancho, cuantos]
const PAISAJE := {
	Terreno.ALDEA: [DORADOS, ORO, 5, 210, ["espiga", "florcita", "espiga"], []],
	Terreno.SAL: [SALADOS, GRIS, 4, 46, ["seca"], []],
	Terreno.PANTANO: [PANTANOSOS, [Color("9dbba8"), Color("a9c0a0"), Color("8fb0a6")], 5, 130, ["junco", "rizo", "junco"], [["nenufar", 2.6, 5]]],
	Terreno.SELVA: [TINTOS, [Color("86a084"), Color("7c9a8c"), Color("6f6a8a"), Color("94a67c")], 5, 100, ["helecho", "flortinta", "hojaza"], []],
	Terreno.MONTES: [PIZARRAS, [Color("b3bcc4"), Color("a6b0ba"), Color("b9bdb4")], 5, 70, ["cojin", "mata", "cojin"], []],
	Terreno.CRATER: [QUEMADOS, [Color("b98a78"), Color("a0736a"), Color("c99a80")], 4, 0, ["ceniza"], [["grieta", 5.0, 2]]],
}
# lo que cierra el paso entre dos regiones: [tipo, alto minimo, alto maximo]
const BORDE := {
	Terreno.MONTE: [["arbol", 5.2, 6.6], ["hoja", 3.2, 4.2], ["palma", 2.6, 3.4], ["arbusto", 2.2, 3.0], ["espino", 2.0, 2.6]],
	Terreno.ALDEA: [["roca", 1.8, 2.8], ["otono", 5.0, 6.2], ["arbusto", 2.2, 3.0], ["espino", 2.0, 2.6]],
	Terreno.SAL: [["sal", 3.2, 5.0], ["sal", 2.2, 3.6], ["seca", 1.2, 1.7]],
	Terreno.PANTANO: [["sauce", 5.6, 7.0], ["junco", 2.2, 2.8], ["espino", 2.2, 2.8], ["roca", 1.8, 2.6]],
	Terreno.SELVA: [["tintero", 6.0, 7.2], ["espino", 2.4, 3.2], ["hojaza", 2.6, 3.4], ["espino", 2.2, 2.8]],
	Terreno.MONTES: [["laja", 3.2, 5.0], ["laja", 2.2, 3.6], ["pino", 3.4, 4.6]],
	Terreno.CRATER: [["basalto", 3.0, 4.8], ["basalto", 2.2, 3.4], ["quemado", 3.4, 4.4]],
}

var main: Node

func _init(m: Node) -> void:
	main = m

func tramo(k: Vector2i, root: Node3D) -> void:
	var o := Vector3(k.x * CHUNK, 0, k.y * CHUNK)
	if o.z >= Terreno.BOSQUE and o.x >= 0.0 and o.x < 192.0:
		main.playa.tramo(k, root)
		return
	var medio := o + Vector3(8, 0, 8)
	var tierra := 0
	for q: Array in [[8, 8], [1, 1], [15, 1], [1, 15], [15, 15]]:
		tierra += int(Terreno.costa(o + Vector3(q[0], 0, q[1])) > 0.0)
	if tierra == 0:
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(k)
	var reg := Terreno.cual(medio)
	if PAISAJE.has(reg):
		_llenar(k, root, rng, o, reg)
	elif Terreno.arena(medio) > 0.4 or o.z >= Terreno.BOSQUE and Terreno.arena(o + Vector3(8, 0, 15)) > 0.3:
		main.playa.tramo(k, root)
	else:
		main.bosque(k, root)
	var r2 := RandomNumberGenerator.new()
	r2.seed = hash(k) + 313
	if reg not in [Terreno.SAL, Terreno.MONTES, Terreno.CRATER]:
		_juncos(root, r2, o, 9 if reg == Terreno.PANTANO else 5)
	_espesura(k, root, r2, o)

func _llenar(k: Vector2i, root: Node3D, rng: RandomNumberGenerator, o: Vector3, reg: int) -> void:
	var q: Array = PAISAJE[reg]
	var grupos: Array = SALADOS_ESTE if reg == Terreno.SAL and o.x > 570.0 else q[0]
	var colores: Array = q[1]
	for i in q[2] + rng.randi_range(0, 1):
		var p: Vector3 = main._free_spot(rng, o, 3.2, 1.9)
		if p == Vector3.INF or reg not in [Terreno.ALDEA, Terreno.SAL] and Terreno.arena(p) > 0.5:
			continue
		main._mancha(root, p, Vector2(rng.randf_range(5.0, 7.0), rng.randf_range(3.2, 4.4)), colores[rng.randi_range(0, colores.size() - 1)], rng)
		main._armar_grupo(grupos[rng.randi_range(0, grupos.size() - 1)], k, root, p, rng)
	for i in rng.randi_range(3, 5):
		var p: Vector3 = main._free_spot(rng, o, 2.2, 0.7)
		if p != Vector3.INF:
			var que: String = "seca" if reg == Terreno.SAL else q[4][rng.randi_range(0, q[4].size() - 1)]
			main._pieza(que, root, p, rng.randf_range(0.8, 1.5), rng)
	var pos: Array[Vector3] = []
	for i in q[3]:
		var p := o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
		if i % 2 == 1 and not pos.is_empty():
			p = pos[rng.randi_range(0, pos.size() - 1)] + Vector3(rng.randf_range(-0.9, 0.9), 0, rng.randf_range(-0.5, 0.5))
		if main.path_dist(p) > 1.35 and Terreno.apto(p, 0.6):
			pos.append(p)
	main._plantar_pasto(root, pos, rng)
	for a: Array in q[5]:
		_acostar(a[0], root, rng, o, a[1], a[2], reg == Terreno.PANTANO)

# dibujos vistos desde arriba: nenufares en el agua quieta, grietas en la tierra
func _acostar(tipo: String, root: Node3D, rng: RandomNumberGenerator, o: Vector3, ancho: float, n: int, en_agua: bool) -> void:
	var van: Array[Vector3] = []
	for i in n * 5:
		var p := o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
		var w := ancho * rng.randf_range(0.7, 1.15)
		var c := Terreno.costa(p)
		if (c > -w * 0.6 or c < -9.0) if en_agua else (c < 3.0 or main.path_dist(p) < 1.4 + w * 0.5):
			continue
		if van.any(func(v: Vector3) -> bool: return v.distance_to(p) < ancho):
			continue
		acostado(tipo, rng.randi_range(1, 2), root, p, w, rng.randf_range(-0.5, 0.5) if en_agua else rng.randf_range(0.0, TAU))
		van.append(p)
		if van.size() >= n:
			break

func acostado(tipo: String, cual: int, root: Node3D, p: Vector3, ancho: float, giro: float) -> MeshInstance3D:
	var tx: Texture2D = main.playa.dibujo("%s_%d" % [tipo, cual])
	var mat: ShaderMaterial = main._mat_pintado(tx, 0.0, 0.0, true)
	return main._flat(root, p, Vector2(ancho, ancho * tx.get_height() / tx.get_width()), giro, mat)

# juncos en la orilla del rio y del lago, no en la playa
func _juncos(root: Node3D, rng: RandomNumberGenerator, o: Vector3, cuantos: int) -> void:
	var van := 0
	for i in cuantos * 5 + 1:
		var p := o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
		var c := Terreno.costa(p)
		if c < -0.7 or c > 1.0 or Terreno.arena(p) > 0.2 or Terreno.sendero(p) < 2.6 or absf(p.x - Terreno.PUENTE.x) < 9.0 and absf(p.z - Terreno.PUENTE.z) < 4.0:
			continue
		main._pieza("junco", root, p, rng.randf_range(1.1, 1.9), rng)
		van += 1
		if van >= cuantos:
			break

# entre dos regiones el monte se cierra: rocas, espinos o troncos segun de que lado caiga
func _espesura(k: Vector2i, root: Node3D, rng: RandomNumberGenerator, o: Vector3) -> void:
	var van := 0
	for i in 110:
		var p := o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
		if Terreno.cerrado(p) > -0.4 or Terreno.costa(p) < 0.8:
			continue
		if main._taken.any(func(q: Dictionary) -> bool: return p.distance_to(q.p) < 1.6):
			continue
		main._taken.append({"p": p, "r": 1.0})
		var reg := Terreno.cual(p)
		var l: Array = BORDE.get(reg, BORDE[Terreno.MONTE])
		if van % 3 == 0:
			main._mancha(root, p, Vector2(6, 4), (PAISAJE[reg][1][0] as Color).darkened(0.12) if PAISAJE.has(reg) else Color("8fa5a3"), rng)
		var que: Array = l[rng.randi_range(0, l.size() - 1)]
		main._pieza(que[0], root, p, rng.randf_range(que[1], que[2]), rng)
		van += 1
		if van >= 15:
			break
