// Mapa de la isla en la agenda: lo explorado pintado, lo bloqueado solo a lapiz.
shader_type canvas_item;

uniform sampler2D color_tex : filter_linear;      // isla pintada
uniform sampler2D ink_tex : filter_linear;        // contorno y grilla a lapiz
uniform sampler2D land_tex : filter_linear;       // tierra
uniform sampler2D explored_tex : filter_linear;   // memoria de lo explorado, la isla entera
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec4 demo_rect = vec4(0.375, 0.6, 0.125, 0.2);   // zona actual (uv)
uniform vec2 vistos[32];        // lugares descubiertos (uv): se pinta a su alrededor
uniform int n_vistos = 0;
uniform float visto_r = 0.065;  // radio, en altos del mapa
uniform float todo = 0.0;       // 1 = la isla entera pintada (equipo)
uniform float acercar = 1.0;    // el punto de Malva no crece con el mapa
uniform vec2 dot_uv = vec2(0.43, 0.7);
uniform float reveal = 1.0;     // 0..1 mientras el mapa se pinta solo
uniform float zone_hl = 1.0;    // marco de la zona actual
uniform vec4 paper : source_color = vec4(0.961, 0.945, 0.910, 1.0);
uniform vec4 ink : source_color = vec4(0.169, 0.149, 0.133, 1.0);

float in_rect(vec2 uv, vec4 r) {
	vec2 a = step(r.xy, uv) * step(uv, r.xy + r.zw);
	return a.x * a.y;
}

void fragment() {
	vec2 uv = UV;
	float n1 = texture(noise_tex, uv * 3.0).r;
	float n2 = texture(noise_tex, uv * 11.0 + vec2(0.3, 0.7)).r;
	// que esta conocido
	float k = 0.0;
	k = smoothstep(0.15, 0.55, texture(explored_tex, uv).r + (n2 - 0.5) * 0.35);
	float cerca = 10.0;
	for (int i = 0; i < n_vistos; i++) {
		cerca = min(cerca, length((uv - vistos[i]) * vec2(1.6, 1.0)));
	}
	float visto = 1.0 - smoothstep(0.75, 1.15, cerca / visto_r + (n1 - 0.5) * 0.7 + (n2 - 0.5) * 0.4);
	visto = max(visto, todo);
	k = max(k, visto);
	// revelado animado: se pinta desde Malva hacia afuera
	float d = length((uv - dot_uv) * vec2(1.6, 1.0));
	float rr = reveal * 1.15 - 0.02;
	k *= smoothstep(rr, rr - 0.04, d + (n1 - 0.5) * 0.06);
	float land = texture(land_tex, uv).r;
	vec4 painted = texture(color_tex, uv);
	vec4 pencil = texture(ink_tex, uv);
	// papel con lapiz encima (siempre visible: muestra el tamaño de la isla)
	vec3 col = paper.rgb;
	// lo bloqueado de la tierra: niebla de papel algo mas oscuro
	col = mix(col, col * vec3(0.95, 0.94, 0.92), land * (1.0 - k) * 0.6);
	col = mix(col, pencil.rgb, pencil.a * (1.0 - k * 0.7));
	// lo conocido: acuarela con borde mojado
	float edge = smoothstep(0.25, 0.5, k) * (1.0 - smoothstep(0.5, 0.85, k));
	vec3 wet = painted.rgb * mix(vec3(1.0), vec3(0.78, 0.74, 0.72), edge * 0.8);
	col = mix(col, wet, smoothstep(0.2, 0.45, k));
	// marco a tinta discontinua de la zona actual
	vec2 ll = (uv - demo_rect.xy) / demo_rect.zw;
	vec2 px = demo_rect.zw / vec2(1.0, 1.0);
	float bx = min(min(ll.x, 1.0 - ll.x), min(ll.y, 1.0 - ll.y));
	float border = in_rect(uv, vec4(demo_rect.xy - 0.004, demo_rect.zw + 0.008)) * (1.0 - smoothstep(0.0, 0.03, abs(bx)));
	float dash = step(0.5, fract((uv.x + uv.y) * 60.0));
	col = mix(col, vec3(0.48, 0.31, 0.63), border * dash * zone_hl * 0.9);
	// punto de Malva
	float dd = length((uv - dot_uv) * vec2(1.6, 1.0));
	float pulse = (0.013 + 0.004 * sin(TIME * 4.0)) / acercar;
	col = mix(col, vec3(0.48, 0.31, 0.63), 1.0 - smoothstep(pulse * 0.6, pulse, dd));
	col = mix(col, vec3(0.48, 0.31, 0.63), (1.0 - smoothstep(0.0, 0.004 / acercar, abs(dd - pulse * 1.9))) * 0.6);
	float landsoft = smoothstep(0.0, 0.6, texture(land_tex, uv, 2.0).r);
	// el papel del mar no se dibuja: solo el agua pintada de la orilla
	float agua = smoothstep(0.03, 0.10, distance(painted.rgb, texture(color_tex, vec2(0.004)).rgb));
	float a = max(max(landsoft, pencil.a), max(smoothstep(0.2, 0.45, k) * max(landsoft, agua), border * dash * zone_hl));
	a = max(a, 1.0 - smoothstep(pulse * 1.6, pulse * 2.2, dd));
	COLOR = vec4(col, a * COLOR.a);
}
