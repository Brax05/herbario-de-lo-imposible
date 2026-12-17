// Lluvia a trazos finos y niebla, sobre la escena.
shader_type canvas_item;
render_mode blend_mix, unshaded;

uniform sampler2D lluvia_tex : filter_linear, repeat_enable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform float lluvia = 0.0;
uniform float niebla = 0.0;
uniform float sesgo = 0.22;          // cuanto la inclina el viento
uniform float noche = 0.0;
uniform float aspecto = 1.7778;
uniform vec2 corre = vec2(0.0);

void fragment() {
	vec2 p = UV * vec2(aspecto, 1.0);
	float a = 0.0;
	if (lluvia > 0.01) {
		vec2 q = vec2(p.x + p.y * sesgo, p.y);
		float g = texture(lluvia_tex, q * 1.25 - vec2(0.0, TIME * 1.9)).r * 0.62
			+ texture(lluvia_tex, q * 2.1 + vec2(0.37, -TIME * 2.5)).r * 0.36;
		a = g * lluvia;
	}
	vec3 trazo = mix(vec3(0.33, 0.40, 0.52), vec3(0.62, 0.70, 0.84), noche);
	float f = 0.0;
	if (niebla > 0.01) {
		vec2 q = p + corre;
		float n = texture(noise_tex, q * 0.30 + vec2(TIME * 0.008, 0.0)).r * 0.65 + texture(noise_tex, q * 0.85 - vec2(TIME * 0.013, 0.0)).r * 0.35;
		// deja mas limpio el centro, donde va Malva
		float c = smoothstep(0.12, 0.75, length((UV - vec2(0.5, 0.54)) * vec2(1.5, 1.2)));
		f = niebla * clamp(smoothstep(0.30, 0.72, n + c * 0.22) * (0.30 + 0.62 * c), 0.0, 0.88);
	}
	vec3 bruma = mix(vec3(0.935, 0.93, 0.905), vec3(0.36, 0.41, 0.56), noche);
	float total = a + f * (1.0 - a);
	COLOR = vec4(mix(bruma, trazo, a / max(total, 0.001)), total);
}
