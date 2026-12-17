// Sombra proyectada de Malva: una hoja de sprites vista desde arriba, pintada como una aguada azulada.
// Se multiplica sobre el suelo (blend_mul), con borde que se deshace y un nucleo mas oscuro bajo los pies.
shader_type spatial;
render_mode unshaded, cull_disabled, blend_mul, depth_draw_never, shadows_disabled;
uniform sampler2D tex : filter_linear_mipmap, repeat_disable;
uniform sampler2D noise_tex : filter_linear_mipmap, repeat_enable;
uniform float frames = 1.0;
uniform float rows = 1.0;
uniform float frame = 0.0;
uniform float row = 0.0;
uniform vec4 shade_col : source_color = vec4(0.52, 0.56, 0.72, 1.0);
uniform float strength = 0.75;
uniform vec2 foot_uv = vec2(0.318, 0.318);  // donde estan los pies dentro de la celda
uniform float lift = 0.0;                   // al saltar/correr la sombra se aclara

void fragment() {
	vec2 cell = clamp(UV, vec2(0.002), vec2(0.998));
	vec2 uv = (vec2(frame, row) + cell) / vec2(frames, rows);
	float a = texture(tex, uv).a;
	vec2 wp = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xz;
	float n = texture(noise_tex, wp * 0.35).r;
	float n2 = texture(noise_tex, wp * 1.6 + 3.1).r;
	// Se va aclarando lejos de los pies (luz que rodea la silueta)
	float far = length(cell - foot_uv);
	float fade = 1.0 - smoothstep(0.10, 0.75, far) * 0.55;
	// Contacto: mancha oscura bajo los pies
	float contact = 1.0 - smoothstep(0.0, 0.11, length((cell - foot_uv) * vec2(1.0, 1.3)));
	float k = clamp(a * (0.75 + 0.5 * n) * fade + contact * 0.55, 0.0, 1.0) * strength * (1.0 - lift * 0.4);
	// borde mojado: el pigmento se junta en la orilla
	float edge = smoothstep(0.15, 0.45, a) * (1.0 - smoothstep(0.45, 0.85, a));
	k = clamp(k + edge * 0.18 * n2 * strength, 0.0, 1.0);
	ALBEDO = mix(vec3(1.0), shade_col.rgb, k);
}
