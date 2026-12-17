// Plano pintado de la zona. Lo explorado aparece en acuarela; lo demas es papel con el sendero a lapiz.
// disco = 1: minimapa redondo con aro de tinta que sigue a Malva. disco = 0: la zona entera en la agenda.
shader_type canvas_item;

uniform sampler2D explorado : filter_linear;
uniform sampler2D plano : filter_linear_mipmap;      // rocas y plantas estampadas, 2 px por metro
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec2 centro = vec2(96.0);      // metros
uniform float radio = 45.0;            // metros que caben del centro al borde
#include "mundo.gdshaderinc"
uniform sampler2D regiones : filter_linear, repeat_disable;  // G: metros hasta el borde cerrado
uniform sampler2D tinte : filter_linear, repeat_disable;     // color de cada region
uniform sampler2D terreno : filter_linear, repeat_disable;   // costa, sendero y arena de la playa
uniform float disco = 1.0;
uniform vec3 papel : source_color = vec3(0.969, 0.953, 0.918);
uniform vec3 tinta : source_color = vec3(0.169, 0.145, 0.125);

// igual que path_center() en main.gd
float sendero(vec2 m) {
	float c = 96.0 + sin(m.y * 0.045) * 18.0 + sin(m.y * 0.13) * 4.0;
	float e = 0.81 * cos(m.y * 0.045) + 0.52 * cos(m.y * 0.13);
	return abs(m.x - c) / sqrt(1.0 + e * e);
}

