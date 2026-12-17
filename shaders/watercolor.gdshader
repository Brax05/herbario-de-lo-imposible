// Acuarela + tinta para el suelo y los objetos 3D (troncos, rocas, ruinas).
// Lee dos mascaras del mapa: color_mask (color actual, se destine) y explored_mask (memoria).
shader_type spatial;
render_mode unshaded, cull_back;
#include "luz.gdshaderinc"

uniform sampler2D color_mask : filter_linear, repeat_enable;
uniform sampler2D explored_mask : filter_linear, repeat_disable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
#include "mundo.gdshaderinc"
uniform vec4 base_color : source_color = vec4(0.54, 0.60, 0.36, 1.0);
uniform vec4 paper : source_color = vec4(0.961, 0.945, 0.910, 1.0);
uniform vec4 ink : source_color = vec4(0.17, 0.13, 0.11, 1.0);
uniform float always_color = 0.0;
uniform float is_ground = 0.0;
// Texturas pintadas a mano (opcionales: arte/suelo.png y arte/sendero.png, que se repiten)
uniform sampler2D suelo_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform sampler2D sendero_tex : source_color, filter_linear_mipmap, repeat_enable;
uniform float use_suelo = 0.0;
uniform float use_sendero = 0.0;
// Playa: R metros hasta la costa, G metros hasta el sendero, B arena (tools/gen_terreno.py)
uniform sampler2D terreno : filter_linear, repeat_disable;
// el color de cada region: RGB tinte (1 = 1.25), A cuanto se apaga el verde (tools/gen_terreno.py)
uniform sampler2D tinte : filter_linear, repeat_disable;
uniform float tile_m = 8.0;       // metros que cubre cada repeticion
uniform vec3 sun_dir = vec3(-0.45, 0.8, 0.35);

varying vec3 wpos;
varying vec3 wnorm;
varying float v_nube;    // sombra de nube: muy suave, basta calcularla por vertice

float path_center(float z) {
	return 96.0 + sin(z * 0.045) * 18.0 + sin(z * 0.13) * 4.0;
}

// Color del papel tenido por un pigmento (modelo de transmitancia)
vec3 glaze(vec3 under, vec3 pig, float amount) {
	return under * pow(pig, vec3(amount));
}

// Transmitancia de una capa: 1 donde no llega (x < 0), "pig" donde cubre, y mas cargada en la orilla
vec3 capa(float x, vec3 pig) {
	float a = clamp(x * 83.0 + 0.5, 0.0, 1.0);
	float junta = a * clamp(1.0 - x * 28.0, 0.0, 1.0);
	return mix(vec3(1.0), pig * mix(vec3(1.0), pig, junta * 0.55), a);
}

uniform float irregular = 0.0;   // deforma la malla (rocas)

void vertex() {
	if (irregular > 0.0) {
		vec3 o = NODE_POSITION_WORLD;
		float b = textureLod(noise_tex, VERTEX.xz * 0.22 + o.xz * 0.37 + VERTEX.y * 0.1, 0.0).r - 0.5;
		VERTEX += NORMAL * b * irregular;
		VERTEX.x *= 1.0 + 0.25 * sin(o.x * 5.0);
	}
	wpos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wnorm = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	v_nube = smoothstep(0.5, 0.72, textureLod(noise_tex, wpos.xz * 0.009 + TIME * vec2(0.010, 0.004), 0.0).r) * is_ground;
}

