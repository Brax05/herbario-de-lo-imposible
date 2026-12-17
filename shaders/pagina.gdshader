// Mancha que cubre la pagina (p = 1) o la deja ver (p = 0), con borde mojado. Para las escenas pintadas.
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec4 color : source_color = vec4(0.961, 0.945, 0.910, 1.0);
uniform vec4 orilla : source_color = vec4(0.62, 0.55, 0.66, 1.0);
uniform vec2 centro = vec2(0.5, 0.5);
uniform float p = 1.0;
uniform float desde_centro = 0.0;       // 1: la mancha crece desde el centro; 0: se retira desde el centro
uniform float aspecto = 1.7778;

void fragment() {
	vec2 q = (UV - centro) * vec2(aspecto, 1.0);
	float n = (texture(noise_tex, UV * vec2(aspecto, 1.0) * 0.6).r - 0.5) * 0.75 + (texture(noise_tex, UV * vec2(aspecto, 1.0) * 2.3).r - 0.5) * 0.22;
	float d = length(q) + n;
	float lim = desde_centro > 0.5 ? p * 1.9 - 0.45 : (1.0 - p) * 1.9 - 0.45;
	float dentro = smoothstep(lim - 0.012, lim + 0.012, d);          // 1 fuera del radio
	float a = desde_centro > 0.5 ? 1.0 - dentro : dentro;
	float b = a * (1.0 - smoothstep(0.0, 0.09, abs(d - lim)));
	a *= step(0.001, p);
	COLOR = vec4(mix(color.rgb, orilla.rgb, b * 0.55), a);
}
