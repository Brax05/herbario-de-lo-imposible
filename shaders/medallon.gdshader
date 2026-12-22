// La cara de Malva en su ficha: un circulo de acuarela con aro de tinta; el pelo se sale por arriba (scripts/ficha_malva.gd)
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform sampler2D cara : source_color, filter_linear_mipmap, repeat_disable;
uniform sampler2D cara_antes : source_color, filter_linear_mipmap, repeat_disable;
uniform float cambia = 0.0;      // 1 = todavia la de antes
uniform vec4 marco = vec4(0.5, 0.60, 0.92, 0.0);   // donde va la cara: centro, ancho (en anchos del cuadro)
uniform float prop = 1.17;       // alto / ancho de la cara
uniform vec3 color : source_color = vec3(0.48, 0.31, 0.63);
uniform float herida = 0.0;
uniform float cansada = 0.0;

void fragment() {
	vec2 q = (UV - vec2(0.5, 0.56)) * 2.0;
	float a = atan(q.y, q.x);
	float n = texture(noise_tex, vec2(cos(a), sin(a)) * 0.13 + 0.4).r;
	float n2 = texture(noise_tex, UV * 0.45).r;
	float r = length(q) + (n - 0.5) * 0.06;
	const float R = 0.80;
	float dentro = 1.0 - smoothstep(R - 0.015, R + 0.015, r);
	// aguada de fondo: palida al centro, cargada en la orilla. Herida se va al rojo; cansada, al ocre
	vec3 pig = mix(mix(color, vec3(0.71, 0.33, 0.27), herida), vec3(0.78, 0.62, 0.38), cansada * (1.0 - herida));
	float carga = smoothstep(0.25, R, r + (n2 - 0.5) * 0.5);
	vec3 c = mix(vec3(0.973, 0.957, 0.925), pig, 0.16 + 0.34 * carga);
	float mancha = 1.0 - smoothstep(R + 0.02, R + 0.10, r + (n2 - 0.5) * 0.16 - q.x * 0.03 - q.y * 0.03);
	vec4 o = vec4(mix(vec3(0.973, 0.957, 0.925), pig, 0.36), mancha * 0.55);
	o = mix(o, vec4(c, 1.0), dentro);
	float g = 0.018 + 0.016 * smoothstep(-0.6, 0.9, q.x * 0.5 + q.y);
	float aro = (1.0 - smoothstep(g, g + 0.02, abs(r - R))) * smoothstep(0.24, 0.32, texture(noise_tex, vec2(a * 0.11, 0.2)).r);
	vec4 tinta = vec4(0.17, 0.14, 0.13, aro);
	// la cara: recortada por el aro abajo, libre arriba
	vec2 u = (UV - marco.xy) / vec2(marco.z, marco.z * prop) + 0.5;
	vec4 k = vec4(0.0);
	if (u.x > 0.0 && u.x < 1.0 && u.y > 0.0 && u.y < 1.0) {
		// la de antes se lava hasta el papel y recien ahi se pinta la nueva: nunca hay dos caras juntas
		k = cambia > 0.5 ? texture(cara_antes, u) : texture(cara, u);
		k.a *= smoothstep(0.0, 0.32, abs(cambia - 0.5));
	}
	k.a *= q.y < 0.10 ? 1.0 : dentro;
	k.rgb = mix(k.rgb, k.rgb * vec3(1.0, 0.80, 0.78), herida * 0.6);
	o = mix(o, tinta, tinta.a);
	o = vec4(mix(o.rgb * step(0.001, o.a), k.rgb, k.a), max(o.a, k.a));
	COLOR = vec4(o.rgb, o.a * COLOR.a);
}
