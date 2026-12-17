extends RefCounted
# Pliego de los zorros: a la izquierda, su idioma (los garabatos que Malva oyo y lo que ya entiende); a la derecha, a quienes conocio.

const INK := Color("2b2520")
const MORADO := Color("7b4fa0")

var a: CanvasLayer                 # la agenda
var L: Control
var R: Control
var palabras: Control
var gente: Control

func _init(agenda: CanvasLayer) -> void:
	a = agenda

func pliego() -> Array:
	L = Control.new()
	R = Control.new()
	R.position = Vector2(a.PAGE.x, 0)
	a.book.add_child(L)
	a.book.add_child(R)
	a._lbl(L, "Idioma de los zorros", Vector2(60, 26), 56, a.f_title)
	a._underline(L, Vector2(62, 98), 300, MORADO)
	a._lbl(R, "Gente con cola", Vector2(60, 26), 56, a.f_title)
	a._underline(R, Vector2(62, 98), 230, Color(0.78, 0.48, 0.27))
	palabras = Control.new()
	gente = Control.new()
	for c: Control in [palabras, gente]:
		c.mouse_filter = Control.MOUSE_FILTER_IGNORE
	L.add_child(palabras)
	R.add_child(gente)
	return [L, R]

func refrescar() -> void:
	for c: Control in [palabras, gente]:
		for n in c.get_children():
			n.queue_free()
	var d: Dictionary = a.main.dialogos.datos
	var y := 124.0
	for id: String in d.palabras:
		var sabe: bool = a.main.dialogos.sabe(id)
		var g := TextureRect.new()
		g.texture = load("res://textures/idioma/%s.png" % id)
		g.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		g.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		g.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		g.mouse_filter = Control.MOUSE_FILTER_IGNORE
		g.size = Vector2(112, 66)
		g.position = Vector2(62, y)
		g.modulate.a = 1.0 if sabe else 0.35
		palabras.add_child(g)
		var p: Dictionary = d.palabras[id]
		a._lbl(palabras, p.suena if sabe else "?", Vector2(200, y - 2), 36, a.f_title, INK if sabe else Color("b8382c"))
		a._lbl(palabras, p.significa if sabe else "Todavía no la entiendo.", Vector2(200, y + 34), 25, null, MORADO if sabe else Color(INK, 0.55))
		y += 80.0
	var n := 0
	for q: String in a.main.aldea.conocidos:
		if not d.personajes.has(q):
			continue
		var pos := Vector2(50, 108 + n * 58.0)
		var t := TextureRect.new()
		t.texture = a.main.dialogos.cara_de(q, "")
		t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		t.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		t.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
		t.mouse_filter = Control.MOUSE_FILTER_IGNORE
		t.size = Vector2(72, 60)
		t.position = pos
		gente.add_child(t)
		a._lbl(gente, d.personajes[q].nombre, pos + Vector2(86, -2), 29, a.f_title)
		a._lbl(gente, d.personajes[q].get("nota", ""), pos + Vector2(86, 31), 19, null, Color(INK, 0.85))
		n += 1
	if n == 0:
		var l: Label = a._parrafo(gente, Vector2(62, 130), 370, 27)
		l.text = "Vi uno de lejos. Con capa. Si aprendo a saludar, quizás no salga corriendo."
