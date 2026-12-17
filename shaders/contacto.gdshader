// Sombra de contacto de un personaje: la franja de las botas del mismo cuadro, ablandada y corrida hacia abajo.
// Pega el pie al suelo. El pie que va en el aire casi no la tiene.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mul, depth_draw_never, shadows_disabled;

uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform float frames = 1.0;
uniform float rows = 1.0;
uniform float frame = 0.0;
uniform float row = 0.0;
uniform float flip = 0.0;
uniform float pie = 1.0;
uniform float fuerza = 0.75;
uniform vec3 tono = vec3(0.40, 0.38, 0.34);

float bota(vec2 uv) {
	if (flip > 0.5) { uv.x = 1.0 - uv.x; }
	float banda = smoothstep(pie - 0.085, pie - 0.015, uv.y);
	return textureLod(tex, (vec2(frame, row) + clamp(uv, vec2(0.02), vec2(0.98))) / vec2(frames, rows), 2.6).a * banda * step(uv.y, pie + 0.012);
}

void fragment() {
	if (UV.y < pie - 0.09 || UV.y > pie + 0.07) { discard; }
	// varias copias corridas hacia abajo y a la derecha (la luz viene de arriba a la izquierda)
	float a = max(max(bota(UV - vec2(0.004, 0.008)), bota(UV - vec2(0.020, 0.018))), max(bota(UV - vec2(-0.020, 0.012)), bota(UV - vec2(0.040, 0.028)) * 0.7));
	a = smoothstep(0.08, 0.75, a) * fuerza;
	if (a < 0.02) { discard; }
	ALBEDO = mix(vec3(1.0), tono, a);
}
