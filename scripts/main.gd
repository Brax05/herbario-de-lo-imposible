# Demo: el mapa se pinta en acuarela mientras Malva avanza.
# - Cerca de Malva: a todo color.
# - Zona nueva: un pincel la pinta con pinceladas grandes.
# - Lo que queda atras: se destine y queda tinta sobre papel.
# - Nunca visto: papel en blanco.
# - El mundo se carga por tramos (chunks) de 16 m alrededor de Malva.
extends Node3D

const MUNDO := Terreno.MUNDO            # metros: la isla entera; el primer bosque va de 0 a 192 y la playa sigue al sur
const DESDE := Terreno.DESDE            # esquina noroeste
const CHUNK := 16.0             # cada tramo mide 16 x 16 m
const GRID0 := Vector2i(-36, -36)  # primer tramo
const GRID := Vector2i(60, 24)   # y el que sigue al ultimo
const PX_PER_M := 2.0
const COLOR_M := 256.0           # la mascara de color es una ventana que sigue a Malva y se repite (shaders/mundo.gdshaderinc)
const EXPLORA_PX := 1.0          # pixeles por metro de la memoria del mapa
const LOAD_RADIUS := 2          # carga 5 x 5 tramos alrededor de Malva
const PINTA_M := 15.0            # hasta donde llega el pincel: un poco mas de lo que se ve
const PAINT_CELL := 8.0         # el pincel trabaja en celdas de 8 m (4 por tramo)
const PAINT0 := Vector2i(-72, -72)
const PAINT_GRID := Vector2i(120, 48)
const NINGUNA := Vector2i(-9999, -9999)
const DESTINE_M := 70.0         # lo que se destine esta siempre a menos de esto

@export var color_radius_m := 14.5     # radio a todo color
@export var explore_radius_m := 17.0   # radio que queda dibujado en la memoria
@export var fade_seconds := 9.0        # cuanto tarda en desteñirse lo de atras
@export var stroke_seconds := 0.24     # duracion de cada pincelada
@export var strokes_per_cell := 3
@export var walk_speed := 2.3
const RUN_BASE := 2.2
@export var run_mult := RUN_BASE            # Shift, boton B o palanca hasta el borde: correr
@export var empuje := 15.0             # que tan rapido toma velocidad; mas bajo = mas pesada
@export var freno := 20.0              # que tan rapido se detiene
@export var paso_caminar_m := 0.61     # metros que avanza en cada paso; si los pies patinan, se ajusta aqui
@export var paso_correr_m := 1.48
@export var vuelta_quieta_s := 2.4     # lo que dura el ciclo de respiracion

# Vistas de camara del documento: [inclinacion, distancia]
const VIEWS := {
	"Exploración": [55.0, 24.0],
	"Recolección": [51.0, 15.0],
	"Jefe": [58.0, 30.0],
	"Vista de prueba": [60.0, 42.0],
}
var view_names := ["Exploración", "Recolección", "Jefe", "Vista de prueba"]
var view_index := 0
var cam_pitch := 55.0
var cam_dist := 24.0

var noise_tex: ImageTexture
var round_tex: ImageTexture
var stroke_tex: ImageTexture

var color_vp: SubViewport
var explored_vp: SubViewport
var color_painter: Node2D
var explored_painter: Node2D
var fader: Node2D
var fade_acc := 0.0
var borrar_color := false
var explora_v := 0                # cambia cada vez que se pinta
var explora_n := 60               # cuadros que le quedan por pintar a la memoria

var player: Node3D
var player_model: Node3D
var malva_mat: ShaderMaterial
var camera: Camera3D
var brush: Node3D
var hud: Label
var tarea: Label
var capa_ui: CanvasLayer
var minimapa: Control
var lugares: Lugares
var plano_cosas: Array = []       # lo que el minimapa tiene que estampar
var plano_hechos := {}            # tramos que ya estan en su plano

var player_px := Vector2.ZERO
var frame_stamps: Array = []

var loaded := {}        # Vector2i -> Node3D
var painted := {}       # celda Vector2i -> true (ya pasó el pincel)
var paint_queue: Array = []   # Vector2i
var current_strokes: Array = []
var stroke_t := 0.0
var last_chunk := NINGUNA
var last_cell := NINGUNA

var mats := {}
var sprite_mats := {}
var texs := {}
var sprite_shader: Shader
var quad_mesh: QuadMesh
const UPRIGHT_PITCH := 55.0   # los dibujos miran a la camara alta
const INK := Color("2b211c")
var outline_mat: ShaderMaterial
var outline_always: ShaderMaterial
var wc_shader: Shader

# Modo de prueba (sin teclado): godot -- --autoplay=/ruta/salida
var autoplay_dir := ""
var no_post := false

# Movimiento
var vel := Vector3.ZERO
var acel := Vector3.ZERO       # la velocidad cambia con inercia: arranca blando, dobla en curva y frena
var controles: CanvasLayer
var solidos := {}          # tramo -> [[Vector2, radio, otro extremo o null, dibujo o null], ...]: un circulo, o una pastilla entre dos puntos
const RADIO_MALVA := 0.28
var blandos := {}          # tramo -> [[Vector2, radio, dibujo], ...]: matas que frenan un poco y se apartan
var solidos_fijos: Array = []  # igual que solidos, pero no se descargan: barco, carpa, fogata, poza, mesa
var fisica: RefCounted     # scripts/fisica.gd
var cielo: Node            # scripts/cielo.gd: hora, noche y clima
var necesidades: Control   # scripts/necesidades.gd: hambre y sed
var ficha: Control         # scripts/ficha_malva.gd: su cara, la vida y el aliento
var en_escena := false     # cinematica o conversacion: el mundo espera
var velo: ColorRect        # tapa la pantalla al dormir y entre escenas
var plantas_luz: Array = []    # Node3D de cada planta que brilla (dan luz a los personajes)
var luz_t := 0.0
var mirada := Vector3.ZERO     # la camara se adelanta hacia donde camina
var cam_target := Vector3.INF
var cam_lejos := Vector2(55.0, 24.0)
var teclas_t := 0.0               # cuanto mas se muestran las teclas
var teclas_ya := ""
var ver_fps := false
var calidad_t := 0.0
var calidad_n := 0
var facing := 1.0          # 1 derecha, -1 izquierda (con giro suave)
var facing_target := 1.0
var step_phase := 0.0
var step_count := 0
var idle_t := 0.0
var lentejo_n: RefCounted        # scripts/lentejo.gd
var dialogos: CanvasLayer
var cine: CanvasLayer
var historia: Node
var enfoque := {}                # la camara se acerca a algo: {p, lejos: Vector2(grados, metros)}
var arts := {}
var anims := {}
var anim_dir := "abajo"
var malva_quad: MeshInstance3D
var jig := Vector2.ZERO
var jig_v := Vector2.ZERO
var running := false
# Huellas de pintura
var prints: Array = []      # {mi, mat, age}
var print_next := 0
# Ambiente
var pollen: CPUParticles3D
var mists: Array = []       # {mi, seed}
var step_players: Array = []
var step_next := 0
# Lugares fijos de la escena
const INICIO := Vector3(70.6, 0, 330.4)        # despierta junto a los restos del naufragio
const RUIN_POS := Vector3(85.7, 0, 119.6)
const FOX_POS := Vector3(75.5, 0, 104.0)
var reserved := [{"p": Vector3(87.5, 0, 122.5), "r": 3.2}, {"p": Vector3(75.5, 0, 104.0), "r": 2.0}]
var gestos: RefCounted           # scripts/gestos.gd
var bolso: Bolso                 # lo que lleva y lo que fabrico
var partida: Partida             # guardado automatico
var continuar := false           # lo decide el menu
var recoleccion: Node            # scripts/recoleccion.gd
var playa: RefCounted            # scripts/playa.gd: lo que hay en la arena
var pradera: RefCounted          # scripts/pradera.gd: bosque nuevo, orillas, pradera y acantilados
var aldea: RefCounted            # scripts/aldea.gd: puente, vigia y aldea de los zorros
var parajes: RefCounted          # los lugares de las regiones nuevas y sus jefes
var regiones: Node               # lo que cierra cada region y como se abre
var bichos: RefCounted           # scripts/bichos.gd: cangrejos, ranas y conejos
var habilidades: RefCounted      # scripts/habilidades.gd: el arbol del pincel
var enemigos: RefCounted         # scripts/enemigos.gd: los Borrones
var combate: RefCounted          # scripts/combate.gd: el pincel, la voltereta y la vida
var sonidos: RefCounted          # scripts/sonidos.gd: que suena en cada lugar
var fox: Node3D
var fox_mat: ShaderMaterial
var fox_ani: Animado
var fox_mov: Texture2D
var fox_vel := Vector3.ZERO
var fox_fase := 0.0
var fox_state := "mira"
var fox_t := 0.0
var fox_dir := Vector3.ZERO
var quad_sway: QuadMesh
var auto_wait := 0.0
var auto_t := 0.0
var auto_shots := [2.2, 3.6, 9.0, 14.0, 17.9, 31.5, 34.6, 37.4, 39.6]
var auto_shot_n := 0
# Recorrido por el sendero: [x, z, modo]  (modo: "c" camina, "r" corre, "e" espera 1.6 s al llegar)
var auto_path := [[104.0, 151.0, "c"], [103.0, 156.0, "c"], [98.5, 157.0, "c"], [95.5, 153.0, "r"], [99.0, 144.0, "c"], [91.5, 138.0, "c"], [86.0, 132.0, "c"], [83.2, 126.0, "e"], [82.5, 120.0, "c"],
	[82.7, 114.0, "r"], [82.2, 108.0, "r"], [80.7, 102.0, "r"], [79.0, 96.0, "c"], [78.8, 90.0, "c"],
	[81.3, 84.0, "c"], [86.9, 78.0, "c"], [94.5, 72.0, "c"], [102.0, 66.0, "c"]]
var auto_seg := 0
# menu, agenda, musica y fauna
var menu: CanvasLayer
var agenda: CanvasLayer
var in_menu := true
var menu_t := 0.0
var menu_events := [[2.4, "hover", 1], [2.9, "shot", 0], [3.3, "hover", 0], [3.9, "press", 0]]
var agenda_events := [[32.0, "open"], [35.6, "turn"], [38.3, "close"]]
var post_rect: TextureRect
var borde_vp: SubViewport
var borde_mat: ShaderMaterial
var music: AudioStreamPlayer
var sfx := {}
var butterflies: Array = []
var birds: Array = []
var bird_t := 3.0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--autoplay="):
			autoplay_dir = a.substr(11)
		if a == "--nopost":
			no_post = true
	RenderingServer.set_default_clear_color(Color.BLACK)
	var ctl: GDScript = load("res://scripts/controles.gd")
	ctl.registrar()
	controles = ctl.new()
	add_child(controles)
	Terreno.cargar()
	_make_textures()
	_make_masks()
	_make_materials()
	_make_environment()
	_make_ground()
	_make_player()
	gestos = load("res://scripts/gestos.gd").new(self)
	bolso = Bolso.new()
	bolso.fabricado.connect(_al_fabricar)
	recoleccion = load("res://scripts/recoleccion.gd").new()
	recoleccion.preparar(self, bolso)
	add_child(recoleccion)
	_make_landmarks()
	playa = load("res://scripts/playa.gd").new(self)
	pradera = load("res://scripts/pradera.gd").new(self)
	aldea = load("res://scripts/aldea.gd").new(self)
	fisica = load("res://scripts/fisica.gd").new(self)
	playa.lugares_fijos()
	aldea.lugares_fijos()
	solidos_fijos.append([Vector2(RUIN_POS.x - 1.05, RUIN_POS.z - 0.1), 0.52, Vector2(RUIN_POS.x + 1.05, RUIN_POS.z - 0.1), null])
	_make_ambience()
	_make_brush()
	_make_camera()
	_make_ui()
	cielo = load("res://scripts/cielo.gd").new()
	cielo.preparar(self)
	add_child(cielo)
	_make_fauna()
	_make_audio()
	_update_chunks(true)
	_update_paint(true)
	habilidades = load("res://scripts/habilidades.gd").new(self)
	enemigos = load("res://scripts/enemigos.gd").new(self)
	combate = load("res://scripts/combate.gd").new(self)
	agenda = CanvasLayer.new()
	agenda.set_script(load("res://scripts/agenda.gd"))
	agenda.main = self
	add_child(agenda)
	dialogos = load("res://scripts/dialogos.gd").new()
	add_child(dialogos)
	dialogos.preparar(self)
	cine = load("res://scripts/cinematica.gd").new()
	add_child(cine)
	cine.preparar(self)
	lentejo_n = load("res://scripts/lentejo.gd").new(self)
	historia = load("res://scripts/historia.gd").new()
	add_child(historia)
	historia.preparar(self, capa_ui)
	aldea.preparar()
	parajes = load("res://scripts/parajes.gd").new(self)
	regiones = load("res://scripts/regiones.gd").new()
	add_child(regiones)
	regiones.preparar(self)
	bichos = load("res://scripts/bichos.gd").new(self)
	sonidos = load("res://scripts/sonidos.gd").new(self)
	if OS.has_environment("AGENDA_T"):   # prueba rapida de la agenda
		var t0 := float(OS.get_environment("AGENDA_T"))
		agenda_events = [[t0, "open"], [t0 + 3.6, "turn"], [t0 + 6.3, "close"]]
		auto_shots = [t0 + 2.6, t0 + 5.4]
	partida = Partida.new()
	partida.preparar(self)
	add_child(partida)
	# lo que anota tambien le da pigmento para el arbol
	bolso.fabricado.connect(func(_id: String) -> void:
		habilidades.sumar(2, false)
		partida.pronto())
	bolso.nuevo.connect(func(_m: Dictionary) -> void:
		habilidades.sumar(2, false)
		partida.pronto())
	lugares.descubierto.connect(func(_l: Dictionary) -> void:
		habilidades.sumar(3, false)
		partida.pronto())
	if "--sinmenu" in OS.get_cmdline_user_args():
		continuar = partida.hay()
		_on_start_game("--historia" in OS.get_cmdline_user_args())
	else:
		menu = CanvasLayer.new()
		menu.set_script(load("res://scripts/menu.gd"))
		menu.main = self
		add_child(menu)
		menu.start_game.connect(_on_start_game)

# con_historia: desde la cinematica; si no (pruebas con --sinmenu), todo suelto
func _on_start_game(con_historia := true) -> void:
	in_menu = false
	if continuar and partida.cargar():
		partida.empezar()
	else:
		partida.borrar()
		partida.empezar()
		if con_historia:
			historia.nueva_partida()
			return
		historia.sin_tutorial()
	music.volume_db = -40.0
	music.play()
	create_tween().tween_property(music, "volume_db", -13.0, 3.0)

# ---------- musica, efectos y buses ----------
func _make_audio() -> void:
	for b in ["Musica", "Efectos"]:
		if AudioServer.get_bus_index(b) < 0:
			AudioServer.add_bus()
			AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
	for ap in find_children("*", "AudioStreamPlayer", true, false):
		ap.bus = "Efectos"
	var m: AudioStreamWAV = load("res://audio/musica_exploracion.wav")
	m.loop_mode = AudioStreamWAV.LOOP_FORWARD
	m.loop_begin = 0
	m.loop_end = int(m.get_length() * m.mix_rate)
	music = AudioStreamPlayer.new()
	music.stream = m
	music.bus = "Musica"
	add_child(music)
	for n in ["tomar", "fabricar", "pagina", "agenda_abrir", "agenda_cerrar", "mapa_pinta", "ui_click", "beber", "comer", "trueno", "golpe_aire_1", "golpe_aire_2", "golpe_pincel", "golpe_fuerte", "pintar", "rodar", "herida", "especial", "escupe", "marca", "mejora", "frena", "borron", "frotar", "soplo", "prende"]:
		var ap := AudioStreamPlayer.new()
		ap.stream = load("res://audio/%s.wav" % n)
		ap.bus = "Efectos"
		ap.volume_db = -4.0
		add_child(ap)
		sfx[n] = ap

# un sonido que se repite; empieza callado
func cielo_bucle(n: String) -> AudioStreamPlayer:
	var w: AudioStreamWAV = load("res://audio/%s.wav" % n)
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_begin = 0
	w.loop_end = int(w.get_length() * w.mix_rate)
	var ap := AudioStreamPlayer.new()
	ap.stream = w
	ap.volume_db = -60.0
	add_child(ap)
	return ap

func _sfx(n: String) -> void:
	if sfx.has(n):
		sfx[n].play()

func set_post(on: bool) -> void:
	borde_mat.set_shader_parameter("filtro", 1.0 if on else 0.0)
	borde_vp.render_target_update_mode = SubViewport.UPDATE_ONCE

# ---------- fauna: mariposas y pajaros con sombra ----------
func _fauna_mat(tex: Texture2D) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	m.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	m.cull_mode = BaseMaterial3D.CULL_DISABLED
	m.albedo_texture = tex
	m.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	return m

