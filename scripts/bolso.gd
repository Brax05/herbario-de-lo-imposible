class_name Bolso
extends RefCounted
# Lo que Malva lleva y lo que ya fabrico. Las cantidades y recetas estan en datos/materiales.json.

signal cambio
signal nuevo(material: Dictionary)          # primera vez que lo encuentra
signal fabricado(id: String)

var datos: Dictionary
var materiales: Array
var recetas: Array
var por_id := {}                            # materiales y recetas, por id
var tiene := {}                             # material -> cuantos
var vistos := {}                            # materiales que ya conoce
var hecho := {}                             # cosas fabricadas

func _init() -> void:
	datos = JSON.parse_string(FileAccess.get_file_as_string("res://datos/materiales.json"))
	materiales = datos.materiales
	recetas = datos.recetas
	for d: Dictionary in materiales + recetas:
		por_id[d.id] = d

func cuantos(id: String) -> int:
	return int(tiene.get(id, 0))

func capacidad() -> int:
	return int(datos.capacidad_grande if hecho.has("bolso") else datos.capacidad)

func lleno(id: String) -> bool:
	return cuantos(id) >= capacidad()

# herramienta que le falta para sacar ese material; "" si puede
func le_falta(id: String) -> String:
	var h: String = por_id[id].herramienta
	return "" if h == "" or hecho.has(h) else h

func guardar(id: String, n: int) -> int:
	var entra := mini(n, capacidad() - cuantos(id))
	if entra <= 0:
		return 0
	tiene[id] = cuantos(id) + entra
	if not vistos.has(id):
		vistos[id] = true
		nuevo.emit(por_id[id])
	cambio.emit()
	return entra

# {material: cuantos faltan} para una receta
func falta(receta: Dictionary) -> Dictionary:
	var f := {}
	for m: String in receta.con:
		var n := int(receta.con[m]) - cuantos(m)
		if n > 0:
			f[m] = n
	return f

# todo pasa por la mesa, salvo la mesa misma
func puede(receta: Dictionary) -> bool:
	return not hecho.has(receta.id) and (receta.id == "mesa" or hecho.has("mesa")) and falta(receta).is_empty()

func fabricar(id: String) -> bool:
	var r: Dictionary = por_id[id]
	if not puede(r):
		return false
	for m: String in r.con:
		tiene[m] = cuantos(m) - int(r.con[m])
	hecho[id] = true
	fabricado.emit(id)
	cambio.emit()
	return true

static var _dibujos := {}
static func dibujo(id: String) -> Texture2D:
	if not _dibujos.has(id):
		var propio := "res://arte/mat_%s.png" % id
		_dibujos[id] = Lugares.con_mipmaps(load(propio if ResourceLoader.exists(propio) else "res://textures/materiales/%s.png" % id))
	return _dibujos[id]
