class_name Partida
extends Node
# Guardado automatico en user://partida (en Linux: ~/.local/share/godot/app_userdata/<nombre del juego>/partida).
#   partida.json   bolso, cosas fabricadas, lugares, plantas agotadas, posicion y tramos ya vistos
#   partida.bak    la version anterior, por si el archivo se daña
#   explorado.png  memoria del mapa;  plano.png  el dibujo del minimapa
# Guarda al fabricar, al descubrir, cada minuto, al salir y cuando el celular manda el juego al fondo.
# Con -- --sinmenu (pruebas) no guarda, salvo que se indique otra carpeta: --guardar-en=user://prueba

const VERSION := 2            # la 1 (antes de la historia) se convierte al cargar
const PARTES := ["cielo", "necesidades", "dialogos", "aldea", "habilidades", "combate", "historia", "regiones"]      # cosas de main con estado() y poner_estado()
const CADA_S := 60.0

var main: Node
var dir := "user://partida"
var activa := false            # hay un juego en curso que guardar
var prueba := false              # se uso F5 o F6: no se guarda mas
var puede := true
var falta := CADA_S
var ex_v := -1                 # lo ultimo que se guardo de cada imagen
var pl_v := -1
var tarea := -1                # hilo que escribe las imagenes

func preparar(m: Node) -> void:
	main = m
	var otra := false
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--guardar-en="):
			dir = a.substr(13)
			otra = true
	puede = otra or not ("--sinmenu" in OS.get_cmdline_user_args() or main.autoplay_dir != "")

func _leer() -> Dictionary:
	if not puede:
		return {}
	for n: String in ["partida.json", "partida.bak"]:
		var ruta := dir.path_join(n)
		if not FileAccess.file_exists(ruta):
			continue
		var j := JSON.new()
		if j.parse(FileAccess.get_file_as_string(ruta)) == OK and _sirve(j.data):
			return j.data
	return {}

func _sirve(d: Variant) -> bool:
	if not d is Dictionary or int(d.get("version", 0)) not in [1, VERSION]:
		return false
	for k: String in ["tiene", "vistos", "hecho", "lugares", "agotado"]:
		if not d.get(k) is Dictionary:
			return false
	return d.get("pos") is Array and d.pos.size() == 2 and d.get("pintado") is Array and d.get("tramos") is Array

func hay() -> bool:
	return not _leer().is_empty()

# lo guardado va despues de "Unos meses despues": el menu tambien muestra a Malva con el poncho
func pasaron_meses() -> bool:
	var d := _leer()
	if d.is_empty():
		return false
	if not d.get("historia") is Dictionary:
		return true            # las de antes de la historia siguen en la aldea
	var pasos: Array = main.historia.PASOS
	return pasos.find(String(d.historia.get("paso", ""))) > pasos.find("meses")

func borrar() -> void:
	if not puede:
		return            # en las pruebas no se toca la partida del jugador
	_esperar()
	for n: String in ["partida.json", "partida.bak", "explorado.png", "plano.png"]:
		if FileAccess.file_exists(dir.path_join(n)):
			DirAccess.remove_absolute(dir.path_join(n))

func empezar() -> void:
	activa = puede and not prueba
	falta = CADA_S

# F5 y F6: guarda lo que habia y deja de guardar, para que la prueba no quede en la partida
func modo_prueba() -> void:
	if prueba:
		return
	prueba = true
	guardar(true)
	activa = false

# ---------- guardar ----------
func _process(delta: float) -> void:
	if not activa:
		return
	falta -= delta
	if falta <= 0.0:
		guardar()

# junta varios cambios seguidos en un solo guardado
func pronto() -> void:
	falta = minf(falta, 1.5)

func _notification(que: int) -> void:
	if que in [NOTIFICATION_WM_CLOSE_REQUEST, NOTIFICATION_APPLICATION_PAUSED, NOTIFICATION_WM_GO_BACK_REQUEST]:
		guardar(true)
	elif que == NOTIFICATION_PREDELETE:
		_esperar()

