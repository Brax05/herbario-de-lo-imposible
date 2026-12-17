// Tira o ficha de papel con bordes rasgados, linea de tinta y una sombra corta. Para pensamientos y conversaciones.
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec2 tam = vec2(700.0, 90.0);
uniform vec4 color : source_color = vec4(0.965, 0.95, 0.915, 1.0);
uniform vec4 tinta : source_color = vec4(0.17, 0.14, 0.12, 1.0);
uniform float margen = 12.0;
uniform float semilla = 0.0;
varying vec4 modula;

void vertex() { modula = COLOR; }

float hoja(vec2 p) {
	float n = texture(noise_tex, p / 260.0 + semilla).r * 7.0 + texture(noise_tex, p / 55.0 + semilla).r * 3.5;
	vec2 d = min(p, tam - p) - margen * 0.35;
	return min(d.x, d.y) - n;
}

void fragment() {
	vec2 p = UV * tam;
	float h = hoja(p);
	float a = smoothstep(-0.7, 0.7, h);
	float s = smoothstep(-6.0, 5.0, hoja(p - vec2(3.0, 5.0))) * 0.22;
	float linea = smoothstep(2.2, 3.0, h) * (1.0 - smoothstep(3.8, 4.8, h)) * smoothstep(0.30, 0.42, texture(noise_tex, p / 130.0 + 0.3).r);
	float m = texture(noise_tex, p / 420.0 + semilla * 1.7).r;
	vec3 c = color.rgb * (1.0 - smoothstep(0.52, 0.60, m) * 0.035);
	c = mix(c, tinta.rgb, linea * 0.75);
	float t = a + s * (1.0 - a);
	COLOR = vec4(mix(vec3(0.16, 0.12, 0.14), c, a / max(t, 0.001)), t) * modula;
}
