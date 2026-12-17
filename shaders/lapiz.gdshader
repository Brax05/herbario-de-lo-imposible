// Dibujo de la agenda: en lapiz hasta conocerlo (visto = 0), a todo color despues (visto = 1).
shader_type canvas_item;
uniform float visto = 1.0;
uniform float umbral = 0.42;     // dibujos chicos: la linea ya llega aclarada, se sube
uniform vec3 grafito : source_color = vec3(0.42, 0.39, 0.37);
uniform sampler2D noise_tex : filter_linear, repeat_enable;

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	float l = dot(c.rgb, vec3(0.3, 0.59, 0.11));
	float n = texture(noise_tex, UV * 0.9).r;
	float linea = c.a * (1.0 - smoothstep(umbral * 0.38, umbral, l));
	float raya = c.a * smoothstep(0.30, 0.0, abs(fract((UV.x + UV.y) * 13.0) - 0.5)) * (1.0 - smoothstep(0.35, 0.65, l)) * 0.35;
	vec4 lapiz = vec4(grafito, max(linea * (0.45 + n * 0.5), raya) * 0.85);
	// el color entra como una mancha de agua
	float k = smoothstep(-0.12, 0.12, visto * 1.5 - 0.25 - n);
	vec3 col = mix(lapiz.rgb, c.rgb, k);
	COLOR = vec4(col, mix(lapiz.a, c.a, k) * COLOR.a);
}