func guardar(ya := false) -> void:
	falta = CADA_S
	if not activa:
		return
	_esperar()
	DirAccess.make_dir_recursive_absolute(dir)
	var lug := {}
	for l: Dictionary in main.lugares.lista:
		lug[l.id] = l.estado
	var b: Bolso = main.bolso
	var pos: Vector3 = main.player.position
	var d := {"version": VERSION, "tiene": b.tiene, "vistos": b.vistos, "hecho": b.hecho, "lugares": lug,
		"agotado": main.recoleccion.agotado, "reloj": main.recoleccion.reloj, "pos": [snappedf(pos.x, 0.01), snappedf(pos.z, 0.01)],
		"mundo": [main.DESDE.x, main.DESDE.y, main.MUNDO.x, main.MUNDO.y],
		"pintado": _pares(main.painted), "tramos": _pares(main.plano_hechos)}
	for k: String in PARTES:
		d[k] = main.get(k).estado()
	d["fuego"] = main.playa.fuego_vivo
	var ruta := dir.path_join("partida.json")
	var f := FileAccess.open(ruta + ".tmp", FileAccess.WRITE)
	if f == null:
		return
	f.store_string(JSON.stringify(d))
	f.close()
	# la buena pasa a ser el respaldo y recien entonces entra la nueva
	if FileAccess.file_exists(ruta):
		DirAccess.rename_absolute(ruta, dir.path_join("partida.bak"))
	DirAccess.rename_absolute(ruta + ".tmp", ruta)
	# comprimir las imagenes toma tiempo: va en otro hilo, salvo que el juego se este cerrando
	# y solo las que cambiaron: son grandes
	var ex: Image = main.explored_vp.get_texture().get_image() if main.explora_v != ex_v else null
	var pl: Image = main.minimapa.plano_vp.get_texture().get_image() if main.plano_hechos.size() != pl_v else null
	ex_v = main.explora_v
	pl_v = main.plano_hechos.size()
	if ya:
		_escribir(ex, pl)
	else:
		tarea = WorkerThreadPool.add_task(_escribir.bind(ex, pl))

func _escribir(ex: Image, pl: Image) -> void:
	if ex != null:
		ex.convert(Image.FORMAT_L8)
	for q: Array in [[ex, "explorado"], [pl, "plano"]]:
		if q[0] == null:
			continue
		var tmp := dir.path_join(q[1] + ".tmp.png")
		if (q[0] as Image).save_png(tmp) == OK:
			DirAccess.rename_absolute(tmp, dir.path_join(q[1] + ".png"))

func _esperar() -> void:
	if tarea >= 0:
		WorkerThreadPool.wait_for_task_completion(tarea)
		tarea = -1

func _pares(d: Dictionary) -> Array:
	return d.keys().map(func(k: Vector2i) -> Array: return [k.x, k.y])

# ---------- continuar ----------
func cargar() -> bool:
	var d := _leer()
	if d.is_empty():
		return false
	var b: Bolso = main.bolso
	for id: String in d.tiene:
		if b.por_id.has(id):
			b.tiene[id] = int(d.tiene[id])
	b.vistos = d.vistos
	for l: Dictionary in main.lugares.lista:
		l.estado = d.lugares.get(l.id, l.estado)
	for id: String in d.hecho:
		if b.por_id.has(id):
			b.hecho[id] = true
			main._al_fabricar(id)
	main.recoleccion.restaurar(d.agotado, float(d.get("reloj", 0.0)))
	# las partidas de antes de la aldea tenian solo el primer bosque y la playa: su mapa se recoloca
	var w: Array = d.mundo if d.get("mundo") is Array else [0.0, 0.0, 192.0, 384.0]
	var mundo := Rect2(w[0], w[1], w[2], w[3])
	var ex := _imagen("explorado.png")
	var pl := _imagen("plano.png")
	# sin la imagen de lo explorado, esas zonas se vuelven a pintar al pasar
	if ex != null:
		for k: Array in d.pintado:
			main.painted[Vector2i(int(k[0]), int(k[1]))] = true
		_reponer(main.explored_vp, ex, CanvasItemMaterial.BLEND_MODE_ADD, mundo)
	if pl != null:
		for k: Array in d.tramos:
			main.plano_hechos[Vector2i(int(k[0]), int(k[1]))] = true
		_reponer(main.minimapa.plano_vp, pl, CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA, mundo)
	main.llevar_a(Vector3(clampf(float(d.pos[0]), main.DESDE.x + 2.0, main.DESDE.x + main.MUNDO.x - 2.0), 0, clampf(float(d.pos[1]), main.DESDE.y + 2.0, main.DESDE.y + main.MUNDO.y - 2.0)))
	for k: String in PARTES:
		if d.get(k) is Dictionary:
			main.get(k).poner_estado(d[k])
	if not d.get("historia") is Dictionary:
		main.historia.vieja()
	if not bool(d.get("fuego", true)):
		main.playa.prender(false)
	b.cambio.emit()
	return true

func _imagen(n: String) -> Image:
	var ruta := dir.path_join(n)
	if not FileAccess.file_exists(ruta):
		return null
	var img := Image.new()
	return img if img.load_png_from_buffer(FileAccess.get_file_as_bytes(ruta)) == OK and not img.is_empty() else null

# dibuja lo guardado una sola vez dentro de su textura, que no se borra entre cuadros
func _reponer(vp: SubViewport, img: Image, mezcla: int, mundo: Rect2) -> void:
	var s := Sprite2D.new()
	s.texture = ImageTexture.create_from_image(img)
	s.centered = false
	s.z_index = -1
	var ppm: Vector2 = Vector2(vp.size) / main.MUNDO
	s.position = (mundo.position - main.DESDE) * ppm
	s.scale = mundo.size * ppm / Vector2(img.get_size())
	var m := CanvasItemMaterial.new()
	m.blend_mode = mezcla as CanvasItemMaterial.BlendMode
	s.material = m
	vp.add_child(s)
	vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	await RenderingServer.frame_post_draw
	s.queue_free()
