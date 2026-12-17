// Matas de pasto a tinta: un MultiMesh por tramo (una sola llamada de dibujo). Cada instancia trae en
// INSTANCE_CUSTOM.x la columna del atlas (textures/pasto_tinta.png, 4 columnas).
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, shadows_disabled;

global uniform vec3 player_pos;
global uniform float viento;
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D explored_mask : filter_linear, repeat_disable;
#include "mundo.gdshaderinc"
uniform vec4 ink_col : source_color = vec4(0.17, 0.13, 0.11, 1.0);
varying flat float ver;
varying vec2 uv;

void vertex() {
	vec3 base = MODEL_MATRIX[3].xyz;     // en un MultiMesh la posicion de cada mata esta en MODEL_MATRIX
	float top = clamp(1.0 - UV.y, 0.0, 1.0);
	vec2 d = base.xz - player_pos.xz;
	float near = 1.0 - smoothstep(0.3, 1.1, length(d));
	float w = (sin(TIME * 1.7 + base.x * 0.35 + base.z * 0.21)) * viento;
	VERTEX.x += (w * 0.07 + near * 0.35 * sign(d.x + 0.001)) * top * top;
	VERTEX.y -= near * top * 0.25;
	ver = smoothstep(0.30, 0.6, textureLod(explored_mask, uv_mundo(base.xz), 0.0).r);
	uv = vec2((clamp(UV.x, 0.02, 0.98) + INSTANCE_CUSTOM.x) * 0.25, UV.y);
}

void fragment() {
	float a = texture(tex, uv).a * ver;
	if (a < 0.03) { discard; }
	ALBEDO = ink_col.rgb;
	ALPHA = a * 0.88;
}