func _make_fauna() -> void:
	var sh := ShaderMaterial.new()
	sh.shader = load("res://shaders/soft_sprite.gdshader")
	sh.set_shader_parameter("tex", _tex("suave"))
	sh.set_shader_parameter("color", Color("5d6680"))
	sh.set_shader_parameter("opacity", 0.32)
	var rng := RandomNumberGenerator.new()
	rng.seed = 21
	for i in 7:
		var mi := MeshInstance3D.new()
		mi.mesh = quad_mesh
		mi.material_override = _fauna_mat(_sheet("res://textures/fauna/mariposa_%d.png" % (i % 3)))
		mi.rotation = Vector3(-deg_to_rad(UPRIGHT_PITCH), 0, 0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(mi)
		var shm := _flat(self, Vector3.ZERO, Vector2(0.4, 0.28), 0.0, sh)
		butterflies.append({"mi": mi, "sh": shm, "home": player.position + Vector3(rng.randf_range(-10, 10), 0, rng.randf_range(-8, 6)),
			"ph": rng.randf_range(0, TAU), "s": rng.randf_range(0.38, 0.5), "sp": rng.randf_range(0.8, 1.3)})
	var bt := _fauna_mat(_sheet("res://textures/fauna/pajaro.png"))
	var bsh := ShaderMaterial.new()
	bsh.shader = sh.shader
	bsh.set_shader_parameter("tex", _tex("suave"))
	bsh.set_shader_parameter("color", Color("5d6680"))
	bsh.set_shader_parameter("opacity", 0.22)
	for i in 3:
		var mi := MeshInstance3D.new()
		mi.mesh = quad_mesh
		mi.material_override = bt
		mi.rotation = Vector3(-deg_to_rad(UPRIGHT_PITCH), 0, 0)
		mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mi.sorting_offset = 80.0
		mi.visible = false
		add_child(mi)
		var shm := _flat(self, Vector3.ZERO, Vector2(2.4, 1.0), 0.0, bsh)
		shm.visible = false
		birds.append({"mi": mi, "sh": shm, "off": Vector3([0.0, -1.6, 1.4][i], 0, [0.0, 1.2, 1.5][i]) * 1.6, "ph": i * 1.7})

func _update_fauna(delta: float) -> void:
	var t := Time.get_ticks_msec() * 0.001 if autoplay_dir == "" else auto_t + menu_t
	var hay := clampf(1.0 - cielo.noche * 1.6 - cielo.lluvia * 2.0, 0.0, 1.0)      # de noche y con lluvia se esconden
	var la := Vector3(0.62, 0, 0.5).normalized()
	for b in butterflies:
		var home: Vector3 = b.home
		# si quedo lejos, aparece mas adelante; si Malva pasa cerca, se espanta
		if home.distance_to(player.position) > 17.0:
			var a := randf_range(0, TAU)
			b.home = player.position + vel.normalized() * 9.0 + Vector3(cos(a), 0, sin(a)) * randf_range(3.0, 7.0)
			home = b.home
		var tt: float = t * b.sp + b.ph
		var p := home + Vector3(sin(tt * 0.7) * 2.6 + sin(tt * 2.3) * 0.4, 0, cos(tt * 0.53) * 1.9 + cos(tt * 1.9) * 0.3)
		var away := Vector2(p.x - player.position.x, p.z - player.position.z)
		if away.length() < 2.2:
			b["susto"] = Vector3(away.x, 0, away.y).normalized() * 4.5
		b["susto"] = (b.get("susto", Vector3.ZERO) as Vector3) * exp(-2.2 * delta)      # se aparta de golpe y se va calmando
		b.home += b.susto * delta
		var h := 0.9 + 0.45 * sin(tt * 1.7) + 0.15 * sin(tt * 5.0)
		# aletea para subir y planea al bajar
		b["al"] = b.get("al", b.ph) + delta * lerpf(5.0, 19.0, smoothstep(-0.4, 0.5, cos(tt * 1.7)))
		var flap := 0.18 + 0.82 * absf(cos(b.al))
		var mi: MeshInstance3D = b.mi
		mi.position = p + Vector3(0, h, 0)
		mi.visible = hay > 0.02
		mi.scale = Vector3(b.s * flap, b.s * 0.75, 1.0) * maxf(hay, 0.01)
		var shm: MeshInstance3D = b.sh
		shm.position = p + la * h * 0.9 + Vector3(0, 0.05, 0)
		shm.visible = hay > 0.5
		shm.scale = Vector3(0.4 * flap, 0.28, 1.0)
	# bandada de tres pajaros que cruza cada tanto, con su sombra grande sobre el suelo
	bird_t -= delta
	if bird_t <= 0.0 and hay > 0.6 and not birds[0].has("start"):
		var from := player.position + Vector3(-30, 0, randf_range(-14, -6))
		for b in birds:
			b.start = from
			b.dir = Vector3(1.0, 0, randf_range(0.25, 0.4)).normalized()
			b.age = 0.0
			b.mi.visible = true
			b.sh.visible = true
	for b in birds:
		if not b.has("start"):
			continue
		b.age += delta
		# no van en linea recta: la bandada ondula, se estira y se junta
		var cruza: Vector3 = (b.dir as Vector3).rotated(Vector3.UP, PI * 0.5)
		var p: Vector3 = b.start + b.dir * (b.age * 7.5 + sin(b.age * 0.9 + b.ph) * 0.9) + b.off * (1.0 + 0.18 * sin(b.age * 0.7)) + cruza * (sin(b.age * 0.55) * 2.6 + sin(b.age * 1.3 + b.ph) * 0.35)
		var h := 8.0 + sin(b.age * 0.8 + b.ph) * 0.5
		var glide := 0.5 + 0.5 * sin(b.age * 0.9 + b.ph)
		var flap := lerpf(0.35 + 0.65 * absf(sin(b.age * 7.0 + b.ph)), 0.85, glide)
		b.mi.position = p + Vector3(0, h, 0)
		b.mi.scale = Vector3(1.7, 0.75 * flap, 1.0)
		b.sh.position = p + la * h * 0.9 + Vector3(0, 0.06, 0)
		b.sh.scale = Vector3(2.4, 1.0 * flap, 1.0)
		if b.age > 9.0:
			b.erase("start")
			b.mi.visible = false
			b.sh.visible = false
			bird_t = randf_range(9.0, 14.0)

# ---------- texturas procedurales ----------
func _make_textures() -> void:
	var fn := FastNoiseLite.new()
	fn.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	fn.frequency = 0.012
	fn.fractal_octaves = 4
	var img := fn.get_seamless_image(256, 256)
	noise_tex = ImageTexture.create_from_image(img)

	var n2 := FastNoiseLite.new()
	n2.frequency = 0.08
	# Mancha redonda con borde irregular
	var rimg := Image.create(96, 96, false, Image.FORMAT_RGBA8)
	for y in 96:
		for x in 96:
			var p := Vector2(x - 47.5, y - 47.5) / 47.5
			var ang := atan2(p.y, p.x)
			var edge := 0.82 + 0.16 * n2.get_noise_2d(cos(ang) * 40.0, sin(ang) * 40.0)
			var a := clampf((edge - p.length()) * 4.0, 0.0, 1.0)
			rimg.set_pixel(x, y, Color(1, 1, 1, a))
	rimg.generate_mipmaps()
	round_tex = ImageTexture.create_from_image(rimg)

	# Huella de pincel plano: borde seco y cerdas
	var w := 64
	var h := 96
	var simg := Image.create(w, h, false, Image.FORMAT_RGBA8)
	for y in h:
		for x in w:
			var u := float(x) / (w - 1)            # a lo largo del trazo
			var v := (float(y) / (h - 1)) * 2.0 - 1.0   # a lo ancho
			var width := 0.86 + 0.12 * n2.get_noise_2d(u * 30.0, 3.0)
			var body := clampf((width - absf(v)) * 6.0, 0.0, 1.0)
			var ends := clampf(sin(u * PI) * 2.2, 0.0, 1.0)
			var bristle := 0.72 + 0.28 * (0.5 + 0.5 * sin(v * 46.0 + n2.get_noise_2d(v * 20.0, u * 4.0) * 6.0))
			simg.set_pixel(x, y, Color(1, 1, 1, body * ends * bristle))
	stroke_tex = ImageTexture.create_from_image(simg)

# ---------- mascaras del mapa (GPU) ----------
func _make_masks() -> void:
	color_vp = _new_mask_viewport("ColorMask", Vector2i.ONE * int(COLOR_M * PX_PER_M))
	explored_vp = _new_mask_viewport("ExploredMask", Vector2i(MUNDO * EXPLORA_PX))

	# El Fader resta un poco cada frame: asi lo de atras se destine
	fader = Node2D.new()
	fader.set_script(load("res://scripts/mask_painter.gd"))
	fader.main = self
	fader.vuelta = COLOR_M * PX_PER_M
	fader.borrador = true
	var fm := CanvasItemMaterial.new()
	fm.blend_mode = CanvasItemMaterial.BLEND_MODE_SUB
	fader.material = fm
	fader.visible = false
	color_vp.add_child(fader)

	color_painter = Node2D.new()
	color_painter.set_script(load("res://scripts/mask_painter.gd"))
	color_vp.add_child(color_painter)
	color_painter.main = self
	color_painter.radius_px = color_radius_m * PX_PER_M
	color_painter.vuelta = COLOR_M * PX_PER_M

	explored_painter = Node2D.new()
	explored_painter.set_script(load("res://scripts/mask_painter.gd"))
	explored_vp.add_child(explored_painter)
	explored_painter.main = self
	explored_painter.radius_px = explore_radius_m * PX_PER_M
	explored_painter.scale = Vector2.ONE * EXPLORA_PX / PX_PER_M       # se pinta igual que el color, a menor escala
	explored_painter.position = -DESDE * EXPLORA_PX

func _new_mask_viewport(n: String, mide: Vector2i) -> SubViewport:
	var vp := SubViewport.new()
	vp.name = n
	vp.size = mide
	vp.disable_3d = true
	vp.transparent_bg = false
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.render_target_clear_mode = SubViewport.CLEAR_MODE_ONCE
	add_child(vp)
	return vp

# ---------- materiales ----------
func _make_materials() -> void:
	wc_shader = load("res://shaders/watercolor.gdshader")
	sprite_shader = load("res://shaders/wc_sprite.gdshader")
	quad_mesh = QuadMesh.new()
	quad_sway = QuadMesh.new()
	quad_sway.subdivide_depth = 4
	var outline_shader: Shader = load("res://shaders/ink_outline.gdshader")
	outline_mat = ShaderMaterial.new()
	outline_mat.shader = outline_shader
	outline_mat.set_shader_parameter("explored_mask", explored_vp.get_texture())
	outline_mat.set_shader_parameter("noise_tex", noise_tex)
	outline_mat.set_shader_parameter("ink", INK)
	outline_always = outline_mat.duplicate()
	outline_always.set_shader_parameter("always_show", 1.0)
	outline_always.set_shader_parameter("thickness", 0.025)

func _tex(n: String) -> Texture2D:
	if not texs.has(n):
		texs[n] = load("res://textures/%s.png" % n)
	return texs[n]

# Arte pintado a mano (opcional). Lo deja tools/preparar_sprites.py en la carpeta arte/.
# Si un archivo no esta, el juego usa el dibujo provisional.
func _art(n: String) -> Texture2D:
	var path := "res://arte/%s.png" % n
	if arts.has(path):
		return arts[path]
	var t: Texture2D = null
	if ResourceLoader.exists(path):
		t = load(path)
	elif FileAccess.file_exists(path):
		var img := Image.load_from_file(ProjectSettings.globalize_path(path))
		if img != null:
			img.generate_mipmaps()
			t = ImageTexture.create_from_image(img)
	arts[path] = t
	return t

# Hojas de animacion de Malva: 8 filas (direcciones) x N cuadros.
# Filas: 0 abajo, 1 abajo-derecha, 2 derecha, 3 arriba-derecha, 4 arriba, 5 arriba-izquierda, 6 izquierda, 7 abajo-izquierda.
# Primero busca arte pintado a mano en arte/malva_<anim>.png (mismo formato); si no esta, usa el dibujo
# por codigo de textures/anim/ (tools/gen_malva.py). Celdas en proporcion 224 x 384.
const ANIM_CELL := Vector2(224.0, 384.0)
const ANIM_FEET := 332.0           # pies dentro de la celda (px desde arriba)
const ANIM_PX_PER_M := 150.0       # escala del dibujo
const MALVA_SCALE := 1.10          # un poco mas grande que la escala real, para que se lea desde arriba
# Luz: viene de arriba a la izquierda. Las sombras caen hacia LUZ, cortas, como en diseno/escena-camara-alta.jpg
const LUZ := Vector3(0.778, 0.0, 0.628)
const SOMBRA_LARGO := 0.26         # largo de la sombra / alto del dibujo
# Donde toca el suelo cada dibujo (0 arriba, 1 abajo)
const PIES := {"bush_wash_0": 0.787, "bush_wash_1": 0.764, "fern_wash_0": 0.934, "fern_wash_1": 0.953, "fern_wash_2": 0.961,
	"tree_wash_0": 0.719, "tree_wash_1": 0.742, "brillo_ink": 0.984, "ruina_wash": 0.99, "zorro": 0.934}
var face_yaw := 0.0
var anim_state := "quieta"
var shadow_mat: ShaderMaterial
var contacto_mat: ShaderMaterial

func _sheet(path: String) -> Texture2D:
	if arts.has(path):
		return arts[path]
	var t: Texture2D = null
	if ResourceLoader.exists(path):
		t = load(path)      # importada: comprimida en la GPU y con mipmaps (ver los .import)
	elif FileAccess.file_exists(path):
		var img := Image.load_from_file(ProjectSettings.globalize_path(path))
		if img != null:
			img.generate_mipmaps()
			t = ImageTexture.create_from_image(img)
	arts[path] = t
	return t

# ---------- que ropa lleva ----------
# "" = la de la llegada; "meses/" = suelta, con poncho, despues de "Unos meses despues" (tools/ropa_meses.py).
# Sus hojas van en arte/meses/ y textures/anim/meses/, con los mismos nombres. Si falta una, usa la de la llegada.
var ropa := ""

func _hoja_malva(n: String) -> Array:
	for r: String in ([ropa, ""] if ropa != "" else [""]):
		for src: String in ["arte", "textures/anim"]:
			var ruta := "res://%s/%smalva_%s.png" % [src, r, n]
			var tx := _sheet(ruta)
			if tx != null:
				return [tx, src, ruta]
	return []

func vestir_malva(meses: bool) -> void:
	var r := "meses/" if meses else ""
	if r == ropa or anims.is_empty():
		return
	ropa = r
	# suelta las hojas de antes: nunca quedan las dos ropas en memoria
	for d: Dictionary in anims.values():
		arts.erase(d.ruta)
	anims.clear()
	_cargar_hojas()
	anim_prev.tex = null
	fundido = 0.0
	malva_mat.set_shader_parameter("tex_b", anims.quieta.tex)
	_set_anim("quieta", 0.0)
	minimapa.cara = hoja_quieta()
	ficha.otra_ropa()

func hoja_quieta() -> Texture2D:
	return anims.quieta.tex if anims.has("quieta") else null

# Las otras hojas de Malva, de 8 cuadros por fila: arte/malva_<nombre>.png, o las de tools/gen_libreta.py, gen_gestos.py y
# gen_combate.py en textures/anim/. [filas, celda en px, donde van los pies]. Acostada ocupa mas ancho que de pie.
const HOJAS := {"libreta": [3, ANIM_CELL, ANIM_FEET], "gestos": [6, ANIM_CELL, ANIM_FEET], "combate": [8, Vector2(288, 384), ANIM_FEET],
	"dormir": [2, Vector2(336, 256), 204.0], "orilla": [5, Vector2(352, 384), ANIM_FEET],
	"fuego": [5, Vector2(272, 384), ANIM_FEET]}
func _hoja_extra(n: String) -> void:
	var h := _hoja_malva(n)
	if not h.is_empty():
		anims[n] = {"tex": h[0], "n": 8, "src": h[1], "ruta": h[2], "rows": HOJAS[n][0], "celda": HOJAS[n][1], "pies": HOJAS[n][2]}

# como despierta en la playa: es grande y se ve una sola vez, asi que se carga al empezar y despues se suelta
func poner_orilla(si: bool) -> void:
	if si:
		_hoja_extra("orilla")
	elif anims.has("orilla"):
		arts.erase(anims.orilla.ruta)
		anims.erase("orilla")

func _cargar_hojas() -> void:
	for a: String in ["quieta", "caminar", "correr"]:
		var h := _hoja_malva(a)
		if h.is_empty():
			continue
		var tx: Texture2D = h[0]
		var cell_h := float(tx.get_height()) / 8.0
		var n := maxi(1, int(round(float(tx.get_width()) / (cell_h * ANIM_CELL.x / ANIM_CELL.y))))
		anims[a] = {"tex": tx, "n": n, "src": h[1], "ruta": h[2]}
	if anims.is_empty():
		return
	var jc: Variant = JSON.parse_string(FileAccess.get_file_as_string("res://datos/malva_cabezas%s.json" % ("_meses" if ropa != "" else "")))
	cabezas = jc if jc is Dictionary else {}
	for n: String in HOJAS:
		if n != "orilla":             # esa solo hace falta al empezar una partida: ver poner_orilla()
			_hoja_extra(n)
	# quieta con la cabeza girada (tools/tinta_malva.py): 2 columnas, 8 filas
	var tm := _hoja_malva("mirar")
	if not tm.is_empty() and anims.has("quieta") and anims.quieta.src == "arte":
		anims["mirar"] = {"tex": tm[0], "n": 2, "src": tm[1], "ruta": tm[2]}

func _load_animations() -> void:
	_cargar_hojas()
	if anims.is_empty():
		return
	malva_mat.set_shader_parameter("hair_top", 0.0)
	malva_mat.set_shader_parameter("cloth_from", 2.0)
	malva_mat.set_shader_parameter("rows", 8.0)
	malva_mat.set_shader_parameter("shade_amt", 0.12)      # el dibujo ya trae su sombra pintada
	# Sombra: la silueta del mismo cuadro, acostada en el suelo (sirve igual para el arte nuevo)
	shadow_mat = _sombra_mat(anims.values()[0].tex, ANIM_FEET / ANIM_CELL.y, {"rows": 8.0, "siempre": 1.0, "fuerza": 0.95, "rayado": 0.7})
	sombra_quad = _acostar(player, -LUZ * 0.06, Vector2.ONE, ANIM_FEET / ANIM_CELL.y, shadow_mat)
	sombra_quad.sorting_offset = -20.0
	# Sombra de contacto: pega las botas al suelo
	contacto_mat = ShaderMaterial.new()
	contacto_mat.shader = load("res://shaders/contacto.gdshader")
	contacto_mat.set_shader_parameter("rows", 8.0)
	contacto_quad = MeshInstance3D.new()
	contacto_quad.mesh = quad_mesh
	contacto_quad.material_override = contacto_mat
	contacto_quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	contacto_quad.sorting_offset = -15.0
	player.add_child(contacto_quad)
	_medida(ANIM_CELL, ANIM_FEET)
	_set_anim("quieta", 0.0)
	print("Animaciones de Malva: ", anims.keys(), " (", anims.values().map(func(d): return d.src), ")")

var sombra_quad: MeshInstance3D
var contacto_quad: MeshInstance3D
var medida := []                 # [celda, pies] del cuadro que se ve
# Los quads de Malva, su sombra y su contacto pasan a medir lo que mide la celda, con los pies siempre en el mismo punto
func _medida(celda: Vector2, pies: float) -> void:
	if medida == [celda, pies]:
		return
	medida = [celda, pies]
	var px := MALVA_SCALE / ANIM_PX_PER_M
	var pie := pies / celda.y
	var pr := deg_to_rad(UPRIGHT_PITCH)
	malva_quad.scale = Vector3(celda.x * px, celda.y * px, 1.0)
	malva_quad.position = Vector3(0, cos(pr), -sin(pr)) * (pies - celda.y * 0.5) * px + Vector3(0, 0, 0.05)
	contacto_quad.transform = malva_quad.transform
	contacto_quad.position += Vector3(0, -0.01, -0.02)
	var eje := LUZ * celda.y * px * SOMBRA_LARGO
	sombra_quad.transform = Transform3D(Basis(Vector3(celda.x * px, 0, 0), eje, Vector3.UP), -LUZ * 0.06 - eje * (0.5 - pie) + Vector3(0, 0.03, 0))
	for m: ShaderMaterial in [malva_mat, shadow_mat, contacto_mat]:
		m.set_shader_parameter("pie", pie)

var anim_row := 0
var anim_prev := {"tex": null, "n": 1.0, "f": 0.0, "r": 0.0, "rows": 8.0, "e": 0.0}
var fundido := 0.0
const FUNDIDO_S := 0.13       # cambio de pose o de direccion
var fundido_s := FUNDIDO_S
# Donde esta la cabeza en cada cuadro (tools/gen_cabezas.py): x desde el centro, y hacia arriba desde los pies, en px del dibujo.
# Al cambiar de pose los dos dibujos se inclinan hasta que sus cabezas coinciden: se ve una sola, que va de un sitio al otro.
var cabezas := {}
var cab := Vector2.ZERO           # la del cuadro actual
var cab_antes := Vector2.ZERO     # la del cuadro que se funde
var cab_desde := Vector2.ZERO     # donde se veia al empezar el cambio
var cab_vista := Vector2.ZERO     # donde se ve ahora
const CAB_LEJOS := 90.0           # mas que esto (rodar, acostarse) no es la misma postura: no se inclina

func _cabeza(state: String, fila: int, f: int, espejo: bool) -> Vector2:
	var h: Array = cabezas.get(state, [])
	if fila >= h.size() or f >= (h[fila] as Array).size():
		return Vector2.ZERO
	var q: Array = h[fila][f]
	return Vector2(-float(q[0]) if espejo else float(q[0]), float(q[1]))

# el paso de una pose a la otra, en cada cuadro
func _pasar_pose() -> void:
	malva_mat.set_shader_parameter("b_mix", smoothstep(0.22, 0.78, fundido))
	var lejos: bool = cab.distance_to(cab_desde) > CAB_LEJOS or cab == Vector2.ZERO or cab_desde == Vector2.ZERO
	cab_vista = cab if fundido <= 0.0 or lejos else cab.lerp(cab_desde, smoothstep(0.0, 1.0, fundido))
	var celda: Vector2 = medida[0]
	var a := cab_vista - cab
	var b := Vector2.ZERO if lejos else cab_vista - cab_antes
	malva_mat.set_shader_parameter("cab_a", Vector2(a.x, -a.y) / celda)
	malva_mat.set_shader_parameter("cab_b", Vector2(b.x, -b.y) / celda)
	malva_mat.set_shader_parameter("cab_y", (cab_vista.y - 30.0) / celda.y)

# cuanto se corre, en px de la celda (y hacia abajo), algo pegado a Malva a esa altura: Lentejo en el hombro, el pincel en la espalda.
# De pie se compara con ella quieta: al correr el hombro va mas adelante y mas abajo.
func corrida(alto: float) -> Vector2:
	var base := cab
	if anim_state in ["quieta", "mirar", "caminar", "correr"]:
		base = _cabeza("quieta", anim_row, 0, false)
	var d := (cab_vista - base) * clampf(alto / maxf(cab_vista.y - 30.0, 1.0), 0.0, 1.0)
	return Vector2(d.x, -d.y)

# Muestra el cuadro de la fase pedida. Entre cuadros mezcla: toda la transicion al respirar,
# solo el ultimo tramo al caminar o correr (asi las piernas no se ven dobles).
func _set_anim(state: String, phase01: float) -> void:
	var d: Dictionary = anims.get(state, anims.get("caminar", {}))
	if d.is_empty():
		return
	# Fila con un margen: en el limite entre dos direcciones no salta de una a otra
	var paso := PI * 0.25
	if absf(wrapf(face_yaw - anim_row * paso, -PI, PI)) > paso * 0.5 + 0.10:
		anim_row = posmod(int(round(face_yaw / paso)), 8)
	var n: int = d.n
	var ff := fposmod(phase01, 1.0) * n
	var f := int(ff) % n
	var tramo: float = {"quieta": 1.0, "correr": 0.30}.get(state, 0.22)
	_cuadro(state, anim_row, f, (f + 1) % n, smoothstep(1.0 - tramo, 1.0, ff - floorf(ff)), false)

# Pone un cuadro en Malva, su sombra y su contacto con el suelo. Si cambia de hoja o de fila, funde con el anterior.
func _cuadro(state: String, fila: int, f: int, sig: int, mezcla: float, espejo: bool) -> void:
	var d: Dictionary = anims[state]
	var filas := float(d.get("rows", 8))
	var r := float(fila)
	var e := 1.0 if espejo else 0.0
	var celda: Vector2 = d.get("celda", ANIM_CELL)
	var pies: float = d.get("pies", ANIM_FEET)
	if anim_prev.tex != null and (anim_prev.tex != d.tex or anim_prev.r != r and state != "libreta" or anim_prev.e != e):
		malva_mat.set_shader_parameter("tex_b", anim_prev.tex)
		malva_mat.set_shader_parameter("frames_b", anim_prev.n)
		malva_mat.set_shader_parameter("frame_b", anim_prev.f)
		malva_mat.set_shader_parameter("row_b", anim_prev.r)
		malva_mat.set_shader_parameter("rows_b", anim_prev.rows)
		malva_mat.set_shader_parameter("flip_b", anim_prev.e)
		# si la hoja anterior tiene otra medida de celda, donde cae cada punto en ella
		var k: Vector2 = celda / (medida[0] as Vector2)
		malva_mat.set_shader_parameter("b_uv", Vector4(k.x, k.y, 0.5 - 0.5 * k.x, medida[1] / medida[0].y - pies / celda.y * k.y))
		cab_antes = cab
		cab_desde = cab_vista
		fundido = 1.0
		# pararse y arrancar, mas blando; pelear, mas seco
		fundido_s = 0.09 if state == "combate" else 0.18 if state in ["quieta", "mirar"] or anim_state in ["quieta", "mirar"] else FUNDIDO_S
	anim_state = state
	cab = _cabeza(state, fila, f, espejo)
	_medida(celda, pies)
	if anim_prev.tex != d.tex:
		for m: ShaderMaterial in [malva_mat, shadow_mat, contacto_mat]:
			m.set_shader_parameter("tex", d.tex)
			m.set_shader_parameter("frames", float(d.n))
			m.set_shader_parameter("rows", filas)
	malva_mat.set_shader_parameter("frame_next", float(sig))
	malva_mat.set_shader_parameter("mezcla", mezcla)
	for m: ShaderMaterial in [malva_mat, shadow_mat, contacto_mat]:
		m.set_shader_parameter("frame", float(f))
		m.set_shader_parameter("row", r)
		m.set_shader_parameter("flip", e)
	anim_prev = {"tex": d.tex, "n": float(d.n), "f": float(f), "r": r, "rows": filas, "e": e}

func _sprite_mat(ink: String, wash: String, tint: Color, opts := {}) -> ShaderMaterial:
	var key := "%s|%s|%s|%s" % [ink, wash, tint.to_html(), str(opts)]
	if sprite_mats.has(key):
		return sprite_mats[key]
	var m := ShaderMaterial.new()
	m.shader = sprite_shader
	if ink != "":
		m.set_shader_parameter("ink_tex", _tex(ink))
	else:
		m.set_shader_parameter("has_ink", 0.0)
	if wash != "":
		m.set_shader_parameter("wash_tex", _tex(wash))
	else:
		m.set_shader_parameter("has_wash", 0.0)
	m.set_shader_parameter("color_mask", color_vp.get_texture())
	m.set_shader_parameter("explored_mask", explored_vp.get_texture())
	m.set_shader_parameter("noise_tex", noise_tex)
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("ink_col", INK)
	for k in opts:
		m.set_shader_parameter(k, opts[k])
	sprite_mats[key] = m
	return m

# Dibujo de pie (mira a la camara): base en el suelo
func _upright(parent: Node3D, base: Vector3, size: Vector2, mat: Material, lift := 0.0, mesh: Mesh = null) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh if mesh != null else quad_mesh
	mi.scale = Vector3(size.x, size.y, 1.0)
	var pr := deg_to_rad(UPRIGHT_PITCH)
	var up := Vector3(0, cos(pr), -sin(pr))
	mi.position = base + up * (size.y * 0.5 + lift)
	mi.rotation = Vector3(-pr, 0, 0)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi

# Dibujo plano sobre el suelo (salpicaduras, sombras)
func _flat(parent: Node3D, center: Vector3, size: Vector2, rot: float, mat: Material) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = quad_mesh
	mi.scale = Vector3(size.x, size.y, 1.0)
	mi.position = center + Vector3(0, 0.03, 0)
	mi.rotation = Vector3(-PI * 0.5, rot, 0)
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.sorting_offset = -30.0      # lo del suelo se dibuja antes que lo que esta de pie
	parent.add_child(mi)
	return mi

# ---------- sombras ----------
func _sombra_mat(tex: Texture2D, pie: float, opts := {}) -> ShaderMaterial:
	var key := "sombra|%d|%s" % [tex.get_rid().get_id(), str(opts)]
	if sprite_mats.has(key):
		return sprite_mats[key]
	var m := ShaderMaterial.new()
	m.shader = load("res://shaders/sombra.gdshader")
	m.set_shader_parameter("tex", tex)
	m.set_shader_parameter("pie", pie)
	m.set_shader_parameter("color_mask", color_vp.get_texture())
	for k in opts:
		m.set_shader_parameter(k, opts[k])
	sprite_mats[key] = m
	return m

# Acuesta un dibujo de pie sobre el suelo: la base queda en su sitio y la punta cae hacia LUZ
func _acostar(parent: Node3D, base: Vector3, size: Vector2, pie: float, mat: ShaderMaterial, largo := SOMBRA_LARGO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = quad_mesh
	var eje := LUZ * size.y * largo
	mi.transform = Transform3D(Basis(Vector3(size.x, 0, 0), eje, Vector3.UP), base - eje * (0.5 - pie) + Vector3(0, 0.03, 0))
	mi.material_override = mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.sorting_offset = -25.0
	parent.add_child(mi)
	return mi

# Sombra de un dibujo de textures/ con su propia silueta
func _sombra(parent: Node3D, base: Vector3, size: Vector2, n: String, opts := {}, largo := SOMBRA_LARGO) -> void:
	var pie: float = PIES.get(n, 1.0)
	# empieza un poco detras de la base: asi nunca se despega del dibujo
	_acostar(parent, base - LUZ * size.y * 0.07, size, pie, _sombra_mat(_tex(n), pie, opts), largo)

# Sombra redonda para cosas 3D (rocas, base de los troncos)
func _sombra_redonda(parent: Node3D, base: Vector3, ancho: float, largo_m: float) -> void:
	var m := _sombra_mat(round_tex, 0.92, {"fuerza": 0.9, "rayado": 0.8})
	_acostar(parent, base - LUZ * ancho * 0.25, Vector2(ancho, largo_m), 0.92, m, 1.0)

# ---------- arte pintado para el escenario ----------
# arte/roca_1.png, arte/helecho_1.png, arte/helecho_2.png... Si existe, reemplaza al dibujo por codigo.
var pintados := {}
func _pintados(tipo: String) -> Array:
	if not pintados.has(tipo):
		var l: Array = []
		for i in range(1, 7):
			var t := _art("%s_%d" % [tipo, i])
			var mia := "res://textures/playa/%s_%d.png" % [tipo, i]
			for otra: String in ["aldea", "regiones"]:
				if not ResourceLoader.exists(mia):
					mia = "res://textures/%s/%s_%d.png" % [otra, tipo, i]
			if t == null and _art(tipo + "_1") == null and ResourceLoader.exists(mia):
				t = load(mia)      # provisional de tools/gen_playa.py, gen_aldea.py o gen_regiones.py
			if t != null:
				l.append(t)
		pintados[tipo] = l
	return pintados[tipo]

func _planta_pintada(tipo: String, parent: Node3D, p: Vector3, alto: float, rng: RandomNumberGenerator, sway := 0.0, push := 0.0) -> bool:
	var l := _pintados(tipo)
	if l.is_empty():
		return false
	var t: Texture2D = l[rng.randi_range(0, l.size() - 1)]
	var esp := rng.randf() < 0.5
	var mi := _poner(t, parent, p, alto, sway, push, esp, rng.randf_range(-0.13, 0.13) if sway > 0.0 else 0.0)
	mi.set_meta("tipo", tipo)
	mi.set_meta("alto", alto)
	# el pie del tronco, no el centro del dibujo: los arboles y cocoteros son curvos
	var pie := p + Vector3(_pie_x(t) * alto * t.get_width() / t.get_height() * (-1.0 if esp else 1.0), 0, 0) if tipo in ["arbol", "cocotero", "otono", "sauce", "tintero", "pino", "quemado"] else p
	recoleccion.anotar(tipo, p, alto, mi, pie)
	_solidez(tipo, pie, alto, mi)
	plano_cosas.append([t, tipo, p, alto, esp])
	return true

# donde toca el suelo un dibujo, en fracciones de su ancho desde el centro
var pies_x := {}
func _pie_x(t: Texture2D) -> float:
	if not pies_x.has(t):
		pies_x[t] = 0.0
		var im := t.get_image()
		if im != null and not im.is_empty():
			if im.is_compressed():
				im.decompress()
			var uso := im.get_used_rect()
			var y := uso.end.y - 1 - int(uso.size.y * 0.04)
			var a := -1
			var b := -1
			for x in range(uso.position.x, uso.end.x):
				if im.get_pixel(x, y).a > 0.4:
					a = x if a < 0 else a
					b = x
			if a >= 0:
				pies_x[t] = (a + b) * 0.5 / im.get_width() - 0.5
	return pies_x[t]

# Coloca un dibujo pintado de pie, con su sombra. "espejo" lo da vuelta, para que no se note que se repite.
func _poner(t: Texture2D, parent: Node3D, p: Vector3, alto: float, sway := 0.0, push := 0.0, espejo := false, inclina := 0.0) -> MeshInstance3D:
	var size := Vector2(alto * t.get_width() / t.get_height() * (-1.0 if espejo else 1.0), alto)
	# sombra corta y rayada, pegada a la base
	var ancho := absf(size.x)
	_sombra_redonda(parent, p - Vector3(0, 0, alto * 0.06), ancho * 0.78, clampf(ancho * 0.42, 0.25, 1.5))
	var mi := _upright(parent, p, size, _mat_pintado(t, sway, push), -alto * 0.03, quad_sway if sway > 0.0 else quad_mesh)
	if inclina != 0.0:
		var centro := mi.position - p
		var eje := Vector3(0, sin(deg_to_rad(UPRIGHT_PITCH)), cos(deg_to_rad(UPRIGHT_PITCH)))
		mi.transform = Transform3D(Basis(eje, inclina) * mi.basis, p + Basis(eje, inclina) * centro)
	return mi

func _mat_pintado(t: Texture2D, sway := 0.0, push := 0.0, acostado := false) -> ShaderMaterial:
	var key := "pintado|%s|%s|%s|%s" % [t.resource_path, sway, push, acostado]
	if not sprite_mats.has(key):
		var m := ShaderMaterial.new()
		m.shader = load("res://shaders/planta_pintada.gdshader")
		m.set_shader_parameter("tex", t)
		m.set_shader_parameter("color_mask", color_vp.get_texture())
		m.set_shader_parameter("explored_mask", explored_vp.get_texture())
		m.set_shader_parameter("noise_tex", noise_tex)
		m.set_shader_parameter("sway", sway)
		m.set_shader_parameter("push", push)
		if acostado:
			m.set_shader_parameter("tapa", 0.0)
		sprite_mats[key] = m
	return sprite_mats[key]

# Aguada suelta en el suelo, bajo las plantas (textures/mancha.png)
func _mancha(parent: Node3D, p: Vector3, size: Vector2, col: Color, rng: RandomNumberGenerator) -> void:
	var c := rng.randi_range(0, 3)
	var at := Vector4((c % 2) * 0.5, (c / 2) * 0.5, 0.5, 0.5)
	_flat(parent, p, size, rng.randf_range(-0.4, 0.4), _sprite_mat("", "mancha", col, {"atlas": at, "pigment": 1.0, "side_shade": 0.0}))

func _mat(col: Color, always := false, ground := false) -> ShaderMaterial:
	var key := "%s_%s_%s" % [col.to_html(), always, ground]
	if mats.has(key):
		return mats[key]
	var m := ShaderMaterial.new()
	m.shader = wc_shader
	m.set_shader_parameter("color_mask", color_vp.get_texture())
	m.set_shader_parameter("explored_mask", explored_vp.get_texture())
	m.set_shader_parameter("noise_tex", noise_tex)
	m.set_shader_parameter("base_color", col)
	m.set_shader_parameter("always_color", 1.0 if always else 0.0)
	m.set_shader_parameter("is_ground", 1.0 if ground else 0.0)
	if not ground:
		m.next_pass = outline_always if always else outline_mat
	mats[key] = m
	return m

func _roca_mat() -> ShaderMaterial:
	if not mats.has("roca"):
		var m: ShaderMaterial = _mat(Color("a3a59c")).duplicate()
		m.set_shader_parameter("irregular", 1.1)
		var o: ShaderMaterial = outline_mat.duplicate()
		o.set_shader_parameter("irregular", 1.1)
		o.set_shader_parameter("thickness", 0.028)
		m.next_pass = o
		mats["roca"] = m
	return mats["roca"]

func _make_environment() -> void:
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color("f5f1e8")
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

func _make_ground() -> void:
	var g := MeshInstance3D.new()
	var pm := PlaneMesh.new()
	pm.size = MUNDO
	pm.subdivide_width = 70
	pm.subdivide_depth = 44
	g.mesh = pm
	g.position = Vector3(DESDE.x + MUNDO.x * 0.5, 0, DESDE.y + MUNDO.y * 0.5)
	var gm := _mat(Color("8a9a5b"), false, true)
	var suelo := _art("suelo")
	if suelo != null:
		gm.set_shader_parameter("suelo_tex", suelo)
		gm.set_shader_parameter("use_suelo", 1.0)
	var sendero := _art("sendero")
	if sendero != null:
		gm.set_shader_parameter("sendero_tex", sendero)
		gm.set_shader_parameter("use_sendero", 1.0)
	gm.set_shader_parameter("terreno", Terreno.tex)
	gm.set_shader_parameter("tinte", Terreno.tinte_tex)
	g.material_override = gm
	add_child(g)

# ---------- Malva y Lentejo (formas simples) ----------
func _make_player() -> void:
	player = Node3D.new()
	player.position = INICIO if autoplay_dir == "" else Vector3(path_center(150.0), 0, 150.0)
	add_child(player)
	player_model = Node3D.new()
	player.add_child(player_model)
	# Malva: la vista de frente de tu hoja "unos meses despues"
	var cm := ShaderMaterial.new()
	cm.shader = load("res://shaders/character_sprite.gdshader")
	cm.set_shader_parameter("tex", _tex("malva"))
	cm.set_shader_parameter("noise_tex", noise_tex)
	malva_mat = cm
	var t: Texture2D = _tex("malva")
	var h := 2.1
	var w := h * t.get_width() / t.get_height()
	# Malla con varias filas para que el pelo y el poncho se puedan mecer
	var qm := QuadMesh.new()
	qm.subdivide_depth = 24
	malva_quad = _upright(player_model, Vector3.ZERO, Vector2(w, h), cm, 0.0, qm)
	_load_animations()
	# Huellas de pintura (se reciclan)
	for i in 36:
		var fm := _sprite_mat("", "huella", Color("8a7650"), {"pigment": 1.3, "side_shade": 0.0}).duplicate()
		fm.set_shader_parameter("fade", 1.0)
		var mi := _flat(self, Vector3(-100, 0, -100), Vector2(0.24, 0.34), 0.0, fm)
		prints.append({"mi": mi, "mat": fm, "age": 99.0})
	# Pasos
	var ps: AudioStream = load("res://audio/paso.wav")
	for i in 4:
		var ap := AudioStreamPlayer.new()
		ap.stream = ps
		ap.volume_db = -9.0
		add_child(ap)
		step_players.append(ap)

# ---------- ruina, zorro y plantas que brillan ----------
func _make_landmarks() -> void:
	var root := Node3D.new()
	add_child(root)
	var rng := RandomNumberGenerator.new()
	rng.seed = 404
	# Estela antigua con el circulo tallado + musgo
	var ruina_art := _art("ruina")
	if ruina_art != null:
		# follaje denso y fresco detras, como en la escena de referencia
		_mancha(root, RUIN_POS + Vector3(0.6, 0, -1.6), Vector2(9.0, 5.5), Color("8fa3a0"), rng)
		_mancha(root, RUIN_POS + Vector3(2.4, 0, -0.6), Vector2(5.0, 3.6), Color("7d949a"), rng)
		for q: Array in [["hoja", -2.3, -0.7, 4.0], ["palma", -0.6, -1.5, 3.4], ["arbol", 2.2, -1.9, 6.5], ["palma", 3.4, -0.9, 3.0], ["arbusto", 3.5, 0.5, 2.7], ["helecho", -1.2, -1.0, 3.0], ["helecho", 2.5, 0.3, 2.2]]:
			_pieza(q[0], root, RUIN_POS + Vector3(q[1], 0, q[2]), q[3], rng)
		_poner(ruina_art, root, RUIN_POS, 4.1)
	else:
		_upright(root, RUIN_POS, Vector2(3.3, 3.3), _sprite_mat("ruina_ink", "ruina_wash", Color("9ea3a0"), {"pigment": 1.5}), 0.03)
		_upright(root, RUIN_POS + Vector3(0, 0, 0.01), Vector2(3.3, 3.3), _sprite_mat("", "ruina_musgo", Color("7f9a4e"), {"pigment": 1.6}), 0.03)
		_sombra(root, RUIN_POS, Vector2(3.3, 3.3), "ruina_wash", {"rayado": 0.8})
	for off in [Vector3(-2.0, 0, 0.5), Vector3(1.9, 0, 0.9), Vector3(-1.5, 0, 1.0)]:
		_glow_plant(root, RUIN_POS + off, rng)
	for off in [Vector3(2.4, 0, -0.6), Vector3(-2.2, 0, -0.4)]:
		if ruina_art != null: break
		_upright(root, RUIN_POS + off, Vector2(2.4, 2.4), _sprite_mat("fern_ink_%d" % rng.randi_range(0, 2), "fern_wash_0", Color("6f8f45"), {"sway": 0.12, "push": 0.0}), 0.0, quad_sway)
	# Zorro que mira (y se va si Malva se acerca mucho)
	fox = Node3D.new()
	fox.position = FOX_POS
	add_child(fox)
	fox_mat = ShaderMaterial.new()
	fox_mat.shader = load("res://shaders/character_sprite.gdshader")
	fox_mat.set_shader_parameter("tex", _art("zorro_explorador") if _art("zorro_explorador") != null else load("res://textures/aldea/zorro_explorador.png"))
	fox_mat.set_shader_parameter("frames", 4.0)
	fox_ani = Animado.new(fox_mat)
	fox_mov = _art("zorro_explorador_mov")
	if fox_mov == null and _art("zorro_explorador") == null:
		fox_mov = load("res://textures/aldea/zorro_explorador_mov.png")
	fox_mat.set_shader_parameter("noise_tex", noise_tex)
	fox_mat.set_shader_parameter("hair_top", 0.0)
	fox_mat.set_shader_parameter("cloth_from", 2.0)
	_sombra_redonda(fox, Vector3(0, 0, -0.05), 1.05, 0.55)
	_upright(fox, Vector3.ZERO, Vector2(2.0 * 220.0 / 260.0, 2.0), fox_mat, -0.076)

# Punta del bulbo mas alto de una planta que brilla (0..1 dentro del dibujo)
var bulbos := {}
func _bulbo(t: Texture2D) -> Vector2:
	if not bulbos.has(t):
		var img := t.get_image()
		if img.is_compressed():
			img.decompress()
		img.clear_mipmaps()
		img.convert(Image.FORMAT_RGBA8)
		img.resize(24, 48, Image.INTERPOLATE_BILINEAR)
		bulbos[t] = Vector2(0.5, 0.1)
		for y in 48:
			var sx := 0.0
			var n := 0
			for x in 24:
				if img.get_pixel(x, y).a > 0.5:
					sx += x + 0.5
					n += 1
			if n > 0:
				bulbos[t] = Vector2(sx / n / 24.0, minf((y + 4.0) / 48.0, 1.0))
				break
	return bulbos[t]

func _glow_plant(parent: Node3D, p: Vector3, rng: RandomNumberGenerator, charco := true) -> void:
	var s := rng.randf_range(0.8, 1.15)
	plano_cosas.append([null, "brillo", p, s, false])
	recoleccion.anotar("brillo", p, s, null)
	var bulbo := Vector2(-0.1 * s, s * 0.35)          # donde va el halo: x, altura
	var dibujos := _pintados("brillo")
	if not dibujos.is_empty():
		var dib: Texture2D = dibujos[rng.randi_range(0, dibujos.size() - 1)]
		var alto := s * 1.6
		var esp := rng.randf() < 0.5
		_poner(dib, parent, p, alto, 0.05, 0.18, esp)
		var u := _bulbo(dib)
		bulbo = Vector2((u.x - 0.5) * alto * dib.get_width() / dib.get_height() * (-1.0 if esp else 1.0), (0.97 - u.y) * alto - 0.65 * s)
	else:
		_upright(parent, p, Vector2(s, s), _sprite_mat("brillo_ink", "brillo_wash", Color("6fc6c0"), {"pigment": 1.6, "sway": 0.05, "push": 0.18}), 0.0, quad_sway)
		_sombra(parent, p, Vector2(s, s), "brillo_ink", {"rayado": 0.0, "fuerza": 0.6})
	# punto de luz que tine a los personajes
	var luz := Node3D.new()
	luz.position = p
	luz.set_meta("fuerza", 0.75 * s)
	luz.add_to_group("luz_planta")
	parent.add_child(luz)
	var hm := ShaderMaterial.new()
	hm.shader = load("res://shaders/soft_sprite.gdshader")
	hm.set_shader_parameter("tex", _tex("suave"))
	hm.set_shader_parameter("color", Color("bff3ec"))
	hm.set_shader_parameter("opacity", 0.75)
	hm.set_shader_parameter("pulse", rng.randf_range(1.6, 2.6))
	var halo := _upright(parent, p + Vector3(bulbo.x, 0, 0), Vector2(1.3 * s, 1.3 * s), hm, bulbo.y)
	halo.position += Vector3(0, 0.02, 0.02)
	if not charco:
		return            # en un grupo tupido basta con algunos: los charcos encimados son caros
	# Charco de luz calida sobre el suelo
	var lp := ShaderMaterial.new()
	lp.shader = load("res://shaders/light_pool.gdshader")
	lp.set_shader_parameter("noise_tex", noise_tex)
	lp.set_shader_parameter("pulse", hm.get_shader_parameter("pulse"))
	lp.set_shader_parameter("strength", 0.15)
	_flat(parent, p + Vector3(0, 0.02, 0.15), Vector2(3.4 * s, 3.4 * s), 0.0, lp)

# ---------- polen, neblina y sonido ----------
func _make_ambience() -> void:
	pollen = CPUParticles3D.new()
	pollen.amount = 45
	pollen.lifetime = 7.0
	pollen.preprocess = 7.0
	pollen.local_coords = false
	pollen.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	pollen.emission_box_extents = Vector3(15, 1.2, 12)
	pollen.direction = Vector3(0.4, 1, 0)
	pollen.spread = 70.0
	pollen.initial_velocity_min = 0.05
	pollen.initial_velocity_max = 0.3
	pollen.gravity = Vector3(0.25, 0.04, 0.05)
	pollen.scale_amount_min = 0.5
	pollen.scale_amount_max = 1.3
	var ramp := Gradient.new()
	ramp.set_color(0, Color(1, 0.97, 0.8, 0.0))
	ramp.set_color(1, Color(1, 0.97, 0.8, 0.0))
	ramp.add_point(0.2, Color(1, 0.96, 0.75, 0.9))
	ramp.add_point(0.8, Color(1, 0.96, 0.75, 0.9))
	pollen.color_ramp = ramp
	var qm := QuadMesh.new()
	qm.size = Vector2(0.13, 0.13)
	var pm := StandardMaterial3D.new()
	pm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	pm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	pm.billboard_mode = BaseMaterial3D.BILLBOARD_PARTICLES
	pm.vertex_color_use_as_albedo = true
	pm.albedo_texture = _tex("suave")
	qm.material = pm
	pollen.mesh = qm
	add_child(pollen)
	# Neblina: manchas blancas grandes que pasan despacio sobre el suelo
	var mm := ShaderMaterial.new()
	mm.shader = load("res://shaders/soft_sprite.gdshader")
	mm.set_shader_parameter("tex", _tex("neblina"))
	mm.set_shader_parameter("color", Color("f7f4ec"))
	mm.set_shader_parameter("opacity", 0.16)
	var rng := RandomNumberGenerator.new()
	rng.seed = 9
	for i in 4:
		var s := rng.randf_range(7.0, 13.0)
		var mi := _flat(self, Vector3.ZERO, Vector2(s, s * 0.6), 0.0, mm)
		mi.sorting_offset = 0.0
		mists.append({"mi": mi, "seed": Vector2(rng.randf_range(-24, 24), rng.randf_range(-20, 20)), "h": rng.randf_range(0.25, 0.7)})
	# Sonido ambiente: viento, hojas y pajaritos en loop
	var amb: AudioStreamWAV = load("res://audio/ambiente.wav")
	amb.loop_mode = AudioStreamWAV.LOOP_FORWARD
	amb.loop_begin = 0
	amb.loop_end = int(amb.get_length() * amb.mix_rate)
	var ap := AudioStreamPlayer.new()
	ap.stream = amb
	ap.volume_db = -6.0
	ap.autoplay = true
	add_child(ap)

# ---------- el pincel ----------
# Cuatro pinceles dibujados (redondo, plano, abanico, mopa). Cada celda nueva elige uno, con su
# pinceladas propias, el color del lugar en la punta, salpicaduras al cargar y al sacudir, gotas que
# caen mientras pinta y un rastro humedo de cerdas que se seca.
const BRUSHES := {
	"redondo": {"trazos": ["redondo", "seco"], "ancho": [3.6, 4.4], "n": 3},
	"plano": {"trazos": ["plano"], "ancho": [4.2, 5.0], "n": 3},
	"abanico": {"trazos": ["abanico", "seco"], "ancho": [3.0, 3.6], "n": 4},
	"mopa": {"trazos": ["mopa", "redondo"], "ancho": [5.2, 6.2], "n": 2},
}
var brush_mat: ShaderMaterial
var brush_quad: MeshInstance3D
var brush_shadow: MeshInstance3D
var brush_kind := "plano"
var brush_pig := Color("8a9a5b")
var brush_h := 1.0
var brush_lean := 0.0
var stroke_texs := {}
var gota_texs: Array = []
var drops: Array = []       # gotas en el aire {mi, mat, p, v, alive}
var splats: Array = []      # salpicaduras y rastro sobre el suelo {mi, mat, age, life}
var splat_next := 0
var drip_t := 0.0
var brush_sfx: Array = []
var drop_sfx: Array = []

func _make_brush() -> void:
	for t in ["plano", "seco", "redondo", "abanico", "mopa"]:
		stroke_texs[t] = _sheet("res://textures/pincel/trazo_%s.png" % t)
	for i in 4:
		gota_texs.append(_sheet("res://textures/pincel/gota_%d.png" % i))
	brush = Node3D.new()
	add_child(brush)
	var face := Node3D.new()
	face.rotation = Vector3(-deg_to_rad(UPRIGHT_PITCH), 0, 0)
	brush.add_child(face)
	brush_mat = ShaderMaterial.new()
	brush_mat.shader = load("res://shaders/brush_sprite.gdshader")
	brush_quad = MeshInstance3D.new()
	brush_quad.mesh = quad_mesh
	brush_quad.material_override = brush_mat
	brush_quad.scale = Vector3(1.0, 4.0, 1.0)
	brush_quad.position = Vector3(0, 2.0, 0)   # la punta queda en el pivote
	var lean := Node3D.new()
	lean.name = "Lean"
	face.add_child(lean)
	lean.add_child(brush_quad)
	brush_quad.sorting_offset = 50.0
	_set_brush("plano")
	# sombra del pincel en el suelo
	var sm := _sprite_mat("", "bush_wash_0", Color("8592aa"), {"pigment": 0.8, "side_shade": 0.0})
	brush_shadow = _flat(self, Vector3.ZERO, Vector2(0.5, 3.2), 0.0, sm)
	brush_shadow.visible = false
	# gotas en el aire
	var soft: Shader = load("res://shaders/soft_sprite.gdshader")
	for i in 40:
		var dm := ShaderMaterial.new()
		dm.shader = soft
		dm.set_shader_parameter("tex", _tex("suave"))
		dm.set_shader_parameter("opacity", 0.95)
		var mi := MeshInstance3D.new()
		mi.mesh = quad_mesh
		mi.material_override = dm
		mi.rotation = Vector3(-deg_to_rad(UPRIGHT_PITCH), 0, 0)
		mi.visible = false
		add_child(mi)
		drops.append({"mi": mi, "mat": dm, "p": Vector3.ZERO, "v": Vector3.ZERO, "alive": false, "s": 0.2})
	# salpicaduras y rastro de cerdas en el suelo (se reciclan)
	for i in 70:
		var gm := ShaderMaterial.new()
		gm.shader = sprite_shader
		gm.set_shader_parameter("has_ink", 0.0)
		gm.set_shader_parameter("wash_tex", gota_texs[0])
		gm.set_shader_parameter("color_mask", color_vp.get_texture())
		gm.set_shader_parameter("explored_mask", explored_vp.get_texture())
		gm.set_shader_parameter("noise_tex", noise_tex)
		gm.set_shader_parameter("ink_col", INK)
		gm.set_shader_parameter("side_shade", 0.0)
		gm.set_shader_parameter("always_color", 1.0)
		gm.set_shader_parameter("fade", 1.0)
		var mi2 := _flat(self, Vector3(-100, 0, -100), Vector2(0.5, 0.5), 0.0, gm)
		splats.append({"mi": mi2, "mat": gm, "age": 99.0, "life": 1.0})
	var bs: AudioStream = load("res://audio/pincel.wav") if ResourceLoader.exists("res://audio/pincel.wav") else null
	var ds: AudioStream = load("res://audio/gota.wav") if ResourceLoader.exists("res://audio/gota.wav") else null
	for i in 3:
		var ap := AudioStreamPlayer.new()
		ap.stream = bs
		ap.volume_db = -14.0
		add_child(ap)
		brush_sfx.append(ap)
		var ap2 := AudioStreamPlayer.new()
		ap2.stream = ds
		ap2.volume_db = -16.0
		add_child(ap2)
		drop_sfx.append(ap2)
	brush.visible = false

func _set_brush(kind: String) -> void:
	brush_kind = kind
	brush_mat.set_shader_parameter("tex", _sheet("res://textures/pincel/pincel_%s.png" % kind))
	brush_mat.set_shader_parameter("tip_tex", _sheet("res://textures/pincel/pincel_%s_punta.png" % kind))

const PIGMENTOS := {
	Terreno.ALDEA: [Color("d6a860"), Color("c9954e"), Color("dfbb7c"), Color("b9a45a")],
	Terreno.SAL: [Color("d9d2c0"), Color("c8c4b8"), Color("bcc3bd")],
	Terreno.SELVA: [Color("4f6f4a"), Color("3f5c46"), Color("6b8452"), Color("4a4560")],
	Terreno.PANTANO: [Color("7fa38c"), Color("6f9690"), Color("93ad7e"), Color("a3b79a")],
	Terreno.MONTES: [Color("8f9aa6"), Color("7d8896"), Color("a5adb3"), Color("98a08f")],
	Terreno.CRATER: [Color("b8694e"), Color("a4553f"), Color("c98a66"), Color("6d4a44")],
}
# Color del lugar: tierra en el sendero, verdes distintos en el pasto, a veces un toque azul
func _cell_pigment(k: Vector2i, rng: RandomNumberGenerator) -> Color:
	var c := Vector2((k.x + 0.5) * PAINT_CELL, (k.y + 0.5) * PAINT_CELL)
	if path_dist(Vector3(c.x, 0, c.y)) < 2.0:
		return Color("c8a86b").lerp(Color("b98d5a"), rng.randf())
	var cp := Vector3(c.x, 0, c.y)
	if not Terreno.viejo(cp) and Terreno.costa(cp) < 0.0:
		return Color("6f93bd").lerp(Color("4f74a8"), rng.randf())
	if not Terreno.viejo(cp):
		if Terreno.arena(cp) > 0.5:
			return Color("d8bd86").lerp(Color("c9a56c"), rng.randf())
		var pig: Array = PIGMENTOS.get(Terreno.cual(cp), [])
		if not pig.is_empty():
			return pig[rng.randi_range(0, pig.size() - 1)]
	var greens := [Color("8a9a5b"), Color("6f8f4e"), Color("9aa65f"), Color("7f9a86")]
	if rng.randf() < 0.12:
		return Color("7fa3a0")
	return greens[rng.randi_range(0, greens.size() - 1)]

func _start_cell_strokes(k: Vector2i) -> void:
	painted[k] = true
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(k) + 7
	var o := Vector2(k.x * PAINT_CELL, k.y * PAINT_CELL)
	var kinds := BRUSHES.keys()
	var kind: String = kinds[rng.randi_range(0, kinds.size() - 1)]
	var cfg: Dictionary = BRUSHES[kind]
	_set_brush(kind)
	brush_pig = _cell_pigment(k, rng)
	brush_mat.set_shader_parameter("pigment", brush_pig)
	var horizontal := rng.randf() < 0.5
	var diag := rng.randf() < 0.3
	var n: int = cfg.n
	for i in n:
		var lane := (i + 0.5) * PAINT_CELL / n
		var a: Vector2
		var b: Vector2
		if horizontal:
			a = o + Vector2(-1.5, lane + rng.randf_range(-0.8, 0.8))
			b = o + Vector2(PAINT_CELL + 1.5, lane + rng.randf_range(-1.2, 1.2))
		else:
			a = o + Vector2(lane + rng.randf_range(-0.8, 0.8), -1.5)
			b = o + Vector2(lane + rng.randf_range(-1.2, 1.2), PAINT_CELL + 1.5)
		if diag:
			var cc := o + Vector2(PAINT_CELL, PAINT_CELL) * 0.5
			a = cc + (a - cc).rotated(0.6)
			b = cc + (b - cc).rotated(0.6)
		if i % 2 == 1:
			var tmp := a
			a = b
			b = tmp
		var mid := (a + b) * 0.5 + Vector2(rng.randf_range(-1.8, 1.8), rng.randf_range(-1.8, 1.8))
		var tr: Array = cfg.trazos
		var w: Array = cfg.ancho
		current_strokes.append({"a": a, "m": mid, "b": b, "w": rng.randf_range(w[0], w[1]),
			"tex": stroke_texs[tr[rng.randi_range(0, tr.size() - 1)]], "first": i == 0, "last": i == n - 1})
	stroke_t = 0.0

func _bezier(s: Dictionary, t: float) -> Vector2:
	var u := 1.0 - t
	return s.a * u * u + s.m * 2.0 * u * t + s.b * t * t

func _process_strokes(delta: float) -> void:
	_update_drops(delta)
	if current_strokes.is_empty():
		if paint_queue.is_empty():
			# sin trabajo: el pincel sube y se va
			brush_h = lerpf(brush_h, 3.5, delta * 3.0)
			brush.position.y = brush_h
			if brush_h > 3.2:
				brush.visible = false
				brush_shadow.visible = false
			return
		_start_cell_strokes(paint_queue.pop_front())
	var s: Dictionary = current_strokes[0]
	var t0 := stroke_t
	if t0 == 0.0:
		_brush_sound()
		if s.first:
			_flick(_bezier(s, 0.0), (s.b - s.a).normalized(), 5)   # carga: salpica al tocar el papel
	# Si hay cola, el pincel se apura
	stroke_t = minf(stroke_t + delta * (1.0 + paint_queue.size() * 0.5) / stroke_seconds, 1.0)
	var length: float = (s.b - s.a).length()
	var steps := maxi(1, int(ceil((stroke_t - t0) * length / 0.6)))
	for i in steps:
		var t := lerpf(t0, stroke_t, float(i + 1) / steps)
		var p := _bezier(s, t)
		var tan := (_bezier(s, minf(t + 0.02, 1.0)) - _bezier(s, maxf(t - 0.02, 0.0)))
		var press := clampf(sin(t * PI) * 2.5, 0.25, 1.0)
		frame_stamps.append({"pos": p * PX_PER_M, "angle": tan.angle(), "size": Vector2(1.9, s.w * (0.8 + 0.2 * press)) * PX_PER_M,
			"alpha": 0.6 * press, "tex": s.tex})
		# rastro humedo de cerdas cada ~1.3 m
		if int(t * length / 1.3) != int(maxf(t - 0.001, 0.0) * length / 1.3) or (t0 == 0.0 and i == 0):
			_ground_mark(Vector3(p.x, 0, p.y), Vector2(1.8, s.w * 0.7), tan.angle(), s.tex, brush_pig.darkened(0.1), 1.8, 0.0)
	var bp := _bezier(s, stroke_t)
	var dir := (_bezier(s, minf(stroke_t + 0.05, 1.0)) - bp)
	# altura: apoya en medio de la pincelada, sube entre una y otra
	var want_h := 0.15 + 0.9 * pow(1.0 - sin(stroke_t * PI), 2.0)
	brush_h = lerpf(brush_h, want_h, minf(1.0, delta * 18.0))
	brush.position = Vector3(bp.x, brush_h, bp.y)
	if dir.length() > 0.001:
		brush.rotation.y = 0.0
		# se inclina hacia donde avanza (en la pantalla), como una mano que arrastra
		var d3 := Vector3(dir.x, 0, dir.y).normalized()
		brush_lean = lerpf(brush_lean, clampf(-d3.x * 0.55 + 0.25, -0.7, 0.7), minf(1.0, delta * 10.0))
	(brush.get_child(0).get_node("Lean") as Node3D).rotation.z = brush_lean + sin(Time.get_ticks_msec() * 0.02) * 0.02
	brush_mat.set_shader_parameter("load", clampf(1.0 - stroke_t * 0.5, 0.3, 1.0))
	# El pincel nunca tapa a Malva: cerca de ella se oculta (la pincelada igual se pinta)
	var far_from_malva := bp.distance_to(Vector2(player.position.x, player.position.z)) > 3.0
	brush.visible = far_from_malva
	brush_shadow.visible = far_from_malva
	var la := Vector3(0.62, 0, 0.5).normalized()
	brush_shadow.position = Vector3(bp.x, 0.04, bp.y) + la * (brush_h * 0.9 + 1.0)
	brush_shadow.rotation = Vector3(-PI * 0.5, -atan2(la.z, la.x) + PI * 0.5 + brush_lean * 0.5, 0)
	# gotas que caen de la punta mientras pinta
	drip_t -= delta
	if drip_t <= 0.0:
		drip_t = randf_range(0.4, 0.9)
		_spawn_drop(Vector3(bp.x, brush_h + 0.1, bp.y), Vector3(randf_range(-0.3, 0.3), 0.0, randf_range(-0.3, 0.3)), randf_range(0.12, 0.2))
	if stroke_t >= 1.0:
		if s.last:
			_flick(bp, dir.normalized() if dir.length() > 0.001 else Vector2.RIGHT, 6)   # sacude el pincel al terminar
		current_strokes.pop_front()
		stroke_t = 0.0

func _brush_sound() -> void:
	if brush_sfx.is_empty() or brush_sfx[0].stream == null:
		return
	for ap in brush_sfx:
		if not ap.playing:
			ap.pitch_scale = randf_range(0.8, 1.25)
			ap.play()
			return

# Salpicadura: un punado de gotas sale disparado hacia adelante y arriba
func _flick(p: Vector2, dir: Vector2, n: int) -> void:
	for i in n:
		var d := dir.rotated(randf_range(-0.7, 0.7)) * randf_range(2.5, 7.0)
		_spawn_drop(Vector3(p.x, brush_h + 0.3, p.y), Vector3(d.x, randf_range(2.0, 5.0), d.y), randf_range(0.12, 0.3))

func _spawn_drop(p: Vector3, v: Vector3, size: float) -> void:
	for d in drops:
		if not d.alive:
			d.alive = true
			d.p = p
			d.v = v
			d.s = size
			d.mat.set_shader_parameter("color", brush_pig.darkened(0.1))
			d.mi.visible = true
			d.mi.scale = Vector3(size, size * 1.3, 1.0)
			d.mi.position = p
			return

func _update_drops(delta: float) -> void:
	for d in drops:
		if not d.alive:
			continue
		d.v.y -= 22.0 * delta
		d.p += d.v * delta
		d.mi.position = d.p
		# se estira con la velocidad
		d.mi.scale = Vector3(d.s, d.s * (1.0 + minf(d.v.length() * 0.12, 1.4)), 1.0)
		if d.p.y <= 0.0:
			d.alive = false
			d.mi.visible = false
			var gp := Vector3(d.p.x, 0, d.p.z)
			var sz: float = d.s * randf_range(4.0, 7.0)
			_ground_mark(gp, Vector2(sz, sz), randf_range(0, TAU), gota_texs[randi() % gota_texs.size()], d.mat.get_shader_parameter("color"), 6.0, 0.2)
			frame_stamps.append({"pos": Vector2(gp.x, gp.z) * PX_PER_M, "angle": randf_range(0, TAU), "size": Vector2(sz, sz) * PX_PER_M * 0.8,
				"alpha": 0.7, "tex": gota_texs[randi() % gota_texs.size()]})
			if not drop_sfx.is_empty() and drop_sfx[0].stream != null and randf() < 0.35:
				for ap in drop_sfx:
					if not ap.playing:
						ap.pitch_scale = randf_range(0.8, 1.5)
						ap.play()
						break

# Marca en el suelo que se seca: queda un rastro tenue (rest) despues de "life" segundos
func _ground_mark(p: Vector3, size: Vector2, ang: float, tex: Texture2D, col: Color, life: float, rest: float) -> void:
	var g: Dictionary = splats[splat_next]
	splat_next = (splat_next + 1) % splats.size()
	g.mi.position = p + Vector3(0, 0.035 + splat_next * 0.0004, 0)
	g.mi.rotation = Vector3(-PI * 0.5, -ang, 0)
	g.mi.scale = Vector3(size.x, size.y, 1.0)
	g.mat.set_shader_parameter("wash_tex", tex)
	g.mat.set_shader_parameter("tint", col)
	g.mat.set_shader_parameter("pigment", 0.9)
	g.age = 0.0
	g.life = life
	g.rest = rest
	g.mat.set_shader_parameter("fade", 0.0)

func _update_marks(delta: float) -> void:
	for g in splats:
		if g.age < g.life + 1.0:
			g.age += delta
			# moja fuerte y se seca hasta quedar en "rest"
			var f := clampf(g.age / g.life, 0.0, 1.0)
			g.mat.set_shader_parameter("fade", lerpf(0.0, 1.0 - g.rest * 0.6, f))

func _make_camera() -> void:
	camera = Camera3D.new()
	camera.fov = 30.0
	add_child(camera)
	_apply_view(true)

func _make_ui() -> void:
	# Acabado de acuarela y bordes: se dibuja una sola vez en una textura (shaders/borde.gdshader)
	borde_vp = SubViewport.new()
	borde_vp.disable_3d = true
	borde_vp.transparent_bg = true
	add_child(borde_vp)
	var pinta := ColorRect.new()
	pinta.set_anchors_preset(Control.PRESET_FULL_RECT)
	borde_mat = ShaderMaterial.new()
	borde_mat.shader = load("res://shaders/borde.gdshader")
	borde_mat.set_shader_parameter("noise_tex", noise_tex)
	borde_mat.set_shader_parameter("paper_tex", _tex("paper"))
	borde_mat.set_shader_parameter("manchas_tex", _tex("borde_manchas"))
	borde_mat.set_shader_parameter("splat_tex", _tex("edge_splats"))
	borde_mat.set_shader_parameter("filtro", 0.0 if no_post else 1.0)
	pinta.material = borde_mat
	borde_vp.add_child(pinta)
	var capa := CanvasLayer.new()
	capa.layer = 1
	add_child(capa)
	post_rect = TextureRect.new()
	post_rect.texture = borde_vp.get_texture()
	post_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	post_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	post_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var pre := CanvasItemMaterial.new()
	pre.blend_mode = CanvasItemMaterial.BLEND_MODE_PREMULT_ALPHA
	post_rect.material = pre
	capa.add_child(post_rect)
	get_tree().root.size_changed.connect(_dibujar_borde)
	_dibujar_borde()
	# Capa 3: interfaz
	var ui := CanvasLayer.new()
	capa_ui = ui
	ui.layer = 3
	add_child(ui)

	hud = Label.new()
	hud.add_theme_font_override("font", load("res://fonts/Caveat.ttf"))
	hud.add_theme_color_override("font_color", Color("2b2622"))
	hud.add_theme_font_size_override("font_size", 21)
	hud.add_theme_color_override("font_outline_color", Color("f5f1e8", 0.9))
	hud.add_theme_constant_override("outline_size", 8)
	hud.anchor_top = 1.0              # las teclas, abajo a la izquierda, y solo un rato
	hud.anchor_bottom = 1.0
	hud.offset_left = 26.0
	hud.offset_top = -40.0
	ui.add_child(hud)

	# Lugares de la isla y minimapa en vivo
	lugares = Lugares.new()
	lugares.ubicar("ruina_lentejo", RUIN_POS)
	lugares.ubicar("claro_zorro", FOX_POS)
	lugares.descubierto.connect(func(_l: Dictionary) -> void: _sfx("mapa_pinta"))
	minimapa = Control.new()
	minimapa.set_script(load("res://scripts/minimapa.gd"))
	ui.add_child(minimapa)
	minimapa.preparar(self, lugares)
	minimapa.estampar(plano_cosas)
	plano_cosas = []
	recoleccion.preparar_interfaz(ui)
	necesidades = load("res://scripts/necesidades.gd").new()
	necesidades.preparar(self, ui)
	ficha = load("res://scripts/ficha_malva.gd").new()
	ficha.preparar(self, ui)
	var arriba := CanvasLayer.new()
	arriba.layer = 18
	add_child(arriba)
	velo = ColorRect.new()
	velo.set_anchors_preset(Control.PRESET_FULL_RECT)
	velo.mouse_filter = Control.MOUSE_FILTER_IGNORE
	velo.color = Color("20223a", 0.0)
	velo.visible = false
	arriba.add_child(velo)
	bolso.nuevo.connect(minimapa.al_conocer)
	# que toca hacer ahora
	tarea = Label.new()
	tarea.position = Vector2(24, 40)
	tarea.add_theme_font_override("font", load("res://fonts/Caveat.ttf"))
	tarea.add_theme_font_size_override("font_size", 28)
	tarea.add_theme_color_override("font_color", Color("2b2622"))
	tarea.add_theme_color_override("font_outline_color", Color("f5f1e8"))
	tarea.add_theme_constant_override("outline_size", 14)
	ui.add_child(tarea)

# cada cosa fabricada cambia algo del juego
func _al_fabricar(id: String) -> void:
	lugares.hechos[id] = true
	match id:
		"mesa": playa.poner_mesa()
		"suelas": run_mult = RUN_BASE * 1.1
		"farol":
			color_painter.radius_px = color_radius_m * 1.35 * PX_PER_M
			explored_painter.radius_px = explore_radius_m * 1.35 * PX_PER_M
			lugares.cerca_m = Lugares.CERCA * 1.5

func _dibujar_borde() -> void:
	var t := get_tree().root.size
	if t.x < 8 or t.y < 8:
		return
	borde_vp.size = t
	borde_mat.set_shader_parameter("aspecto", float(t.x) / t.y)
	borde_vp.render_target_update_mode = SubViewport.UPDATE_ONCE

# Si el equipo no llega a 60, baja la resolucion de la imagen 3D (no la de los textos) hasta un minimo de 60 %.
# En acuarela casi no se nota y en celulares modestos es lo que mas ayuda.
func _ajustar_calidad(delta: float) -> void:
	calidad_t += delta
	calidad_n += 1
	if calidad_t < 2.0:
		return
	var fps := calidad_n / calidad_t
	calidad_t = 0.0
	calidad_n = 0
	var vp := get_viewport()
	if fps < 52.0 and vp.scaling_3d_scale > 0.61 and not in_menu and DisplayServer.window_is_focused():
		vp.scaling_3d_scale = maxf(0.6, vp.scaling_3d_scale - 0.1)

# ---------- helpers de mallas ----------
func _cyl(top: float, bottom: float, height: float) -> CylinderMesh:
	var m := CylinderMesh.new()
	m.top_radius = top
	m.bottom_radius = bottom
	m.height = height
	m.radial_segments = 12
	m.rings = 2
	return m

func _sphere(r: float, height: float) -> SphereMesh:
	var m := SphereMesh.new()
	m.radius = r
	m.height = height
	m.radial_segments = 14
	m.rings = 8
	return m

func _box(s: Vector3) -> BoxMesh:
	var m := BoxMesh.new()
	m.size = s
	return m

func _part(parent: Node3D, mesh: Mesh, pos: Vector3, col: Color, always := false) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = pos
	mi.material_override = _mat(col, always)
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(mi)
	return mi

static func path_center(z: float) -> float:
	return 96.0 + sin(z * 0.045) * 18.0 + sin(z * 0.13) * 4.0

# Metros hasta el eje del sendero (corrige la pendiente de la curva, igual que watercolor.gdshader)
static func path_dist(p: Vector3) -> float:
	if not Terreno.viejo(p):
		return Terreno.sendero(p)
	var eje := 0.81 * cos(p.z * 0.045) + 0.52 * cos(p.z * 0.13)
	return absf(p.x - path_center(p.z)) / sqrt(1.0 + eje * eje)

# ---------- tramos (chunks) ----------
func _chunk_of(p: Vector3) -> Vector2i:
	return Vector2i(clampi(int(floor(p.x / CHUNK)), GRID0.x, GRID.x - 1), clampi(int(floor(p.z / CHUNK)), GRID0.y, GRID.y - 1))

func _update_chunks(force := false) -> void:
	var c := _chunk_of(player.position)
	if not force and c == last_chunk:
		# el resto de los tramos nuevos se arma de a uno por cuadro: sin tirones
		if not por_cargar.is_empty():
			_cargar_tramo(por_cargar.pop_front())
		return
	last_chunk = c
	por_cargar.clear()
	# Cargar 5x5 alrededor, descargar lo que quedo lejos
	for dz in range(-LOAD_RADIUS, LOAD_RADIUS + 1):
		for dx in range(-LOAD_RADIUS, LOAD_RADIUS + 1):
			var k := c + Vector2i(dx, dz)
			if k.x < GRID0.x or k.y < GRID0.y or k.x >= GRID.x or k.y >= GRID.y:
				continue
			if not loaded.has(k):
				if force:
					_cargar_tramo(k)
				else:
					por_cargar.append(k)
	por_cargar.sort_custom(func(a, b): return (a - c).length_squared() < (b - c).length_squared())
	for k in loaded.keys():
		if absi(k.x - c.x) > LOAD_RADIUS + 1 or absi(k.y - c.y) > LOAD_RADIUS + 1:
			loaded[k].queue_free()
			loaded.erase(k)
			solidos.erase(k)
			blandos.erase(k)
			recoleccion.olvidar(k)

var por_cargar: Array = []
func _cargar_tramo(k: Vector2i) -> void:
	recoleccion.tramo = k
	var node := _build_chunk(k)
	recoleccion.suelo(k, node)
	recoleccion.tramo = recoleccion.FIJO
	add_child(node)
	loaded[k] = node
	if not plano_hechos.has(k):
		plano_hechos[k] = true
		minimapa.estampar(plano_cosas)
	plano_cosas = []

# Saca a Malva de troncos, rocas y ruina: se desliza por el costado en vez de trabarse
# guarda en "tope" lo que la freno, para reaccionar al golpe
var tope: Array = []
var tope_cuanto := 0.0
func _chocar(p: Vector3, radio := RADIO_MALVA, malva := true) -> Vector3:
	if malva:
		tope = []
		tope_cuanto = 0.0
		if sin_choque:
			return p
	var c := _chunk_of(p)
	# dos vueltas: si al salir de una roca queda dentro de otra, tambien sale de esa
	for vuelta in 2:
		var p0 := p
		for dz in range(-1, 2):
			for dx in range(-1, 2):
				for o: Array in solidos.get(c + Vector2i(dx, dz), []):
					p = _empujar(p, o, radio, malva)
		for o: Array in _fijos_de(c):
			p = _empujar(p, o, radio, malva)
		for o: Array in solidos_vivos:
			p = _empujar(p, o, radio, malva)
		if p == p0:
			break
	return p

# los fijos de toda la isla son muchos: se reparten por tramo una vez, y de nuevo solo si aparece o se va alguno
var fijos_por := {}
var fijos_n := -1
func _fijos_de(c: Vector2i) -> Array:
	if fijos_n != solidos_fijos.size():
		fijos_n = solidos_fijos.size()
		fijos_por.clear()
		for o: Array in solidos_fijos:
			var a: Vector2 = o[0]
			var b: Vector2 = o[2] if o[2] != null else a
			var m := Vector2.ONE * (float(o[1]) + 3.0)      # 3 m de sobra para el que choca
			var de := _chunk_of(Vector3(minf(a.x, b.x) - m.x, 0, minf(a.y, b.y) - m.y))
			var ha := _chunk_of(Vector3(maxf(a.x, b.x) + m.x, 0, maxf(a.y, b.y) + m.y))
			for z in range(de.y, ha.y + 1):
				for x in range(de.x, ha.x + 1):
					fijos_por.get_or_add(Vector2i(x, z), []).append(o)
	return fijos_por.get(c, [])

var solidos_vivos: Array = []     # personajes: se mueven, su dueno los actualiza

# el punto del obstaculo mas cercano a q
static func punto_de(o: Array, q: Vector2) -> Vector2:
	if o.size() < 3 or o[2] == null:
		return o[0]
	return Geometry2D.get_closest_point_to_segment(q, o[0], o[2])

func _empujar(p: Vector3, o: Array, radio: float, malva: bool) -> Vector3:
	var q := punto_de(o, Vector2(p.x, p.z))
	var d := Vector2(p.x, p.z) - q
	var r: float = o[1] + radio
	var l := d.length()
	if l >= r:
		return p
	d = d / l if l > 0.001 else Vector2(0, 1)
	if malva and r - l > tope_cuanto:
		tope_cuanto = r - l
		tope = o
	return Vector3(q.x + d.x * r, p.y, q.y + d.y * r)

# lo que estorba de cada pieza del escenario. Los dibujos altos se apoyan en un punto, aunque la copa sea ancha.
func _solidez(tipo: String, p: Vector3, alto: float, mi: MeshInstance3D) -> void:
	var k: Vector2i = recoleccion.tramo
	var l: Array = solidos_fijos if k == recoleccion.FIJO else solidos.get_or_add(k, [])
	var q := Vector2(p.x, p.z)
	match tipo:
		"arbol": l.append([q, 0.4, null, mi])
		"sauce", "tintero": l.append([q, 0.46, null, mi])
		"pino", "quemado": l.append([q, 0.32, null, mi])
		"laja", "basalto": l.append([q + Vector2(-alto * 0.22, -alto * 0.10), alto * 0.20, q + Vector2(alto * 0.22, -alto * 0.10), mi])
		"cristal": l.append([q + Vector2(-alto * 0.18, -alto * 0.06), alto * 0.18, q + Vector2(alto * 0.18, -alto * 0.06), mi])
		"espino": l.append([q + Vector2(-alto * 0.48, -0.1), 0.34, q + Vector2(alto * 0.48, -0.1), mi])
		"hongo", "mojon": l.append([q, alto * 0.30, null, mi])
		"hojaza":
			if alto > 2.2: l.append([q, 0.24, null, mi])
		"otono": l.append([q, 0.36, null, mi])
		"heno": l.append([q + Vector2(-0.35, -0.35), 0.62, q + Vector2(0.35, -0.35), mi])
		"sal": l.append([q + Vector2(-alto * 0.16, -alto * 0.12), alto * 0.26, q + Vector2(alto * 0.16, -alto * 0.12), mi])
		"cocotero": l.append([q, 0.32, null, mi])
		"palma": l.append([q, 0.26, null, mi])
		"hoja":
			if alto > 2.2: l.append([q, 0.24, null, mi])
		"arbusto":
			if alto > 1.7: l.append([q + Vector2(-alto * 0.14, -0.12), alto * 0.13, q + Vector2(alto * 0.14, -0.12), mi])
		"roca":
			if alto > 0.6: l.append([q + Vector2(-alto * 0.2, -alto * 0.14), alto * 0.30, q + Vector2(alto * 0.2, -alto * 0.14), mi])
		"deriva": l.append([q + Vector2(-0.8, 0), 0.3, q + Vector2(0.8, 0), mi])
		"helecho", "mata", "rojiza", "espiga", "seca", "junco", "rizo", "flortinta", "ceniza":
			if alto > 0.9: blandos.get_or_add(k, []).append([q, alto * 0.24, mi])

# cuanto la frena la mata que esta pisando; al entrar, la sacude
var mata_actual: MeshInstance3D
func _entre_matas(p: Vector3) -> float:
	var c := _chunk_of(p)
	for dz in range(-1, 2):
		for dx in range(-1, 2):
			for o: Array in blandos.get(c + Vector2i(dx, dz), []):
				if Vector2(p.x, p.z).distance_squared_to(o[0]) < o[1] * o[1]:
					if mata_actual != o[2] and is_instance_valid(o[2]):
						mata_actual = o[2]
						sacudir(o[2], 0.5)
						golpe_sfx(0.12, 1.9)
					return 0.80
	mata_actual = null
	return 1.0

func sacudir(mi: MeshInstance3D, fuerza := 1.0) -> void:
	if not is_instance_valid(mi) or mi.has_meta("sacude"):
		return
	mi.set_meta("sacude", true)
	var tw := mi.create_tween()
	var centro := mi.position
	for i in 5:
		tw.tween_property(mi, "position", centro + Vector3((0.07 - i * 0.013) * fuerza * (1.0 if i % 2 == 0 else -1.0), 0, 0), 0.05).set_trans(Tween.TRANS_SINE)
	tw.tween_property(mi, "position", centro, 0.06)
	tw.tween_callback(mi.remove_meta.bind("sacude"))

# Malva topa de frente con algo: pone la mano, la planta se sacude y caen hojas
var golpe_t := 0.0                # hace cuanto no toca nada
var golpeo := false               # ya reacciono a este obstaculo
var rapidez := 0.0                # a cuanto venia
var sin_coco := {}
func _golpear(o: Array, fuerte: bool) -> void:
	var q := punto_de(o, Vector2(player.position.x, player.position.z))
	gestos.hacer(gestos.CHOCAR, Vector3(q.x, 0, q.y), false)
	golpe_sfx(0.8 if fuerte else 0.45)
	var mi: MeshInstance3D = o[3] if o.size() > 3 and is_instance_valid(o[3]) else null
	if mi == null:
		return
	var tipo: String = mi.get_meta("tipo", "")
	if tipo in ["roca", "deriva", "sal", "heno", ""]:
		return
	sacudir(mi, 1.4 if fuerte else 0.8)
	var alto: float = mi.get_meta("alto", 2.0)
	var pie := Vector3(q.x, 0, q.y)
	fisica.hojas_desde(pie + Vector3(0, minf(alto * 0.6, 2.4), 0.2), 5 if fuerte else 3)
	if tipo == "cocotero" and fuerte and not sin_coco.has(mi) and randf() < 0.7:
		sin_coco[mi] = true
		fisica.soltar_coco(pie)

func golpe_sfx(v: float, tono := 1.0) -> void:
	var ap: AudioStreamPlayer = step_players[step_next]
	step_next = (step_next + 1) % step_players.size()
	ap.pitch_scale = randf_range(0.5, 0.62) * tono
	ap.volume_db = linear_to_db(clampf(v, 0.02, 1.2)) - 3.0
	ap.play()

func _cell_of(p: Vector3) -> Vector2i:
	return Vector2i(clampi(int(floor(p.x / PAINT_CELL)), PAINT0.x, PAINT_GRID.x - 1), clampi(int(floor(p.z / PAINT_CELL)), PAINT0.y, PAINT_GRID.y - 1))

# El pincel pinta la celda actual y las vecinas hacia donde camina Malva
func _update_paint(force := false) -> void:
	var c := _cell_of(player.position)
	if c == last_cell and not force:
		return
	var move_dir := Vector2(c - last_cell) if last_cell != NINGUNA else Vector2.ZERO
	last_cell = c
	var cand: Array = []
	for dz in range(-2, 2):              # hacia el norte se ve mas lejos
		for dx in range(-2, 3):
			var k := c + Vector2i(dx, dz)
			if Vector2((k.x + 0.5) * PAINT_CELL - player.position.x, (k.y + 0.5) * PAINT_CELL - player.position.z).length() > PINTA_M:
				continue
			if k.x < PAINT0.x or k.y < PAINT0.y or k.x >= PAINT_GRID.x or k.y >= PAINT_GRID.y:
				continue
			if painted.has(k) or paint_queue.has(k):
				continue
			var off := Vector2(dx, dz)
			if off != Vector2.ZERO and (move_dir == Vector2.ZERO or off.dot(move_dir) <= 0.0):
				continue
			cand.append(k)
	cand.sort_custom(func(a, b): return Vector2(a - c).length() < Vector2(b - c).length())
	for k in cand:
		paint_queue.append(k)
	# Si quedo atras una celda en la cola, se descarta: el pincel siempre trabaja adelante
	paint_queue = paint_queue.filter(func(k): return absi(k.x - c.x) <= 2 and absi(k.y - c.y) <= 2)

var _taken: Array = []

# Lugar libre: fuera del sendero y sin pisar otro objeto grande del tramo
func _free_spot(rng: RandomNumberGenerator, o: Vector3, margin := 4.2, radius := 0.0) -> Vector3:
	for i in 26:
		var p := o + Vector3(rng.randf_range(0.5, CHUNK - 0.5), 0, rng.randf_range(0.5, CHUNK - 0.5))
		if path_dist(p) < margin or not Terreno.apto(p, 2.4):
			continue
		var ok := true
		for t in reserved:
			if p.distance_to(t.p) < t.r + radius + 0.6:
				ok = false
		for t in _taken:
			if p.distance_to(t.p) < t.r + radius:
				ok = false
				break
		if ok:
			if radius > 0.0:
				_taken.append({"p": p, "r": radius})
			return p
	return Vector3.INF

# Una pieza del escenario. Si no hay dibujo pintado de ese tipo en arte/, usa el provisional hecho por codigo.
func _pieza(tipo: String, root: Node3D, p: Vector3, alto: float, rng: RandomNumberGenerator) -> void:
	if Terreno.desvio(p) and path_dist(p) > 1.8:
		_descartar(func(b: Node3D) -> void: _pieza_en(tipo, b, p, alto, rng))
	else:
		_pieza_en(tipo, root, p, alto, rng)

# lo que habria caido en el camino nuevo: se arma igual, para no cambiar el azar del resto del bosque, y se bota
func _descartar(armar: Callable) -> void:
	var k: Vector2i = recoleccion.tramo
	var listas: Array = [solidos.get_or_add(k, []), blandos.get_or_add(k, []), recoleccion.fuentes.get_or_add(k, []), plano_cosas, solidos_fijos]
	var eran := listas.map(func(l: Array) -> int: return l.size())
	var basura := Node3D.new()
	armar.call(basura)
	for i in listas.size():
		(listas[i] as Array).resize(eran[i])
	basura.free()

func _pieza_en(tipo: String, root: Node3D, p: Vector3, alto: float, rng: RandomNumberGenerator) -> void:
	var mece: Vector2 = {"helecho": Vector2(0.07, 0.30), "hoja": Vector2(0.06, 0.20), "arbusto": Vector2(0.03, 0.10), "palma": Vector2(0.05, 0.20),
		"rojiza": Vector2(0.03, 0.15), "mata": Vector2(0.05, 0.25), "espiga": Vector2(0.07, 0.30), "florcita": Vector2(0.06, 0.25), "junco": Vector2(0.05, 0.15), "otono": Vector2(0.04, 0.0), "arbol": Vector2(0.05, 0.0), "cocotero": Vector2(0.05, 0.0),
		"sauce": Vector2(0.05, 0.0), "tintero": Vector2(0.04, 0.0), "pino": Vector2(0.03, 0.0), "hojaza": Vector2(0.05, 0.18), "rizo": Vector2(0.06, 0.28), "flortinta": Vector2(0.06, 0.25), "cojin": Vector2(0.04, 0.15), "ceniza": Vector2(0.04, 0.2)}.get(tipo, Vector2.ZERO)
	if _planta_pintada(tipo, root, p, alto, rng, mece.x, mece.y):
		return
	var verde: Color = [Color("6f8f45"), Color("7f9a4e"), Color("5f7f4a"), Color("8a9a5b")][rng.randi_range(0, 3)]
	match tipo:
		"helecho", "mata":
			var n := rng.randi_range(0, 2)
			_upright(root, p, Vector2(alto, alto), _sprite_mat("fern_ink_%d" % n, "fern_wash_%d" % n, verde, {"sway": 0.13, "push": 0.45}), -alto * (1.0 - PIES["fern_wash_%d" % n]), quad_sway)
		"arbusto", "hoja", "palma":
			var n := rng.randi_range(0, 1)
			_upright(root, p, Vector2(alto, alto), _sprite_mat("bush_ink_%d" % n, "bush_wash_%d" % n, verde, {"sway": 0.04, "push": 0.12}), -alto * (1.0 - PIES["bush_wash_%d" % n]), quad_sway)
		"roca":
			var r := alto * 0.55
			var roca := _part(root, _sphere(r, r * 1.3), p + Vector3(0, r * 0.25, 0), Color("a3a59c"))
			roca.material_override = _roca_mat()
			_sombra_redonda(root, p, r * 2.3, r * 2.3)
	recoleccion.anotar(tipo, p, alto, null)
	_solidez(tipo, p, alto, null)

# Rincones: grupos densos armados alrededor de una pieza grande, con claros vacios entre ellos.
# [tipo, x, z, alto]: metros desde el centro; z negativo queda atras.
const RINCONES := [
	[["helecho", -1.7, -0.7, 2.4], ["roca", 0.0, 0.0, 1.7], ["mata", 1.5, 0.1, 1.4], ["rojiza", 1.5, 1.1, 1.2], ["brillo", -1.0, 0.9, 0.0]],
	[["hoja", 0.4, -1.1, 3.7], ["helecho", -1.4, -0.4, 2.6], ["rojiza", 0.2, 0.3, 1.4], ["brillo", 1.3, -0.1, 0.0], ["mata", -0.9, 0.9, 1.0]],
	[["arbusto", 0.0, -0.4, 2.7], ["helecho", 1.9, 0.1, 2.1], ["mata", -1.7, 0.4, 1.3], ["rojiza", 0.8, 0.9, 1.0]],
	[["helecho", 0.0, -0.3, 3.4], ["rojiza", 1.3, 0.8, 1.3], ["brillo", 2.0, 0.2, 0.0], ["brillo", -1.3, 0.8, 0.0], ["mata", 0.2, 1.1, 1.0]],
	[["palma", 0.3, -0.9, 2.5], ["roca", -0.7, 0.0, 1.4], ["roca", 0.8, 0.5, 0.9], ["brillo", 1.7, 0.1, 0.0], ["mata", -1.9, 0.5, 1.2]],
	[["palma", -0.4, -0.4, 2.2], ["rojiza", 1.2, 0.3, 1.4], ["helecho", -1.6, 0.5, 1.7], ["brillo", 0.4, 0.8, 0.0]],
]
# Espesura: follaje alto y tupido, lejos del sendero
const ESPESURA := [["arbol", 0.2, -1.6, 6.2], ["hoja", -1.9, -1.0, 4.0], ["palma", 1.9, -0.9, 3.0], ["arbusto", 2.3, 0.2, 2.6],
	["helecho", -2.4, 0.3, 2.8], ["palma", -0.5, -0.1, 2.3], ["arbusto", -1.0, 0.6, 1.9], ["helecho", 1.0, 0.8, 2.3], ["rojiza", 0.1, 1.2, 1.2]]

func _armar_grupo(grupo: Array, k: Vector2i, root: Node3D, c: Vector3, rng: RandomNumberGenerator) -> void:
	var lado := -1.0 if rng.randf() < 0.5 else 1.0
	for q: Array in grupo:
		var p := c + Vector3(q[1] * lado + rng.randf_range(-0.25, 0.25), 0, q[2] + rng.randf_range(-0.2, 0.2))
		if path_dist(p) < 1.9 or not Terreno.apto(p, 1.2):
			continue          # nada tapa el sendero ni cae al agua
		if q[0] in ["sauce", "tintero", "pino", "quemado"] and [2.0, 4.0, 6.0].any(func(d: float) -> bool: return path_dist(p - Vector3(0, 0, d)) < 1.4):
			continue          # ni lo esconde detras de la copa
		if q[0] == "piedrita":
			continue
		if q[0] == "brillo":
			if Terreno.desvio(p):
				_descartar(func(b: Node3D) -> void: _glow_plant(b, p, rng))
			else:
				_glow_plant(root, p, rng)
			continue
		var alto: float = q[3] * rng.randf_range(0.88, 1.12)
		_pieza(q[0], root, p, alto, rng)

func _build_chunk(k: Vector2i) -> Node3D:
	var root := Node3D.new()
	root.name = "Tramo_%d_%d" % [k.x, k.y]
	var medio := Vector3((k.x + 0.5) * CHUNK, 0, (k.y + 0.5) * CHUNK)
	if not Terreno.viejo(medio):
		_taken = []
		solidos[k] = []
		pradera.tramo(k, root)
		return root
	_taken = []
	solidos[k] = []
	bosque(k, root)
	return root

func bosque(k: Vector2i, root: Node3D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = hash(k)
	var o := Vector3(k.x * CHUNK, 0, k.y * CHUNK)
	var frio := [Color("a9bfb4"), Color("9db3b0"), Color("b5c19a"), Color("a7b48c")]
	# Espesura, lejos del sendero
	if rng.randf() < 0.75:
		var p := _free_spot(rng, o, 6.0, 3.4)
		if p != Vector3.INF:
			_mancha(root, p + Vector3(0, 0, -0.6), Vector2(8.5, 5.5), Color("8fa5a3"), rng)
			_mancha(root, p + Vector3(rng.randf_range(-1, 1), 0, 0.5), Vector2(6.5, 4.0), Color("a3b088"), rng)
			_armar_grupo(ESPESURA, k, root, p, rng)
	# Rincones
	for i in rng.randi_range(4, 5):
		var p := _free_spot(rng, o, 3.1, 1.9)
		if p == Vector3.INF: continue
		_mancha(root, p + Vector3(0, 0, 0.1), Vector2(rng.randf_range(5.0, 6.5), rng.randf_range(3.2, 4.2)), frio[rng.randi_range(0, 3)], rng)
		_armar_grupo(RINCONES[rng.randi_range(0, RINCONES.size() - 1)], k, root, p, rng)
	# Alguna planta suelta en los claros
	for i in rng.randi_range(2, 4):
		var p := _free_spot(rng, o, 2.2, 0.7)
		if p == Vector3.INF: continue
		if rng.randf() < 0.25:
			if Terreno.desvio(p):
				_descartar(func(b: Node3D) -> void: _glow_plant(b, p, rng))
			else:
				_glow_plant(root, p, rng)
		else:
			_pieza("mata" if rng.randf() < 0.6 else "helecho", root, p, rng.randf_range(0.9, 1.5), rng)
	_pasto(root, o, rng)
	# Salpicaduras de tinta
	if rng.randf() < 0.4:
		var p := o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
		var cell := rng.randi_range(0, 3)
		var at := Vector4((cell % 2) * 0.5, (cell / 2) * 0.5, 0.5, 0.5)
		_flat(root, p, Vector2(0.6, 0.6), rng.randf_range(0, TAU), _sprite_mat("splats", "", Color.WHITE, {"atlas": at}))

# Pasto a tinta: todo el tramo en un solo MultiMesh. Se junta en manojos y en la orilla del sendero.
@export var pasto_por_tramo := 110
var pasto_mat: ShaderMaterial
func _pasto(root: Node3D, o: Vector3, rng: RandomNumberGenerator) -> void:
	var pos: Array[Vector3] = []
	for i in pasto_por_tramo * 2:
		if pos.size() >= pasto_por_tramo:
			break
		var p: Vector3
		if i % 3 == 0 and not Terreno.viejo(o + Vector3(8, 0, 8)):
			for j in 5:
				p = o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
				if absf(path_dist(p) - 1.85) < 0.55:
					break
		elif i % 3 == 0:
			# orilla del sendero, a los dos lados
			var z := o.z + rng.randf_range(0, CHUNK)
			var eje := 0.81 * cos(z * 0.045) + 0.52 * cos(z * 0.13)
			p = Vector3(path_center(z) + (1.0 if rng.randf() < 0.5 else -1.0) * rng.randf_range(1.35, 2.3) * sqrt(1.0 + eje * eje), 0, z)
			if p.x < o.x or p.x >= o.x + CHUNK:
				continue
		elif i % 3 == 1 and not pos.is_empty():
			# junto a otra mata
			var q := pos[rng.randi_range(0, pos.size() - 1)]
			p = q + Vector3(rng.randf_range(-0.9, 0.9), 0, rng.randf_range(-0.5, 0.5))
		else:
			p = o + Vector3(rng.randf_range(0, CHUNK), 0, rng.randf_range(0, CHUNK))
		if path_dist(p) < 1.3 or not Terreno.apto(p, 0.5):
			continue
		pos.append(p)
	_plantar_pasto(root, pos, rng)

func _plantar_pasto(root: Node3D, pos: Array[Vector3], rng: RandomNumberGenerator) -> void:
	if pos.is_empty():
		return
	if pasto_mat == null:
		pasto_mat = ShaderMaterial.new()
		pasto_mat.shader = load("res://shaders/pasto.gdshader")
		pasto_mat.set_shader_parameter("tex", _tex("pasto_tinta"))
		pasto_mat.set_shader_parameter("explored_mask", explored_vp.get_texture())
		pasto_mat.set_shader_parameter("ink_col", INK)
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = quad_mesh
	mm.instance_count = pos.size()
	var pr := deg_to_rad(UPRIGHT_PITCH)
	var giro := Basis(Vector3.RIGHT, -pr)
	var up := Vector3(0, cos(pr), -sin(pr))
	for i in pos.size():
		var t := rng.randf_range(0.34, 0.62)
		var b := giro.scaled_local(Vector3(t * (1.0 if rng.randf() < 0.5 else -1.0), t, 1.0))
		if Terreno.desvio(pos[i]):
			b = b.scaled_local(Vector3(0.001, 0.001, 1.0))
		mm.set_instance_transform(i, Transform3D(b, pos[i] + up * t * 0.46))
		mm.set_instance_custom_data(i, Color(float(rng.randi_range(0, 3)), 0, 0, 0))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	mi.material_override = pasto_mat
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mi.sorting_offset = -20.0       # encima de sombras y manchas, debajo de todo lo que esta de pie
	root.add_child(mi)

# ---------- pinceladas ----------
# pone a Malva en otro punto del mapa, sin que se note
func llevar_a(p: Vector3) -> void:
	borrar_color = borrar_color or p.distance_to(player.position) > 40.0
	player.position = p
	vel = Vector3.ZERO
	acel = Vector3.ZERO
	player_px = Vector2(p.x, p.z) * PX_PER_M
	last_cell = NINGUNA
	paint_queue.clear()
	current_strokes.clear()
	_update_chunks(true)
	_update_paint(true)
	cam_target = Vector3.INF

# ---------- camara ----------
func _apply_view(snap := false) -> void:
	var v: Array = VIEWS[view_names[view_index]]
	cam_pitch = v[0]
	cam_dist = v[1]
	if snap:
		cam_target = Vector3.INF
		_place_camera(1.0)

func _place_camera(k: float) -> void:
	var pr := deg_to_rad(cam_pitch)
	# Malva un poco bajo el centro de la pantalla: miramos 1.2 m por delante
	# y la camara se adelanta un poco hacia donde camina. Se suaviza el punto que mira, sin temblores.
	mirada = mirada.lerp(Vector3(vel.x, 0, vel.z) * 0.28, k * 0.35)
	var target := player.position + Vector3(0, 1.0, -1.2) + mirada
	var lejos := Vector2(cam_pitch, cam_dist)
	if leyendo:
		# cerca, y corrida para que Malva quede en el espacio libre a la izquierda del libro
		lejos = Vector2(48.0, 12.5)
		var pant := get_viewport().get_visible_rect().size
		var ndc: float = agenda.libro_pos().x / pant.x - 1.0      # centro del espacio libre, de -1 a 1
		target = player.position + Vector3(-ndc * lejos.y * tan(deg_to_rad(camera.fov * 0.5)) * pant.x / pant.y, 0.9, -0.2)
	elif not enfoque.is_empty():
		lejos = enfoque.lejos
		target = enfoque.p + Vector3(0, 1.0, 0.8)      # deja sitio abajo para la ficha del dialogo
	elif dialogos != null and dialogos.activa:
		lejos = Vector2(52.0, 16.0)
		target = player.position + Vector3(0, 0.9, 1.3)
	elif parajes != null and parajes.cuanto > 0.0:      # ante algo grande la vista se aleja sola, hasta que quepa
		lejos.y = maxf(lejos.y, 18.0 + parajes.cuanto * 1.02)
		target.z -= parajes.cuanto * 0.34
	elif combate != null and combate.pelea > 0.0:         # peleando abre un poco, para ver quien viene
		lejos.y += 1.2 * smoothstep(0.0, 1.0, combate.pelea)
	cam_target = target if cam_target == Vector3.INF else cam_target.lerp(target, k)
	# acercarse y alejarse va lento, y se frena al llegar: que se note el lugar, no la camara
	cam_lejos = lejos if k >= 1.0 else cam_lejos.lerp(lejos, k * 0.36)
	pr = deg_to_rad(cam_lejos.x)
	camera.position = cam_target + Vector3(0, sin(pr), cos(pr)) * cam_lejos.y + (combate.sacude(get_process_delta_time()) if combate != null else Vector3.ZERO)
	camera.rotation = Vector3(-pr, 0, 0)

# para el equipo: muestra todos los lugares, o vuelve a lo que Malva sabe
func mapa_completo() -> void:
	lugares.todo = not lugares.todo
	minimapa.avisar("Mapa completo" if lugares.todo else "Mapa de Malva")
	agenda.refrescar_mapa()

func _unhandled_input(e: InputEvent) -> void:
	if in_menu or en_escena:
		return
	if e.is_action_pressed("agenda"):
		if historia.con_libreta:
			agenda.toggle()
		return
	if e.is_action_pressed("comer") and not agenda.is_open:
		necesidades.comer()
		return
	if agenda.is_open:
		if e is InputEventKey and e.pressed and not e.echo and e.keycode == KEY_F4:
			mapa_completo()
		elif e.is_action_pressed("pagina_sig"):
			agenda.turn(1)
		elif e.is_action_pressed("pagina_ant"):
			agenda.turn(-1)
		elif e.is_action_pressed("cerrar"):
			agenda.close()
		elif e is InputEventScreenTouch and e.pressed:
			agenda.turn(1 if e.position.x > get_viewport().get_visible_rect().size.x * 0.5 else -1)
		return
	if _pelear(e):
		return
	if e.is_action_pressed("tomar"):
		recoleccion.tomar()
	elif e.is_action_pressed("camara"):
		view_index = (view_index + 1) % 3      # la vista de prueba solo con la tecla 4
		_apply_view()
	elif e is InputEventKey and e.pressed and not e.echo:
		if e.keycode == KEY_F3:
			ver_fps = not ver_fps
		elif e.keycode == KEY_F4:
			mapa_completo()
		elif e.keycode == KEY_F5 and OS.has_feature("editor"):      # prueba: abre o cierra todas las regiones, sin guardar
			regiones.abrir_todo()
		elif e.keycode == KEY_F6 and OS.has_feature("editor"):      # prueba: salta al siguiente lugar del mapa
			regiones.saltar()
		elif e.keycode >= KEY_1 and e.keycode <= KEY_4:
			view_index = e.keycode - KEY_1
			_apply_view()

# pintar, rodar y girar; el clic apunta hacia donde esta el cursor
func _pelear(e: InputEvent) -> bool:
	if e.is_action_pressed("atacar"):
		combate.pedir("golpe")
	elif e.is_action_pressed("rodar"):
		combate.pedir("rueda")
	elif e.is_action_pressed("remolino"):
		combate.pedir("remolino")
	elif e is InputEventMouseButton and e.pressed and e.device != InputEvent.DEVICE_ID_EMULATION and not controles.tactil:
		if e.button_index == MOUSE_BUTTON_LEFT:
			var de := camera.project_ray_origin(e.position)
			var va := camera.project_ray_normal(e.position)
			combate.pedir("golpe", de - va * (de.y / va.y) if va.y < -0.01 else Vector3.INF)
		elif e.button_index == MOUSE_BUTTON_RIGHT:
			combate.pedir("rueda")
		else:
			return false
	else:
		return false
	return true

# no puede caminar ni usar nada
func parada() -> bool:
	return in_menu or en_escena or (agenda != null and agenda.is_open) or gestos.traba

# tapa (1) o descubre (0) la pantalla; se puede esperar con await
func fundir(a: float, seg: float, color := Color.TRANSPARENT) -> void:
	if color.a > 0.0:
		velo.color = Color(color, velo.color.a)
	velo.visible = true
	var tw := create_tween()
	tw.tween_property(velo, "color:a", a, seg).set_trans(Tween.TRANS_SINE)
	await tw.finished
	velo.visible = a > 0.0

# un pensamiento de Malva, por su nombre en datos/dialogos.json
func pensar(id: String) -> void:
	dialogos.pensar(id)

# ---------- bucle ----------
func _process(delta: float) -> void:
	frame_stamps.clear()
	var move := Vector3.ZERO
	if autoplay_dir != "":
		move = _autoplay(delta)
	else:
		var dir2: Vector2 = controles.direccion()
		move = Vector3(dir2.x, 0, dir2.y)
		running = controles.corriendo() and combate.puede_correr()
	controles.con_pincel = combate.tiene
	controles.con_giro = combate.tiene and habilidades.tiene("salpicon")
	controles.mostrar(not in_menu and not en_escena, agenda.is_open)
	if gestos.actual() == "calentar" and move.length() > 0.3 and not en_escena:
		gestos.soltar(gestos.PARARSE)       # sentada junto al fuego: se levanta al querer caminar
	if parada():
		move = Vector3.ZERO
	if paseo != Vector3.INF:
		move = _pasear(delta)
	var pausado: bool = in_menu or agenda.is_open or en_escena
	combate.mover(delta, pausado or gestos.traba)
	_move_player(move, delta)
	cielo.avanzar(delta, pausado)
	necesidades.avanzar(delta, pausado)
	ficha.avanzar(delta, pausado)
	_update_fauna(delta)
	_update_fox(delta)
	_update_luces(delta)
	_ajustar_calidad(delta)
	_update_ambience(delta)
	playa.mover(delta)
	aldea.mover(delta)
	regiones.mover(delta)
	parajes.mover(delta)
	bichos.mover(delta)
	enemigos.mover(delta, pausado)
	combate.seguir_mano()
	sonidos.mover(delta)
	lentejo_n.mover(delta)
	historia.avanzar(delta)
	fisica.mover(delta)
	_update_marks(delta)
	player_px = Vector2(player.position.x, player.position.z) * PX_PER_M

	_update_chunks()
	_update_paint()
	_process_strokes(delta)

	# Desteñir lo de atras (resta enteros de 1/255 para no perder precision en 8 bits)
	fade_acc += delta * 255.0 / fade_seconds
	if fade_acc >= 1.0:
		var n := floorf(fade_acc)
		fade_acc -= n
		var f := (minf(n, 6.0) + 0.3) / 255.0
		fader.resta = f
		fader.visible = true
		fader.queue_redraw()
	else:
		fader.visible = false

	if borrar_color:              # se fue lejos de golpe: nada queda a medio desteñir
		borrar_color = false
		fader.visible = true
		fader.resta = 1.0
		fader.queue_redraw()
	color_painter.queue_redraw()
	# la memoria del mapa solo se toca cuando hay algo nuevo que pintar
	explora_n = 40 if vel.length() > 0.1 or not frame_stamps.is_empty() else explora_n - 1
	if explora_n > 0:
		explora_v += 1
		explored_painter.queue_redraw()
		explored_vp.render_target_update_mode = SubViewport.UPDATE_ONCE
	_place_camera(1.0 - exp(-7.0 * delta))

	if not in_menu:
		lugares.revisar(player.position)
	var toca: String = "" if agenda.is_open or in_menu or en_escena else historia.tarea()
	if toca != tarea.text:
		# si solo cambia una cuenta (ramas 1/4 -> 2/4) no vuelve a aparecer desde cero
		if toca.get_slice(":", 0).left(6) != tarea.text.get_slice(":", 0).left(6):
			tarea.modulate.a = 0.0
			create_tween().tween_property(tarea, "modulate:a", 0.9, 0.6)
		tarea.text = toca
	tarea.position.y = lerpf(tarea.position.y, 126.0 if necesidades.con_ficha else 24.0, 1.0 - exp(-6.0 * delta))
	if ver_fps:
		hud.text = "FPS %d   3D al %d%%   Tramos %d   Vel %.1f m/s" % [Engine.get_frames_per_second(), roundi(get_viewport().scaling_3d_scale * 100.0), loaded.size(), vel.length()]
	elif controles.tactil or agenda.is_open or en_escena or not historia.con_libreta:
		hud.text = ""
	else:
		var pinta := "   J: pintar   K: rodar" + ("   R: giro" if controles.con_giro else "") if combate.tiene else ""
		var teclas := "WASD: mover   Shift: correr   E: usar   F: comer%s   Tab: agenda   C: vista (%s)" % [pinta, view_names[view_index]]
		hud.text = teclas
		if teclas != teclas_ya:        # cambia al ganar el pincel, aprender el giro o cambiar de vista: vuelve a mostrarse
			teclas_ya = teclas
			teclas_t = 22.0
		if not dialogos.tira.visible:  # un pensamiento va en el mismo sitio: esperan a que termine
			teclas_t -= delta
	hud.modulate.a = 1.0 if ver_fps else 0.0 if dialogos.tira.visible else clampf(teclas_t, 0.0, 0.85)

# Las 4 plantas que brillan mas cercanas tinen a Malva y al zorro
func _update_luces(delta: float) -> void:
	luz_t -= delta
	if luz_t > 0.0:
		return
	luz_t = 0.15
	var l := get_tree().get_nodes_in_group("luz_planta")
	for par: Array in [[malva_mat, player.position], [fox_mat, fox.position]]:
		var cerca: Array = []
		for n: Node3D in l:
			var d := n.global_position.distance_squared_to(par[1])
			if d < 16.0:
				cerca.append([d, n])
		cerca.sort_custom(func(a, b): return a[0] < b[0])
		var datos: Array[Vector4] = []
		for i in 4:
			if i < cerca.size():
				var q: Vector3 = cerca[i][1].global_position
				datos.append(Vector4(q.x, q.y, q.z, cerca[i][1].get_meta("fuerza")))
			else:
				datos.append(Vector4.ZERO)
		(par[0] as ShaderMaterial).set_shader_parameter("luces", datos)

# ---------- camina sola hasta un punto (se puede esperar con await) ----------
var paseo := Vector3.INF
var paseo_t := 0.0
var sin_choque: bool:             # entra donde siempre chocaria: la carpa, la fogata
	get: return playa != null and (playa.adentro or playa.enc.capas or playa.enc.fase != "")

func pasear(p: Vector3) -> void:
	paseo = Vector3(p.x, 0, p.z)
	paseo_t = 0.0
	while paseo != Vector3.INF:
		await get_tree().process_frame

func _pasear(delta: float) -> Vector3:
	paseo_t += delta
	running = false
	var d := Vector3(paseo.x - player.position.x, 0, paseo.z - player.position.z)
	if d.length() < 0.05 or paseo_t > 4.0:
		if d.length() < 0.6:       # el ultimo pasito, para quedar justo
			player.position += d
		paseo = Vector3.INF
		vel = Vector3.ZERO
		acel = Vector3.ZERO
		return Vector3.ZERO
	return d.normalized() * clampf(d.length() / 0.45, 0.12, 1.0)

# ---------- movimiento de Malva ----------
func _move_player(move: Vector3, delta: float) -> void:
	# La palanca es gradual: empujada a medias, camina mas lento
	var fuerza := minf(move.length(), 1.0)
	var top := walk_speed * (run_mult if running else lerpf(0.45, 1.0, fuerza))
	var want := Vector3.ZERO
	if fuerza > 0.01:
		want = move.normalized() * top * _entre_matas(player.position) * necesidades.factor()
		if running and habilidades.tiene("pies_ligeros"):
			want *= 1.08
	combate.revisar_vuelta(want)
	# Resorte sin rebote sobre la velocidad: no arranca, dobla ni para en seco
	var w := empuje if want.length() > 0.01 else freno
	var prev_vel := vel
	var dt := minf(delta, 0.1)
	var dif := (acel + (vel - want) * w) * dt
	var baja := exp(-w * dt)
	vel = want + (vel - want + dif) * baja
	acel = (acel - dif * w) * baja
	if want == Vector3.ZERO and vel.length() < 0.03:
		vel = Vector3.ZERO
		acel = Vector3.ZERO
	var manda: Vector3 = combate.velocidad()      # golpe, voltereta o patinazo
	if manda != Vector3.INF:
		vel = manda
		acel = Vector3.ZERO
	var antes := player.position
	player.position = Terreno.fuera_del_agua(_chocar(player.position + vel * delta))
	player.position.x = clampf(player.position.x, DESDE.x + 2.0, DESDE.x + MUNDO.x - 2.0)
	player.position.z = clampf(player.position.z, DESDE.y + 2.0, DESDE.y + MUNDO.y - 2.0)
	if delta > 0.0:
		# Velocidad real: contra una roca se desliza, y de frente se queda quieta (no camina en el sitio)
		var real := (player.position - antes) / delta
		rapidez = maxf(vel.length(), rapidez - delta * 12.0)
		if tope.is_empty():
			golpe_t += delta
			if golpe_t > 0.3:            # se alejo: la proxima vez vuelve a reaccionar
				golpeo = false
		else:
			golpe_t = 0.0
			if not golpeo and manda == Vector3.INF and want.length() > 1.2 and real.length() < want.length() * 0.35 and rapidez > 1.4:
				golpeo = true
				_golpear(tope, rapidez > 3.2)
		if real.length() < vel.length() - 0.01:
			vel = real
			acel = Vector3.ZERO
	RenderingServer.global_shader_parameter_set("player_pos", player.position)
	var spd := Vector2(vel.x, vel.z).length()
	var k := clampf(spd / walk_speed, 0.0, run_mult)   # 0 quieta, 1 caminando, 1.7 corriendo
	if not anims.is_empty():
		_move_animated(spd, k, delta)
		return
	# Giro: se da vuelta con un pequeno "aplaste" en vez de voltearse de golpe
	if absf(vel.x) > 0.6:
		facing_target = signf(vel.x)
	facing = move_toward(facing, facing_target, delta * 8.0)
	if absf(facing) < 0.02:
		facing = facing_target * 0.02
	malva_mat.set_shader_parameter("flip", 1.0 if facing < 0.0 else 0.0)
	# Ciclo de paso: rebote, aplaste al pisar, balanceo
	var t := Time.get_ticks_msec() * 0.001
	if spd > 0.3:
		idle_t = 0.0
		step_phase += delta * spd * PI / (0.95 if not running else 1.25)
		var s := absf(sin(step_phase))
		var kk := minf(k, 1.0)
		player_model.position.y = s * (0.07 + 0.05 * float(running)) * kk
		var squash := (1.0 - s) * 0.05 * kk
		player_model.scale = Vector3(maxf(absf(facing), 0.12) * (1.0 + squash * 0.6), 1.0 - squash + s * 0.02 * kk, 1.0)
		player_model.rotation.z = -vel.x / (walk_speed * run_mult) * 0.14 + sin(step_phase) * 0.035 * kk
		player_model.rotation.x = vel.z / (walk_speed * run_mult) * 0.08
		var n := int(floor(step_phase / PI))
		if n != step_count:
			step_count = n
			_footstep(n % 2 == 0, spd)
	else:
		# Quieta: respira
		idle_t += delta
		step_phase = 0.0
		var b := sin(t * 2.2) * 0.5 + 0.5
		player_model.position.y = lerpf(player_model.position.y, 0.0, delta * 10.0)
		player_model.scale = Vector3(maxf(absf(facing), 0.12) * (1.0 - b * 0.008), 1.0 + b * 0.016, 1.0)
		player_model.rotation.z = lerpf(player_model.rotation.z, 0.0, delta * 8.0)
		player_model.rotation.x = lerpf(player_model.rotation.x, 0.0, delta * 8.0)
	# Pelo y poncho se arrastran hacia atras y se mecen
	malva_mat.set_shader_parameter("move_amt", k)
	malva_mat.set_shader_parameter("drag", clampf(-vel.x / (walk_speed * run_mult), -1.0, 1.0))
	# Lentejo: resorte que reacciona a los cambios de velocidad y al rebote
	var acc_v := (vel - prev_vel) / maxf(delta, 0.001)
	jig_v += (Vector2(-acc_v.x * 0.0018, -player_model.position.y * 0.0) - jig * 90.0 - jig_v * 9.0) * delta
	jig_v.y += (sin(step_phase * 2.0 + 0.8) * 0.03 * minf(k, 1.0) - jig.y) * 60.0 * delta
	jig += jig_v * delta
	jig = jig.clamp(Vector2(-0.08, -0.05), Vector2(0.08, 0.05))

# Con hojas de animacion: 8 direcciones, el giro pasa por las direcciones intermedias
var corre := false
var vel_anim := 0.0
func _move_animated(spd: float, _k: float, delta: float) -> void:
	vel_anim = lerpf(vel_anim, spd, 1.0 - exp(-18.0 * delta))
	fundido = maxf(0.0, fundido - delta / fundido_s)
	if combate.animar():
		libreta_f = -1.0
		step_phase = TAU * 0.30
		idle_t = 0.01
		_pasar_pose()
		player_model.rotation.z = lerpf(player_model.rotation.z, 0.0, 1.0 - exp(-14.0 * delta))
		return
	if gestos.activo() and (gestos.traba or spd < 0.4) and libreta_f < 0.0 and not leyendo:
		gestos.mover(delta)
		step_phase = TAU * 0.30
		idle_t = 0.01
		_pasar_pose()
		player_model.rotation.z = lerpf(player_model.rotation.z, 0.0, 1.0 - exp(-9.0 * delta))
		return
	if gestos.activo():
		gestos.soltar()
	if spd > 0.4:
		var diff := wrapf(atan2(vel.x, vel.z) - face_yaw, -PI, PI)
		face_yaw = wrapf(face_yaw + diff * (1.0 - exp(-13.0 * delta)), -PI, PI)
	if vel_anim > 0.25 and not leyendo:
		libreta_f = -1.0      # si camina, la guarda de una vez
		# Con margen para que no salte entre caminar y correr
		corre = vel_anim > walk_speed * (1.12 if corre else 1.35)
		if idle_t > 0.0:
			step_phase = TAU * 0.30      # arranca con los pies juntos y levanta uno
			step_count = 0
		idle_t = 0.0
		# un paso = media vuelta del ciclo: la velocidad de las piernas sale de los metros recorridos
		var largo := paso_correr_m if corre else paso_caminar_m
		if not corre:
			largo *= lerpf(0.7, 1.0, clampf(vel_anim / walk_speed, 0.0, 1.0))
		step_phase += delta * vel_anim * PI / largo
		_set_anim("correr" if corre else "caminar", step_phase / TAU)
		var n := int(floor(step_phase / PI))      # el pie toca el suelo en el cuadro 1 y a mitad del ciclo
		if n != step_count:
			step_count = n
			_footstep(n % 2 == 0, spd)
	elif anim_state in ["caminar", "correr"] and not leyendo and libreta_f < 0.0 and _juntar_pies(delta):
		pass
	elif not _animar_libreta(delta):
		idle_t += delta
		var lado := gestos.mirar(delta) as int
		if lado < 0:
			_set_anim("quieta", idle_t / vuelta_quieta_s)
		else:
			_cuadro("mirar", anim_row, lado, lado, 0.0, false)
	_pasar_pose()
	# Leve inclinacion hacia donde va; al arrancar se echa adelante y al frenar, atras
	var inclina := -vel.x / (walk_speed * run_mult) * 0.05 - clampf(acel.x * 0.0022, -0.05, 0.05)
	player_model.rotation.z = lerpf(player_model.rotation.z, inclina, 1.0 - exp(-9.0 * delta))

# lo que le llama la atencion cuando esta quieta: [clave, posicion, metros que le perdona]
func interesante() -> Array:
	var l: Array = []
	for f: Dictionary in recoleccion.a_la_vista():
		if not recoleccion.agotada(f) and f.mat != "fibra":
			l.append([f.clave, f.p, 3.0 if f.tipo == "brillo" else 0.0])
	if fox != null and fox.visible:
		l.append(["zorro", fox.position, 5.0])
	return l

# Al frenar termina el paso: junta los pies y recien entonces queda quieta
func _juntar_pies(delta: float) -> bool:
	if idle_t > 0.0:
		return false
	var f := fposmod(step_phase / PI, 1.0)        # medio ciclo: los pies se cruzan en 0.55
	var resta := fposmod(0.55 - f, 1.0)
	if resta < 0.04 or resta > 0.75:
		return false
	step_phase += minf(resta, delta * 4.2) * PI
	step_count = int(floor(step_phase / PI))
	_set_anim("caminar", step_phase / TAU)
	return true

# ---------- la libreta ----------
const LIBRETA_LEE := 7            # desde este cuadro esta leyendo (scripts/gestos.gd elige cual)
var leyendo := false
var libreta_f := -1.0             # cuadro actual; -1 = guardada

func abrir_libreta(si: bool) -> void:
	leyendo = si
	gestos.soltar()
	gestos.escena = []

# la saca mirando a la camara, la abre y lee; al cerrar hace lo mismo al reves
func _animar_libreta(delta: float) -> bool:
	if not anims.has("libreta") or (not leyendo and libreta_f < 0.0):
		return false
	idle_t += delta
	if leyendo and libreta_f < 0.0:
		face_yaw = lerp_angle(face_yaw, 0.0, 1.0 - exp(-20.0 * delta))
		if absf(wrapf(face_yaw, -PI, PI)) > 0.35:
			return false
		libreta_f = 0.0
	face_yaw = lerp_angle(face_yaw, 0.0, 1.0 - exp(-20.0 * delta))
	if leyendo:
		libreta_f = minf(libreta_f + delta * 13.0, LIBRETA_LEE + 0.5)
	else:
		libreta_f -= delta * 16.0
		if libreta_f < 0.0:
			libreta_f = -1.0
			return false
	var f := int(libreta_f)
	if leyendo and f >= LIBRETA_LEE:
		f = gestos.cuadro_lectura(delta)
	_cuadro("libreta", f / 8, f % 8, f % 8, 0.0, false)
	return true

# donde tiene la libreta, en la pantalla
func mano_libreta() -> Vector2:
	var pr := deg_to_rad(UPRIGHT_PITCH)
	return camera.unproject_position(player.position + Vector3(0, cos(pr), -sin(pr)) * (ANIM_FEET - 172.0) / ANIM_PX_PER_M * MALVA_SCALE)

func _footstep(left: bool, _spd: float) -> void:
	var dir := Vector3(vel.x, 0, vel.z).normalized()
	var side := Vector3(-dir.z, 0, dir.x) * (0.16 if left else -0.16)
	var f: Dictionary = prints[print_next]
	print_next = (print_next + 1) % prints.size()
	var mi: MeshInstance3D = f.mi
	mi.position = player.position + side - dir * 0.15 + Vector3(0, 0.035, 0)
	mi.rotation = Vector3(-PI * 0.5, atan2(dir.x, dir.z), 0)
	var sc := 1.25 if running else 1.0
	mi.scale = Vector3(0.24 * sc, 0.34 * sc, 1.0)
	f.age = 0.0
	var ap: AudioStreamPlayer = step_players[step_next]
	step_next = (step_next + 1) % step_players.size()
	ap.stream = sonidos.de_paso(player.position)
	ap.pitch_scale = randf_range(0.88, 1.12) * (1.06 if running else 1.0)
	ap.volume_db = -7.0 if running else -11.0
	if corre and _spd > 3.6:
		combate.polvo(player.position + side - dir * 0.2, -dir * 0.5, 1)
	ap.play()

# ---------- zorro y ambiente ----------
func _update_fox(delta: float) -> void:
	if fox == null or fox_state == "fuera":
		return
	var d := player.position - fox.position
	d.y = 0.0
	fox_t += delta
	fox_ani.mover(delta)
	match fox_state:
		"mira":
			# Mira hacia Malva (el dibujo mira a la izquierda)
			# al verla venir deja la cola quieta
			fox.scale.y = 1.0 + sin(fox_t * 2.0) * 0.012
			if fox_mov != null:
				var ff := fposmod(fox_t * 0.42, 1.0) * 4.0 if d.length() > 9.0 else 1.0
				var k: Array = [8, 9, 10, 9]
				fox_ani.poner(fox_mov, 4, 3, k[int(ff)], k[(int(ff) + 1) % 4], smoothstep(0.35, 1.0, fposmod(ff, 1.0)), d.x > 0.0, "mira", 0.2)
			else:
				fox_mat.set_shader_parameter("flip", 1.0 if d.x > 0.0 else 0.0)
			if d.length() < 6.0:
				fox_state = "huye"
				fox_t = 0.0
				fox_dir = Vector3(-signf(d.x) if absf(d.x) > 0.3 else -1.0, 0, -0.45).normalized()
				fox_vel = Vector3.ZERO
		"huye":
			# se da vuelta, toma impulso y se va en curva
			var quiere := fox_dir.rotated(Vector3.UP, sin(fox_t * 2.6) * 0.55 * signf(fox_dir.x)) * 6.4
			fox_vel = fox_vel.lerp(quiere if fox_t > 0.16 else Vector3.ZERO, 1.0 - exp(-4.0 * delta))
			fox.position += fox_vel * delta
			fox_fase += fox_vel.length() * delta / 1.35
			var der := fox_dir.x > 0.0
			if fox_mov != null:
				fox_ani.ciclo(fox_mov, 4, 3, 0, 8, fox_fase, der, "anda", 0.12)
			else:
				fox_mat.set_shader_parameter("flip", 1.0 if der else 0.0)
				fox_mat.set_shader_parameter("frame", 1.0 + float(int(fox_fase * 2.0) % 2))
			fox_mat.set_shader_parameter("alpha_mul", clampf((1.9 - fox_t) / 0.6, 0.0, 1.0))
			if fox_t > 1.9:
				fox.visible = false
				fox_state = "fuera"

func _update_ambience(delta: float) -> void:
	pollen.emitting = cielo.noche < 0.4 and cielo.lluvia < 0.3
	pollen.position = player.position + Vector3(0, 1.0, -2.0)
	var t := Time.get_ticks_msec() * 0.001
	for m in mists:
		var mi: MeshInstance3D = m.mi
		var rel: Vector2 = m.seed + Vector2(t * 0.6, t * 0.15)
		rel.x = fposmod(rel.x + 26.0, 52.0) - 26.0
		rel.y = fposmod(rel.y + 22.0, 44.0) - 22.0
		mi.position = Vector3(player.position.x + rel.x, m.h, player.position.z - 4.0 + rel.y)
	for f in prints:
		if f.age < 8.0:
			f.age += delta
			f.mat.set_shader_parameter("fade", clampf((f.age - 2.5) / 4.5, 0.0, 1.0))

func _autoplay(delta: float) -> Vector3:
	if in_menu:
		menu_t += delta
		while not menu_events.is_empty() and menu_t >= menu_events[0][0]:
			var ev: Array = menu_events.pop_front()
			match ev[1]:
				"hover": menu.auto_hover(ev[2])
				"press": menu.auto_press(ev[2])
				"shot": get_viewport().get_texture().get_image().save_png("%s/captura_menu.png" % autoplay_dir)
		return Vector3.ZERO
	auto_t += delta
	while not agenda_events.is_empty() and auto_t >= agenda_events[0][0]:
		var aev: Array = agenda_events.pop_front()
		match aev[1]:
			"open": agenda.open()
			"turn": agenda.turn(1)
			"close": agenda.close()
	if OS.has_environment("DBG") and int(auto_t * 2.0) != int((auto_t - delta) * 2.0):
		print("t=%.1f p=(%.1f,%.1f) seg=%d fox=%s" % [auto_t, player.position.x, player.position.z, auto_seg, fox_state])
	if not auto_shots.is_empty() and auto_t >= auto_shots[0]:
		var idx := auto_shot_n
		auto_shot_n += 1
		auto_shots.pop_front()
		var img := get_viewport().get_texture().get_image()
		img.save_png("%s/captura_%d.png" % [autoplay_dir, idx])
		if auto_shots.is_empty():
			get_tree().quit()
	# Camara: Exploracion -> Recoleccion (de cerca) -> Exploracion -> Vista de prueba
	var want_view := 0
	if auto_t < 4.6 or (auto_t > 11.0 and auto_t < 16.8):
		want_view = 1
	elif auto_t > 25.0:
		want_view = 3
	if want_view != view_index:
		view_index = want_view
		_apply_view()
	if auto_wait > 0.0:
		auto_wait -= delta
		return Vector3.ZERO
	if auto_seg >= auto_path.size():
		return Vector3.ZERO
	var wp: Array = auto_path[auto_seg]
	var target := Vector2(wp[0], wp[1])
	running = wp[2] == "r"
	var p := Vector2(player.position.x, player.position.z)
	if p.distance_to(target) < 0.6:
		auto_seg += 1
		if wp[2] == "e":
			auto_wait = 1.8
			return Vector3.ZERO
	var d := (target - p).normalized()
	return Vector3(d.x, 0, d.y)
