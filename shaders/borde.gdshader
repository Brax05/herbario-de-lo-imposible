// Acabado de acuarela de toda la pantalla: grano del papel, pigmento disparejo, bordes frios con forma
// de pincelada y salpicaduras. No cambia con el tiempo, asi que se dibuja UNA vez en una textura
// (main.gd, _make_ui) y en cada cuadro solo cuesta una lectura. Sale en alfa premultiplicado.
shader_type canvas_item;
render_mode unshaded, blend_disabled;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform sampler2D paper_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D splat_tex : filter_linear;
uniform vec3 paper = vec3(0.961, 0.945, 0.910);
uniform sampler2D manchas_tex : filter_linear;   // textures/borde_manchas.png: R papel, G aguada palida, B azul
uniform vec3 frio = vec3(0.30, 0.43, 0.49);   // azul verdoso de las esquinas
uniform float filtro = 1.0;                   // opcion "filtro de acuarela"
uniform float aspecto = 1.778;

vec4 sobre(vec4 abajo, vec3 rgb, float a) {
	return vec4(rgb * a, a) + abajo * (1.0 - a);
}

void fragment() {
	vec2 uv = UV;
	vec2 q = uv * vec2(aspecto / 1.778, 1.0);
	float n2 = texture(noise_tex, q * vec2(9.0, 5.0) + 0.3).r;
	float n4 = texture(noise_tex, q * vec2(1.3, 0.75) + 0.77).r;
	vec4 o = vec4(0.0);
	// pigmento disparejo: zonas lavadas y zonas cargadas
	float turb = (n4 - 0.5) * 0.24 + (n2 - 0.5) * 0.10;
	o = sobre(o, paper, clamp(-turb, 0.0, 0.2) * 0.25 * filtro);
	o = sobre(o, vec3(0.30, 0.28, 0.20), clamp(turb, 0.0, 0.2) * 0.30 * filtro);
	// grano del papel
	float g = (texture(paper_tex, q * vec2(2.5, 1.4)).r - 0.86) / 0.1;
	o = sobre(o, vec3(0.25, 0.20, 0.15), clamp(-g, 0.0, 1.0) * 0.075 * filtro);
	o = sobre(o, vec3(1.0), clamp(g, 0.0, 1.0) * 0.05 * filtro);
	// orilla hecha de toques redondos de pincel, en capas que se aclaran hacia el papel (tools/gen_manchas.py)
	vec3 m = texture(manchas_tex, uv).rgb;
	o = sobre(o, paper, m.g * 0.55);
	o = sobre(o, frio, m.b * 0.38);
	o = sobre(o, paper, smoothstep(0.35, 0.65, m.r));
	vec4 s = texture(splat_tex, uv);
	// sin gotas donde va la ficha de Malva
	float ficha = (1.0 - smoothstep(0.26, 0.34, uv.x * aspecto / 1.778)) * (1.0 - smoothstep(0.23, 0.30, uv.y));
	o = sobre(o, s.rgb, s.a * 0.9 * (1.0 - ficha));
	COLOR = o;
}
