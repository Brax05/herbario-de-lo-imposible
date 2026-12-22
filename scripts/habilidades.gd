extends RefCounted
# Arbol de habilidades del pincel (datos/habilidades.json). Se aprenden con pigmento: el color que sueltan los Borrones al pintarlos,
# y el que Malva anota al descubrir lugares, materiales, palabras y al fabricar. El pliego de la agenda: scripts/agenda_habilidades.gd.

signal cambio

var main: Node
var ramas: Array = []
var lista: Array = []
var por_id := {}
var aprendidas := {}
var pigmento := 0

func _init(m: Node) -> void:
	main = m
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://datos/habilidades.json"))
	ramas = d.ramas
	lista = d.habilidades
	var antes := {}
	for h: Dictionary in lista:
		h.pide = antes.get(h.rama, "")
		h.nivel = 1 + int(por_id[h.pide].nivel) if h.pide != "" else 1
		antes[h.rama] = h.id
		por_id[h.id] = h

func tiene(id: String) -> bool:
	return aprendidas.has(id)

func sumar(n: int, avisa := true) -> void:
	pigmento += n
	if avisa and main.combate.tiene:
		main.recoleccion.flotar("+%d pigmento  (%d)" % [n, pigmento], Color("7b4fa0"), 0.35)
		if lista.any(func(h: Dictionary) -> bool: return puede(h.id)):
			main.historia.una_vez("habilidad_lista")
	cambio.emit()

func falta(id: String) -> String:
	var h: Dictionary = por_id[id]
	if tiene(id):
		return ""
	if not main.combate.tiene:
		return "Todavía me falta algo con qué pintarla."
	if h.pide != "" and not tiene(h.pide):
		return "Primero: " + String(por_id[h.pide].nombre).to_lower() + "."
	if pigmento < int(h.cuesta):
		return "Me falta pigmento: %d de %d." % [pigmento, int(h.cuesta)]
	return ""

func puede(id: String) -> bool:
	return not tiene(id) and falta(id) == ""

func aprender(id: String) -> bool:
	if not puede(id):
		return false
	pigmento -= int(por_id[id].cuesta)
	aprendidas[id] = true
	if id == "cuero_duro":
		main.combate.curar(2.0)
	cambio.emit()
	main.partida.pronto()
	return true

func estado() -> Dictionary:
	return {"aprendidas": aprendidas.keys(), "pigmento": pigmento}

func poner_estado(d: Dictionary) -> void:
	aprendidas.clear()
	for id: String in d.get("aprendidas", []):
		if por_id.has(id):
			aprendidas[id] = true
	pigmento = maxi(0, int(d.get("pigmento", 0)))
	cambio.emit()
