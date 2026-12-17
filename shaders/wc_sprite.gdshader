// Dibujos planos (helechos, copas, arbustos, pasto, salpicaduras, sombras, huellas).
// Se multiplican sobre lo de abajo, como capas de acuarela (veladuras).
// Las plantas se mecen con el viento y se apartan cuando Malva pasa cerca.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mul, depth_draw_never;

global uniform vec3 player_pos;
global uniform float viento;
uniform sampler2D ink_tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D wash_tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D color_mask : filter_linear, repeat_enable;
uniform sampler2D explored_mask : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
#include "mundo.gdshaderinc"
uniform vec4 tint : source_color = vec4(0.47, 0.58, 0.31, 1.0);
uniform vec4 paper : source_color = vec4(0.961, 0.945, 0.910, 1.0);
uniform vec4 ink_col : source_color = vec4(0.29, 0.204, 0.149, 1.0);
uniform float has_ink = 1.0;
uniform float has_wash = 1.0;
uniform float pigment = 1.8;
uniform float hatch = 0.0;           // achurado de tinta dentro de la mancha (sombras)
uniform vec4 atlas = vec4(0.0, 0.0, 1.0, 1.0);
uniform float sway = 0.0;            // metros que se mece la punta con el viento
uniform float push = 0.0;            // metros que se aparta cuando pasa Malva
uniform float fade = 0.0;            // 0 = normal, 1 = desaparecida (huellas)
uniform float always_color = 0.0;
uniform float side_shade = 0.28;    // lado lejos de la luz (derecha) y base mas oscuros


varying vec3 base;
varying vec3 wpos;

void vertex() {
	base = NODE_POSITION_WORLD;
	float top = pow(clamp(1.0 - UV.y, 0.0, 1.0), 1.6);
	if (sway > 0.0 || push > 0.0) {
		float sx = length(MODEL_MATRIX[0].xyz);
		float gust = smoothstep(0.4, 1.0, sin(TIME * 0.55 - base.x * 0.07 - base.z * 0.03));
		float w = (sin(TIME * 1.7 + base.x * 0.35 + base.z * 0.21) * 0.7
			+ sin(TIME * 3.9 + base.z * 0.5) * 0.3) * viento;
		float disp = sway * (w * (0.6 + gust * 0.8) + gust * 0.9);
		vec2 d = base.xz - player_pos.xz;
		float near = 1.0 - smoothstep(0.5, 1.9, length(d));
		disp += push * near * sign(d.x + 0.001);
		VERTEX.x += disp * top / max(sx, 0.001);
		VERTEX.y -= push * near * top * 0.25 / max(length(MODEL_MATRIX[1].xyz), 0.001);
	}
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	vec2 uv = atlas.xy + UV * atlas.zw;
	// Primero el dibujo: la mayor parte de cada cuadrado esta vacia y se descarta barato
	vec4 w = texture(wash_tex, uv);
	float k = texture(ink_tex, uv).a * has_ink;
	if (max(w.a * has_wash, k) * (1.0 - fade) < 0.01) { discard; }
	vec2 muv = mix(base.xz, wpos.xz, 0.35);
	float n1 = textureLod(noise_tex, wpos.xz * 0.05 + wpos.y * 0.03, 0.0).r;
	float n2 = textureLod(noise_tex, UV * 0.7 + base.xz * 0.013, 0.0).r;
	float cm = max(textureLod(color_mask, uv_color(muv), 0.0).r, always_color);
	float em = max(textureLod(explored_mask, uv_mundo(muv), 0.0).r, always_color);
	float wc = smoothstep(0.34, 0.46, cm + (n1 - 0.5) * 0.40);
	float inked = smoothstep(0.25, 0.6, em + (n1 - 0.5) * 0.3);

	if (hatch > 0.0) {
		float h = fract((uv.x + uv.y * 0.85) * 16.0 + (n2 - 0.5) * 0.9);
		k = max(k, smoothstep(0.86, 0.9, h) * smoothstep(0.25, 0.6, w.a) * hatch);
	}
	// Transmitancia de la capa de pigmento (1 = no tine nada)
	vec3 trans = pow(tint.rgb, vec3(w.r * pigment));
	float wa = w.a * has_wash * (1.0 - fade);
	vec3 colored = mix(vec3(1.0), trans, wa * wc);
	vec3 ghost = mix(vec3(1.0), pow(tint.rgb, vec3(0.25)), wa * em * (1.0 - wc) * 0.5);
	vec3 m = colored * ghost;
	// Volumen: la luz viene de arriba a la izquierda; la derecha y la base quedan en sombra fria
	float sd = side_shade * wa * wc;
	float side = smoothstep(0.38, 1.0, UV.x + (n2 - 0.5) * 0.35);
	float low = smoothstep(0.62, 1.0, UV.y) * 0.7;
	m *= mix(vec3(1.0), vec3(0.70, 0.75, 0.90), clamp((side * 0.8 + low) * sd, 0.0, 0.75));
	// brillo calido del lado de la luz
	m = mix(m, min(m * vec3(1.08, 1.05, 0.95), vec3(1.0)), (1.0 - side) * (1.0 - low) * sd * 0.8);
	m = mix(m, ink_col.rgb / paper.rgb, k * inked * 0.92 * (1.0 - fade));
	if (max(wa * max(wc, em * 0.3), k * inked) < 0.01) {
		discard;
	}
	ALBEDO = m;
}
