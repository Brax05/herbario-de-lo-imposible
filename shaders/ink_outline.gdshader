// Contorno de tinta sepia (casco invertido). Tiembla a 8 fps y se corta como trazo a mano.
// Solo aparece en zonas exploradas; lo nunca visto queda papel en blanco.
shader_type spatial;
render_mode unshaded, cull_front;

uniform sampler2D explored_mask : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
#include "mundo.gdshaderinc"
uniform float thickness = 0.05;
uniform vec4 ink : source_color = vec4(0.17, 0.13, 0.11, 1.0);
uniform float always_show = 0.0;
uniform float irregular = 0.0;

varying vec3 wpos;
varying vec3 lpos;

void vertex() {
	if (irregular > 0.0) {      // misma deformacion que watercolor.gdshader
		vec3 o = NODE_POSITION_WORLD;
		float b = textureLod(noise_tex, VERTEX.xz * 0.22 + o.xz * 0.37 + VERTEX.y * 0.1, 0.0).r - 0.5;
		VERTEX += NORMAL * b * irregular;
		VERTEX.x *= 1.0 + 0.25 * sin(o.x * 5.0);
	}
	float s = floor(TIME * 8.0);
	vec2 q = VERTEX.xy * 0.6 + vec2(VERTEX.z * 0.4) + vec2(s * 0.137, s * 0.071);
	float n = textureLod(noise_tex, q, 0.0).r;
	VERTEX += NORMAL * thickness * (0.3 + n * 1.6);
	lpos = VERTEX;
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
}

void fragment() {
	float em = max(textureLod(explored_mask, uv_mundo(wpos.xz), 0.0).r, always_show);
	float n = texture(noise_tex, wpos.xz * 0.5 + wpos.y).r;
	float brk = texture(noise_tex, lpos.xy * 0.35 + lpos.z * 0.2 + 0.5).r;
	if (em + (n - 0.5) * 0.35 < 0.4 || brk < 0.3) {
		discard;
	}
	ALBEDO = ink.rgb;
}
