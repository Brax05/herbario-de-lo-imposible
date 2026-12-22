// La cinematica como un dibujo: primero la tinta, despues las aguadas; la linea tiembla como redibujada a mano,
// el papel granula y la lamina termina en una orilla irregular con salpicaduras.
shader_type canvas_item;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 papel : source_color = vec3(0.961, 0.945, 0.910);
uniform float tinta_p = 1.0;      // cuanto se dibujo a tinta
uniform float color_p = 1.0;      // cuanto se pinto
uniform float vineta = 1.0;       // 0 = hasta el borde de la pantalla
uniform float tiembla = 1.0;
uniform vec2 centro = vec2(0.5);  // desde donde se extiende la aguada

float ruido(vec2 p) { return texture(noise_tex, p).r; }
float luz(vec3 c) { return dot(c, vec3(0.30, 0.59, 0.11)); }

void fragment() {
	vec2 px = TEXTURE_PIXEL_SIZE;
	float asp = px.y / px.x;
	vec2 q = UV * vec2(asp, 1.0);
	float paso = floor(TIME * 6.5);                       // redibujado 6 o 7 veces por segundo
	vec2 azar = vec2(fract(paso * 0.377), fract(paso * 0.713));
	vec2 t = vec2(ruido(q * 1.7 + azar), ruido(q * 1.7 + azar.yx + 0.5)) - 0.5;
	vec2 uv = UV + t * px * 5.0 * tiembla;
	vec3 c = texture(TEXTURE, uv).rgb;
	vec3 b = vec3(0.0);
	for (int i = 0; i < 8; i++) {
		float a = float(i) * 0.785398;
		b += texture(TEXTURE, uv + vec2(cos(a), sin(a)) * px * 4.5).rgb;
	}
	b /= 8.0;
	float tinta = smoothstep(0.05, 0.22, luz(b) - luz(c));
	float n = ruido(q * 0.62);
	float n2 = ruido(q * 2.3 + 0.3);
	float grano = 0.5 + (ruido(mat2(vec2(0.80, 0.60), vec2(-0.60, 0.80)) * q * 5.3) - 0.5) * 0.6 + (ruido(mat2(vec2(0.45, -0.89), vec2(0.89, 0.45)) * q * 11.7) - 0.5) * 0.4;
	// la aguada: el pigmento se junta en los bordes y en los huecos del papel
	float junta = smoothstep(0.02, 0.16, length(c - b)) * (1.0 - tinta);
	vec3 agua = c * (1.0 - junta * 0.10);
	agua *= 0.95 + 0.10 * grano;
	agua = mix(agua, papel, smoothstep(0.62, 0.95, n2) * 0.16);
	// se pinta de a manchas desde el centro
	float d = length((UV - centro) * vec2(asp, 1.0)) * 0.52;
	float cae = d + (n - 0.5) * 0.75 + (n2 - 0.5) * 0.18;
	float va = mix(-0.55, 1.65, color_p);
	float moja = smoothstep(0.0, 0.10, va - cae);
	float filo = moja * (1.0 - smoothstep(0.06, 0.20, va - cae));
	float raya = smoothstep(0.0, 0.05, mix(-0.4, 1.5, tinta_p) - (UV.x * 0.55 + (n - 0.5) * 0.7 + UV.y * 0.25));
	vec3 lapiz = mix(papel * (0.985 + 0.03 * grano), vec3(0.17, 0.15, 0.13), tinta * raya * 0.85);
	vec3 r = mix(lapiz, agua * (1.0 - filo * 0.22), moja);
	// la orilla de la lamina, en la pantalla
	if (vineta > 0.001) {
		vec2 pant = SCREEN_UV;
		vec2 m = min(pant, 1.0 - pant) * vec2(asp, 1.0);
		float hondo = min(m.x, m.y);
		float esq = length(max(vec2(0.13) - m, 0.0));       // esquinas redondeadas
		float lim = 0.030 + 0.085 * (n - 0.25) + 0.05 * (n2 - 0.5) + esq * 0.35;
		float dentro = smoothstep(0.0, 0.012, hondo - lim * vineta);
		float borde = dentro * (1.0 - smoothstep(0.004, 0.030, hondo - lim * vineta));
		float gota = smoothstep(0.735, 0.75, ruido(q * 2.9 + 0.71)) * smoothstep(-0.05, -0.01, hondo - lim * vineta);
		vec3 fuera = mix(papel * (0.985 + 0.03 * grano), agua, gota * moja * 0.8);
		r = mix(fuera, r * (1.0 - borde * 0.20 * moja), dentro);
	}
	COLOR = vec4(r, 1.0);
}
