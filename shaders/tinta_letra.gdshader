// Letras escritas a pluma: la tinta se junta abajo, varia de carga y aparece de izquierda a derecha.
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec4 claro : source_color = vec4(0.36, 0.30, 0.28, 1.0);
uniform vec4 oscuro : source_color = vec4(0.13, 0.10, 0.09, 1.0);
uniform vec2 caja = vec2(400.0, 160.0);
uniform float progress = 1.0;

varying vec2 p;

void vertex() {
	p = VERTEX;
}

void fragment() {
	float n = texture(noise_tex, p / 210.0).r;
	float n2 = texture(noise_tex, p / 46.0 + 0.3).r;
	float carga = clamp(p.y / caja.y * 1.15 - 0.15 + (n - 0.5) * 1.1 + (n2 - 0.5) * 0.35, 0.0, 1.0);
	float x = p.x / caja.x + (n2 - 0.5) * 0.16;
	float ya = smoothstep(x - 0.02, x + 0.05, progress * 1.25 - 0.1);
	COLOR.rgb = mix(claro.rgb, oscuro.rgb, carga);
	COLOR.a *= ya;
}
