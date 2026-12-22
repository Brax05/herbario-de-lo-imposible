// Una barra que es una pincelada: contorno a tinta que tiembla, pigmento cargado en la punta y papel rayado a lapiz donde ya se gasto.
// La vida y el aliento de Malva (scripts/ficha_malva.gd). El dibujo entero sale de aqui: no usa imagenes.
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec2 medida = vec2(240.0, 34.0);   // px
uniform vec3 color : source_color = vec3(0.48, 0.31, 0.63);
uniform float nivel = 1.0;
uniform float antes = 1.0;       // lo que habia: queda la mancha palida y se va secando
uniform float partes = 0.0;      // marcas de tinta, una por golpe que aguanta
uniform float alerta = 0.0;
uniform float destello = 0.0;    // se ilumina al recibir o al curarse
uniform float linea = 1.7;       // grosor de la tinta
uniform float azar = 0.0;

float ruido(vec2 q) { return texture(noise_tex, q + azar).r; }

void fragment() {
	const float M = 7.0;
	vec2 q = UV * medida - M;
	vec2 t = medida - 2.0 * M;
	// caja a mano alzada: los lados tiemblan y los extremos se cierran inclinados
	float arriba = (ruido(vec2(q.x * 0.0042, 0.11)) - 0.5) * 6.0;
	float abajo = t.y + (ruido(vec2(q.x * 0.0046, 0.63)) - 0.5) * 6.0;
	float izq = (ruido(vec2(0.21, q.y * 0.011)) - 0.5) * 5.0 - q.y * 0.10;
	float der = t.x + (ruido(vec2(0.77, q.y * 0.011)) - 0.5) * 5.0 - q.y * 0.22;
	vec2 e = vec2(min(q.x - izq, der - q.x), min(q.y - arriba, abajo - q.y));
	const float R = 6.0;
	float d = min(min(e.x, e.y), R - length(max(vec2(R) - e, 0.0)));     // > 0 adentro
	float x = (q.x - izq) / max(der - izq, 1.0);
	// papel, con el lapiz de lo que falta
	float lleva = smoothstep(-0.8, 0.8, d);
	vec3 papel = mix(vec3(0.973, 0.957, 0.925), vec3(0.93, 0.66, 0.56), alerta * (0.45 + 0.35 * sin(TIME * 5.0)));
	float raya = smoothstep(0.80, 1.0, sin((q.x + q.y * 0.8) * 0.85 + ruido(q * 0.006) * 5.0));
	vec3 c = mix(papel, vec3(0.45, 0.41, 0.38), raya * 0.20);
	float al = lleva * 0.96;
	// el pigmento no calza justo con la linea: se corre un poco abajo y a la derecha
	vec2 z = vec2(min(q.x - izq + 1.0, der - q.x + 1.5), min(q.y - arriba - 1.0, abajo - q.y + 2.2));
	float dz = min(min(z.x, z.y), R - length(max(vec2(R) - z, 0.0)));
	float cerda = ruido(vec2(q.x * 0.0012, q.y * 0.036));
	float n = ruido(q * vec2(0.0055, 0.010));
	float borde = (cerda - 0.5) * 13.0 / t.x + sin(TIME * 1.3 + q.y * 0.35) * 0.7 / t.x;
	float aqui = nivel >= 0.995 ? 2.0 : nivel + borde * step(0.004, nivel);
	float palido = (1.0 - smoothstep(antes - 0.01, antes + 0.01, x - borde)) * smoothstep(-0.8, 0.8, dz);
	c = mix(c, mix(papel, color, 0.42), palido);
	al = max(al, palido * 0.85);
	float lleno = (1.0 - smoothstep(aqui - 1.2 / t.x, aqui + 1.2 / t.x, x)) * smoothstep(-0.8, 0.8, dz);
	// aguada: mas cargada en la orilla y en la punta, con brillo de papel arriba
	float falta = (aqui - x) * t.x;
	float orilla = clamp((1.0 - smoothstep(0.0, 4.0, dz)) * 0.55 + (nivel < 0.995 ? 1.0 - smoothstep(0.0, 7.0, falta) : 0.0) * 0.8, 0.0, 1.0);
	vec3 pig = mix(mix(color, papel, 0.26), color * 0.86, smoothstep(0.34, 0.62, n));
	pig *= 0.95 + 0.10 * cerda;
	pig = mix(pig, color * 0.58, orilla * 0.75);
	float seco = smoothstep(0.60, 0.74, ruido(vec2(q.x * 0.0022, q.y * 0.055) + 0.37)) * (1.0 - smoothstep(0.10, 0.42, q.y / t.y));
	pig = mix(pig, vec3(0.97, 0.95, 0.94), seco * 0.55);
	c = mix(c, pig, lleno);
	al = max(al, lleno);
	c = mix(c, vec3(1.0), destello * 0.6 * max(lleno, palido));
	// marcas: un trazo corto por cada golpe que aguanta
	if (partes > 1.5) {
		float k = x * partes;
		float px = abs(k - round(k)) * t.x / partes + (ruido(vec2(q.y * 0.02, round(k) * 0.17)) - 0.5) * 2.0;
		float marca = (1.0 - smoothstep(0.5, 1.6, px)) * step(0.5, k) * step(k, partes - 0.5) * smoothstep(0.52, 0.62, q.y / t.y);
		c = mix(c, vec3(0.17, 0.14, 0.13), marca * 0.75);
	}
	// tinta: mas gruesa abajo, y se corta en algun punto
	float g = linea * (0.75 + 0.55 * smoothstep(0.2, 0.9, q.y / t.y)) * (0.7 + 0.6 * ruido(q * 0.013));
	float corta = smoothstep(0.20, 0.27, ruido(vec2(q.x * 0.0021 + 0.13, 0.31 + step(t.y * 0.5, q.y) * 0.4)));
	float tinta = (1.0 - smoothstep(g * 0.5, g * 0.5 + 1.1, abs(d))) * corta;
	c = mix(c, vec3(0.17, 0.14, 0.13), tinta);
	COLOR = vec4(c, max(al, tinta) * COLOR.a);
}
