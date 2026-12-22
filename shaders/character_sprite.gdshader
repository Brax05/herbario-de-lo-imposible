// Personajes: dibujo opaco, siempre a color, iluminado por la escena:
// - se oscurecen y enfrian bajo la sombra de las copas
// - reciben el brillo cian de las plantas cercanas, del lado en que esta la planta
// Hoja de sprites: columnas = cuadros, filas = direcciones. Entre cuadro y cuadro se mezcla
// ("mezcla") y al cambiar de pose o direccion se funde la anterior ("b_mix"): se ve fluido con pocos cuadros.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_opaque;
#include "luz.gdshaderinc"

uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D tex_b : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float flip = 0.0;
uniform float flip_b = 0.0;
uniform float alpha_mul = 1.0;
uniform float move_amt = 0.0;    // 0 quieta, 1 caminando, 1.7 corriendo
uniform float drag = 0.0;        // hacia donde se arrastra el pelo/poncho (-1..1)
uniform float hair_top = 0.18;   // hasta donde llega el pelo (desde arriba)
uniform float cloth_from = 0.30; // poncho: desde
uniform float cloth_to = 0.64;   // poncho: hasta
uniform float frames = 1.0;
uniform float rows = 1.0;
uniform float frame = 0.0;
uniform float frame_next = 0.0;
uniform float mezcla = 0.0;      // 0 = cuadro actual, 1 = cuadro siguiente
uniform float row = 0.0;
uniform float frames_b = 1.0;    // pose anterior, para el fundido
uniform float frame_b = 0.0;
uniform float row_b = 0.0;
uniform float rows_b = 1.0;
uniform float b_mix = 0.0;
uniform vec4 b_uv = vec4(1.0, 1.0, 0.0, 0.0);   // la hoja anterior puede tener otra medida de celda: escala y corrimiento
uniform vec2 cab_a = vec2(0.0);  // al cambiar de pose cada dibujo se inclina desde los pies: cuanto se corre la cabeza de este...
uniform vec2 cab_b = vec2(0.0);  // ...y la del anterior, para que se vea una sola
uniform float cab_y = 0.7;       // alto de la cabeza sobre los pies (en celdas)
uniform float shade_amt = 0.0;   // lado lejos de la luz
uniform float pie = 1.0;
uniform vec4 luces[4];           // plantas que brillan cerca: xyz posicion, w fuerza
uniform vec3 luz_col = vec3(0.50, 1.0, 0.92);
uniform float destello = 0.0;    // al recibir un golpe, o al avisar que va a atacar
uniform vec3 destello_col : source_color = vec3(1.0);
uniform float pintado = 0.0;     // Borrones: cuanto color les puso ya el pincel, de abajo hacia arriba
uniform vec3 pinta_col : source_color = vec3(0.6, 0.4, 0.8);

varying flat float v_copa;
varying flat vec2 v_luz;         // x = fuerza, y = lado (-1 izquierda, 1 derecha)

void vertex() {
	float sx = max(length(MODEL_MATRIX[0].xyz), 0.001);
	if (hair_top > 0.0) {
		float hair = 1.0 - smoothstep(0.0, hair_top, UV.y);
		float cloth = smoothstep(cloth_from, cloth_from + 0.22, UV.y) * (1.0 - smoothstep(cloth_to - 0.05, cloth_to + 0.04, UV.y));
		float dx = hair * (sin(TIME * 2.3) * 0.012 + drag * 0.05 + sin(TIME * 9.0) * 0.012 * move_amt)
			+ cloth * (sin(TIME * 7.5 + UV.y * 9.0) * 0.018 * move_amt + drag * 0.035 * smoothstep(cloth_from, cloth_to, UV.y));
		VERTEX.x += dx / sx;
	}
	vec3 c = NODE_POSITION_WORLD;
	v_copa = copa_en(noise_tex, c.xz);
	float f = 0.0;
	float lado = 0.0;
	for (int i = 0; i < 4; i++) {
		float w = luces[i].w * (1.0 - smoothstep(0.6, 3.6, distance(luces[i].xz, c.xz)));
		f += w;
		lado += w * clamp((luces[i].x - c.x) * 1.2, -1.0, 1.0);
	}
	v_luz = vec2(min(f, 1.0), lado / max(f, 0.001));
}

vec4 cuadro(sampler2D s, vec2 uv, float f, float r, float nf, float nr) {
	vec4 c = texture(s, (vec2(f, r) + uv) / vec2(nf, nr));
	c.rgb *= c.a;       // premultiplicado: al mezclar no salen halos
	return c;
}

void fragment() {
	vec2 uv = UV;
	float alza = clamp((pie - uv.y) / cab_y, 0.0, 1.0);
	vec2 ub = (uv - cab_b * alza) * b_uv.xy + b_uv.zw;
	uv -= cab_a * alza;
	if (flip > 0.5) { uv.x = 1.0 - uv.x; }
	if (rows * frames > 1.5) { uv = clamp(uv, vec2(0.004), vec2(0.996)); }
	vec4 c = cuadro(tex, uv, frame, row, frames, rows);
	if (mezcla > 0.01) { c = mix(c, cuadro(tex, uv, frame_next, row, frames, rows), mezcla); }
	if (b_mix > 0.01) {
		vec4 antes = cuadro(tex_b, clamp(flip_b > 0.5 ? vec2(1.0 - ub.x, ub.y) : ub, vec2(0.004), vec2(0.996)), frame_b, row_b, frames_b, rows_b);
		if (abs(ub.x - 0.5) > 0.5 || abs(ub.y - 0.5) > 0.5) { antes = vec4(0.0); }
		c = mix(c, antes, b_mix);
	}
	if (c.a * alpha_mul < 0.06) { discard; }
	vec3 col = c.rgb / c.a;
	// lado en sombra fria (la luz viene de arriba a la izquierda) y pies un poco mas oscuros
	float sh = smoothstep(0.42, 0.75, UV.x) * shade_amt + smoothstep(pie * 0.6, pie, UV.y) * shade_amt * 0.5;
	col *= mix(vec3(1.0), vec3(0.76, 0.80, 0.88), min(sh, 1.0));
	// bajo las copas: mas oscuro y fresco; al sol: un velo calido
	col *= mix(vec3(1.035, 1.015, 0.97), vec3(0.78, 0.85, 0.86), v_copa);
	// brillo de las plantas, desde el lado en que estan
	float hacia = clamp(0.5 + (UV.x - 0.5) * 3.0 * v_luz.y, 0.0, 1.0);
	col += luz_col * (0.03 + col * 0.20) * v_luz.x * hacia;
	if (pintado > 0.01) {
		float n = texture(noise_tex, UV * 0.8).r;
		float moja = smoothstep(-0.05, 0.05, pintado * 1.25 - (1.0 - UV.y) - (n - 0.5) * 0.7);
		float lum = dot(c.rgb / c.a, vec3(0.3, 0.59, 0.11));
		col = mix(col, pinta_col * (0.42 + lum * 1.15), moja * smoothstep(0.10, 0.22, lum));
	}
	col = mix(col, destello_col, destello);
	ALBEDO = min(col, vec3(1.0));
	ALPHA = c.a * alpha_mul;
}
