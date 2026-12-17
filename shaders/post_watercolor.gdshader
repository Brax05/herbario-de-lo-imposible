// Filtro de pantalla: termina el aspecto de acuarela sobre la imagen 3D.
// - pigmento disparejo (zonas mas cargadas y mas lavadas)
// - granulado en el grano del papel
shader_type canvas_item;

uniform sampler2D screen_tex : hint_screen_texture, filter_linear;
uniform sampler2D paper_tex : filter_linear_mipmap, repeat_enable;
uniform sampler2D noise_tex : filter_linear, repeat_enable;
uniform vec4 paper : source_color = vec4(0.961, 0.945, 0.910, 1.0);
uniform vec4 ink : source_color = vec4(0.29, 0.204, 0.149, 1.0);
uniform float grain_strength = 0.6;

float lum(vec3 c) { return dot(c, vec3(0.3, 0.59, 0.11)); }

void fragment() {
	vec2 uv = SCREEN_UV;
	// Nota: en el renderer Compatibility, leer la pantalla corrida unos pixeles
	// trae basura gris; por eso este filtro trabaja pixel a pixel
	// (el color que se sale de la linea ya viene en las texturas de los sprites).
	float n2 = texture(noise_tex, uv * vec2(7.0, 4.0) + 0.41).r;
	float n3 = texture(noise_tex, uv * vec2(1.3, 0.75) + 0.77).r;
	vec3 c = texture(screen_tex, uv).rgb;
	float sl = lum(c);
	float is_ink = 1.0 - smoothstep(0.28, 0.42, sl);
	float dens = clamp(1.0 - lum(c / paper.rgb), 0.0, 1.0);
	// Pigmento disparejo: zonas un poco mas cargadas y otras mas lavadas
	float turb = (n3 - 0.5) * 0.24 + (n2 - 0.5) * 0.10;
	vec3 outc = mix(c, paper.rgb, clamp(-turb, 0.0, 0.2) * dens * (1.0 - is_ink));
	outc *= 1.0 - clamp(turb, 0.0, 0.2) * dens * 0.6;
	// Granulado: el pigmento se mete en el grano del papel
	float pv = texture(paper_tex, uv * vec2(2.5, 1.4)).r;
	float g = (pv - 0.86) / 0.1;
	outc *= 1.0 + g * 0.07 * grain_strength * (0.5 + dens * 1.8);
	COLOR = vec4(clamp(outc, 0.0, 1.0), 1.0);
}
