extends RefCounted
# Gestos de Malva: agacharse, beber, sentarse, calentarse, apoyarse, hablar, dormir y como despierta en la playa
# (textures/anim/malva_gestos.png, malva_dormir.png y malva_orilla.png, tools/gen_gestos.py; malva_fuego.png, tools/gen_fuego.py), y lo que hace mientras lee la libreta.
# Un gesto es una lista de pasos [nombre, cuadro inicial, cuadro final, segundos, vueltas]; vueltas -1 = hasta soltar().

# [hoja, fila]
const DONDE := {"agachar": ["gestos", 0], "beber": ["gestos", 1], "sentar": ["gestos", 2], "calentar": ["gestos", 3], "apoyar": ["gestos", 4], "hablar": ["gestos", 5],
	"dormir": ["dormir", 0], "despertar": ["dormir", 1],
	"tirada": ["orilla", 0], "reacciona": ["orilla", 1], "rodillas": ["orilla", 2], "marea": ["orilla", 3], "pararse": ["orilla", 4],
	"arrodillarse": ["fuego", 0], "frotar": ["fuego", 1], "soplar": ["fuego", 2], "prende": ["fuego", 3], "levantarse": ["fuego", 4]}
const TOMAR := [["agachar", 0, 7, 0.26, 1], ["agachar", 7, 7, 0.16, 1], ["agachar", 7, 0, 0.24, 1]]
const ALCANZAR := [["apoyar", 0, 7, 0.22, 1], ["apoyar", 7, 7, 0.2, 1], ["apoyar", 7, 0, 0.22, 1]]
const CHOCAR := [["apoyar", 0, 7, 0.13, 1], ["apoyar", 7, 7, 0.18, 1], ["apoyar", 7, 0, 0.2, 1]]
const SENTARSE := [["sentar", 0, 7, 0.55, 1], ["calentar", 0, 8, 2.6, -1]]
const PARARSE := [["sentar", 7, 0, 0.5, 1]]
const DORMIRSE := [["sentar", 0, 7, 0.55, 1], ["despertar", 7, 0, 0.8, 1], ["dormir", 0, 8, 3.2, -1]]
const DORMIDA := [["dormir", 0, 8, 3.2, -1]]
const DESPERTAR := [["despertar", 0, 7, 1.7, 1], ["sentar", 7, 7, 0.5, 1], ["sentar", 7, 0, 0.6, 1]]
# en la playa, al llegar: tirada boca abajo; tose, se levanta sobre los brazos, queda de rodillas, se toma la cabeza, mira y se para
const TIRADA := [["tirada", 0, 8, 3.6, -1]]
const VOLVER := [["tirada", 0, 8, 2.4, 1], ["reacciona", 0, 3, 0.75, 1], ["reacciona", 3, 3, 0.45, 1], ["reacciona", 3, 4, 0.16, 1], ["reacciona", 4, 5, 0.16, 1], ["reacciona", 5, 4, 0.2, 1],
	["reacciona", 4, 5, 0.14, 1], ["reacciona", 5, 5, 0.5, 1], ["reacciona", 5, 7, 0.55, 1], ["reacciona", 7, 7, 0.7, 1],
	["rodillas", 0, 7, 1.15, 1], ["rodillas", 7, 7, 0.35, 1], ["marea", 0, 2, 0.4, 1], ["marea", 2, 3, 0.45, 1], ["marea", 3, 4, 0.45, 1], ["marea", 4, 4, 0.35, 1],
	["marea", 4, 6, 0.45, 1], ["marea", 6, 6, 0.9, 1], ["marea", 7, 7, 1.0, 1], ["marea", 6, 6, 0.5, 1], ["pararse", 0, 7, 1.2, 1]]
const BEBER := [["agachar", 0, 7, 0.3, 1], ["beber", 0, 8, 1.5, 2], ["agachar", 7, 0, 0.3, 1]]
const HABLAR := [["hablar", 0, 8, 1.1, -1]]

var main: Node
var cola: Array = []
var t := 0.0
var traba := false               # no puede caminar mientras dura
var izquierda := false
var al_fin := Callable()

func _init(m: Node) -> void:
	main = m

func activo() -> bool:
	return not cola.is_empty()

func actual() -> String:
	return cola[0][0] if activo() else ""

# hacia: donde queda lo que toca; los gestos de lado miran hacia alli
func hacer(pasos: Array, hacia := Vector3.INF, quieta := true, fin := Callable()) -> void:
	if not main.anims.has(DONDE[pasos[0][0]][0]):
		if fin.is_valid():
			fin.call()
		return
	if hacia != Vector3.INF:
		izquierda = hacia.x < main.player.position.x
	elif not activo():
		izquierda = sin(main.face_yaw) < -0.1
	cola = pasos.duplicate(true)
	t = 0.0
	traba = quieta
	al_fin = fin

# corta la vuelta sin fin en la que esta y sigue con otra cosa
func soltar(pasos: Array = [], fin := Callable()) -> void:
	if not activo():
		if fin.is_valid():
			fin.call()
		return
	cola = pasos.duplicate(true)
	t = 0.0
	if fin.is_valid():
		al_fin = fin
	if cola.is_empty():
		_terminar()

# por donde va la vuelta (0 a 1), y cambiarle la velocidad sin que salte
func avance() -> float:
	return fposmod(t / cola[0][3], 1.0) if activo() else 0.0

