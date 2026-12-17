// Mancha de acuarela que se vacia: hambre, sed y la hora. La textura trae tinta en R y la figura en G.
shader_type canvas_item;

uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec3 color : source_color = vec3(0.6, 0.3, 0.55);
uniform float nivel = 1.0;
uniform float alerta = 0.0;
varying vec4 modula;

void vertex() { modula = COLOR; }

void fragment() {
	vec3 t = texture(TEXTURE, UV).rgb;
	float n = texture(noise_tex, UV * 0.7).r;
	float borde = 0.90 - nivel * 0.74 + sin(UV.x * 9.0 + TIME * 1.1) * 0.014 + (n - 0.5) * 0.10;
	float lleno = smoothstep(borde - 0.012, borde + 0.012, UV.y);
	float orilla = lleno * (1.0 - smoothstep(0.0, 0.07, UV.y - borde));
	vec3 pig = mix(color * 1.12, color * 0.74, clamp((n - 0.35) * 1.4 + orilla * 0.6, 0.0, 1.0));
	vec3 papel = mix(vec3(0.965, 0.95, 0.915), vec3(0.90, 0.52, 0.44), alerta * (0.45 + 0.35 * sin(TIME * 4.0)));
	vec3 c = mix(papel, pig, lleno);
	c = mix(c, vec3(0.17, 0.13, 0.12), t.r);
	COLOR = vec4(c, max(t.r, t.g)) * modula;
}
