// Sombra proyectada: usa la silueta del propio dibujo, acostada sobre el suelo hacia donde va la luz.
// Corta, pegada a la base y con rayado de tinta; se ablanda hacia la punta (lee mipmaps mas chicos).
// Sirve para plantas (una imagen) y para Malva (hoja de sprites: siempre coincide con el cuadro).
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mul, depth_draw_never, shadows_disabled;

global uniform vec3 player_pos;
global uniform float viento;
global uniform vec2 sol;      // x = largo de la sombra, y = fuerza
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D color_mask : filter_linear, repeat_enable;
#include "mundo.gdshaderinc"
uniform float frames = 1.0;
uniform float rows = 1.0;
uniform float frame = 0.0;
uniform float row = 0.0;
uniform float flip = 0.0;
uniform float pie = 1.0;        // donde toca el suelo dentro del dibujo (0 arriba, 1 abajo)
uniform vec3 shade_col = vec3(0.55, 0.58, 0.56);
uniform float fuerza = 0.8;
uniform float rayado = 0.55;
uniform float siempre = 0.0;    // 1 = no depende de lo explorado (Malva)
uniform float sway = 0.0;
uniform float push = 0.0;

varying vec2 wp;

void vertex() {
	if (sway + push > 0.0) {
		vec3 base = NODE_POSITION_WORLD;
		float top = pow(clamp(1.0 - UV.y, 0.0, 1.0), 1.6);
		float w = (sin(TIME * 1.7 + base.x * 0.35 + base.z * 0.21) * 0.7) * viento;
		vec2 d = base.xz - player_pos.xz;
		float near = 1.0 - smoothstep(0.5, 1.9, length(d));
		VERTEX.x += (sway * w + push * near * sign(d.x + 0.001)) * top / max(length(MODEL_MATRIX[0].xyz), 0.001);
	}
	float base_y = 0.5 - pie;
	VERTEX.y = base_y + (VERTEX.y - base_y) * sol.x;      // al atardecer se alarga desde los pies
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xz;
}

void fragment() {
	float d = clamp((pie - UV.y) / pie, 0.0, 1.0);     // 0 en la base, 1 en la punta
	vec2 u = flip > 0.5 ? vec2(1.0 - UV.x, UV.y) : UV;
	vec2 uv = (vec2(frame, row) + clamp(u, vec2(0.01), vec2(0.99))) / vec2(frames, rows);
	float a = texture(tex, uv, 1.0 + d * 2.0).a * step(UV.y, pie + 0.01);
	if (a < 0.04) { discard; }
	float ve = max(smoothstep(0.30, 0.46, textureLod(color_mask, uv_color(wp), 0.0).r), siempre);
	float k = smoothstep(0.12, 0.6, a) * mix(1.0, 0.5, d);
	// borde mojado: el pigmento se junta en la orilla
	k += smoothstep(0.12, 0.35, a) * (1.0 - smoothstep(0.4, 0.75, a)) * 0.12;
	vec3 m = mix(vec3(1.0), shade_col, clamp(k * fuerza * ve * sol.y, 0.0, 1.0));
	// rayado de tinta, mas fuerte junto al objeto
	float h = fract((wp.x * 0.75 - wp.y) * 6.0 + sin(wp.x * 2.6) * 0.12);
	float ray = smoothstep(0.74, 0.86, h) * (1.0 - smoothstep(0.92, 1.0, h));
	m *= mix(vec3(1.0), vec3(0.50, 0.43, 0.38), ray * smoothstep(0.35, 0.7, a) * (1.0 - d * 0.8) * rayado * ve * sol.y);
	ALBEDO = m;
}
