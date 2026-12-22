// El trazo que deja el pincel de Malva al golpear: un arco de tinta que se barre y se seca. Un solo cuadro, sin leer la pantalla.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mix, depth_draw_never, depth_test_disabled;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 color : source_color = vec3(0.48, 0.31, 0.63);
uniform float p = 0.0;          // 0..1 cuanto barrio
uniform float seca = 0.0;       // 0..1 se va
uniform float abre = 1.25;      // medio angulo
uniform float lado = 1.0;       // hacia donde barre
uniform float dentro = 0.42;    // donde empieza, desde el centro
uniform float azar = 0.0;

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float r = length(q);
	float a = atan(q.y, q.x) * lado;
	float k = (a + abre) / (2.0 * abre);             // 0 donde empieza, 1 donde termina
	if (r > 1.0 || r < dentro * 0.6 || k < -0.05 || k > p + 0.02) { discard; }
	float cola = clamp(k / max(p, 0.05), 0.0, 1.0);  // la punta va cargada; la cola, casi seca
	float n = texture(noise_tex, vec2(k * 0.55 + azar, r * 0.8)).r;
	float cerda = texture(noise_tex, vec2(k * 0.16 + azar, r * 4.6)).r;
	float grosor = mix(0.10, 1.0, smoothstep(0.0, 0.55, cola)) * (1.0 - smoothstep(0.93, 1.02, k));
	float medio = mix(0.90, (1.0 + dentro) * 0.5, 0.45);
	float d = abs(r - medio) / ((1.0 - dentro) * 0.5 * grosor + 0.001);
	float cuerpo = 1.0 - smoothstep(0.72, 1.0, d + (n - 0.5) * 0.7);
	float seco = smoothstep(0.30, 0.52, cerda + cola * 0.42 - seca * 0.75);
	float orilla = smoothstep(0.45, 0.95, d + (n - 0.5) * 0.7);
	float al = cuerpo * seco * (0.58 + 0.26 * orilla) * (1.0 - smoothstep(0.35, 1.0, seca));
	if (al < 0.01) { discard; }
	ALBEDO = mix(color * 1.18, color * 0.62, orilla * 0.7 + (0.5 - n) * 0.5);
	ALPHA = clamp(al, 0.0, 1.0);
}