void fragment() {
	vec2 muv = uv_mundo(wpos.xz);
	// Papel en blanco: nada que pintar (ahorra casi todo el costo del suelo no explorado)
	float cm0 = textureLod(color_mask, uv_color(wpos.xz), 0.0).r;
	float em0 = textureLod(explored_mask, muv, 0.0).r;
	if (cm0 + em0 + always_color < 0.004) {
		ALBEDO = paper.rgb;
	} else {
	float n1 = texture(noise_tex, wpos.xz * 0.035 + wpos.y * 0.02).r;
	float n2 = texture(noise_tex, wpos.xz * 0.21 + vec2(0.37, 0.11) + wpos.y * 0.15).r;
	float cm = max(cm0, always_color);
	float em = max(em0, always_color);

	// borde de pincelada: definido, no neblinoso
	float wc = smoothstep(0.34, 0.45, cm + (n1 - 0.5) * 0.40 + (n2 - 0.5) * 0.16);
	float wet = smoothstep(0.05, 0.4, wc) * (1.0 - smoothstep(0.4, 0.9, wc));
	float light = clamp(dot(normalize(wnorm), normalize(sun_dir)), 0.0, 1.0);
	vec3 pig = base_color.rgb;
	float line = 0.0;
	float amount = mix(1.6, 0.55, light * light);
	float path_v = 0.0;
	float playa_v = 0.0;      // 1 en arena y mar: ahi no hay copas que den sombra
	vec3 plano = vec3(1.0);

	if (is_ground > 0.5) {
		float n4 = texture(noise_tex, wpos.xz * 0.052 + vec2(0.19, 0.63)).r;
		float fino = (n2 - 0.5) * 0.16;
		// Sendero: distancia real al eje (corrige la pendiente de la curva) con orilla irregular.
		// Contorno, tierra y piedritas se calculan solo cerca de el.
		float eje = 0.81 * cos(wpos.z * 0.045) + 0.52 * cos(wpos.z * 0.13);
		float pd = abs(wpos.x - path_center(wpos.z)) / sqrt(1.0 + eje * eje);
		vec3 ter = textureLod(terreno, muv, 0.0).rgb;
		// el primer bosque sigue la curva exacta; lo demas, la imagen
		bool lejos = wpos.x < 0.0 || wpos.x > 192.0 || wpos.z < 0.0 || wpos.z > 192.0;
		pd = lejos ? ter.g * 8.0 : min(mix(pd, 8.0, smoothstep(184.0, 192.0, wpos.z)), ter.g * 8.0);
		vec4 tin = vec4(1.0, 1.0, 1.0, 0.0);
		if (lejos) {
			// el borde entre dos regiones es de pincel: ondula y corta limpio entre un metro y otro
			vec2 q = wpos.xz + vec2(n4 - 0.5, n1 - 0.5) * 5.0 + vec2(n2 - 0.5, 0.5 - n2) * 1.6 - 0.5;
			vec2 f = fract(q);
			tin = textureLod(tinte, uv_mundo(floor(q) + smoothstep(0.32, 0.68, f) + 0.5), 0.0);
			tin.rgb *= 1.25;
		}
		float costa = (ter.r - 0.5) * 32.0;
		float orilla = pd - 1.15 - (n4 - 0.5) * 1.5 - (n2 - 0.5) * 0.8;     // < 0 = sendero
		float path = 0.0;
		if (orilla < 0.6) {
			float n5 = textureLod(noise_tex, wpos.xz * 0.55 + vec2(0.4, 0.9), 0.0).r;
			orilla -= (n5 - 0.5) * 0.22;
			path = smoothstep(0.02, -0.02, orilla);
			// Contorno a tinta: fino, del mismo grosor en pantalla, cortado a ratos
			float px = abs(orilla) / max(length(vec2(dFdx(orilla), dFdy(orilla))), 0.0001) * 1080.0 / VIEWPORT_SIZE.y;
			if (px < 2.3) {
				float corte = smoothstep(0.36, 0.42, textureLod(noise_tex, wpos.xz * 0.13 + 0.5, 0.0).r);
				line = (1.0 - smoothstep(1.1, 2.3, px)) * corte * 0.95;
			}
			// Piedritas: ovalos a tinta, sueltos
			if (orilla < -0.3) {
				vec2 celda = floor(wpos.xz / 1.1);
				vec2 az = fract(sin(vec2(dot(celda, vec2(127.1, 311.7)), dot(celda, vec2(269.5, 183.3)))) * 43758.5453);
				if (az.x < 0.16) {
					vec2 q = (fract(wpos.xz / 1.1) - 0.5 - (az.yx - 0.5) * 0.3) * 1.1;
					float rr = length(q * vec2(1.0, 1.35)) - (0.07 + az.y * 0.10) - (n5 - 0.5) * 0.05;
					line = max(line, (1.0 - smoothstep(0.008, 0.022, abs(rr))) * smoothstep(0.35, 0.45, n5 + az.y * 0.3) * 0.85);
				}
			}
		}
		path_v = path;
		vec3 grass = vec3(0.950, 0.935, 0.840);
		vec3 dirt = vec3(0.965, 0.935, 0.865);
		// Aguadas planas, una capa sobre otra: cada una con su borde definido y pigmento juntado en la orilla.
		// Colores medidos en diseno/escena-camara-alta.jpg
		// "ar" es la arena de la playa: donde cubre del todo, ni el pasto ni la tierra se calculan
		float ar = ter.b > 0.02 ? smoothstep(0.485, 0.515, ter.b + (n4 - 0.5) * 0.45 + (n2 - 0.5) * 0.22 - path * 0.04) : 0.0;
		if (path < 0.99 && ar < 0.99) {
			float n3 = textureLod(noise_tex, wpos.xz * 0.017 + vec2(0.71, 0.29), 0.0).r;
			grass *= capa(n1 + fino - 0.36, vec3(0.960, 0.950, 0.885));
			grass *= capa(n4 + fino - 0.50, vec3(0.955, 0.960, 0.900));
			grass *= capa(n3 + fino * 1.3 - 0.60, vec3(0.925, 0.950, 0.890));
			grass *= capa(n1 * 0.5 + n4 * 0.5 + fino - 0.60, vec3(0.930, 0.915, 0.830));
			grass *= capa(n3 * 0.45 + (1.0 - n4) * 0.55 + fino - 0.72, vec3(0.955, 0.890, 0.790));   // ocre
			if (orilla < 1.4) { grass *= capa(0.62 + (n2 - 0.5) * 1.4 - orilla, vec3(0.955, 0.950, 0.860)); }   // mas cargado junto al sendero
			if (lejos) {
				grass = mix(grass, vec3(dot(grass, vec3(0.34))) + 0.02, tin.a) * tin.rgb;
				playa_v = clamp(max((tin.r - tin.b) * 2.4, tin.a * 1.25), 0.0, 1.0);       // pradera, sal, montes y crater: sin copas
			}
			if (use_suelo > 0.5) { grass = mix(grass, texture(suelo_tex, wpos.xz / tile_m).rgb, 0.9); }
		}
		if (path > 0.01 && ar < 0.99) {
			dirt *= capa(n2 * 0.6 + n1 * 0.4 - 0.47, vec3(0.960, 0.930, 0.880));
			dirt *= capa(n4 * 0.5 + n2 * 0.5 - 0.56, vec3(0.935, 0.905, 0.850));
			if (use_sendero > 0.5) { dirt = mix(dirt, texture(sendero_tex, wpos.xz / (tile_m * 0.5)).rgb, 0.9); }
		}
		dirt *= mix(vec3(1.0), min(tin.rgb, vec3(1.0)), 0.4 * (1.0 - smoothstep(0.87, 0.90, min(tin.r, tin.g))));     // pradera y sal: sendero claro
		plano = mix(grass, dirt, path);
		if (ter.b > 0.02 || costa < 3.0) {
			// Arena: aguadas ocres que entran en manchones al pasto
			if (ar > 0.0) {
				vec3 sand = vec3(0.972, 0.932, 0.828);
				sand *= capa(n1 + fino - 0.44, vec3(0.968, 0.940, 0.880));
				sand *= capa(n4 * 0.6 + n2 * 0.4 - 0.54, vec3(0.955, 0.915, 0.840));
				sand *= mix(vec3(1.0), vec3(0.945, 0.915, 0.865), path);          // sendero pisado
				sand *= capa(2.6 - costa * 1.0 + (n4 - 0.5) * 2.2, vec3(0.900, 0.865, 0.800));   // arena mojada
				sand *= capa(0.9 - costa * 1.0 + (n2 - 0.5) * 1.2, vec3(0.905, 0.895, 0.870));
				// granitos a tinta
				vec2 gc = floor(wpos.xz / 0.55);
				vec2 gz = fract(sin(vec2(dot(gc, vec2(127.1, 311.7)), dot(gc, vec2(269.5, 183.3)))) * 43758.5453);
				if (gz.x < 0.10) {
					float gr = length((fract(wpos.xz / 0.55) - 0.25 - gz * 0.5) * 0.55);
					line = max(line, (1.0 - smoothstep(0.018, 0.034, gr)) * 0.45);
				}
				plano = mix(plano, sand, ar);
				playa_v = max(playa_v, ar);
			}
			if (costa < 3.0) {
				// Mar: la orilla respira despacio
				float ola = sin(TIME * 0.55 + wpos.x * 0.06) * 0.45;
				float hondo = -costa + (n4 - 0.5) * 2.0 + (n2 - 0.5) * 0.7 + ola;      // metros mar adentro
				float agua = smoothstep(-0.03, 0.03, hondo);
				if (agua > 0.0) {
					vec3 mar = vec3(0.800, 0.905, 0.890);
					mar *= capa((hondo - 2.2) * 0.2, vec3(0.830, 0.915, 0.945));
					mar *= capa((hondo - 5.5 + (n1 - 0.5) * 4.0) * 0.12, vec3(0.800, 0.880, 0.945));
					mar *= capa((hondo - 10.0 + (n1 - 0.5) * 6.0) * 0.08, vec3(0.790, 0.855, 0.935));
					mar *= capa(n2 * 0.5 + n4 * 0.5 - 0.55, vec3(0.930, 0.960, 0.985));
					// espuma: papel blanco junto a la orilla y una segunda linea que va y viene
					float f1 = 1.0 - smoothstep(0.30, 0.36, hondo + (n2 - 0.5) * 0.5);
					float f2 = 1.0 - smoothstep(0.09, 0.13, abs(hondo - 1.7 - sin(TIME * 0.4 + wpos.x * 0.045) * 0.5 + (n2 - 0.5) * 1.1));
					f2 *= smoothstep(0.42, 0.50, n1);
					mar = mix(mar, vec3(0.985, 0.985, 0.965), max(f1, f2 * 0.9));
					// olitas a tinta, sueltas
					vec2 oc = wpos.xz / vec2(3.4, 1.5) + vec2(sin(TIME * 0.25) * 0.10, 0.0);
					vec2 oz = fract(sin(vec2(dot(floor(oc), vec2(127.1, 311.7)), dot(floor(oc), vec2(269.5, 183.3)))) * 43758.5453);
					float tl = 0.0;
					if (oz.x < 0.30 && hondo > 2.6) {
						vec2 w = fract(oc) - 0.5 - (oz.yx - 0.5) * vec2(0.3, 0.4);
						float arco = abs(w.y * 1.5 + 0.13 * abs(sin(w.x * 12.0)) - 0.06);
						tl = (1.0 - smoothstep(0.018, 0.040, arco)) * (1.0 - smoothstep(0.20, 0.27, abs(w.x))) * 0.55;
					}
					plano = mix(plano, mar * tin.rgb, agua);
					line = mix(line, tl, agua);
					path *= 1.0 - agua;
				}
				// contorno de la orilla, cortado a ratos
				float ph = abs(hondo) / max(length(vec2(dFdx(hondo), dFdy(hondo))), 0.0001) * 1080.0 / VIEWPORT_SIZE.y;
				line = max(line, (1.0 - smoothstep(0.9, 2.1, ph)) * smoothstep(0.38, 0.46, textureLod(noise_tex, wpos.xz * 0.11 + 0.3, 0.0).r) * 0.8);
				playa_v = max(playa_v, agua);
			}
		}
	} else {
		// Achurado tembloroso en el lado en sombra, cruzado donde es mas oscuro
		float wob = (n2 - 0.5) * 0.35;
		float h1 = smoothstep(0.82, 0.9, fract((wpos.x + wpos.y * 0.7 + wpos.z * 0.3) * 4.2 + wob));
		float h2 = smoothstep(0.84, 0.92, fract((wpos.x - wpos.y * 0.6 + wpos.z * 0.8) * 4.2 - wob));
		float sh = 1.0 - light;
		line = h1 * smoothstep(0.5, 0.85, sh) * 0.55 + h2 * smoothstep(0.75, 0.95, sh) * 0.45;
		// Musgo: un manchon verde encima (colores grises), con la piedra a la vista alrededor
		vec3 b = base_color.rgb;
		float grey = 1.0 - smoothstep(0.1, 0.18, max(b.r, max(b.g, b.b)) - min(b.r, min(b.g, b.b)));
		vec3 wn = normalize(wnorm);
		float up = smoothstep(0.80, 0.84, wn.y - wn.x * 0.30 - wn.z * 0.10 + (n2 - 0.5) * 0.16);
		float moss = grey * up;
		float tb = smoothstep(0.45, 0.6, textureLod(noise_tex, wpos.xz * 1.1, 0.0).r);
		pig = mix(pig, mix(vec3(0.50, 0.55, 0.27), vec3(0.64, 0.66, 0.36), tb), moss);
		amount = mix(amount + grey * 0.45 * (1.0 - smoothstep(0.35, 0.5, light)), 1.35, moss);
		line *= 1.0 - moss;
	}

	// Pigmento disparejo y granulado
	amount *= 0.8 + (n2 - 0.5) * 0.5;
	amount += wet * 0.5;
	vec3 wash = glaze(paper.rgb, pig, amount);
	if (is_ground > 0.5) { wash = plano * (1.0 + (n2 - 0.5) * 0.05) * (1.0 - wet * 0.06); pig = plano * 0.8; }
	vec3 base = mix(paper.rgb, glaze(paper.rgb, pig, 0.18), em);
	vec3 col = mix(base, wash, wc);
	col = mix(col, ink.rgb, clamp(line, 0.0, 1.0) * smoothstep(0.25, 0.6, em + (n1 - 0.5) * 0.3) * 0.85);
	// Sombra de copas: mas oscura y fresca, con manchas de sol que se mueven como hojas
	if (is_ground > 0.5) {
		float ve = max(wc, em * 0.4) * (1.0 - playa_v * 0.85);
		float canopy = copa_en(noise_tex, wpos.xz + (n2 - 0.5) * 1.6) * ve;
		float fleck = 0.0;
		if (canopy > 0.02) {
			vec2 leaf = vec2(sin(TIME * 0.9 + wpos.z * 0.2), cos(TIME * 0.7 + wpos.x * 0.2)) * 0.035;
			float f1 = textureLod(noise_tex, wpos.xz * 0.75 + leaf + vec2(0.31, 0.77), 0.0).r;
			fleck = smoothstep(0.66, 0.74, f1 + (n2 - 0.5) * 0.2) * canopy;
		}
		vec3 tono = mix(vec3(0.78, 0.86, 0.80), vec3(0.86, 0.85, 0.83), path_v);   // en la tierra, sombra neutra
		col *= mix(vec3(1.0), tono, canopy * 0.45 * (1.0 - fleck * 0.6));
		// sol directo: un velo calido
		col *= mix(vec3(1.0), vec3(1.02, 1.01, 0.98), (1.0 - canopy) * wc);
	}
	// Sombras de nubes que pasan despacio
	col *= mix(vec3(1.0), vec3(0.84, 0.88, 0.93), v_nube * max(wc, em * 0.5) * 0.3);
	ALBEDO = col;
	}
}
