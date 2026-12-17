// Gota de acuarela reventada en la pantalla: pigmento transparente que se junta en la orilla,
// con grano de papel y chorros que bajan despacio.
// El cuadro mide 2 x 3.2 unidades; el centro de la mancha esta a 1 unidad de arriba.
shader_type canvas_item;

uniform sampler2D forma : filter_linear, repeat_disable;   // distancia al borde, ver gen_salpicaduras.py
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec4 pintura : source_color = vec4(0.48, 0.31, 0.63, 1.0);
uniform vec4 oscuro : source_color = vec4(0.30, 0.17, 0.46, 1.0);
uniform vec4 chorros[4];        // x, largo, grosor, demora
uniform float baja = 0.0;       // 0..1 cuanto han bajado
uniform float seca = 0.0;       // 0..1 se destine hasta desaparecer
uniform float giro = 0.0;
uniform float fuerza = 1.0;     // cuanto pigmento lleva
uniform vec2 azar = vec2(0.0);

float junta(float a, float b, float k) {
	float h = clamp(0.5 + 0.5 * (b - a) / k, 0.0, 1.0);
	return mix(b, a, h) - k * h * (1.0 - h);
}

float dist(vec2 p) {
	float c = cos(giro), s = sin(giro);
	vec2 q = mat2(vec2(c, s), vec2(-s, c)) * p;
	float fuera = max(length(q) - 0.96, 0.0);
	float d = (0.5 - texture(forma, clamp(q * 0.5 + 0.5, 0.0, 1.0)).r) * 0.5 + fuera;
	for (int i = 0; i < 4; i++) {
		vec4 h = chorros[i];
		float l = h.y * smoothstep(h.w, 1.0, baja);
		if (l > 0.01) {
			vec2 v = p - vec2(h.x, 0.1);
			float k = clamp(v.y / l, 0.0, 1.0);
			float cuerpo = length(v - vec2(0.0, k * l)) - h.z * mix(1.5, 0.55, smoothstep(0.0, 0.6, k));
			vec2 g = v - vec2(0.0, l);
			g.y *= g.y < 0.0 ? 0.62 : 1.0;     // gota alargada hacia arriba
			d = junta(d, junta(cuerpo, length(g) - h.z * 1.2, 0.04), 0.07);
		}
	}
	return d;
}

void fragment() {
	vec2 p = vec2(UV.x * 2.0 - 1.0, UV.y * 3.2 - 1.0);
	float n = texture(noise_tex, p * 0.30 + azar).r;
	float n2 = texture(noise_tex, p * 1.1 + azar.yx).r;
	float d = dist(p) + (n2 - 0.5) * 0.035;
	float aa = fwidth(p.x) * 1.5;
	if (d > aa) {
		discard;
	}
	float dentro = smoothstep(aa, -aa, d);
	float orilla = smoothstep(-0.050, -0.006, d);          // el pigmento se junta en el borde
	float charco = smoothstep(0.35, 0.70, n + p.y * 0.10); // zonas mas y menos cargadas
	float carga = 0.26 + 0.17 * charco + 0.07 * (n2 - 0.5) + 0.30 * orilla;
	// al secarse se aclara primero el centro y queda un rato la orilla, como en el papel
	carga *= fuerza * (1.0 - smoothstep(0.0, 0.75 + 0.25 * orilla, seca));
	COLOR = vec4(mix(pintura.rgb, oscuro.rgb, orilla * 0.55 + charco * 0.15), carga * dentro * COLOR.a);
}