void fragment() {
	vec2 q = (UV - 0.5) * 2.0;
	float r = length(q) * 1.13;            // deja lugar para el aro y la sombra
	float n = texture(noise_tex, UV * 1.3).r;
	float n2 = texture(noise_tex, UV * 5.0).r;
	float borde = 1.0 + (n - 0.5) * 0.10 + (n2 - 0.5) * 0.05;
	if (disco > 0.5 && r > 1.13) {
		discard;
	}
	vec2 m = centro + q * (disco > 0.5 ? 1.13 : 1.0) * radio;
	vec2 z = uv_mundo(m);
	float px = fwidth(m.x);                // metros por pixel
	float g1 = texture(noise_tex, m / 46.0).r;
	float g2 = texture(noise_tex, m / 13.0 + 0.4).r;
	float en = step(0.0, z.x) * step(z.x, 1.0) * step(0.0, z.y) * step(z.y, 1.0);
	vec3 ter = textureLod(terreno, clamp(z, 0.0, 1.0), 0.0).rgb;
	float reg = textureLod(regiones, clamp(z, 0.0, 1.0), 0.0).g;
	float cerrado = smoothstep(0.0, 1.0, (0.5 - reg) * 32.0 + (g2 - 0.5) * 3.0);
	vec4 tin = textureLod(tinte, clamp(z + (vec2(g2, g1) - 0.5) * 5.0 / MUNDO, 0.0, 1.0), 0.0);
	tin.rgb *= 1.25;
	float costa = (ter.r - 0.5) * 32.0 + (g2 - 0.5) * 1.6;
	float dt = ter.g * 8.0;
	float d = (m.x < 0.0 || m.x > 192.0 || m.y < 0.0 || m.y > 192.0 ? dt : min(mix(sendero(m), 8.0, smoothstep(184.0, 192.0, m.y)), dt)) + (g2 - 0.5) * 0.9;

	// papel: grilla de 16 m y sendero insinuado a lapiz
	vec3 col = papel * (0.975 + 0.05 * n2);
	vec2 gr = abs(fract(m / 16.0 + 0.5) - 0.5) * 16.0;
	col = mix(col, tinta, (1.0 - smoothstep(0.0, px * 1.2, min(gr.x, gr.y))) * 0.10);
	float guion = step(0.45, fract((m.x * 0.6 + m.y) / 5.0));
	col = mix(col, tinta, (1.0 - smoothstep(px * 0.5, px * 1.5, abs(d - 1.5))) * guion * 0.28 * en);
	// la costa tambien se ve a lapiz
	col = mix(col, tinta, (1.0 - smoothstep(px * 0.5, px * 1.6, abs(costa))) * 0.34 * en);
	float ar = smoothstep(0.47, 0.53, ter.b + (g2 - 0.5) * 0.5);
	float mar = 1.0 - smoothstep(-px * 0.5, px * 0.5, costa);

	// acuarela de lo explorado
	float e = en * texture(explorado, clamp(z, 0.0, 1.0)).r;
	float k = smoothstep(0.26, 0.40, e + (g2 - 0.5) * 0.30);
	if (k > 0.001) {
		vec3 p = vec3(0.845, 0.850, 0.640);
		p = mix(p, vec3(0.740, 0.775, 0.520), smoothstep(0.50, 0.54, g1));
		p = mix(p, vec3(0.640, 0.700, 0.470), smoothstep(0.60, 0.63, g1 * 0.75 + g2 * 0.25) * 0.8);
		p = mix(p, vec3(dot(p, vec3(0.34))) + 0.05, tin.a) * mix(vec3(1.0), tin.rgb * tin.rgb, 0.8);
		p = mix(p, p * vec3(0.72, 0.72, 0.70), cerrado * 0.8);
		vec3 arena = mix(vec3(0.945, 0.870, 0.690), vec3(0.905, 0.815, 0.620), smoothstep(0.52, 0.56, g1));
		arena = mix(arena, vec3(0.840, 0.750, 0.590), 1.0 - smoothstep(1.6, 1.6 + px, costa));
		p = mix(p, arena, ar);
		float cam = 1.0 - smoothstep(1.7, 1.7 + px, d);
		p = mix(p, mix(vec3(0.955, 0.895, 0.785), vec3(0.985, 0.945, 0.850), ar), cam);
		p = mix(p, tinta, (1.0 - smoothstep(px * 0.45, px * 1.25, abs(d - 1.7))) * smoothstep(0.30, 0.42, g2) * 0.85);
		vec3 agua = mix(vec3(0.560, 0.720, 0.800), vec3(0.420, 0.560, 0.740), smoothstep(5.0, 5.0 + px, -costa));
		agua = mix(agua, vec3(0.975, 0.975, 0.950), 1.0 - smoothstep(px * 0.8, px * 1.6, abs(costa + 1.4 + px)));
		p = mix(p, agua * tin.rgb, mar);
		p = mix(p, tinta, (1.0 - smoothstep(px * 0.6, px * 1.5, abs(costa))) * 0.85);
		vec4 s = texture(plano, clamp(z, 0.0, 1.0));
		p = mix(p, s.rgb / max(s.a, 0.001), s.a);
		float mojado = k * (1.0 - smoothstep(0.40, 0.62, e + (g2 - 0.5) * 0.30));
		p *= mix(vec3(1.0), vec3(0.80, 0.80, 0.72), mojado);
		col = mix(col, p, k);
	}
	// fuera de la zona: achurado a lapiz
	float ach = 1.0 - smoothstep(0.0, px * 1.3, abs(fract((m.x + m.y) / 7.0) - 0.5) * 7.0);
	col = mix(col, tinta, max(1.0 - en, cerrado * 0.5) * (0.05 + ach * 0.16));

	float a = 1.0;
	if (disco > 0.5) {
		float aa = fwidth(r) * 1.2;
		float aro = 1.0 - smoothstep(0.011, 0.011 + aa, abs(r - 0.925 + (n2 - 0.5) * 0.010));
		float aro2 = 1.0 - smoothstep(0.003, 0.003 + aa, abs(r - 0.885 + (n - 0.5) * 0.016));
		col = mix(col, papel, smoothstep(0.885, 0.885 + aa, r));
		col = mix(col, tinta, max(aro, aro2 * 0.6));
		float hoja = 1.0 - smoothstep(borde - aa, borde, r);
		float sombra = (1.0 - smoothstep(0.90, 1.12, length(q + vec2(-0.018, -0.030)) * 1.13)) * 0.40;
		a = hoja + sombra * (1.0 - hoja);
		col = mix(vec3(0.16, 0.12, 0.14), col, hoja / max(a, 0.001));
	} else {
		vec2 o = 0.5 - abs(UV - 0.5);
		a = smoothstep(0.0, 0.03, min(o.x, o.y) + (n2 - 0.5) * 0.030 + 0.004);
	}
	COLOR = vec4(col, a * COLOR.a);
}
