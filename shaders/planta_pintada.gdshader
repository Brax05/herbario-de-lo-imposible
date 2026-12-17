// Plantas, rocas y arboles pintados (Gemini o a mano, en arte/). Dibujo opaco a todo color que
// aparece con el pincel y, cuando queda atras, se destine a sepia sobre papel. Se mece con el viento.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never;
#include "luz.gdshaderinc"

global uniform vec3 player_pos;
global uniform float viento;
uniform sampler2D tex : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D color_mask : filter_linear, repeat_enable;
uniform sampler2D explored_mask : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
#include "mundo.gdshaderinc"
uniform float sway = 0.0;
uniform float push = 0.0;
uniform float tapa = 1.0;        // 0 = esta acostado en el suelo: nunca tapa a Malva
varying flat vec2 v_base;
varying flat float v_copa;
varying vec2 wp;
varying vec2 v_mask;     // color y memoria: cambian lento, basta leerlos por vertice
varying flat vec4 v_malva;     // centro de Malva en la pantalla (xy), si este dibujo queda delante (z) y su medio alto (w)

void vertex() {
	vec3 base = (MODEL_MATRIX * vec4(0.0, -0.47, 0.0, 1.0)).xyz;     // el pie del dibujo, no su centro
	if (sway + push > 0.0) {
		float top = pow(clamp(1.0 - UV.y, 0.0, 1.0), 1.6);
		float w = (sin(TIME * 1.7 + base.x * 0.35 + base.z * 0.21) * 0.7 + sin(TIME * 3.9 + base.z * 0.5) * 0.3) * viento;
		vec2 d = base.xz - player_pos.xz;
		float near = 1.0 - smoothstep(0.5, 1.9, length(d));
		VERTEX.x += (sway * w + push * near * sign(d.x + 0.001)) * top / max(length(MODEL_MATRIX[0].xyz), 0.001);
	}
	v_base = base.xz;
	v_copa = copa_en(noise_tex, base.xz);
	vec4 q0 = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(player_pos, 1.0));
	vec4 q1 = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(player_pos + vec3(0.0, 1.25, -1.8), 1.0));
	vec2 s0 = q0.xy / q0.w * vec2(0.5, -0.5) + 0.5;
	vec2 s1 = q1.xy / q1.w * vec2(0.5, -0.5) + 0.5;
	v_malva = vec4((s0 + s1) * 0.5, tapa * step(player_pos.z + 0.05, base.z), abs(s0.y - s1.y) * 0.5);
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
	vec2 m = mix(v_base, wp, 0.35);
	v_mask = vec2(textureLod(color_mask, uv_color(m), 0.0).r, textureLod(explored_mask, uv_mundo(m), 0.0).r);
}

void fragment() {
	vec4 c = texture(tex, UV);
	if (c.a < 0.02) { discard; }
	float n = textureLod(noise_tex, wp * 0.12 + UV * 0.2, 0.0).r;
	float wc = smoothstep(0.34, 0.46, v_mask.x + (n - 0.5) * 0.38);
	float em = smoothstep(0.25, 0.6, v_mask.y + (n - 0.5) * 0.3);
	float l = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	vec3 sepia = mix(vec3(0.17, 0.13, 0.11), vec3(0.961, 0.945, 0.910), smoothstep(0.12, 0.5, l));
	vec3 col = c.rgb * mix(vec3(1.0), vec3(0.92, 0.94, 0.93), v_copa);
	ALBEDO = mix(sepia, col, wc);
	// si tapa a Malva, se abre como una aguada a su alrededor
	vec2 dm = (SCREEN_UV - v_malva.xy) * vec2(VIEWPORT_SIZE.x / VIEWPORT_SIZE.y, 1.0) * vec2(1.5, 1.0);
	float abre = v_malva.z * (1.0 - smoothstep(0.95, 1.45, length(dm) / v_malva.w + (n - 0.5) * 0.5));
	ALPHA = c.a * max(wc, em) * (1.0 - abre * 0.78);
}
