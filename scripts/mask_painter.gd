# Dibuja en una mascara del mapa (vista desde arriba, 2 px por metro).
# Se suma (blend ADD) y nunca se limpia: lo pintado se queda hasta que el "Fader" (el mismo guion, con "borrador") lo borre.
# La mascara de color es una ventana que se repite: lo que cae en su borde se dibuja tambien del otro lado.
extends Node2D

var main: Node
var radius_px := 10.0
var circle_strength := 0.25
var vuelta := 0.0          # pixeles de la ventana que se repite; 0 = la mascara cubre todo el mapa
var borrador := false
var resta := 0.0           # cuanto quita el borrador en este cuadro; 1 = limpia todo

func _ready() -> void:
	var mat := CanvasItemMaterial.new()
	mat.blend_mode = CanvasItemMaterial.BLEND_MODE_SUB if borrador else CanvasItemMaterial.BLEND_MODE_ADD
	material = mat

func _draw() -> void:
	if main == null:
		return
	if borrador and resta >= 1.0:
		draw_rect(Rect2(0, 0, vuelta, vuelta), Color.WHITE)
		return
	if vuelta <= 0.0:
		_pintar(Vector2.ZERO)
		return
	var cerca: float = main.DESTINE_M * main.PX_PER_M
	var de: Vector2 = ((main.player_px - Vector2.ONE * cerca) / vuelta).floor()
	var a: Vector2 = ((main.player_px + Vector2.ONE * cerca) / vuelta).floor()
	for y in range(int(de.y), int(a.y) + 1):
		for x in range(int(de.x), int(a.x) + 1):
			_pintar(-Vector2(x, y) * vuelta)

func _pintar(corre: Vector2) -> void:
	if borrador:         # solo alrededor de Malva: lo de mas lejos ya se destino
		var l: float = main.DESTINE_M * main.PX_PER_M
		draw_rect(Rect2(corre + main.player_px - Vector2(l, l), Vector2(l, l) * 2.0), Color(resta, resta, resta, 1.0))
		return
	# Circulo de color alrededor de Malva
	var r := radius_px
	draw_texture_rect(main.round_tex, Rect2(corre + main.player_px - Vector2(r, r), Vector2(r, r) * 2.0), false, Color(1, 1, 1, circle_strength))
	# Pinceladas de este frame
	for s in main.frame_stamps:
		draw_set_transform(corre + s.pos, s.angle, Vector2.ONE)
		draw_texture_rect(s.get("tex", main.stroke_tex), Rect2(-s.size * 0.5, s.size), false, Color(1, 1, 1, s.alpha))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