func ritmo(seg: float) -> void:
	if activo():
		t *= seg / cola[0][3]
		cola[0][3] = seg

func _terminar() -> void:
	traba = false
	var f := al_fin
	al_fin = Callable()
	if f.is_valid():
		f.call()

# pone el cuadro que toca; false si no hay gesto
func mover(delta: float) -> bool:
	if cola.is_empty():
		return false
	var p: Array = cola[0]
	t += delta
	var total: float = p[3]
	if p[4] >= 0 and t >= total * p[4]:
		t -= total * p[4]
		cola.pop_front()
		if cola.is_empty():
			_terminar()
			return activo() and mover(0.0)
		p = cola[0]
		total = p[3]
	var k := fposmod(t / total, 1.0) if p[4] != 1 else clampf(t / total, 0.0, 1.0)
	var x := lerpf(p[1], p[2], k)
	var f := mini(int(floorf(x)), 7) if p[4] != 1 else clampi(roundi(x), 0, 7)
	var sig := (f + 1) % 8 if p[4] != 1 else f
	if p[0] != "hablar":
		main.face_yaw = -PI * 0.5 if izquierda else PI * 0.5
	else:
		main.face_yaw = lerp_angle(main.face_yaw, 0.0, 1.0 - exp(-14.0 * delta))
	main._cuadro(DONDE[p[0]][0], DONDE[p[0]][1], f, sig, smoothstep(0.6, 1.0, x - floorf(x)) if p[4] != 1 else 0.0, izquierda and p[0] != "hablar")
	return true

# ---------- quieta: gira la cabeza hacia lo interesante ----------
var mira_t := 0.0                 # cuanto le queda a esto
var mira_lado := -1               # -1 de frente; 0 hacia la fila anterior, 1 hacia la siguiente
var visto := {}                   # lo que ya miro, para no volver a lo mismo

func mirar(delta: float) -> int:
	if not main.anims.has("mirar"):
		return -1
	if main.idle_t < 0.9:
		mira_t = 0.0
		mira_lado = -1
		return -1
	mira_t -= delta
	if mira_t <= 0.0:
		if mira_lado >= 0:
			mira_lado = -1
			mira_t = randf_range(1.6, 3.2)
		else:
			mira_lado = _que_mirar()
			mira_t = randf_range(1.5, 2.6) if mira_lado >= 0 else 0.8
	return mira_lado

func _que_mirar() -> int:
	var yo: Vector3 = main.player.position
	var mejor := 1e9
	var lado := -1
	var cual: Variant = null
	for q: Array in main.interesante():         # [clave, posicion, cuanto interesa en metros]
		var d: Vector3 = q[1] - yo
		if d.length() > 7.0 or d.length() < 0.3:
			continue
		var giro := wrapf(atan2(d.x, d.z) - main.anim_row * PI * 0.25, -PI, PI)
		if absf(giro) < 0.4 or absf(giro) > 2.0:
			continue
		var v: float = d.length() - q[2] + visto.get(q[0], 0) * 3.0
		if v < mejor:
			mejor = v
			cual = q[0]
			lado = 1 if giro > 0.0 else 0
	if cual != null:
		visto[cual] = visto.get(cual, 0) + 1
	return lado

# ---------- mientras lee ----------
# [cuadro, segundos]: pequenas escenas que se van alternando
const LEE := [[7, 0.55], [8, 0.45], [9, 0.6], [7, 0.5], [8, 0.4], [9, 0.35], [10, 0.13], [9, 0.3]]
const ESCENAS := {
	"respira": [[8, 0.4], [11, 0.7], [8, 0.3], [10, 0.13], [7, 0.5]],
	"escribe": [[15, 0.16], [16, 0.13], [17, 0.15], [16, 0.12], [17, 0.13], [18, 0.2], [17, 0.12], [18, 0.14], [15, 0.2], [16, 0.12], [17, 0.14], [18, 0.4], [8, 0.4]],
	"mira": [[19, 0.8], [10, 0.12], [19, 0.6], [8, 0.4]],
	"piensa": [[20, 1.0], [10, 0.12], [20, 0.7], [7, 0.4]],
	"duda": [[21, 0.7], [22, 0.5], [10, 0.12], [21, 0.9], [8, 0.3]],
	"alegre": [[23, 0.5], [10, 0.12], [23, 0.9], [19, 0.5]],
	"hoja": [[12, 0.12], [13, 0.12], [14, 0.14], [7, 0.3]],
}
var escena: Array = []
var paso := 0
var paso_t := 0.0
var cuenta := 0

func actuar(nombre: String) -> void:
	escena = ESCENAS[nombre]
	paso = 0
	paso_t = 0.0

func cuadro_lectura(delta: float) -> int:
	if escena.is_empty():
		escena = LEE
		paso = 0
		paso_t = 0.0
	paso_t += delta
	if paso_t >= escena[paso][1]:
		paso_t = 0.0
		paso += 1
		if paso >= escena.size():
			paso = 0
			if escena == LEE:
				cuenta += 1
				# alterna: lee, y cada tanto escribe, respira, piensa o levanta la vista
				escena = ESCENAS[["escribe", "respira", "piensa", "escribe", "mira"][cuenta % 5]]
			else:
				escena = LEE
	return escena[paso][0]
