class_name Animado
extends RefCounted
# Pone cuadros en un personaje (shaders/character_sprite.gdshader). Cuando cambia de gesto, de hoja o de lado,
# funde con lo que se veia antes en vez de saltar.

var mat: ShaderMaterial
var prev := {}                     # lo ultimo que se mostro
var fund := 0.0
var fund_s := 0.12

func _init(m: ShaderMaterial) -> void:
	mat = m

# hoja de n columnas y filas; gesto: mientras no cambie, pasa de cuadro en cuadro sin fundir
func poner(tex: Texture2D, n: int, filas: int, f: int, sig := -1, mezcla := 0.0, flip := false, gesto := "", s := 0.12) -> void:
	var e := 1.0 if flip else 0.0
	if not prev.is_empty() and (prev.gesto != gesto or prev.tex != tex or prev.e != e):
		for k: Array in [["tex_b", prev.tex], ["frames_b", prev.n], ["rows_b", prev.filas], ["frame_b", prev.c], ["row_b", prev.r], ["flip_b", prev.e]]:
			mat.set_shader_parameter(k[0], k[1])
		fund = 1.0
		fund_s = maxf(s, 0.01)
	if prev.is_empty() or prev.tex != tex:
		mat.set_shader_parameter("tex", tex)
		mat.set_shader_parameter("frames", float(n))
		mat.set_shader_parameter("rows", float(filas))
	var c := float(f % n)
	var r := float(f / n)
	mat.set_shader_parameter("frame", c)
	mat.set_shader_parameter("row", r)
	mat.set_shader_parameter("flip", e)
	# el cuadro siguiente solo se puede mezclar si esta en la misma fila: si no, pasa sin mezcla
	var une := sig >= 0 and sig / n == f / n
	mat.set_shader_parameter("frame_next", float(sig % n) if une else c)
	mat.set_shader_parameter("mezcla", mezcla if une else 0.0)
	prev = {"tex": tex, "n": float(n), "filas": float(filas), "c": c, "r": r, "e": e, "gesto": gesto}

# un ciclo de total cuadros desde el cuadro de; fase en vueltas
func ciclo(tex: Texture2D, n: int, filas: int, de: int, total: int, fase: float, flip := false, gesto := "", s := 0.12, tramo := 0.4) -> void:
	var ff := fposmod(fase, 1.0) * total
	var f := int(ff) % total
	poner(tex, n, filas, de + f, de + (f + 1) % total, smoothstep(1.0 - tramo, 1.0, ff - floorf(ff)), flip, gesto, s)

func mover(delta: float) -> void:
	if fund > 0.0:
		fund = maxf(0.0, fund - delta / fund_s)
		mat.set_shader_parameter("b_mix", smoothstep(0.0, 1.0, fund))
