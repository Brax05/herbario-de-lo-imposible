class_name Lugares
extends RefCounted
# Los lugares de la isla (datos/isla_lugares.json): donde estan, que se sabe de cada uno y cual es el objetivo.
# Los usan el minimapa y la agenda. Posiciones en metros de la isla; el (0, 0) del juego es "origen".

signal descubierto(lugar: Dictionary)

const CERCA := 12.0            # a esta distancia se descubre un lugar
const TIPOS := {"historia": "Inicio", "base": "Base", "ciudad": "Ciudad", "aldea": "Aldea", "personaje": "Personaje", "jefe": "Jefe",
	"minijefe": "Minijefe", "ruina": "Ruina", "fenomeno": "Sin explicación", "recurso": "Recurso"}

# objetivos que no son un lugar sino algo que se fabrica en la base
const TAREAS := {"mesa": "Arma tu mesa de trabajo en la base", "cuchillo": "Fabrica un cuchillo de piedra en la mesa"}

var hechos := {}               # lo que Malva ya fabrico (lo llena scripts/bolso.gd)
var lista: Array = []
var por_id := {}
var objetivos: Array = []
var origen := Vector2.ZERO
var cerca_m := CERCA           # el farol la agranda
var todo := false              # mapa completo a la vista, para el equipo (F4 o -- --mapa-completo)

func _init() -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://datos/isla_lugares.json"))
	lista = d.lugares
	objetivos = d.objetivos
	origen = Vector2(d.origen[0], d.origen[1])
	for l: Dictionary in lista:
		por_id[l.id] = l
		l.pos = Vector2(l.x, l.z)
	todo = "--mapa-completo" in OS.get_cmdline_user_args()

# lo que ya esta puesto en el juego manda sobre el archivo
func ubicar(id: String, en_juego: Vector3) -> void:
	por_id[id].pos = origen + Vector2(en_juego.x, en_juego.z)

func en_juego(l: Dictionary) -> Vector2:
	return l.pos - origen

func estado(l: Dictionary) -> String:
	return "descubierto" if todo else l.estado

func revisar(p: Vector3) -> void:
	var yo := origen + Vector2(p.x, p.z)
	for l: Dictionary in lista:
		if l.estado != "descubierto" and yo.distance_to(l.pos) < cerca_m:
			l.estado = "descubierto"
			descubierto.emit(l)

# lo que toca hacer ahora, en palabras
func tarea() -> String:
	for id: String in objetivos:
		if TAREAS.has(id):
			if not hechos.has(id):
				return TAREAS[id]
		elif por_id[id].estado != "descubierto":
			return "Llega a: " + por_id[id].nombre
	return ""

func objetivo() -> Dictionary:
	for id: String in objetivos:
		if TAREAS.has(id):
			if not hechos.has(id):
				return por_id.base
		elif por_id[id].estado != "descubierto":
			return por_id[id]
	return {}

static var _dibujos := {}

# los dibujos se ven muy achicados en el mapa: sin mipmaps la linea de tinta sale cortada
static func con_mipmaps(t: Texture2D) -> Texture2D:
	var img := t.get_image()
	if img == null or img.has_mipmaps():
		return t
	if img.is_compressed():
		img.decompress()
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)

static func dibujo(nombre: String) -> Texture2D:
	if _dibujos.has(nombre):
		return _dibujos[nombre]
	var propio := "res://arte/mapa_%s.png" % nombre      # si Gemini entrega uno, se usa ese
	_dibujos[nombre] = con_mipmaps(load(propio if ResourceLoader.exists(propio) else "res://textures/mapa/%s.png" % nombre))
	return _dibujos[nombre]
